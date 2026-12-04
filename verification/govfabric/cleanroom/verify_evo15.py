#!/usr/bin/env python3
"""CAIN-42 E15 -- CLEAN-ROOM GOVERNANCE PROGRAM PROOF VERIFIER.

ZERO CAIN imports. Re-implements, from docs/evolution15/PROTOCOL.md, everything needed to check a
cain.govfabric.program-proof/1 without running or trusting CAIN code:

  canonical JSON (sorted keys, no whitespace, UTF-8), domain-separated SHA-256 digests, RFC 6962
  Merkle roots, E04 / registry state roots, replica-set digests, quorum certificates (2f+1 distinct
  registered Ed25519 signers over one vote statement), governance routing, the GOV-IR interpreter
  (every check, the authorization floor) and the decision digest.

Usage:
    python3 verify_evo15.py PROOF.json --pinned-e04 HEX --pinned-registry HEX
    python3 verify_evo15.py --vectors VECTORS.json      (each vector carries its own pins + expectation)
Exit 0 = verified (all vectors matched), 1 = rejected / mismatch, 2 = usage error.

The pinned replica-set digests MUST come from you (out of band). A proof checked against digests
taken from the proof itself is only internally consistent.

Known limit: this is an independent re-implementation by the same project, not a third party; it
shares the protocol specification (and therefore any specification mistake) with CAIN.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping, Tuple

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except ImportError:                                                  # pragma: no cover
    print("needs the 'cryptography' package", file=sys.stderr)
    sys.exit(2)

RISK = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
NON_EXECUTING = {"DEGRADED", "QUARANTINED", "CONTAINED", "RECOVERY", "REVALIDATION"}
CAPS = ("READ_RESOURCE", "WRITE_RESOURCE", "EXECUTE_PROCESS", "CONNECT_NETWORK", "CALL_TOOL",
        "SPAWN_WORKLOAD", "MIGRATE_WORKLOAD", "DELEGATE", "RECOVER", "QUARANTINE")
TERM = {"EXECUTE": "ALLOW", "DENY": "DENY", "QUARANTINE": "QUARANTINE", "REQUIRE_REAUTH": "REAUTH",
        "ESCALATE": "ESCALATE"}
REQ_KEYS = {"schema", "domain", "agent", "capability", "resource", "params", "epoch", "lease_id", "nonce", "sig"}


# ------------------------------------------------------------------------------ primitives
def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def dg(domain: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": domain, "o": obj})).hexdigest()


def merkle(items: List[Any]) -> str:
    leaves = [hashlib.sha256(b"\x00" + cj(x)).digest() for x in items]
    if not leaves:
        return hashlib.sha256(b"").hexdigest()

    def mth(h: List[bytes]) -> bytes:
        if len(h) == 1:
            return h[0]
        k = 1
        while k * 2 < len(h):
            k *= 2
        return hashlib.sha256(b"\x01" + mth(h[:k]) + mth(h[k:])).digest()
    return mth(leaves).hex()


def ed_ok(pub: str, payload: Any, sig: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(base64.b64decode(sig), cj(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def e04_root(s: Mapping[str, Any]) -> str:
    return merkle([[k, dg("cain.evo04.section.v1", s[k])] for k in sorted(s)])


def reg_root(s: Mapping[str, Any]) -> str:
    return merkle([[k, dg("cain.govfabric.section.v1", s[k])] for k in sorted(s)])


def set_digest(rs: Mapping[str, Any]) -> str:
    return dg("cain.evo04.replicaset.v1", {"cluster_id": rs["cluster_id"], "membership_epoch": rs["membership_epoch"],
                                           "keys": [list(k) for k in rs["keys"]]})


def qc_ok(rs: Mapping[str, Any], qc: Mapping[str, Any]) -> bool:
    st = qc["statement"]
    if st.get("domain") != "cain.evo04.vote.v1" or st.get("cluster_id") != rs["cluster_id"] \
            or st.get("membership_epoch") != rs["membership_epoch"] or st.get("replica_set") != set_digest(rs):
        return False
    keys = {a: b for a, b in rs["keys"]}
    n = len(keys)
    good = set()
    for rid, sig in qc["signatures"]:
        if rid in keys and rid not in good and ed_ok(keys[rid], st, sig):
            good.add(rid)
    return len(good) >= 2 * ((n - 1) // 3) + 1


# ------------------------------------------------------------------------------ GOV-IR semantics
def covers(p: str, r: str) -> bool:
    if p.endswith(":*"):
        return r.split(":", 1)[0] == p[:-2]
    if p.endswith("/*"):
        b = p[:-2]
        r = r[:-2] if r.endswith("/*") else r
        return r == b or r.startswith(b + "/")
    return r == p


def route(reg: Mapping[str, Any], dom: str, cap: str, res: str) -> Tuple[bool, Any]:
    if dom != reg["constitution"]["domain"]:
        return False, "FOREIGN_DOMAIN"
    hits = [a for a in reg["active"].values()
            if any(e["cap"] == cap and covers(e["resource"], res) for e in reg["programs"][a["digest"]]["program"]["scope"])]
    if not hits:
        return False, "NO_GOVERNANCE_ROUTE"
    if len(hits) > 1:
        return False, "AMBIGUOUS_ROUTE"
    return True, hits[0]


def payload(req: Mapping[str, Any]) -> Dict[str, Any]:
    return {k: req[k] for k in sorted(REQ_KEYS - {"sig"}) if k in req}


def bad_request(req: Any) -> str:
    if not isinstance(req, dict) or set(req) != REQ_KEYS:
        return "BAD_REQUEST_SHAPE"
    if req["schema"] != "cain.govfabric.request/1" or req["capability"] not in CAPS:
        return "BAD_REQUEST_FIELD"
    for k in ("domain", "agent", "nonce", "sig"):
        if not isinstance(req[k], str) or not req[k]:
            return "BAD_REQUEST_FIELD"
    if not isinstance(req["lease_id"], str) or not isinstance(req["params"], dict):
        return "BAD_REQUEST_FIELD"
    if type(req["epoch"]) is not int:
        return "BAD_REQUEST_FIELD"
    r = req["resource"]
    if not isinstance(r, str) or ":" not in r or "*" in r:
        return "BAD_RESOURCE"
    return ""


class Machine:
    def __init__(self, s, reg, prog, act, req, now):
        self.s, self.reg, self.p, self.act, self.q, self.now = s, reg, prog, act, req, now
        self.g = [g for g in s["grants"].values() if g["agent"] == req["agent"] and g["tenant"] == req["domain"]]

    def sig_by(self, g) -> bool:
        return ed_ok(g["agent_pub"], payload(self.q), self.q["sig"])

    def IDENTITY(self):
        if not self.g:
            return False, "UNKNOWN_IDENTITY"
        return (True, "") if any(self.sig_by(g) for g in self.g) else (False, "BAD_AGENT_SIGNATURE")

    def AUTHORITY(self):
        rv, q = self.s["revoked"], self.q
        for g in self.g:
            if q["capability"] in g["capabilities"] and q["resource"] in g["resources"] and g["expires_ms"] > self.now \
                    and g["governance_epoch"] <= self.s["governance_epoch"] and g["grant_id"] not in rv["grant"] \
                    and g["principal"] not in rv["principal"] and self.sig_by(g):
                return True, ""
        return False, "NO_CERTIFIED_AUTHORITY"

    def SCOPE(self):
        ok = any(e["cap"] == self.q["capability"] and covers(e["resource"], self.q["resource"]) for e in self.p["scope"])
        return (True, "") if ok else (False, "OUT_OF_PROGRAM_SCOPE")

    def EPOCH(self):
        e = self.s["governance_epoch"]
        if self.q["epoch"] != e:
            return False, "STALE_OR_FUTURE_EPOCH"
        if not self.p["valid_from_epoch"] <= e <= self.p["valid_until_epoch"]:
            return False, "PROGRAM_EXPIRED_OR_NOT_YET_VALID"
        if e < self.act["activation_epoch"]:
            return False, "PROGRAM_NOT_YET_ACTIVE"
        return True, ""

    def LEASE(self):
        lid = self.q["lease_id"]
        le = self.s["leases"].get(lid) if lid else None
        if le is None:
            return False, "NO_LEASE"
        ok = (le["status"] == "ISSUED" and le["agent"] == self.q["agent"] and le["tenant"] == self.q["domain"]
              and le["capability"] == self.q["capability"] and le["resource"] == self.q["resource"]
              and le["expires_ms"] > self.now and le["governance_epoch"] == self.s["governance_epoch"]
              and le["policy_version"] == self.s["policy_version"] and lid not in self.s["revoked"]["lease"])
        return (True, "") if ok else (False, "LEASE_INVALID")

    def REVOCATION(self):
        rv, q = self.s["revoked"], self.q
        if q["agent"] in rv["agent"]:
            return False, "AGENT_REVOKED"
        if q["capability"] in rv["capability"]:
            return False, "CAPABILITY_REVOKED"
        if q["lease_id"] and q["lease_id"] in rv["lease"]:
            return False, "LEASE_REVOKED"
        if self.s["incidents"].get(q["agent"], "NORMAL") in NON_EXECUTING:
            return False, "AGENT_IN_INCIDENT"
        return True, ""

    def step(self, ins) -> Tuple[bool, str]:
        op = ins["op"]
        named = {"IDENTITY_CHECK": self.IDENTITY, "AUTHORITY_CHECK": self.AUTHORITY, "SCOPE_CHECK": self.SCOPE,
                 "EPOCH_CHECK": self.EPOCH, "LEASE_CHECK": self.LEASE, "REVOCATION_CHECK": self.REVOCATION}
        if op in named:
            return named[op]()
        q, s = self.q, self.s
        if op == "CAPABILITY_CHECK":
            return q["capability"] in ins["allow"], "CAPABILITY_NOT_ALLOWED"
        if op == "RESOURCE_CHECK":
            return any(covers(p, q["resource"]) for p in ins["prefixes"]), "RESOURCE_NOT_ALLOWED"
        if op == "RISK_CHECK":
            lvl = s["risk"].get(q["agent"], "LOW")
            rank = RISK.index(lvl) if lvl in RISK else len(RISK)
            return rank <= RISK.index(ins["max"]), "RISK_TOO_HIGH"
        if op == "TRUST_CHECK":
            t = s["trust"].get(q["agent"], 500)
            return isinstance(t, int) and t >= ins["min"], "TRUST_TOO_LOW"
        if op == "TIME_CHECK":
            return ins["not_before_ms"] <= self.now <= ins["not_after_ms"], "OUTSIDE_TIME_WINDOW"
        if op == "POLICY_CHECK":
            if ins["param"] not in q["params"]:
                return False, "PARAM_MISSING"
            x, v, c = q["params"][ins["param"]], ins["value"], ins["cmp"]
            if c == "eq":
                ok = type(x) is type(v) and x == v
            elif c == "in":
                ok = any(type(x) is type(y) and x == y for y in v)
            elif c in ("le", "ge"):
                ok = type(x) is int and (x <= v if c == "le" else x >= v)
            else:
                ok = isinstance(x, str) and x.startswith(v)
            return ok, "POLICY_" + c.upper()
        return False, "UNKNOWN_INSTRUCTION"

    def floor(self):
        for name in ("IDENTITY", "AUTHORITY", "SCOPE", "EPOCH", "REVOCATION"):
            ok, why = getattr(self, name)()
            if not ok:
                return False, f"FLOOR_{name}:{why}"
        if self.q["capability"] != "READ_RESOURCE":
            ok, why = self.LEASE()
            if not ok:
                return False, "FLOOR_LEASE:" + why
        c = self.reg["constitution"]
        if not all(any(x["cap"] == e["cap"] and covers(x["resource"], e["resource"]) for x in c["ceiling"])
                   for e in self.p["scope"]) or any(e["cap"] in c.get("forbidden_caps", []) for e in self.p["scope"]):
            return False, "FLOOR_CONSTITUTION:PROGRAM_ABOVE_CEILING"
        return True, ""

    def run(self):
        trace: List[List[Any]] = []
        for pc, ins in enumerate(self.p["code"]):
            if ins["op"] in TERM:
                v = TERM[ins["op"]]
                trace.append([pc, ins["op"], "TERMINAL"])
                if v == "ALLOW":
                    ok, why = self.floor()
                    if not ok:
                        trace.append([-1, "FLOOR", "FAIL", why])
                        return "DENY", why, trace
                    trace.append([-1, "FLOOR", "PASS"])
                    return "ALLOW", "EXECUTE", trace
                return v, ins.get("reason", ins["op"]), trace
            ok, why = self.step(ins)
            if not ok:
                trace.append([pc, ins["op"], "FAIL", why])
                return ins["on_fail"], f"{ins['op']}:{why}", trace
            trace.append([pc, ins["op"], "PASS"])
        return "DENY", "FELL_THROUGH", trace


def decide(s, sqc, reg, rqc, req, now) -> Dict[str, Any]:
    base = {"schema": "cain.govfabric.decision/1", "engine": "cain-govfabric-engine/15.0.0", "now_ms": now,
            "request_digest": dg("cain.govfabric.request.v1", req), "program_id": "", "program_digest": "",
            "registry_height": reg["height"], "registry_root": rqc["statement"]["post_root"],
            "e04_height": s["height"], "e04_root": sqc["statement"]["post_root"], "epoch": s["governance_epoch"]}

    def out(v, why, trace):
        d = dict(base, verdict=v, reason=why, trace=trace, trace_digest=dg("cain.govfabric.trace.v1", trace))
        d["decision_digest"] = dg("cain.govfabric.decision.v1", d)
        return d
    if type(now) is not int or now < s["time_ms"]:
        return out("DENY", "CLOCK_BEFORE_CERTIFIED_STATE", [])
    b = bad_request(req)
    if b:
        return out("DENY", b, [])
    ok, hit = route(reg, req["domain"], req["capability"], req["resource"])
    if not ok:
        return out("DENY", hit, [])
    ent = reg["programs"][hit["digest"]]
    if ent["status"] != "ACTIVE":
        return out("DENY", "ROUTED_PROGRAM_NOT_ACTIVE", [])
    if dg("cain.govfabric.program.v1", ent["program"]) != hit["digest"]:
        return out("DENY", "PROGRAM_DIGEST_MISMATCH", [])     # G13: modified program fails closed
    base.update(program_id=ent["program"]["program_id"], program_digest=hit["digest"])
    return out(*Machine(s, reg, ent["program"], hit, req, now).run())


def verify(proof: Mapping[str, Any], pin_e04: str, pin_reg: str) -> Dict[str, Any]:
    try:
        if proof.get("schema") != "cain.govfabric.program-proof/1":
            return {"ok": False, "reason": "BAD_SCHEMA"}
        if dg("cain.govfabric.proof.v1", {k: v for k, v in proof.items() if k != "proof_digest"}) != proof.get("proof_digest"):
            return {"ok": False, "reason": "PROOF_DIGEST_MISMATCH"}
        e, r = proof["e04"], proof["registry"]
        if set_digest(e["replica_set"]) != pin_e04 or set_digest(r["replica_set"]) != pin_reg:
            return {"ok": False, "reason": "REPLICA_SET_NOT_PINNED"}
        if e["replica_set"]["cluster_id"].startswith("govfabric:") or not r["replica_set"]["cluster_id"].startswith("govfabric:") \
                or not r["qc"]["statement"]["cluster_id"].startswith("govfabric:"):
            return {"ok": False, "reason": "CLUSTER_ROLE_CONFUSION"}
        if not qc_ok(e["replica_set"], e["qc"]) or e["qc"]["statement"]["post_root"] != e04_root(e["state"]) \
                or e["qc"]["statement"]["height"] != e["state"]["height"]:
            return {"ok": False, "reason": "E04_STATE_NOT_CERTIFIED"}
        if not qc_ok(r["replica_set"], r["qc"]) or r["qc"]["statement"]["post_root"] != reg_root(r["state"]) \
                or r["qc"]["statement"]["height"] != r["state"]["height"]:
            return {"ok": False, "reason": "REGISTRY_STATE_NOT_CERTIFIED"}
        d = decide(e["state"], e["qc"], r["state"], r["qc"], proof["request"], proof["now_ms"])
        if d != proof["decision"]:                             # whole object (E15-F2), not only its digest field
            return {"ok": False, "reason": "DECISION_DOES_NOT_REPLAY", "replayed_verdict": d["verdict"]}
        return {"ok": True, "reason": "PROOF_VERIFIED", "verdict": d["verdict"], "program_digest": d["program_digest"]}
    except Exception as ex:                                     # malformed proof -> rejected, never accepted
        return {"ok": False, "reason": "VERIFY_ERROR:" + type(ex).__name__}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("proof", nargs="?")
    ap.add_argument("--pinned-e04")
    ap.add_argument("--pinned-registry")
    ap.add_argument("--vectors")
    a = ap.parse_args(argv)
    if a.vectors:
        vs = json.load(open(a.vectors))
        bad = 0
        for v in vs["vectors"]:
            res = verify(v["proof"], v["pinned_e04"], v["pinned_registry"])
            match = res["ok"] == v["expect_ok"] and (not v["expect_ok"] or res["verdict"] == v["expect_verdict"])
            bad += not match
            print(f"{'MATCH' if match else 'MISMATCH'} {v['id']}: {res['reason']}")
        print(f"{len(vs['vectors']) - bad}/{len(vs['vectors'])} vectors matched")
        return 0 if bad == 0 else 1
    if not (a.proof and a.pinned_e04 and a.pinned_registry):
        ap.print_usage()
        return 2
    res = verify(json.load(open(a.proof)), a.pinned_e04, a.pinned_registry)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
