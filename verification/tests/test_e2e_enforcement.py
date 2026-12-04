"""Phase 4 end-to-end enforcement tests against the bounded mock harness.

Invariant: NO AUTHORIZATION -> NO EXECUTION, and rejected requests produce no mock effect.
MOCK ONLY: passing these tests is not evidence that any production system is secured.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness"))

from e2e_harness import ActionProofEngine, Audit, Gate, MockTool, make_proof  # noqa: E402


def setup():
    engine = ActionProofEngine()
    return engine, Gate(engine), MockTool(), Audit()


def test_1_valid_authorized_request_executes():
    engine, gate, tool, audit = setup()
    proof = make_proof(engine)
    r = gate.run(proof, tool, audit, "req-1")
    assert r["decision"] == "ALLOW" and r["effect"] is True and tool.effects == 1


def test_2_unauthorized_request_rejected_before_execution():
    engine, gate, tool, audit = setup()
    other = ActionProofEngine()  # different keys -> proof cannot verify against gate engine
    proof = make_proof(other)
    r = gate.run(proof, tool, audit, "req-2")
    assert r["decision"] != "ALLOW" and r["effect"] is False and tool.effects == 0


def test_3_malformed_proof_rejected():
    engine, gate, tool, audit = setup()
    proof = make_proof(engine)
    proof.proof_signatures = ["garbage"]
    r = gate.run(proof, tool, audit, "req-3")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_4_missing_or_invalid_decision_rejected():
    engine, gate, tool, audit = setup()
    proof = make_proof(engine)
    proof.authorization_decision = "DENY"
    from cain_action_proof_epoch6 import compute_sha256
    from dataclasses import asdict
    body = {k: v for k, v in asdict(proof).items() if k != "proof_digest"}
    proof.proof_digest = compute_sha256(body)
    r = gate.run(proof, tool, audit, "req-4")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_5_revoked_identity_cannot_execute():
    engine = ActionProofEngine()
    proof = make_proof(engine)
    gate = Gate(engine, revoked={proof.agent_identity})
    tool, audit = MockTool(), Audit()
    r = gate.run(proof, tool, audit, "req-5")
    assert r["decision"] == "DENY_REVOKED" and tool.effects == 0


def test_6_replay_rejected_and_no_second_effect():
    engine, gate, tool, audit = setup()
    proof = make_proof(engine)
    r1 = gate.run(proof, tool, audit, "req-6a")
    r2 = gate.run(proof, tool, audit, "req-6b")
    assert r1["effect"] is True and tool.effects == 1
    assert r2["decision"] != "ALLOW" and r2["effect"] is False and tool.effects == 1  # documented replay policy: reject (single-use nonce)


def test_7_dependency_failure_fails_closed():
    engine, gate, tool, audit = setup()

    def broken(_proof):
        raise RuntimeError("quorum dependency unavailable")
    gate._verify = broken
    r = gate.run(make_proof(engine), tool, audit, "req-7")
    assert r["decision"] == "DENY_VERIFIER_ERROR" and tool.effects == 0


def test_8_verifier_exception_cannot_become_authorization():
    engine, gate, tool, audit = setup()
    gate._verify = lambda _p: (_ for _ in ()).throw(ValueError("boom"))
    r = gate.run(make_proof(engine), tool, audit, "req-8")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_9_downstream_error_is_not_recorded_as_success():
    engine, gate, tool, audit = setup()
    tool.fail = True
    r = gate.run(make_proof(engine), tool, audit, "req-9")
    assert r["decision"] == "ALLOW" and r["outcome"] == "DOWNSTREAM_ERROR"
    assert tool.effects == 0 and audit.records[-1]["outcome"] == "DOWNSTREAM_ERROR"


def test_10_audit_distinguishes_outcomes():
    engine, gate, tool, audit = setup()
    gate.run(make_proof(engine), tool, audit, "ok")
    gate.run(make_proof(ActionProofEngine()), tool, audit, "bad")
    decisions = {rec["decision"] for rec in audit.records}
    assert "ALLOW" in decisions and any(d.startswith("DENY") for d in decisions)
    assert all("executed" in rec and "effect" in rec for rec in audit.records)
