"""Phase B security-invariant tests (Ironclad Prompt 4).

Each test maps to an invariant I-01..I-10 and states what passing does NOT establish.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))
sys.path.insert(0, str(ROOT / "verification" / "harness"))

from cain_action_proof_epoch6 import ActionProofEngine, compute_sha256, _signing_digest  # noqa: E402
from gov_state_machine import GovMachine  # noqa: E402


def _load(path, name):
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    loader.exec_module(m)
    return m


E13 = _load(ROOT / "verification/govbpf/verify_e13.py", "e13_inv")


def _proof(engine, decision="ALLOW", agent="agent:a"):
    return engine.issue_proof(
        agent_id=agent, model_id="m", tenant_id="t", memory_prov=compute_sha256({"a": 1}),
        obs_prov=compute_sha256({"b": 2}), plan_hash=compute_sha256({"p": 1}), traj_hash=compute_sha256({"t": 1}),
        authority_scope=["tool:m:execute"], capability_hash=compute_sha256({"c": 1}), world_state_version="v",
        expected_effect={"ok": 1}, mcp_tool_identity="tool:m", reversibility="REVERSIBLE", impact="LOW",
        postcondition_req={"ok": 1}, quorum_evidence={"signed_nodes_count": 3, "nodes": ["n1", "n2", "n3"]})


def _verdict(v):
    return getattr(v, "name", None) or str(v)


def test_I01_authorization_integrity():
    """No VALID without a proof; an invalid proof is never VALID."""
    E = ActionProofEngine()
    p = _proof(E)
    assert _verdict(E.verify_proof(p)[0]) == "VALID"
    p.proof_signatures = ["x"]
    assert _verdict(E.verify_proof(p)[0]) != "VALID"


def test_I02_cryptographic_authenticity():
    """A signature is accepted only under the authorized key over the exact payload."""
    E = ActionProofEngine()
    p = _proof(E)
    msg = _signing_digest(p).encode()
    foreign = __import__("cryptography.hazmat.primitives.asymmetric.ed25519", fromlist=["Ed25519PrivateKey"]).Ed25519PrivateKey.generate()
    p.proof_signatures = [base64.b64encode(foreign.sign(msg)).decode()] * 3
    body = {k: v for k, v in asdict(p).items() if k != "proof_digest"}
    p.proof_digest = compute_sha256(body)
    assert _verdict(E.verify_proof(p)[0]) != "VALID"


def test_I03_threshold_integrity():
    """qc_ok rejects insufficient signatures and accepts a valid quorum."""
    keys = [__import__("cryptography.hazmat.primitives.asymmetric.ed25519", fromlist=["Ed25519PrivateKey"]).Ed25519PrivateKey.generate() for _ in range(3)]
    reps = {f"r{i+1}": base64.b64encode(k.public_key().public_bytes_raw()).decode() for i, k in enumerate(keys)}
    body = {"x": 1}
    msg = {"d": E13.ACT + ".qc", "o": body}
    sig = lambda k: base64.b64encode(k.sign(E13.canon(msg))).decode()
    two = {"schema": E13.ACT, "body": body, "sigs": [{"replica": "r1", "sig": sig(keys[0])}, {"replica": "r2", "sig": sig(keys[1])}]}
    one = {"schema": E13.ACT, "body": body, "sigs": [{"replica": "r1", "sig": sig(keys[0])}]}
    assert E13.qc_ok(two, E13.ACT, reps, 2) is True
    assert E13.qc_ok(one, E13.ACT, reps, 2) is False


def test_I04_identity_uniqueness():
    """Duplicate signer identities cannot inflate the count."""
    keys = [__import__("cryptography.hazmat.primitives.asymmetric.ed25519", fromlist=["Ed25519PrivateKey"]).Ed25519PrivateKey.generate()]
    reps = {"r1": base64.b64encode(keys[0].public_key().public_bytes_raw()).decode()}
    body = {"x": 1}
    msg = {"d": E13.ACT + ".qc", "o": body}
    s = base64.b64encode(keys[0].sign(E13.canon(msg))).decode()
    dup = {"schema": E13.ACT, "body": body, "sigs": [{"replica": "r1", "sig": s}, {"replica": "r1", "sig": s}]}
    assert E13.qc_ok(dup, E13.ACT, reps, 2) is False


def test_I05_request_and_policy_binding():
    """An approval for one policy version does not authorize a later one."""
    m = GovMachine()
    m.approve("req1", "agent:a", policy_version=1)
    assert m.execute("req1", "agent:a", "n1") == "ALLOW"
    m2 = GovMachine()
    m2.approve("req1", "agent:a", policy_version=1)
    m2.policy_change(2)
    assert m2.execute("req1", "agent:a", "n1") == "DENY_STALE_POLICY"


def test_I06_replay_resistance():
    m = GovMachine()
    m.approve("req1", "agent:a")
    assert m.execute("req1", "agent:a", "n1") == "ALLOW"
    assert m.execute("req1", "agent:a", "n1") == "DENY_REPLAY"


def test_I07_state_consistency_conflict_recorded():
    m = GovMachine()
    m.approve("req1", "agent:a", policy_version=1)
    m.approve("req1", "agent:a", policy_version=2)
    assert m.s.conflicts, "conflicting approvals must be recorded, not silently merged"


def test_I08_fail_closed_authorization():
    """Verifier exceptions must not become authorization (gate-level)."""
    from e2e_harness import Gate, MockTool, Audit
    E = ActionProofEngine()
    gate = Gate(E)
    gate._verify = lambda _p: (_ for _ in ()).throw(RuntimeError("boom"))
    r = gate.run(_proof(E), MockTool(), Audit(), "r")
    assert r["decision"] != "ALLOW"


def test_I09_evidence_consistency():
    """The audit distinguishes rejected from completed and records the effect."""
    from e2e_harness import Gate, MockTool, Audit
    E = ActionProofEngine()
    gate, tool, audit = Gate(E), MockTool(), Audit()
    gate.run(_proof(E), tool, audit, "ok")
    gate.run(_proof(ActionProofEngine()), tool, audit, "bad")
    assert audit.records[0]["outcome"] == "COMPLETED"
    assert audit.records[1]["decision"].startswith("DENY") and audit.records[1]["effect"] is False


def test_I10_revocation_semantics():
    m = GovMachine()
    m.approve("req1", "agent:a")
    m.revoke("agent:a")
    assert m.execute("req1", "agent:a", "n1") == "DENY_REVOKED"
    E = ActionProofEngine()
    E.revoked_agents.add("agent:a")
    assert _verdict(E.verify_proof(_proof(E, agent="agent:a"))[0]) != "VALID"
