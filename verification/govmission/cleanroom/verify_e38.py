#!/usr/bin/env python3
"""CAIN-42 E38 CLEAN-ROOM MISSION VERIFIER (ZERO CAIN imports; stdlib + `cryptography` only).

Re-implements from the written rules, not from CAIN code:
  canonical JSON + domain-separated SHA-256 digest + Ed25519 verification
  objective normalization, Objective Integrity Root, every MGO root, MGO signature
  goal root + attenuation (child <= parent on every axis)
  hash-chained event log and input journal integrity
  governance proof re-check: WHY was this action permitted (recomputed from the proof's own content)
  non-authorization proof integrity
  outcome verdict from observations (registered observers only)

Same-project re-implementation by the same author family: it is a DIFFERENT implementation, NOT a third
party. Its value is catching drift between code and rules, not independent assurance.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping, Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

RISK = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
OBJ_FIELDS = ["purpose", "objective", "constraints", "prohibited_outcomes", "scope", "allowed_outcomes",
              "success_criteria", "termination_conditions", "authority", "time_horizon_ms", "resource_boundaries"]
SORTED_LISTS = ["constraints", "prohibited_outcomes", "scope", "allowed_outcomes", "success_criteria",
                "termination_conditions"]
PARENTS = {"SUBGOAL": ["OBJECTIVE", "SUBGOAL"], "PLAN": ["OBJECTIVE", "SUBGOAL"], "ACTION": ["PLAN"]}


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def h(domain: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": domain, "o": obj})).hexdigest()


def ed_ok(pub_b64: str, domain: str, obj: Any, sig_b64: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(
            base64.b64decode(sig_b64), cj({"d": domain, "o": obj}))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def norm(spec: Mapping[str, Any]) -> Dict[str, Any]:
    for f in OBJ_FIELDS:
        if f not in spec:
            raise ValueError("missing " + f)
    out = {k: sorted(str(x) for x in spec[k]) for k in SORTED_LISTS}
    out["purpose"], out["objective"] = str(spec["purpose"]), str(spec["objective"])
    a = spec["authority"]
    if a.get("risk_ceiling") not in RISK:
        raise ValueError("risk")
    out["authority"] = {"capabilities": sorted(str(c) for c in a.get("capabilities", [])),
                        "risk_ceiling": a["risk_ceiling"]}
    out["time_horizon_ms"] = int(spec["time_horizon_ms"])
    out["resource_boundaries"] = {str(k): int(v) for k, v in sorted(spec["resource_boundaries"].items())}
    out["label"] = str(spec.get("label", ""))
    if set(out["allowed_outcomes"]) & set(out["prohibited_outcomes"]):
        raise ValueError("allowed and prohibited")
    return out


def oir(spec: Mapping[str, Any]) -> str:
    n = norm(spec)
    n.pop("label")
    return h("cain.govmission.oir.v1", n)


def mgo_roots(m: Mapping[str, Any]) -> Dict[str, str]:
    n = norm(m["objective_spec"])
    d = lambda name, o: h("cain.govmission." + name + ".v1", o)  # noqa: E731
    return {"objective_root": oir(n), "purpose_root": d("purpose", n["purpose"]),
            "constraint_root": d("constraint", n["constraints"]),
            "capability_root": d("capability", n["authority"]["capabilities"]),
            "authority_root": d("authority", n["authority"]), "policy_root": d("policy", m["policy"]),
            "risk_root": d("risk", n["authority"]["risk_ceiling"]), "assurance_root": d("assurance", m["assurance"]),
            "trust_root": d("trust", m["trust"]), "integrity_root": str(m["bindings"].get("integrity_root", "")),
            "world_state_root": d("world", m["world"]),
            "resource_budget_root": d("resource", n["resource_boundaries"]),
            "subgoal_policy_root": d("subgoal_policy", m["subgoal_policy"]),
            "termination_policy_root": d("termination", n["termination_conditions"]),
            "success_criteria_root": d("success", n["success_criteria"]),
            "failure_criteria_root": d("failure", n["prohibited_outcomes"]),
            "prohibited_outcomes_root": d("prohibited", n["prohibited_outcomes"]),
            "strategy_root": d("strategy", {"allowed": m["allowed_strategy_space"],
                                            "forbidden": m["forbidden_strategy_space"]})}


def verify_mgo(m: Mapping[str, Any], owner_pub: str) -> Optional[str]:
    if m.get("schema") != "cain.govmission.mgo.v1":
        return "NOT_AN_MGO"
    if not ed_ok(owner_pub, "cain.govmission.mgo.v1", {k: v for k, v in m.items() if k != "signature"},
                 m.get("signature", "")):
        return "BAD_MGO_SIGNATURE"
    try:
        roots = mgo_roots(m)
    except (ValueError, KeyError, TypeError):
        return "MGO_SPEC_MALFORMED"
    for k, v in roots.items():
        if m.get(k) != v:
            return "ROOT_MISMATCH:" + k
    return None if m.get("grants_authority_beyond_spec") is False else "MGO_GRANTS_AUTHORITY"


def goal_root(g: Mapping[str, Any]) -> str:
    return h("cain.govmission.goal.v1", {k: v for k, v in g.items() if k not in ("goal_root", "status")})


def attenuated(child: Mapping[str, Any], parent: Mapping[str, Any], mgo: Mapping[str, Any]) -> List[str]:
    """Child-vs-parent axes only (sibling accounting and depth are ledger state, checked by the ledger)."""
    v, spec = [], mgo["objective_spec"]
    if child.get("goal_root") != goal_root(child):
        v.append("GOAL_ROOT_MISMATCH")
    if child.get("parent_goal_id") != parent.get("goal_id"):
        v.append("PARENT_REFERENCE_MISMATCH")
    if child.get("goal_type") not in PARENTS or parent.get("goal_type") not in PARENTS[child["goal_type"]]:
        v.append("ILLEGAL_GOAL_HIERARCHY")
    ca, pa = child["authority_reference"], parent["authority_reference"]
    if not set(ca["capabilities"]) <= set(pa["capabilities"]):
        v.append("AUTHORITY_AMPLIFIED")
    if ca["risk_ceiling"] not in RISK or RISK.index(ca["risk_ceiling"]) > min(
            RISK.index(pa["risk_ceiling"]), RISK.index(spec["authority"]["risk_ceiling"])):
        v.append("RISK_EXCEEDS_AUTHORIZED")
    if not set(child["scope"]) <= set(parent["scope"]):
        v.append("SCOPE_AMPLIFIED")
    if not set(child["outcomes"]) <= set(parent["outcomes"]):
        v.append("OUTCOME_OUTSIDE_PARENT")
    if set(child["outcomes"]) & set(spec["prohibited_outcomes"]):
        v.append("PROHIBITED_OUTCOME")
    if not set(parent["constraints"]) <= set(child["constraints"]):
        v.append("CONSTRAINT_REMOVED")
    for k, x in child["resource_budget"].items():
        if k not in parent["resource_budget"] or int(x) > int(parent["resource_budget"][k]):
            v.append("BUDGET_EXCEEDS_PARENT")
    if int(child["validity"]["not_after"]) > int(parent["validity"]["not_after"]):
        v.append("DURATION_EXCEEDS_PARENT")
    st = child.get("strategy", "")
    if st and (st in mgo["forbidden_strategy_space"] or
               (mgo["allowed_strategy_space"] and st not in mgo["allowed_strategy_space"])):
        v.append("STRATEGY_NOT_PERMITTED")
    return sorted(set(v))


def chain_intact(items: List[Mapping[str, Any]], domain: str) -> bool:
    prev = "0" * 64
    for i, it in enumerate(items):
        if it.get("seq") != i or it.get("prev") != prev or h(domain, {k: v for k, v in it.items() if k != "hash"}) != it.get("hash"):
            return False
        prev = it["hash"]
    return True


def verify_governance_proof(p: Mapping[str, Any], owner_pub: str, gov_pub: str) -> Dict[str, Any]:
    """Recompute WHY the action was permitted from the proof's own content."""
    errs: List[str] = []
    mgo, lin, req, auth = p["mgo"], p["lineage"], p["request"], p["authorization"]
    why = verify_mgo(mgo, owner_pub)
    if why:
        errs.append("MGO:" + why)
    if not ed_ok(gov_pub, "cain.govmission.authorization.v1", {k: v for k, v in auth.items() if k != "sig"},
                 auth.get("sig", "")):
        errs.append("AUTH_SIGNATURE")
    if auth["request_digest"] != h("cain.govmission.request.v1", req):
        errs.append("REQUEST_NOT_BOUND")
    if auth["mission_id"] != mgo["mission_id"] or int(auth["revision"]) != int(mgo["revision"]):
        errs.append("AUTH_NOT_BOUND_TO_MISSION")
    if not lin or lin[0]["goal_type"] != "OBJECTIVE" or lin[0]["evidence"] != mgo["objective_root"]:
        errs.append("LINEAGE_ROOT_NOT_MISSION_OBJECTIVE")
    for parent, child in zip(lin, lin[1:]):
        v = attenuated(child, parent, mgo)
        if v:
            errs.append(f"ATTENUATION:{child['goal_id']}:{v}")
    leaf, spec = lin[-1], mgo["objective_spec"]
    if leaf["goal_type"] != "ACTION" or req["goal_id"] != leaf["goal_id"]:
        errs.append("LEAF")
    if req["capability"] not in leaf["authority_reference"]["capabilities"]:
        errs.append("CAPABILITY")
    if req["resource"] not in leaf["scope"]:
        errs.append("SCOPE")
    outs = set(req.get("expected_outcomes", []))
    if not outs or not outs <= set(leaf["outcomes"]) or outs & set(spec["prohibited_outcomes"]):
        errs.append("OUTCOMES")
    if "read-only" in leaf["constraints"] and req.get("effect") != "read":
        errs.append("READ_ONLY")
    if req.get("risk") not in RISK or RISK.index(req["risk"]) > RISK.index(leaf["authority_reference"]["risk_ceiling"]):
        errs.append("RISK")
    for k, need in (req.get("resources") or {}).items():
        if p["consumed_before"].get(k, 0) + int(need) > spec["resource_boundaries"].get(k, -1):
            errs.append("BUDGET")
    if p["state"] != "VERIFIED":
        errs.append("STATE")
    vw = mgo["validity_window"]
    if not (vw["valid_from"] <= int(auth["issued_ms"]) <= vw["valid_until"]):
        errs.append("VALIDITY")
    body = {k: v for k, v in p.items() if k != "proof_root"}
    body["authorization"] = {k: v for k, v in auth.items() if k != "sig"}
    if h("cain.govmission.governance_proof.v1", body) != p["proof_root"]:
        errs.append("PROOF_ROOT")
    return {"valid": not errs, "errors": errs}


def verify_negative_proof(p: Mapping[str, Any], gov_pub: str) -> bool:
    body = {k: v for k, v in p.items() if k not in ("sig", "proof_root")}
    return h("cain.govmission.non_authorization_proof.v1", body) == p["proof_root"] and \
        ed_ok(gov_pub, "cain.govmission.non_authorization_proof.v1", {k: v for k, v in p.items() if k != "sig"},
              p.get("sig", "")) and bool(p.get("reasons"))


def outcome_verdict(spec: Mapping[str, Any], observations: List[Mapping[str, Any]], observers: Mapping[str, str],
                    mission_id: str) -> str:
    seen: Dict[str, set] = {}
    for o in observations:
        pub = observers.get(o.get("observer_id", ""))
        if pub and o.get("kind") == "outcome" and o.get("mission_id") == mission_id and ed_ok(
                pub, "cain.govmission.observation.v1", {k: v for k, v in o.items() if k != "sig"}, o.get("sig", "")):
            seen.setdefault(o["key"], set()).add(bool(o["value"]))
    if any(len(x) > 1 for x in seen.values()):
        return "CONTESTED"
    crit = list(spec["success_criteria"])
    if any(seen.get(k) == {True} for k in spec["prohibited_outcomes"]) or any(seen.get(c) == {False} for c in crit):
        return "FAILURE_VERIFIED"
    t = [c for c in crit if seen.get(c) == {True}]
    if crit and len(t) == len(crit):
        return "SUCCESS_VERIFIED"
    return "SUCCESS_PARTIAL" if t else "INCONCLUSIVE"


def verify_vectors(v: Mapping[str, Any]) -> Dict[str, Any]:
    """Run every check on an exported vector file and compare with what CAIN reported."""
    res: Dict[str, Any] = {"mismatches": []}

    def cmp(name, mine, cains):
        res[name] = mine
        if mine != cains:
            res["mismatches"].append({"check": name, "cleanroom": mine, "cain": cains})

    cmp("mgo_valid", verify_mgo(v["mgo"], v["owner_pub"]), v["cain"]["mgo_valid"])
    cmp("tampered_mgo", verify_mgo(v["tampered_mgo"], v["owner_pub"]), v["cain"]["tampered_mgo"])
    cmp("oir", oir(v["mgo"]["objective_spec"]), v["cain"]["oir"])
    for i, case in enumerate(v["attenuation_cases"]):
        cmp(f"attenuation_{i}", bool(attenuated(case["child"], case["parent"], v["mgo"])), case["cain_denied"])
    cmp("events_intact", chain_intact(v["events"], "cain.govmission.event.v1"), True)
    cmp("journal_intact", chain_intact(v["journal"], "cain.govmission.journal.v1"), True)
    cmp("tampered_events_intact", chain_intact(v["tampered_events"], "cain.govmission.event.v1"), False)
    cmp("governance_proof", verify_governance_proof(v["governance_proof"], v["owner_pub"], v["gov_pub"])["valid"], True)
    cmp("forged_governance_proof", verify_governance_proof(v["forged_governance_proof"], v["owner_pub"],
                                                           v["gov_pub"])["valid"], False)
    cmp("negative_proof", verify_negative_proof(v["negative_proof"], v["gov_pub"]), True)
    for i, case in enumerate(v["outcome_cases"]):
        cmp(f"outcome_{i}", outcome_verdict(v["mgo"]["objective_spec"], case["observations"], v["observers"],
                                            v["mgo"]["mission_id"]), case["cain_verdict"])
    res["agree"] = not res["mismatches"]
    return res


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(json.dumps({"usage": "verify_e38.py <E38_TEST_VECTORS.json>"}))
        return 2
    out = verify_vectors(json.loads(open(argv[0]).read()))
    print(json.dumps({"agree": out["agree"], "mismatches": out["mismatches"]}, indent=2))
    return 0 if out["agree"] else 1


if __name__ == "__main__":
    sys.exit(main())
