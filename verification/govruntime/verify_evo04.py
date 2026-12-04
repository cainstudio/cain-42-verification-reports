#!/usr/bin/env python3
"""Clean-room verifier for CAIN-42 Evolution 04 certified runtime history.

Imports NOTHING from CAIN: Python stdlib + `cryptography` (Ed25519) only. Everything is recomputed
independently from the export: canonical JSON, domain-separated SHA-256, RFC 6962 Merkle roots,
replica-set digest, vote statements, quorum certificates, op signatures by role, height/parent-root
chain, final state root, lease digests, execution-commitment digests, lease-within-grant, lease
lifecycle ordering vs revocation/epoch/expiry, budget accounting, epoch monotonicity, the evidence hash
chain, receipt binding, and the four-way consistency verdicts.

Usage:  python3 verify_evo04.py export.json   (exit 0 = all checks pass)
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


# ---- independent primitives -------------------------------------------------------------------------
def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def h(x: Any) -> str:
    return hashlib.sha256(cj(x) if isinstance(x, (dict, list)) else str(x).encode()).hexdigest()


def dd(domain: str, obj: Any) -> str:
    return h({"d": domain, "o": obj})


def mth(items: List[Any]) -> str:
    lv = [hashlib.sha256(b"\x00" + cj(i)).digest() for i in items]
    if not lv:
        return hashlib.sha256(b"").hexdigest()

    def r(xs):
        if len(xs) == 1:
            return xs[0]
        k = 1
        while k * 2 < len(xs):
            k *= 2
        return hashlib.sha256(b"\x01" + r(xs[:k]) + r(xs[k:])).digest()
    return r(lv).hex()


def sroot(state: Dict[str, Any]) -> str:
    return mth([[k, dd("cain.evo04.section.v1", state[k])] for k in sorted(state)])


def ed_ok(pub_b64: str, payload: Any, sig_b64: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(base64.b64decode(sig_b64), cj(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def op_sig_ok(op: Dict[str, Any], pub: str) -> bool:
    return bool(pub) and ed_ok(pub, {"type": op.get("type"), "body": op.get("body"), "signer": op.get("signer")},
                               op.get("sig", ""))


COMMIT_FIELDS = ("tenant", "principal", "agent", "capability", "action", "resource", "params_hash", "tool_ref",
                 "model_ref", "runtime_id", "runtime_measurement", "policy_version", "governance_epoch",
                 "risk_at_issue", "trust_at_issue", "nonce")


def commitment_of(lease: Dict[str, Any]) -> str:
    c = {k: lease[k] for k in COMMIT_FIELDS}
    c.update({"authority_ref": lease["grant_id"], "state_root": lease["state_root"],
              "plan_digest": lease.get("plan_digest", "")})
    return dd("cain.evo04.commitment.v1", c)


def expected_effect(resource: str, action: str, p_hash: str) -> str:
    return dd("cain.evo04.effect.v1", {"resource": resource, "action": action, "params_hash": p_hash})


def verdict(commit: str, exp_eff: str, att, obs, rc) -> List[str]:
    f = []
    if att is None:
        f.append("UNATTESTED")
    if obs is None:
        f.append("UNOBSERVED")
    if att is not None:
        if att["attempted_commitment"] != commit or att["status"] != "EXECUTED":
            f.append("AUTHORIZED_NE_EXECUTED")
        if rc.get("executed_commitment") != att["attempted_commitment"] or rc.get("status") != att["status"]:
            f.append("EXECUTED_NE_REPORTED")
    if obs is not None:
        if obs["effect"] != exp_eff:
            f.append("AUTHORIZED_NE_OBSERVED")
        if rc.get("effect") != obs["effect"] or int(rc.get("amount", -1)) != int(obs["amount"]):
            f.append("OBSERVED_NE_REPORTED")
    if rc.get("commitment") != commit:
        f.append("RECEIPT_WRONG_COMMITMENT")
    return sorted(set(f))


# ---- verification -----------------------------------------------------------------------------------
def verify_export(ex: Dict[str, Any]) -> Dict[str, Any]:
    checks: List[Dict[str, Any]] = []

    def chk(name: str, ok: bool, detail: Any = "") -> bool:
        checks.append({"check": name, "ok": bool(ok), "detail": detail if not ok else ""})
        return ok

    rsd = ex["replica_set"]
    keys = {rid: pub for rid, pub in rsd["keys"]}
    n = len(keys)
    f = (n - 1) // 3
    thr = 2 * f + 1
    chk("replica_set.bft_size", n >= 4 and len(set(keys.values())) == n, {"n": n})
    set_digest = dd("cain.evo04.replicaset.v1", rsd)
    gen, log, fin = ex["genesis"], ex["log"], ex["final_state"]

    admins, risk = dict(gen["admins"]), dict(gen["risk_services"])
    agents: Dict[str, str] = {}        # grant_id -> agent pub
    grants: Dict[str, Dict[str, Any]] = {}
    runtimes: Dict[str, str] = {}
    witnesses: Dict[str, Dict[str, Any]] = {}
    leases: Dict[str, Dict[str, Any]] = {}
    lease_state: Dict[str, Dict[str, Any]] = {}
    revoked = {k: set() for k in ("agent", "principal", "capability", "lease", "runtime", "grant")}
    epoch, policy = gen["governance_epoch"], gen["policy_version"]
    atts: Dict[str, List[Dict[str, Any]]] = {}
    obss: Dict[str, Dict[str, Any]] = {}
    settles: Dict[str, Dict[str, Any]] = {}
    ev_head, ev_count = gen["evidence"]["head"], gen["evidence"]["count"]
    parent, last_now, prev_h = sroot(gen), gen["time_ms"], 0
    qc_ok_all = sig_ok_all = chain_ok = True
    seen_ops: set = set()
    problems: List[str] = []

    def bad(msg: str) -> None:
        problems.append(msg)

    for i, ent in enumerate(log):
        op, qc = ent["op"], ent["qc"]
        st = qc["statement"]
        good = set()
        for rid, sig in qc["signatures"]:
            if rid in keys and rid not in good and ed_ok(keys[rid], st, sig):
                good.add(rid)
        if not (st.get("domain") == "cain.evo04.vote.v1" and st.get("cluster_id") == rsd["cluster_id"]
                and st.get("membership_epoch") == rsd["membership_epoch"] and st.get("replica_set") == set_digest
                and len(good) >= thr and st.get("op_digest") == dd("cain.evo04.op.v1", op)):
            qc_ok_all = False
            bad(f"qc@{i}")
        if st["height"] != prev_h + 1 or st["parent_root"] != parent:
            chain_ok = False
            bad(f"chain@{i}")
        prev_h, parent = st["height"], st["post_root"]
        t, b, signer = op.get("type"), op.get("body") or {}, op.get("signer", "")
        now = int(b.get("now_ms", -1))
        od_i = dd("cain.evo04.op.v1", op)
        if now <= last_now - 30_000 or od_i in seen_ops:     # stale beyond window, or replayed op
            bad(f"time_regression@{i}")
        seen_ops.add(od_i)
        last_now = max(last_now, now)
        # signature by role
        if t in ("SET_RISK", "SET_TRUST"):
            ok = op_sig_ok(op, risk.get(signer, "")) or op_sig_ok(op, admins.get(signer, ""))
        elif t == "ISSUE_LEASE":
            g = grants.get(b["lease"]["grant_id"], {})
            ok = signer == g.get("agent") and op_sig_ok(op, g.get("agent_pub", ""))
        elif t in ("START", "CHECKPOINT", "SETTLE"):
            L = leases.get(b["lease_id"], {})
            ok = signer == L.get("runtime_id") and op_sig_ok(op, runtimes.get(signer, ""))
        elif t in ("ATTEST", "OBSERVE"):
            w = witnesses.get(signer, {})
            ok = w.get("role") == ("BOUNDARY" if t == "ATTEST" else "OBSERVER") and op_sig_ok(op, w.get("pub", ""))
        elif t == "EVIDENCE":
            ok = any(op_sig_ok(op, k) for k in (admins.get(signer, ""), runtimes.get(signer, ""),
                                                witnesses.get(signer, {}).get("pub", "")))
        elif t == "FLAG_OVERDUE":
            ok = op_sig_ok(op, witnesses.get(signer, {}).get("pub", "")) or op_sig_ok(op, admins.get(signer, ""))
        else:
            ok = op_sig_ok(op, admins.get(signer, ""))
        if not ok:
            sig_ok_all = False
            bad(f"op_sig@{i}:{t}")
        # independent semantic replay of the authority-relevant ops
        if t == "GRANT":
            grants[b["grant_id"]] = dict(b)
            if b.get("parent_grant"):
                p = grants.get(b["parent_grant"])
                if p is None or not all(set(b[k]) <= set(p[k]) for k in ("capabilities", "resources", "actions", "tools", "models")) \
                        or b["expires_ms"] > p["expires_ms"] or b["tenant"] != p["tenant"]:
                    bad(f"delegation_widens@{i}")
        elif t == "REGISTER_RUNTIME":
            runtimes[b["runtime_id"]] = b["pub"]
        elif t == "REGISTER_WITNESS":
            witnesses[b["witness_id"]] = {"pub": b["pub"], "role": b["role"]}
        elif t == "REVOKE":
            revoked[b["kind"]].add(b["subject"])
            changed = True
            while changed:
                changed = False
                for gid, g in grants.items():
                    if gid not in revoked["grant"] and ((g.get("parent_grant") in revoked["grant"]) or
                                                        g["agent"] in revoked["agent"] or g["principal"] in revoked["principal"]):
                        revoked["grant"].add(gid)
                        changed = True
        elif t == "ADVANCE_EPOCH":
            if int(b["to_epoch"]) != epoch + 1:
                bad(f"epoch_not_successor@{i}")
            epoch = int(b["to_epoch"])
        elif t == "SET_POLICY":
            policy = b["policy_version"]
        elif t == "ISSUE_LEASE":
            L = b["lease"]
            g = grants.get(L["grant_id"])
            if dd("cain.evo04.lease.v1", L) != b["lease_digest"]:
                bad(f"lease_digest@{i}")
            if commitment_of(L) != L["commitment"]:
                bad(f"commitment_recompute@{i}")
            if g is None or L["resource"] not in g["resources"] or L["action"] not in g["actions"] \
                    or L["capability"] not in g["capabilities"] or L["tool"] not in g["tools"] \
                    or L["model"] not in g["models"] or L["tenant"] != g["tenant"] or L["agent"] != g["agent"] \
                    or L["principal"] != g["principal"] or L["expires_ms"] > g["expires_ms"]:
                bad(f"lease_outside_grant@{i}")
            if L["expires_ms"] - L["issued_ms"] > 300_000:
                bad(f"lease_ttl@{i}")
            if L["governance_epoch"] != epoch or L["policy_version"] != policy:
                bad(f"lease_epoch@{i}")
            if g is not None and (g["grant_id"] in revoked["grant"] or g["agent"] in revoked["agent"]):
                bad(f"lease_after_revocation@{i}")
            leases[L["lease_id"]] = L
            lease_state[L["lease_id"]] = {"issued_at": i, "epoch": epoch, "policy": policy, "starts": 0}
        elif t == "START":
            L, ls = leases.get(b["lease_id"]), lease_state.get(b["lease_id"])
            if L is None:
                bad(f"start_unknown_lease@{i}")
            else:
                ls["starts"] += 1
                g = grants[L["grant_id"]]
                if ls["starts"] > 1:
                    bad(f"double_start@{i}")
                if ls["epoch"] != epoch or ls["policy"] != policy:
                    bad(f"start_cross_epoch@{i}")
                if now > L["expires_ms"]:
                    bad(f"start_after_expiry@{i}")
                if g["grant_id"] in revoked["grant"] or L["agent"] in revoked["agent"] or L["runtime_id"] in revoked["runtime"] \
                        or L["capability"] in revoked["capability"] or L["lease_id"] in revoked["lease"]:
                    bad(f"start_after_revocation@{i}")
                if b.get("commitment") != L["commitment"]:
                    bad(f"start_commitment@{i}")
        elif t == "ATTEST":
            atts.setdefault(b["lease_id"], []).append(b)
        elif t == "OBSERVE":
            obss[b["lease_id"]] = b
        elif t == "SETTLE":
            L, rc = leases.get(b["lease_id"]), b["receipt"]
            if L is None or lease_state[b["lease_id"]]["starts"] != 1:
                bad(f"settle_without_start@{i}")
            elif rc.get("commitment") != L["commitment"] or rc.get("lease_id") != L["lease_id"]:
                settles[b["lease_id"]] = {"receipt": rc, "atts": list(atts.get(b["lease_id"], [])),
                                          "obs": obss.get(b["lease_id"])}
            else:
                settles[b["lease_id"]] = {"receipt": rc, "atts": list(atts.get(b["lease_id"], [])),
                                          "obs": obss.get(b["lease_id"])}
        elif t == "EVIDENCE":
            ev_head = dd("cain.evo04.evidence.v1", {"prev": ev_head, "kind": b["kind"], "digest": b["digest"], "signer": signer})
            ev_count += 1

    chk("qc.all_valid_2f+1_distinct_registered", qc_ok_all, [p for p in problems if p.startswith("qc@")][:5])
    chk("op.signatures_by_role", sig_ok_all, [p for p in problems if p.startswith("op_sig@")][:5])
    chk("chain.height_and_parent_root_continuity", chain_ok, [p for p in problems if p.startswith("chain@")][:5])
    chk("state.final_root_equals_last_qc_post_root", (not log and sroot(fin) == sroot(gen)) or
        (log and sroot(fin) == log[-1]["qc"]["statement"]["post_root"] and fin["height"] == len(log)))
    for name, pref in (("lease.digests", "lease_digest@"), ("commitment.recomputed", "commitment_recompute@"),
                       ("lease.within_grant", "lease_outside_grant@"), ("lease.ttl_cap", "lease_ttl@"),
                       ("lease.epoch_policy_current", "lease_epoch@"), ("lease.not_after_revocation", "lease_after_revocation@"),
                       ("start.single_use", "double_start@"), ("start.same_epoch", "start_cross_epoch@"),
                       ("start.before_expiry", "start_after_expiry@"), ("start.not_after_revocation", "start_after_revocation@"),
                       ("start.commitment_bound", "start_commitment@"), ("start.known_lease", "start_unknown_lease@"),
                       ("settle.after_start", "settle_without_start@"), ("epoch.successor_only", "epoch_not_successor@"),
                       ("delegation.attenuates", "delegation_widens@"), ("time.window_and_no_replay", "time_regression@")):
        chk(name, not any(p.startswith(pref) for p in problems), [p for p in problems if p.startswith(pref)][:5])
    chk("evidence.hash_chain_recomputed", ev_head == fin["evidence"]["head"] and ev_count == fin["evidence"]["count"])
    # receipts: independent verdict recomputation vs what replicas recorded
    vbad = []
    for lid, s in settles.items():
        L = leases[lid]
        a = next((x for x in s["atts"] if x["status"] == "EXECUTED"), s["atts"][-1] if s["atts"] else None)
        mine = verdict(L["commitment"], expected_effect(L["resource"], L["action"], L["params_hash"]), a, s["obs"], s["receipt"])
        rec = fin["receipts"].get(lid, {})
        if rec.get("discrepancies") != mine or rec.get("verdict") != ("CONSISTENT" if not mine else "DISCREPANT") \
                or rec.get("receipt_digest") != dd("cain.evo04.receipt.v1", s["receipt"]):
            vbad.append(lid)
    chk("receipts.verdicts_recomputed", not vbad, vbad[:5])
    # budgets: every RESERVE matches a certified ISSUE_LEASE; never over the limit at any prefix
    bbad = []
    for bid, bud in fin["budgets"].items():
        res = spent = 0
        reserved_by = {}
        for hgt, kind, lid, amt in bud["history"]:
            if kind == "RESERVE":
                L = leases.get(lid)
                if L is None or L["budget_id"] != bid or int(L["amount"]) != amt:
                    bbad.append(f"{bid}:reserve_unbacked:{lid}")
                res += amt
                reserved_by[lid] = amt
            elif kind == "REFUND":
                res -= reserved_by.pop(lid, 0)
            elif kind in ("SETTLE", "OVERDUE_CHARGE"):
                res -= reserved_by.pop(lid, 0)
                spent += amt
                if lid in leases and amt > int(leases[lid]["amount"]):
                    bbad.append(f"{bid}:overcharge:{lid}")
            if res + spent > bud["limit"]:
                bbad.append(f"{bid}:over_limit@{hgt}")
        if res != bud["reserved"] or spent != bud["spent"]:
            bbad.append(f"{bid}:totals")
    chk("budget.no_double_spend_and_totals", not bbad, bbad[:5])
    chk("authority.only_from_grant_ops", set(fin["grants"]) == set(grants))
    return {"ok": all(c["ok"] for c in checks), "checks": checks, "heights": len(log),
            "verifier": "cain.evo04.cleanroom.v1", "imports": "stdlib+cryptography"}


def main(argv: List[str]) -> int:
    ex = json.load(open(argv[1]))
    r = verify_export(ex)
    print(json.dumps({"ok": r["ok"], "heights": r["heights"],
                      "checks": {c["check"]: ("PASS" if c["ok"] else f"FAIL {c['detail']}") for c in r["checks"]}}, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
