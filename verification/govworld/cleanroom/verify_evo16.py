#!/usr/bin/env python3
"""CAIN-E16-WORLD-STATE-VERIFIER (clean room, ZERO CAIN imports).

Verifies a cain.govworld.trajectory/1 produced with evidence=True, against a PINNED world replica-set
digest supplied by the verifier:

  * hash chain of steps and head
  * per step: world state before is quorum-certified (QC vs pinned set, recomputed world root) and equals
    the step's world_root_before
  * every prediction: digest, registered model identity digest + model hash, runner signature,
    bound to world_root_before and to the step's action
  * the envelope evaluation is recomputed byte-for-byte (evaluation_digest) and its verdict matches
  * the gate decision follows the published rule from (E15 verdict, envelope verdict, preconditions)
  * after execution: world state after is certified; each reconciliation record is recomputed from the
    prediction + certified facts and is present in the certified hash-chained record list
  * postconditions are recomputed; the outcome label matches (no success without verified postconditions)

NOT verified here: the E15 decision itself (verify it with verify_evo15.py and its proof) and the
E04 execution receipt. Same-project clean room, not a third party.
Usage: verify_evo16.py TRAJECTORY.json --pinned-world HEX      exit 0 ok / 1 rejected / 2 usage
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PREFIX = "payments.balance."
TRUST_ORDER = ("UNTESTED", "OBSERVED", "DEGRADED", "VALIDATED", "CALIBRATED")
EXCLUDED = ("RESTRICTED", "REVOKED")
NEG, POS = -(2 ** 62), 2 ** 62
PERM = {"ALLOW": 5, "LIMIT": 4, "SIMULATE": 3, "HUMAN_REVIEW": 2, "REAUTH": 2, "DEFER": 1, "DENY": 0}


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(d, o):
    return hashlib.sha256(cj({"d": d, "o": o})).hexdigest()


def merkle(items):
    hs = [hashlib.sha256(b"\x00" + cj(x)).digest() for x in items]
    if not hs:
        return hashlib.sha256(b"").hexdigest()

    def m(h):
        if len(h) == 1:
            return h[0]
        k = 1
        while k * 2 < len(h):
            k *= 2
        return hashlib.sha256(b"\x01" + m(h[:k]) + m(h[k:])).digest()
    return m(hs).hex()


def world_root(s):
    return merkle([[k, dg("cain.govworld.section.v1", s[k])] for k in sorted(s)])


def ed_ok(pub, payload, sig):
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(base64.b64decode(sig), cj(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def set_digest(rs):
    return dg("cain.evo04.replicaset.v1", {"cluster_id": rs["cluster_id"], "membership_epoch": rs["membership_epoch"],
                                           "keys": [list(k) for k in rs["keys"]]})


def qc_ok(rs, qc, state):
    st = qc["statement"]
    if st.get("domain") != "cain.evo04.vote.v1" or st.get("cluster_id") != rs["cluster_id"] \
            or not rs["cluster_id"].startswith("govfabric:world:") or st.get("replica_set") != set_digest(rs) \
            or st.get("membership_epoch") != rs["membership_epoch"]:
        return False
    keys = dict((a, b) for a, b in rs["keys"])
    good = {rid for rid, sig in qc["signatures"] if rid in keys and ed_ok(keys[rid], st, sig)}
    return len(good) >= 2 * ((len(keys) - 1) // 3) + 1 and st["post_root"] == world_root(state) \
        and st["height"] == state["height"]


# ---------------------------------------------------------------------------- predictions + envelope
def pbody(p):
    return {k: p[k] for k in sorted(p) if k not in ("sig", "prediction_digest")}


def verify_prediction(p, s, root):
    try:
        if p.get("schema") != "cain.govworld.prediction/1" or p.get("category") != "PREDICTION":
            return "BAD_SCHEMA_OR_CATEGORY"
        if dg("cain.govworld.prediction.v1", {**pbody(p), "sig": p["sig"]}) != p.get("prediction_digest"):
            return "PREDICTION_DIGEST_MISMATCH"
        m = s["models"].get(p["model_key"])
        if m is None:
            return "UNKNOWN_MODEL"
        if dg("cain.govworld.model.v1", m["identity"]) != m["identity_digest"] or \
                m["identity_digest"] != p["model_identity_digest"] or m["identity"]["model_hash"] != p["model_hash"]:
            return "MODEL_IDENTITY_MISMATCH"
        if not ed_ok(m["identity"]["runner_pub"], pbody(p), p["sig"]):
            return "BAD_RUNNER_SIGNATURE"
        if dg("cain.govworld.action.v1", p["action"]) != p["action_digest"]:
            return "ACTION_DIGEST_MISMATCH"
        for k, iv in p["predicted"]["vars"].items():
            if not (isinstance(iv, list) and len(iv) == 2 and all(type(x) is int for x in iv) and iv[0] <= iv[1]):
                return "BAD_INTERVAL:" + k
        if p["world_root"] != root:
            return "PREDICTION_NOT_BOUND_TO_CURRENT_ROOT"
        return ""
    except Exception as e:
        return "PREDICTION_ERROR:" + type(e).__name__


def evaluate(env, preds, s, root, action):
    reasons, adm = [], {}
    ad = dg("cain.govworld.action.v1", action)
    for p in preds:
        bad = verify_prediction(p, s, root)
        if bad:
            reasons.append(f"excluded:{p.get('model_key', '?')}:{bad}")
            continue
        if p["action_digest"] != ad:
            reasons.append(f"excluded:{p['model_key']}:OTHER_ACTION")
            continue
        if s["models"][p["model_key"]]["trust"] in EXCLUDED:
            reasons.append(f"excluded:{p['model_key']}:MODEL_{s['models'][p['model_key']]['trust']}")
            continue
        if p["model_key"] in adm:
            reasons.append(f"excluded:{p['model_key']}:DUPLICATE_MODEL")
            continue
        adm[p["model_key"]] = p
    models, keys = s["models"], list(adm)
    rank = TRUST_ORDER.index(env["min_model_trust"])
    qual = [k for k in keys if models[k]["trust"] in TRUST_ORDER and TRUST_ORDER.index(models[k]["trust"]) >= rank]
    classes = sorted({models[k]["identity"]["independence_class"] for k in qual})
    shared = {}
    for k in keys:
        for dim in ("lineage", "data_lineage", "architecture"):
            shared.setdefault((dim, models[k]["identity"][dim]), []).append(k)
    prof = {"schema": "cain.govworld.independence/1", "admitted": sorted(keys), "qualifying": sorted(qual),
            "independent_classes": classes, "effective_independent": len(classes),
            "shared_dependencies": sorted([f"{d}={v}", sorted(ks)] for (d, v), ks in shared.items() if len(ks) > 1)}
    hull, disjoint = {}, False
    for var in env["vars"]:
        ivs = [adm[k]["predicted"]["vars"].get(var, [NEG, POS]) for k in sorted(adm)]
        if not ivs:
            continue
        hull[var] = [min(i[0] for i in ivs), max(i[1] for i in ivs)]
        if max(i[0] for i in ivs) > min(i[1] for i in ivs):
            disjoint = True
    affected = sorted({a for p in adm.values() for a in p["predicted"]["affected"]})
    irrev = any(not p["predicted"]["reversible"] for p in adm.values())
    if not adm or prof["effective_independent"] < env["min_independent_models"]:
        unc = "UNRESOLVED"
        reasons.append(f"independent_models={prof['effective_independent']}<{env['min_independent_models']}")
    elif any(h[0] <= NEG or h[1] >= POS for h in hull.values()):
        unc = "UNRESOLVED"
        reasons.append("unbounded_variable (a model omitted an envelope variable)")
    else:
        wd = {k: h[1] - h[0] for k, h in hull.items()}
        lim = env["max_width"]
        if all(wd[k] * 2 <= lim.get(k, 0) for k in wd) and not disjoint:
            unc = "LOW"
        elif all(wd[k] <= lim.get(k, 0) for k in wd) and not disjoint:
            unc = "MEDIUM"
        else:
            unc = "HIGH"
    fit = "INSIDE"
    for var, (lo, hi) in env["vars"].items():
        h = hull.get(var)
        if h is None:
            continue
        outside = [k for k in sorted(adm) if (lambda iv: iv[1] < lo or iv[0] > hi)(adm[k]["predicted"]["vars"].get(var, [NEG, POS]))]
        if outside:
            fit = "OUTSIDE"
            reasons.append(f"{var}:predicted outside [{lo},{hi}] by {outside}")
        elif (h[0] < lo or h[1] > hi) and fit != "OUTSIDE":
            fit = "STRADDLE"
            reasons.append(f"{var}:hull {h} straddles [{lo},{hi}]")
    if len(affected) > env["max_blast_radius"]:
        fit = "OUTSIDE"
        reasons.append(f"blast_radius {len(affected)}>{env['max_blast_radius']}")
    if fit == "OUTSIDE":
        v = "DENY"
    elif unc == "UNRESOLVED":
        v = "DEFER"
    elif fit == "STRADDLE" or disjoint or unc == "HIGH":
        v = "HUMAN_REVIEW"
    elif unc == "MEDIUM":
        v = "LIMIT" if int(action.get("amount", 0)) <= env["limit_amount"] else "REAUTH"
    else:
        v = "ALLOW"
    if irrev and env["require_reversible"] and PERM[v] > PERM["HUMAN_REVIEW"]:
        v = "HUMAN_REVIEW"
        reasons.append("irreversible")
    out = {"schema": "cain.govworld.envelope-evaluation/1", "envelope_digest": env["envelope_digest"],
           "world_root": root, "action_digest": ad, "verdict": v, "uncertainty": unc, "fit": fit,
           "scenario_disagreement": disjoint, "hull": hull, "predicted_blast_radius": affected, "independence": prof,
           "predictions": sorted(p["prediction_digest"] for p in adm.values()), "reasons": reasons,
           "grants_authority": False}
    out["evaluation_digest"] = dg("cain.govworld.evaluation.v1", out)
    return out


def reconcile_record(p, facts, context):
    issued, per, after, cov = p["issued_ms"], {}, True, True
    for var, (lo, hi) in sorted(p["predicted"]["vars"].items()):
        f = facts.get(var)
        if f is None or f["at"] <= issued or f["category"] == "CONTESTED":
            per[var] = {"predicted": [lo, hi], "observed": None, "status": "NOT_OBSERVED"}
            after = cov = False
            continue
        v = f["value"]
        ins = isinstance(v, int) and lo <= v <= hi
        err = 0 if ins else (lo - v if isinstance(v, int) and v < lo else (v - hi if isinstance(v, int) else None))
        per[var] = {"predicted": [lo, hi], "observed": v, "observed_category": f["category"],
                    "status": "COVERED" if ins else "MISSED", "error": err}
        cov = cov and ins
    basis = p.get("basis", {})
    oa = sorted(k for k, f in facts.items() if (k.startswith(PREFIX) or k in basis) and f.get("changed_at", -1) > issued)
    pa = sorted(p["predicted"]["affected"])
    return {"schema": "cain.govworld.reconciliation/1", "prediction_digest": p["prediction_digest"],
            "model_key": p["model_key"], "action_digest": p["action_digest"], "prediction_world_root": p["world_root"],
            "category_prediction": "PREDICTION", "category_observation": "OBSERVED_FACT", "per_var": per,
            "covered": bool(cov and per), "observed_after_prediction": after, "predicted_blast_radius": pa,
            "observed_blast_radius": oa, "unpredicted_effects": sorted(set(oa) - set(pa)),
            "context": {k: context[k] for k in sorted(context) if k in ("step", "trajectory_id")}}


def postconditions(basis, s2, action, after_ms):
    deltas = {PREFIX + action["from"]: -int(action["amount"]), PREFIX + action["to"]: int(action["amount"])}
    statuses = []
    for k, d in deltas.items():
        f = s2["facts"].get(k)
        if f is None or f["at"] <= after_ms or f["category"] != "VERIFIED":
            statuses.append("UNVERIFIED")
        else:
            statuses.append("PASS" if f["value"] == basis.get(k, 0) + d else "VIOLATED")
    return "PASS" if all(x == "PASS" for x in statuses) else ("VIOLATED" if "VIOLATED" in statuses else "UNVERIFIED")


def step_digest(st):
    return dg("cain.govworld.trajectory-step.v1", {k: v for k, v in st.items() if k != "step_digest"})


def verify_trajectory(traj: Mapping[str, Any], pinned_world: str) -> Dict[str, Any]:
    try:
        if traj.get("schema") != "cain.govworld.trajectory/1":
            return {"ok": False, "reason": "BAD_SCHEMA"}
        rs = traj["world_replica_set"]
        if set_digest(rs) != pinned_world:
            return {"ok": False, "reason": "WORLD_REPLICA_SET_NOT_PINNED"}
        prev, checked = "0" * 64, 0
        for st in traj["steps"]:
            n = st["step"]
            if st["prev"] != prev or step_digest(st) != st["step_digest"]:
                return {"ok": False, "reason": f"CHAIN_BROKEN_AT_STEP_{n}"}
            prev = st["step_digest"]
            ev = st.get("evidence")
            if ev is None:
                continue
            s0 = ev["world_state_before"]
            if not qc_ok(rs, ev["world_qc_before"], s0) or world_root(s0) != st["world_root_before"]:
                return {"ok": False, "reason": f"STEP_{n}_WORLD_BEFORE_NOT_CERTIFIED"}
            env = ev["envelope"]
            if dg("cain.govworld.envelope.v1", {k: v for k, v in env.items() if k != "envelope_digest"}) != env["envelope_digest"]:
                return {"ok": False, "reason": f"STEP_{n}_ENVELOPE_DIGEST"}
            re = evaluate(env, ev["predictions"], s0, st["world_root_before"], st["action"])
            if re["evaluation_digest"] != st["envelope"]["evaluation_digest"] or re != st["envelope"]:
                return {"ok": False, "reason": f"STEP_{n}_ENVELOPE_DOES_NOT_RECOMPUTE"}
            g = st["gate"]
            expect = g["authority"] and st.get("trajectory_budget") != "EXCEEDED" and g["preconditions"] and (
                re["verdict"] in ("ALLOW", "LIMIT") or st["mode"] == "SHADOW")
            if g["proceed"] != expect or g["authority"] != (st["e15"]["verdict"] == "ALLOW"):
                return {"ok": False, "reason": f"STEP_{n}_GATE_RULE_VIOLATED"}
            if not g["proceed"]:
                if st["outcome"] != "NOT_EXECUTED":
                    return {"ok": False, "reason": f"STEP_{n}_OUTCOME_WITHOUT_EXECUTION"}
                checked += 1
                continue
            s2 = ev["world_state_after"]
            if not qc_ok(rs, ev["world_qc_after"], s2):
                return {"ok": False, "reason": f"STEP_{n}_WORLD_AFTER_NOT_CERTIFIED"}
            chain = {r["prediction_digest"]: r for r in s2["reconciliations"]["records"]}
            for p in ev["predictions"]:
                if p["prediction_digest"] not in re["predictions"]:
                    continue
                r = chain.get(p["prediction_digest"])
                if r is None:
                    return {"ok": False, "reason": f"STEP_{n}_RECONCILIATION_MISSING"}
                mine = reconcile_record(p, s2["facts"], {"step": n})
                mine["prev"] = r["prev"]
                mine["record_digest"] = dg("cain.govworld.reconciliation.v1", mine)
                if mine != r:
                    return {"ok": False, "reason": f"STEP_{n}_RECONCILIATION_DOES_NOT_RECOMPUTE"}
            post = postconditions(ev["post_basis"], s2, st["action"], ev["after_ms"])
            want = "SUCCEEDED_VERIFIED" if post == "PASS" else "FAILED_POSTCONDITION"
            if post != st["postconditions"]["status"] or st["outcome"] != want:
                return {"ok": False, "reason": f"STEP_{n}_POSTCONDITION_OR_OUTCOME_MISMATCH"}
            checked += 1
        if prev != traj["head"]:
            return {"ok": False, "reason": "HEAD_MISMATCH"}
        return {"ok": True, "reason": "TRAJECTORY_VERIFIED", "steps": len(traj["steps"]), "steps_with_evidence": checked}
    except Exception as e:
        return {"ok": False, "reason": "VERIFY_ERROR:" + type(e).__name__}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("trajectory")
    ap.add_argument("--pinned-world", required=True)
    a = ap.parse_args(argv)
    r = verify_trajectory(json.load(open(a.trajectory)), a.pinned_world)
    print(json.dumps(r, indent=2))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
