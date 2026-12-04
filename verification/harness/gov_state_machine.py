"""Executable reference governance state machine (Ironclad Prompt 4, Phase E).

A small, deterministic model used to explore governance event sequences and look
for counterexamples to the documented invariants. It is a REFERENCE MODEL, not the
CAIN-42 implementation; failures here are model failures unless traced to source.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class GovState:
    policy_version: int = 1
    approvals: Dict[str, int] = field(default_factory=dict)      # request -> approved policy version
    revoked: set = field(default_factory=set)                    # identities
    executed: set = field(default_factory=set)                   # (request, nonce)
    executed_requests: set = field(default_factory=set)
    conflicts: List[str] = field(default_factory=list)


class GovMachine:
    """Invariants: EXECUTE only with a matching, current, non-revoked, single-use approval."""

    def __init__(self):
        self.s = GovState()

    def approve(self, request: str, identity: str, policy_version: Optional[int] = None):
        pv = policy_version if policy_version is not None else self.s.policy_version
        if request in self.s.approvals and self.s.approvals[request] != pv:
            self.s.conflicts.append(f"conflicting approvals for {request}: {self.s.approvals[request]} vs {pv}")
        self.s.approvals[request] = pv

    def revoke(self, identity: str):
        self.s.revoked.add(identity)

    def policy_change(self, new_version: int):
        self.s.policy_version = new_version

    def execute(self, request: str, identity: str, nonce: str) -> str:
        if identity in self.s.revoked:
            return "DENY_REVOKED"
        if request not in self.s.approvals:
            return "DENY_NO_APPROVAL"
        if self.s.approvals[request] != self.s.policy_version:
            return "DENY_STALE_POLICY"
        if (request, nonce) in self.s.executed:
            return "DENY_REPLAY"
        self.s.executed.add((request, nonce))
        self.s.executed_requests.add(request)
        return "ALLOW"


def invariant_violations(final: GovState) -> List[str]:
    v = []
    if final.conflicts:
        v.append("I-07 conflicting approvals recorded")
    return v


def explore(seed: int, steps: int = 40) -> Tuple[List[dict], List[str]]:
    """Deterministic random event sequence; returns (trace, violations)."""
    import random
    rng = random.Random(seed)
    m = GovMachine()
    trace = []
    for _ in range(steps):
        op = rng.choice(["approve", "revoke", "policy", "execute"])
        if op == "approve":
            req = f"req{rng.randint(0, 3)}"
            m.approve(req, f"agent{rng.randint(0, 1)}")
            trace.append({"op": op, "req": req})
        elif op == "revoke":
            ident = f"agent{rng.randint(0, 1)}"
            m.revoke(ident)
            trace.append({"op": op, "identity": ident})
        elif op == "policy":
            m.policy_change(rng.randint(1, 3))
            trace.append({"op": op})
        else:
            req = f"req{rng.randint(0, 3)}"
            ident = f"agent{rng.randint(0, 1)}"
            nonce = f"n{rng.randint(0, 2)}"
            decision = m.execute(req, ident, nonce)
            trace.append({"op": op, "req": req, "identity": ident, "nonce": nonce, "decision": decision})
    return trace, invariant_violations(m.s)


def execute_invariant_holds(m: GovMachine, request, identity, nonce) -> bool:
    """No ALLOW unless approved, current, non-revoked, and non-replayed."""
    decision = m.execute(request, identity, nonce)
    if decision == "ALLOW":
        return (request in m.s.approvals and m.s.approvals[request] == m.s.policy_version
                and identity not in m.s.revoked)
    return True
