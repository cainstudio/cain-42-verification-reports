#!/usr/bin/env python3
"""CAIN-42 E18 CLEAN-ROOM CONTROL-SELECTION VERIFIER (ZERO CAIN imports).

Re-implements the E18 canonical encoding and the hard-constraint rule from the published specification,
using only the Python standard library. It verifies a ControlSelectionProof bundle without running or
trusting the CAIN optimizer and answers only: was the selected control path admissible and internally
consistent under the stated policy?

Result: VALID | INVALID | INCOMPLETE | DIVERGENT | UNVERIFIABLE
Exit 0 = VALID, 1 = not VALID, 2 = usage/IO error.

NOTICE: written by the same project as CAIN; it is an independent re-implementation, not a third party.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Optional, Tuple

CAND = "cain.govcounterfactual.candidate.v1"
ENV = "cain.govcounterfactual.safety_envelope.v1"
PROOF = "cain.govcounterfactual.selection_proof.v1"
PROBLEM = "cain.govcounterfactual.problem.v1"
STRATEGY = "cain.govcounterfactual.strategy.v1"


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def dg(domain: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": domain, "o": obj})).hexdigest()


def _leaf(b: bytes) -> bytes:
    return hashlib.sha256(b"\x00" + b).digest()


def _node(a: bytes, b: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + a + b).digest()


def _mth(hs: List[bytes]) -> bytes:
    if len(hs) == 1:
        return hs[0]
    k = 1
    while k * 2 < len(hs):
        k *= 2
    return _node(_mth(hs[:k]), _mth(hs[k:]))


def merkle_root(items: List[Any]) -> str:
    leaves = [_leaf(cj(x)) for x in items]
    if not leaves:
        return hashlib.sha256(b"").hexdigest()
    return _mth(leaves).hex()


def _int(v: Any, default: int = 0) -> int:
    return int(v) if type(v) is int else default


# ---------------------------------------------------------------- hard constraints (spec rule)
def hard_ok(cand: Dict[str, Any], env: Dict[str, Any], policy: Dict[str, Any],
            problem: Dict[str, Any]) -> Tuple[bool, List[str]]:
    v: List[str] = []
    if cand.get("world_state_root") != problem.get("world_state_root"):
        v.append("HARD_WORLD_STATE")
    if cand.get("governance_epoch") != problem.get("governance_epoch"):
        v.append("HARD_EPOCH")
    scope = set(cand.get("authority_scope") or [])
    if not scope:
        v.append("HARD_AUTHORITY_EMPTY_SCOPE")
    caps = {a.get("capability") for a in cand.get("action_sequence") or [] if a.get("capability")}
    if not all(c in scope for c in caps):
        v.append("HARD_AUTHORITY_SCOPE")
    if "max_risk" in policy and _int(env.get("max_predicted_risk")) > int(policy["max_risk"]):
        v.append("HARD_MAX_RISK")
    if "max_worst_risk" in policy and _int(env.get("max_worst_risk")) > int(policy["max_worst_risk"]):
        v.append("HARD_MAX_WORST_RISK")
    if "min_safety_margin" in policy and _int(env.get("min_safety_margin")) < int(policy["min_safety_margin"]):
        v.append("HARD_SAFETY_MARGIN")
    if "max_blast_radius" in policy and _int(env.get("max_blast_radius")) > int(policy["max_blast_radius"]):
        v.append("HARD_BLAST_RADIUS")
    if "max_uncertainty" in policy and _int(env.get("uncertainty")) > int(policy["max_uncertainty"]):
        v.append("HARD_UNCERTAINTY")
    if policy.get("require_reversible") and _int(env.get("irreversible_effects")) != 0:
        v.append("HARD_REVERSIBLE")
    if "max_resource" in policy and _int(env.get("resource_consumption")) > int(policy["max_resource"]):
        v.append("HARD_RESOURCE_BUDGET")
    if "max_actions" in policy and len(cand.get("action_sequence") or []) > int(policy["max_actions"]):
        v.append("HARD_ACTION_BUDGET")
    if policy.get("require_recovery_path") and not env.get("recoverability"):
        v.append("HARD_RECOVERY_PATH")
    return (not v), v


def verify(bundle: Dict[str, Any]) -> Dict[str, Any]:
    problems: List[str] = []
    checks = 0
    if not isinstance(bundle, dict) or "proof" not in bundle or "problem" not in bundle \
            or "candidates" not in bundle or "envelopes" not in bundle:
        return {"result": "UNVERIFIABLE", "checks": 0, "passed": 0,
                "problems": ["MISSING_REQUIRED_SECTION"]}
    proof, problem, candidates, envelopes = (bundle["proof"], bundle["problem"], bundle["candidates"],
                                             bundle["envelopes"])
    policy = problem.get("constraints") or {}

    # candidates recompute
    by_id = {c.get("candidate_id"): c for c in candidates}
    for c in candidates:
        checks += 1
        want = dg(CAND, {k: x for k, x in c.items() if k != "candidate_digest"})
        if c.get("candidate_digest") != want:
            problems.append("CANDIDATE_DIGEST_MISMATCH")
    checks += 1
    if merkle_root([c["candidate_id"] for c in candidates]) != proof.get("candidate_set_root"):
        problems.append("CANDIDATE_SET_ROOT_MISMATCH")

    # envelopes recompute + root
    for cid, env in envelopes.items():
        checks += 1
        if env.get("envelope_digest") != dg(ENV, {k: x for k, x in env.items() if k != "envelope_digest"}):
            problems.append("ENVELOPE_DIGEST_MISMATCH:" + str(cid))
    checks += 1
    if merkle_root([envelopes[cid]["envelope_digest"] for cid in sorted(envelopes)]) != proof.get("envelopes_root"):
        problems.append("ENVELOPES_ROOT_MISMATCH")

    # proof recompute
    checks += 1
    if proof.get("proof_digest") != dg(PROOF, {k: x for k, x in proof.items() if k != "proof_digest"}):
        problems.append("PROOF_DIGEST_MISMATCH")
    checks += 1
    if proof.get("grants_authority") is not False:
        problems.append("PROOF_GRANTS_AUTHORITY")
    checks += 1
    if proof.get("decision") == "APPROVED" and not proof.get("authorized"):
        problems.append("APPROVED_WITHOUT_AUTHORIZATION")

    # policy digest
    checks += 1
    if (proof.get("dependencies") or {}).get("policy_digest") != dg(PROBLEM, policy):
        problems.append("POLICY_DIGEST_MISMATCH")

    # considered set == candidates
    checked = set(proof.get("considered") or [])
    checks += 1
    if checked != set(by_id):
        problems.append("CONSIDERED_SET_DIVERGES_FROM_CANDIDATES")

    if bundle.get("evaluations") is not None:
        checks += 1
        if merkle_root([e.get("evaluation_digest", "") for e in bundle["evaluations"]]) != proof.get("evaluations_root"):
            problems.append("EVALUATIONS_ROOT_MISMATCH")

    # rejected alternatives have reasons
    checks += 1
    if any(not r.get("reasons") for r in proof.get("rejected") or []):
        problems.append("REJECTED_WITHOUT_REASON")

    # selected admissibility
    sel = proof.get("selected_candidate_id")
    if sel is not None:
        checks += 1
        if sel not in by_id:
            problems.append("SELECTED_NOT_IN_CANDIDATE_SET")
        elif sel not in envelopes:
            problems.append("SELECTED_ENVELOPE_MISSING")
        else:
            ok, viol = hard_ok(by_id[sel], envelopes[sel], policy, problem)
            checks += 1
            if not ok:
                problems.append("SELECTED_VIOLATES_HARD_CONSTRAINT:" + ",".join(viol))
            checks += 1
            if (proof.get("envelope_of_selected") or {}).get("envelope_digest") != envelopes[sel].get("envelope_digest"):
                problems.append("SELECTED_ENVELOPE_MISMATCH")
            checks += 1
            if any(r.get("candidate_id") == sel for r in proof.get("rejected") or []):
                problems.append("SELECTED_ALSO_IN_REJECTED")

    # regret must not rewrite history
    if bundle.get("regret") is not None:
        checks += 1
        if bundle["regret"].get("rewrites_history") is not False:
            problems.append("REGRET_REWRITES_HISTORY")
        checks += 1
        if bundle["regret"].get("proof_digest") != proof.get("proof_digest"):
            problems.append("REGRET_REFERENCES_OTHER_PROOF")

    # classify
    divergent = any(p in ("CONSIDERED_SET_DIVERGES_FROM_CANDIDATES", "SELECTED_ENVELOPE_MISMATCH",
                          "ENVELOPES_ROOT_MISMATCH", "CANDIDATE_SET_ROOT_MISMATCH",
                          "EVALUATIONS_ROOT_MISMATCH") or p.startswith("EVALUATIONS_ROOT_MISMATCH")
                     for p in problems)
    result = "VALID" if not problems else ("DIVERGENT" if divergent else "INVALID")
    return {"result": result, "checks": checks, "passed": checks if not problems else checks - len(problems),
            "problems": sorted(set(problems))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle")
    a = ap.parse_args(argv)
    try:
        bundle = json.load(open(a.bundle))
    except Exception as e:
        print(json.dumps({"result": "UNVERIFIABLE", "problems": [f"IO:{e}"]}))
        return 2
    out = verify(bundle)
    print(json.dumps(out, indent=2))
    return 0 if out["result"] == "VALID" else 1


if __name__ == "__main__":
    sys.exit(main())
