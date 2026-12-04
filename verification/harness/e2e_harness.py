"""Bounded local end-to-end enforcement harness (Ironclad Prompt 3, Phase 4).

Hypothesis under test: AGENT PROPOSES -> CAIN DECIDES -> MCPGATE ENFORCES ->
SYSTEM EXECUTES -> EVIDENCE REMEMBERS.

This is a MOCK harness: a synthetic agent, a synthetic action-proof decision, a gate,
and a mock execution target instrumented with an independently inspectable effect
counter and append-only log. It does NOT exercise any production deployment and must
not be read as evidence that a real system is secured.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))

from cain_action_proof_epoch6 import ActionProofEngine, compute_sha256  # noqa: E402


def make_proof(engine: ActionProofEngine, decision: str = "ALLOW", agent: str = "agent:alpha"):
    return engine.issue_proof(
        agent_id=agent, model_id="m", tenant_id="tenant-synth",
        memory_prov=compute_sha256({"a": 1}), obs_prov=compute_sha256({"b": 2}),
        plan_hash=compute_sha256({"p": 1}), traj_hash=compute_sha256({"t": 1}),
        authority_scope=["tool:mock:execute"], capability_hash=compute_sha256({"c": 1}),
        world_state_version="v", expected_effect={"ok": 1}, mcp_tool_identity="tool:mock",
        reversibility="REVERSIBLE", impact="LOW", postcondition_req={"ok": 1},
        quorum_evidence={"signed_nodes_count": 3, "nodes": ["n1", "n2", "n3"]})


@dataclass
class MockTool:
    """Mock execution target with an independently inspectable effect counter."""
    effects: int = 0
    log: List[str] = field(default_factory=list)
    fail: bool = False

    def execute(self, request_id: str) -> str:
        if self.fail:
            self.log.append(f"DOWNSTREAM_ERROR {request_id}")
            raise RuntimeError("synthetic downstream failure")
        self.effects += 1
        self.log.append(f"EFFECT {request_id}")
        return "ok"


@dataclass
class Audit:
    records: List[dict] = field(default_factory=list)

    def add(self, **kw):
        self.records.append(kw)


class Gate:
    """CAIN-decision -> MCPGate-enforcement mock. Deny-by-default; fail-closed."""

    def __init__(self, engine: ActionProofEngine, revoked: Optional[set] = None,
                 seen: Optional[set] = None, verify: Optional[Callable] = None):
        self.engine = engine
        self.revoked = revoked or set()
        self.seen = seen or set()
        self._verify = verify or engine.verify_proof

    def _nonce(self, proof) -> str:
        return getattr(proof, "nonce", None) or getattr(proof, "proof_digest", "unknown")

    def decide(self, proof) -> str:
        try:
            verdict, _reason, _diag = self._verify(proof)
        except Exception:  # verifier exception must never become authorization
            return "DENY_VERIFIER_ERROR"
        name = getattr(verdict, "name", str(verdict))
        if name != "VALID":
            return "DENY_INVALID_PROOF"
        if getattr(proof, "authorization_decision", None) != "ALLOW":
            return "DENY_DECISION"
        if getattr(proof, "agent_identity", None) in self.revoked:
            return "DENY_REVOKED"
        if self._nonce(proof) in self.seen:
            return "DENY_REPLAY"
        return "ALLOW"

    def run(self, proof, tool: MockTool, audit: Audit, request_id: str) -> dict:
        decision = self.decide(proof)
        if decision != "ALLOW":
            audit.add(request_id=request_id, decision=decision, executed=False, effect=False)
            return {"decision": decision, "executed": False, "effect": False}
        self.seen.add(self._nonce(proof))  # single-use
        try:
            tool.execute(request_id)
            audit.add(request_id=request_id, decision="ALLOW", executed=True, effect=True, outcome="COMPLETED")
            return {"decision": "ALLOW", "executed": True, "effect": True, "outcome": "COMPLETED"}
        except Exception:  # downstream error must not be recorded as success
            audit.add(request_id=request_id, decision="ALLOW", executed=True, effect=False, outcome="DOWNSTREAM_ERROR")
            return {"decision": "ALLOW", "executed": True, "effect": False, "outcome": "DOWNSTREAM_ERROR"}
