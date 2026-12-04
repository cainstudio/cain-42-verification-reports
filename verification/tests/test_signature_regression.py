"""Independent signature-verifier regression suite (Ironclad Prompt 2).

Reproduces the historical zero-valid-signature defect against the PUBLISHED pre-fix
verifier, confirms the CURRENT verifier rejects it, and mutation-tests the suite so a
bypassed signature check cannot pass silently.

Non-destructive: runs only on synthetic in-memory/temp bundles. No production access.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRE_FIX = ROOT / "platform-gateway/frontend/proof/bundle/e13-bpf-governance-execution-2026-10-05/verify_e13.py.txt"
if not PRE_FIX.exists():
    PRE_FIX = ROOT / "verification/fixtures/verify_e13_prefix.py"  # release fallback
CURRENT = ROOT / "verification/govbpf/verify_e13.py"
GATEWAY = ROOT / "platform-gateway"
if str(GATEWAY) not in sys.path:
    sys.path.insert(0, str(GATEWAY))


def _have_action_proof() -> bool:
    try:
        import cain_action_proof_epoch6  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


HAVE_AP = _have_action_proof()


def _load(path: Path, name: str):
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def _verdict(v):
    return getattr(v, "name", None) or getattr(v, "value", None) or str(v)


def _bundle(tmp_path: Path, genesis=None, events=None) -> Path:
    g = {"replicas": {"r1": "AAAA", "r2": "BBBB", "r3": "CCCC"}, "threshold": 2, "tenant": "t",
         "epoch": 1, "active": None, "revoked": {}, "quarantined": [], "history": []}
    g.update(genesis or {})
    (tmp_path / "genesis.json").write_text(json.dumps(g))
    (tmp_path / "events.json").write_text(json.dumps(events if events is not None else []))
    (tmp_path / "trust.json").write_text(json.dumps({"executor_pub": ""}))
    return tmp_path


# ---- Phase 2A/B: reproduce the historical defect against the published pre-fix verifier ----
def test_pre_fix_accepts_threshold_zero_empty_bundle(tmp_path):
    """The published pre-fix verifier accepted an EMPTY, UNSIGNED bundle with threshold 0."""
    V = _load(PRE_FIX, "e13_prefix")
    r = V.verify_dir(_bundle(tmp_path, genesis={"threshold": 0}))
    assert r["result"] == "INTACT", f"pre-fix no longer reproduces the defect: {r}"


# ---- Phase 2C: the current verifier must reject the same input ----
def test_current_rejects_threshold_zero_empty_bundle(tmp_path):
    V = _load(CURRENT, "e13_current")
    r = V.verify_dir(_bundle(tmp_path, genesis={"threshold": 0}))
    assert r["result"] == "PROBLEMS"
    assert any("threshold" in p or "replicas" in p for p in r["problems"])


@pytest.mark.parametrize("gen", [{"threshold": 0}, {"threshold": -1}, {"threshold": "2"},
                                 {"threshold": 99}, {"threshold": True}, {"replicas": {}}])
def test_current_rejects_invalid_quorum_genesis(tmp_path, gen):
    V = _load(CURRENT, "e13_current2")
    r = V.verify_dir(_bundle(tmp_path, genesis=gen))
    assert r["result"] == "PROBLEMS"


def test_current_rejects_non_list_events(tmp_path):
    V = _load(CURRENT, "e13_current3")
    r = V.verify_dir(_bundle(tmp_path, events={"not": "a list"}))
    assert r["result"] == "PROBLEMS"


# ---- Phase 2C: mutation test — neuter the fix and confirm the suite would catch it ----
def test_mutation_neutering_threshold_validation_is_detected(tmp_path):
    src = CURRENT.read_text()
    # Neuter the genesis validation return and the quorum check.
    mutated = src.replace("return _problems_detail(\"genesis threshold/replicas invalid: threshold must be an integer in \"\n                                \"1..number of replicas\")", "pass")
    mutated = mutated.replace("return len(seen) >= t", "return True")
    assert mutated != src, "mutation did not apply; source text changed"
    mp = tmp_path / "verify_e13_mutated.py"
    mp.write_text(mutated)
    V = _load(mp, "e13_mutated")
    r = V.verify_dir(_bundle(tmp_path, genesis={"threshold": 0}))
    # The mutant now accepts the forgery -> the negative assertion (PROBLEMS) is meaningful.
    assert r["result"] == "INTACT", "mutation was not effective; negative test may be vacuous"


# ---- Phase 2C: action-proof signature regression ----
def _engine():
    from cain_action_proof_epoch6 import ActionProofEngine, compute_sha256
    return ActionProofEngine(), compute_sha256


def _valid_proof():
    E, h = _engine()
    return E, E.issue_proof(
        agent_id="agent:x", model_id="m", tenant_id="t",
        memory_prov=h({"a": 1}), obs_prov=h({"b": 2}), plan_hash=h({"p": 1}), traj_hash=h({"t": 1}),
        authority_scope=["tool:db:execute"], capability_hash=h({"c": 1}), world_state_version="v",
        expected_effect={"ok": 1}, mcp_tool_identity="tool:db", reversibility="REVERSIBLE",
        impact="LOW", postcondition_req={"ok": 1},
        quorum_evidence={"signed_nodes_count": 3, "nodes": ["n1", "n2", "n3"]})


def _reissue_digest(proof, h):
    from dataclasses import asdict
    body = {k: v for k, v in asdict(proof).items() if k != "proof_digest"}
    proof.proof_digest = h(body)


@pytest.mark.skipif(not HAVE_AP, reason='action-proof source not in release')
def test_action_proof_valid_is_accepted():
    E, proof = _valid_proof()
    verdict, _, _ = E.verify_proof(proof)
    assert _verdict(verdict) == "VALID", verdict


@pytest.mark.skipif(not HAVE_AP, reason='action-proof source not in release')
def test_action_proof_rejects_placeholder_signatures():
    E, h = _engine()
    E2, proof = _valid_proof()
    proof.proof_signatures = ["sig-ed25519-node-1-xxxx"] * 3
    _reissue_digest(proof, h)
    verdict, reason, diag = E2.verify_proof(proof)
    assert _verdict(verdict) != "VALID"
    assert diag.get("stage") == "SIGNATURES", diag


@pytest.mark.skipif(not HAVE_AP, reason='action-proof source not in release')
def test_action_proof_rejects_empty_signatures():
    E, h = _engine()
    E2, proof = _valid_proof()
    proof.proof_signatures = ["", "", ""]
    _reissue_digest(proof, h)
    verdict, reason, diag = E2.verify_proof(proof)
    assert _verdict(verdict) != "VALID"


@pytest.mark.skipif(not HAVE_AP, reason='action-proof source not in release')
def test_action_proof_rejects_wrong_key_signature():
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    E, h = _engine()
    E2, proof = _valid_proof()
    from cain_action_proof_epoch6 import _signing_digest
    msg = _signing_digest(proof).encode()
    foreign = Ed25519PrivateKey.generate()
    proof.proof_signatures = [base64.b64encode(foreign.sign(msg)).decode() for _ in range(3)]
    _reissue_digest(proof, h)
    verdict, reason, diag = E2.verify_proof(proof)
    assert _verdict(verdict) != "VALID"


def test_qc_ok_directly_rejects_insufficient_signatures():
    """Closes the mutation gap E2: exercise qc_ok directly, not only via the threshold-0 fixture."""
    V = _load(CURRENT, "e13_qc_ok")
    replicas = {"r1": "AAAA", "r2": "BBBB", "r3": "CCCC"}
    # a certificate with no valid signatures must fail a threshold-2 quorum check
    cert = {"sigs": [], "body": {}}
    assert V.qc_ok(cert, V.ACT, replicas, 2) is False
    # duplicate/placeholder signatures cannot reach quorum either
    cert2 = {"sigs": [["r1", "placeholder"], ["r1", "placeholder"], ["r1", "placeholder"]], "body": {}}
    assert V.qc_ok(cert2, V.ACT, replicas, 2) is False
