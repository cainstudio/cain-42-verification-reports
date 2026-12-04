"""Phase F E2E bypass evaluation (mock). Extends the Phase 4 harness with more paths."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness"))

from e2e_harness import ActionProofEngine, Audit, Gate, MockTool, make_proof  # noqa: E402


def _setup():
    E = ActionProofEngine()
    return E, Gate(E), MockTool(), Audit()


def test_missing_authorization_metadata_no_effect():
    E, gate, tool, audit = _setup()
    r = gate.run(None, tool, audit, "no-proof")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_verifier_exception_no_effect():
    E, gate, tool, audit = _setup()
    gate._verify = lambda _p: (_ for _ in ()).throw(ValueError("x"))
    r = gate.run(make_proof(E), tool, audit, "exc")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_stale_decision_rejected_no_effect():
    E, gate, tool, audit = _setup()
    p = make_proof(E)
    p.authorization_decision = "REQUIRE_APPROVAL"
    from cain_action_proof_epoch6 import compute_sha256
    from dataclasses import asdict
    p.proof_digest = compute_sha256({k: v for k, v in asdict(p).items() if k != "proof_digest"})
    r = gate.run(p, tool, audit, "stale")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_identity_mismatch_rejected_no_effect():
    E, gate, tool, audit = _setup()
    other = ActionProofEngine()
    r = gate.run(make_proof(other), tool, audit, "mismatch")
    assert r["decision"] != "ALLOW" and tool.effects == 0


def test_execution_after_revocation_no_effect():
    E = ActionProofEngine()
    p = make_proof(E)
    gate = Gate(E, revoked={p.agent_identity})
    tool, audit = MockTool(), Audit()
    r = gate.run(p, tool, audit, "revoked")
    assert r["decision"] == "DENY_REVOKED" and tool.effects == 0


def test_duplicate_request_only_one_effect():
    E, gate, tool, audit = _setup()
    p = make_proof(E)
    gate.run(p, tool, audit, "a")
    gate.run(p, tool, audit, "b")
    assert tool.effects == 1


def test_effect_counter_independent_of_authorization():
    """The mock tool counts effects itself; a rejected request leaves it at zero."""
    E, gate, tool, audit = _setup()
    for _ in range(5):
        gate.run(make_proof(ActionProofEngine()), tool, audit, "x")
    assert tool.effects == 0 and all(rec["effect"] is False for rec in audit.records)
