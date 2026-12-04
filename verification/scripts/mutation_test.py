#!/usr/bin/env python3
"""Mutation-testing harness for the CAIN-42 signature verifiers (Ironclad Prompt 3).

Applies controlled mutations to the E13 clean-room verifier and the Epoch-6 action
proof, then runs the negative input each mutation is expected to weaken. A mutation
"survives" when the mutant accepts input that must be rejected.

Synthetic, non-destructive: no production code is modified; mutants are loaded from
temp files. Output is machine-readable.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))
E13_CURRENT = ROOT / "verification/govbpf/verify_e13.py"
ACTION_PROOF = ROOT / "platform-gateway/cain_action_proof_epoch6.py"
OUT = ROOT / "verification/evidence/prompt3_mutation_results.json"


def load_source(path: Path, name: str, text: str | None = None):
    from importlib.machinery import SourceFileLoader
    if text is None:
        loader = SourceFileLoader(name, str(path))
    else:
        tmp = Path(tempfile.mkdtemp()) / f"{name}.py"
        tmp.write_text(text)
        loader = SourceFileLoader(name, str(tmp))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m  # dataclasses need the module registered
    loader.exec_module(m)
    return m


def e13_bundle(tmp: Path, threshold=0, events=None) -> Path:
    g = {"replicas": {"r1": "AAAA", "r2": "BBBB", "r3": "CCCC"}, "threshold": threshold, "tenant": "t",
         "epoch": 1, "active": None, "revoked": {}, "quarantined": [], "history": []}
    (tmp / "genesis.json").write_text(json.dumps(g))
    (tmp / "events.json").write_text(json.dumps(events if events is not None else []))
    (tmp / "trust.json").write_text(json.dumps({"executor_pub": ""}))
    return tmp


def _issue(M, engine):
    h = M.compute_sha256
    return engine.issue_proof(
        agent_id="agent:x", model_id="m", tenant_id="t",
        memory_prov=h({"a": 1}), obs_prov=h({"b": 2}), plan_hash=h({"p": 1}), traj_hash=h({"t": 1}),
        authority_scope=["tool:db:execute"], capability_hash=h({"c": 1}), world_state_version="v",
        expected_effect={"ok": 1}, mcp_tool_identity="tool:db", reversibility="REVERSIBLE",
        impact="LOW", postcondition_req={"ok": 1},
        quorum_evidence={"signed_nodes_count": 3, "nodes": ["n1", "n2", "n3"]})


def _reissue(proof, engine_mod):
    from dataclasses import asdict
    body = {k: v for k, v in asdict(proof).items() if k != "proof_digest"}
    proof.proof_digest = engine_mod.compute_sha256(body)


def _resign(engine_mod, engine, proof):
    """Re-sign a mutated proof with the engine's own keys so the signature stage passes,
    isolating the check under mutation."""
    import base64
    msg = engine_mod._signing_digest(proof).encode()
    proof.proof_signatures = [base64.b64encode(k.sign(msg)).decode() for k in engine._node_keys]
    _reissue(proof, engine_mod)


def verdict_name(v):
    return getattr(v, "name", None) or str(v)


def eval_e13(mutation_name, mutate, input_maker):
    src = E13_CURRENT.read_text()
    mutated = mutate(src)
    if mutated == src:
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": "source replacement did not apply"}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        bundle = input_maker(tmp)
        try:
            V = load_source(E13_CURRENT, f"mut_{mutation_name}", mutated)
            r = V.verify_dir(bundle)
            # The negative test asserts PROBLEMS. If the mutant accepts (INTACT), the
            # test detects the weakened check -> KILLED. If it still rejects -> SURVIVED (gap).
            if r.get("result") == "INTACT":
                return {"mutation": mutation_name, "status": "KILLED",
                        "mutant_result": "INTACT", "detected_by": "negative test expects PROBLEMS"}
            return {"mutation": mutation_name, "status": "SURVIVED",
                    "mutant_result": r.get("result"), "gap": "negative fixture did not exercise this check"}
        except Exception as e:  # noqa: BLE001
            return {"mutation": mutation_name, "status": "KILLED",
                    "mutant_result": f"fail-closed exception {type(e).__name__}"}


def eval_qc_ok(mutation_name, mutate):
    """Exercise qc_ok directly with valid keys/signatures but insufficient count."""
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    src = E13_CURRENT.read_text()
    mutated = mutate(src)
    if mutated == src:
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": "source replacement did not apply"}
    try:
        M = load_source(E13_CURRENT, f"mut_{mutation_name}", mutated)
        keys = [Ed25519PrivateKey.generate() for _ in range(3)]
        replicas = {f"r{i+1}": base64.b64encode(k.public_key().public_bytes_raw()).decode()
                    for i, k in enumerate(keys)}
        body = {"x": 1}
        msg = {"d": M.ACT + ".qc", "o": body}
        sig = base64.b64encode(keys[0].sign(M.canon(msg))).decode()
        cert = {"schema": M.ACT, "body": body, "sigs": [{"replica": "r1", "sig": sig}]}  # 1 sig, need 2
        ok = M.qc_ok(cert, M.ACT, replicas, 2)
        # negative test asserts qc_ok(...) is False; if mutant returns True it accepted -> KILLED
        return {"mutation": mutation_name, "status": "KILLED" if ok else "SURVIVED",
                "mutant_qc_ok": ok, "detected_by": "direct qc_ok negative test"}
    except Exception as e:  # noqa: BLE001
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": f"exception {type(e).__name__}: {e}"}


def eval_qc_forgery(mutation_name, mutate):
    """A cert with a forged signature must be rejected; if ed_ok is neutered it is accepted."""
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    src = E13_CURRENT.read_text()
    mutated = mutate(src)
    if mutated == src:
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": "source replacement did not apply"}
    try:
        M = load_source(E13_CURRENT, f"mut_{mutation_name}", mutated)
        keys = [Ed25519PrivateKey.generate() for _ in range(3)]
        replicas = {f"r{i+1}": base64.b64encode(k.public_key().public_bytes_raw()).decode()
                    for i, k in enumerate(keys)}
        body = {"x": 1}
        forged = base64.b64encode(b"\x00" * 64).decode()
        cert = {"schema": M.ACT, "body": body, "sigs": [{"replica": "r1", "sig": forged}]}
        ok = M.qc_ok(cert, M.ACT, replicas, 1)
        return {"mutation": mutation_name, "status": "KILLED" if ok else "SURVIVED",
                "mutant_qc_ok": ok, "detected_by": "forged-signature negative test"}
    except Exception as e:  # noqa: BLE001
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": f"exception {type(e).__name__}: {e}"}


def eval_action(mutation_name, mutate, make_bad):
    src = ACTION_PROOF.read_text()
    mutated = mutate(src)
    if mutated == src:
        return {"mutation": mutation_name, "status": "UNEVAULATED", "reason": "source replacement did not apply"}
    try:
        M = load_source(ACTION_PROOF, f"mut_{mutation_name}", mutated)
        engine, proof = make_bad(M)
        verdict, reason, diag = engine.verify_proof(proof)
        # Negative test asserts verdict != VALID. If the mutant returns VALID it accepted
        # bad input -> KILLED. If it still rejects -> SURVIVED (the check was not exercised).
        if verdict_name(verdict) == "VALID":
            return {"mutation": mutation_name, "status": "KILLED",
                    "mutant_verdict": "VALID", "detected_by": "negative test expects non-VALID"}
        return {"mutation": mutation_name, "status": "SURVIVED",
                "mutant_verdict": verdict_name(verdict), "reason": reason,
                "gap": "negative fixture did not exercise this check"}
    except Exception as e:  # noqa: BLE001
        return {"mutation": mutation_name, "status": "UNEVALUATED",
                "mutant_verdict": f"exception {type(e).__name__}: {e}"}


def main() -> int:
    results = []

    # E13 mutations
    results.append(eval_e13(
        "E1_remove_genesis_threshold_validation",
        lambda s: s.replace(
            'return _problems_detail("genesis threshold/replicas invalid: threshold must be an integer in "\n                                "1..number of replicas")',
            "pass"),
        lambda tmp: e13_bundle(tmp, threshold=0)))
    results.append(eval_e13(
        "E3_remove_events_list_check",
        lambda s: s.replace('return _problems_detail("events.json must be a list")', "pass"),
        lambda tmp: e13_bundle(tmp, threshold=2, events={"not": "a list"})))
    results.append(eval_qc_ok(
        "E2_quorum_check_always_true",
        lambda s: s.replace("return len(seen) >= t", "return True")))

    # Action-proof mutations
    # Action-proof mutations (require the implementation module; not in the release by default)
    if not ACTION_PROOF.exists():
        for name in ("A1_neuter_signature_stage", "A2_neuter_quorum_count_check",
                     "A3_neuter_decision_check", "A4_neuter_digest_tamper_check",
                     "A5_neuter_revocation_check"):
            results.append({"mutation": name, "status": "UNEVAULATED",
                            "reason": "action-proof source not in release (BLOCKED, not passed)"})
    else:

        def bad_placeholder(M):
            E = M.ActionProofEngine()
            proof = _issue(M, E)
            proof.proof_signatures = ["sig-ed25519-node-1-xxxx"] * 3
            _reissue(proof, M)
            return E, proof

        def bad_quorum(M):
            E = M.ActionProofEngine()
            proof = _issue(M, E)
            proof.quorum_evidence = {"signed_nodes_count": 0, "nodes": []}
            _resign(M, E, proof)
            return E, proof

        def bad_decision(M):
            E = M.ActionProofEngine()
            proof = _issue(M, E)
            proof.authorization_decision = "DENY"
            _resign(M, E, proof)
            return E, proof

        def bad_digest(M):
            E = M.ActionProofEngine()
            proof = _issue(M, E)
            proof.proof_digest = "0" * 64
            return E, proof

        def bad_revoked(M):
            E = M.ActionProofEngine()
            E.revoked_agents.add("agent:x")
            proof = _issue(M, E)
            return E, proof

        results.append(eval_action(
            "A1_neuter_signature_stage", lambda s: s.replace("if len(good) < 3:", "if False:"), bad_placeholder))
        results.append(eval_action(
            "A2_neuter_quorum_count_check",
            lambda s: s.replace(
                'if not isinstance(quorum_count, int) or isinstance(quorum_count, bool) or quorum_count < 3:',
                "if False:"), bad_quorum))
        results.append(eval_action(
            "A3_neuter_decision_check",
            lambda s: s.replace('if proof.authorization_decision != "ALLOW":', "if False:"), bad_decision))
        results.append(eval_action(
            "A4_neuter_digest_tamper_check",
            lambda s: s.replace("if proof.proof_digest != computed_digest:", "if False:"), bad_digest))
        results.append(eval_action(
            "A5_neuter_revocation_check",
            lambda s: s.replace("if proof.agent_identity in self.revoked_agents or proof.capability_hash in self.revoked_tokens:",
                                "if False:"), bad_revoked))

    # E13-based forged-signature mutation (no action-proof needed)
    results.append(eval_qc_forgery(
        "E4_ed_ok_always_true",
        lambda s: s.replace("def ed_ok(pub: str, msg: Any, sig: str) -> bool:\n    try:",
                            "def ed_ok(pub: str, msg: Any, sig: str) -> bool:\n    return True\n    try:")))

    summary = {
        "attempted": len(results),
        "killed": sum(1 for r in results if r["status"] == "KILLED"),
        "survived": sum(1 for r in results if r["status"] == "SURVIVED"),
        "unevaluated": sum(1 for r in results if r["status"] == "UNEVAULATED"),
        "results": results,
        "note": "A SURVIVED mutation is a test gap, not a production vulnerability. "
                "E2 is expected to be killed-or-unevaluated because the genesis guard precedes qc_ok.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("attempted", "killed", "survived", "unevaluated")}, indent=2))
    for r in results:
        print(f"  {r['mutation']}: {r['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
