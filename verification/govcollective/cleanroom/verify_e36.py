#!/usr/bin/env python3
"""CAIN-42 E36 CLEAN-ROOM COLLECTIVE GOVERNANCE VERIFIER (ZERO CAIN imports).

Independently re-implements the collective authority intersection (non-amplification), the membership
epoch check, the collective integrity rule, and the "agreement is not authorization" decision. Same-project
re-implementation, NOT a third party. Deterministic agreement with CAIN is asserted in tests.
"""
from __future__ import annotations

import hashlib
import json
import sys
from typing import Any, Dict, Mapping, Optional, Sequence

RISK_ORDER = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def effective_authority_intersection(member_authorities: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    caps = [set(a.get("capabilities", [])) for a in member_authorities.values()]
    risks = [a.get("risk_ceiling", "LOW") for a in member_authorities.values()]
    budgets = [int(a.get("resource_budget", 0)) for a in member_authorities.values()]
    if not caps:
        raise ValueError("NO_MEMBERS")
    return {"capabilities": sorted(set.intersection(*caps)), "risk_ceiling": min(risks, key=RISK_ORDER.index),
            "resource_budget": min(budgets), "mode": "INTERSECTION"}


def authority_not_amplified(collective: Mapping[str, Any],
                            members: Mapping[str, Mapping[str, Any]]) -> bool:
    ccaps = set(collective.get("capabilities", []))
    for a in members.values():
        if ccaps - set(a.get("capabilities", [])):
            return False
        if RISK_ORDER.index(collective["risk_ceiling"]) > RISK_ORDER.index(a.get("risk_ceiling", "LOW")):
            return False
        if int(collective.get("resource_budget", 0)) > int(a.get("resource_budget", 0)):
            return False
    return True


def membership_epoch_ok(aco_epoch: int, msg_epoch: int) -> bool:
    return int(aco_epoch) == int(msg_epoch)


def collective_integrity_state(member_states: Mapping[str, str], quorum_n: Optional[int] = None) -> str:
    invalid = [m for m, st in member_states.items() if st != "VERIFIED"]
    if not invalid:
        return "VERIFIED"
    if len(invalid) >= (len(member_states) // 2 + 1):
        return "QUARANTINED"
    return "REVALIDATION_REQUIRED"


def decision_authorizes(decision: Mapping[str, Any], local_authorization: Optional[Mapping[str, Any]]) -> bool:
    if decision.get("agreement_is_authorization") or decision.get("grants_authority"):
        return False
    return bool(local_authorization and local_authorization.get("authorizes") is True)


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(json.dumps({"usage": "verify_e36.py <members.json>"}))
        return 2
    members = json.loads(open(argv[0]).read())
    eff = effective_authority_intersection(members)
    print(json.dumps({"effective_authority": eff,
                      "not_amplified": authority_not_amplified(eff, members)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
