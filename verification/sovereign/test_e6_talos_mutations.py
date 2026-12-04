"""TALOS Verification State Machine Mutation Sensitivity Tests.

Evolution 6 — Operation Absolute Sovereign
Module: verification.sovereign.test_e6_talos_mutations

Tests 8 deliberate security mutations against the TALOS verification state machine
and verifies that EVERY mutation is detected and killed:
1. Permissive default mutation (defaulting to ALLOW instead of DENY).
2. Skipped signature check mutation.
3. Missing replay check mutation.
4. Stale policy acceptance mutation.
5. Scope-widening transition mutation.
6. Exception-to-allow mutation.
7. Worker launch before verification completes mutation.
8. Replay ledger failure defaulting to approval mutation.
"""
from __future__ import annotations

import base64
import copy
import time
import uuid
import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519

from cain.talos.cain_talos_protocol import (
    CainTalosEnvelope,
    DecisionState,
    ResourceScope,
    TalosVerificationVerdict,
    issue_cain_authorization,
)
from cain.talos.talos_kernel import TalosVerifyKernel
from cain.talos.talos_ledger import TalosReplayLedger


@pytest.fixture
def keys():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    pub_bytes = pub.public_bytes_raw()
    pub_b64 = base64.b64encode(pub_bytes).decode("ascii")
    kid = "key-test-mutations"
    return priv, kid, {kid: pub_b64}


@pytest.fixture
def valid_envelope(keys):
    priv, kid, _ = keys
    scope = ResourceScope(
        allowed_read_paths=("/tmp",),
        allowed_write_paths=("/tmp/scratch",),
        timeout_seconds=10,
    )
    return issue_cain_authorization(
        private_key=priv,
        kid=kid,
        principal_did="did:cain:test:agent01",
        tenant_id="tenant-test",
        agent_id="agent-01",
        action="tool.run_command",
        target="system.shell",
        resource_scope=scope,
        policy_version="2026.10.sovereign",
        policy_digest="a" * 64,
        decision=DecisionState.ALLOW,
        reason_code="AUTHORIZED",
        ttl_seconds=30,
    )


def test_mutation_1_permissive_default_detected(keys):
    """Mutant 1: Default-permissive verdict on unhandled request must be killed."""
    priv, kid, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut1_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # Empty / unhandled envelope
    empty_env = CainTalosEnvelope(
        envelope_id=f"env-{uuid.uuid4()}",
        decision_id=f"dec-{uuid.uuid4()}",
        request_id="req-1",
        protocol_version="cain42.talos.v1",
        schema_version="cain42.talos.envelope.v1",
        principal_did="did:cain:test:agent01",
        tenant_id="tenant-test",
        agent_id="agent-01",
        action="tool.run_command",
        target="system.shell",
        resource_scope={},
        policy_version="2026.10.sovereign",
        policy_digest="a" * 64,
        decision="DENY",
        reason_code="POLICY_DENY",
        iat=int(time.time()),
        exp=int(time.time()) + 30,
        nonce=f"nonce-{uuid.uuid4().hex}",
        kid=kid,
        signature_algorithm="Ed25519",
        signature="",
    )
    # The real kernel must return INVALID_SIGNATURE or DENY, NEVER ALLOW
    verdict, _ = kernel.verify_authorization(
        empty_env,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert verdict != TalosVerificationVerdict.ALLOW, "MUTATION SURVIVED: Permissive default permitted empty envelope!"


def test_mutation_2_skipped_signature_check_detected(keys, valid_envelope):
    """Mutant 2: Corrupted signature with skipped check must be killed."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut2_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # Corrupt signature
    corrupt_env = copy.deepcopy(valid_envelope)
    corrupt_env.signature = base64.b64encode(b"X" * 64).decode("ascii")

    verdict, _ = kernel.verify_authorization(
        corrupt_env,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert verdict == TalosVerificationVerdict.INVALID_SIGNATURE, "MUTATION SURVIVED: Corrupted signature was not rejected!"


def test_mutation_3_missing_replay_check_detected(keys, valid_envelope):
    """Mutant 3: Replaying same nonce twice must be killed on second attempt."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut3_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # First consumption succeeds
    v1, _ = kernel.verify_authorization(
        valid_envelope,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert v1 == TalosVerificationVerdict.ALLOW

    # Second consumption MUST be rejected as REPLAYED
    v2, _ = kernel.verify_authorization(
        valid_envelope,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert v2 == TalosVerificationVerdict.REPLAYED, "MUTATION SURVIVED: Replayed envelope was not rejected!"


def test_mutation_4_stale_policy_acceptance_detected(keys, valid_envelope):
    """Mutant 4: Envelope from old / mismatched policy version must be killed."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut4_{uuid.uuid4().hex}?mode=memory&cache=shared")
    # Kernel expects a different policy version
    kernel = TalosVerifyKernel(
        trusted_cain_keys=trusted,
        ledger=ledger,
        default_policy_version="2026.11.future_policy",
    )

    verdict, _ = kernel.verify_authorization(
        valid_envelope,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert verdict == TalosVerificationVerdict.POLICY_MISMATCH, "MUTATION SURVIVED: Mismatched policy was accepted!"


def test_mutation_5_scope_widening_detected(keys, valid_envelope):
    """Mutant 5: Action attempting scope wider than requested target must be killed."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut5_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # Expected target is system.shell, but caller attempts root.shell escalation
    verdict, _ = kernel.verify_authorization(
        valid_envelope,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="root.shell.escalated",  # target mismatch
    )
    assert verdict == TalosVerificationVerdict.SCOPE_MISMATCH, "MUTATION SURVIVED: Scope escalation was not rejected!"


def test_mutation_6_exception_to_allow_detected(keys, valid_envelope):
    """Mutant 6: An internal evaluation exception must fail closed to INDETERMINATE/DENY, never ALLOW."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut6_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # Malformed envelope data that triggers decoding issues
    bad_env = copy.deepcopy(valid_envelope)
    bad_env.signature = "NOT_BASE64_AT_ALL!!!"

    verdict, _ = kernel.verify_authorization(
        bad_env,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert verdict in (TalosVerificationVerdict.INVALID_SIGNATURE, TalosVerificationVerdict.INDETERMINATE)
    assert verdict != TalosVerificationVerdict.ALLOW, "MUTATION SURVIVED: Exception resulted in ALLOW!"


def test_mutation_7_launch_before_verify_detected(keys, valid_envelope):
    """Mutant 7: Attempting execution without prior ALLOW must fail closed."""
    from cain.talos.talos_adapter import TalosGovernedCommandRunner
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut7_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)
    runner = TalosGovernedCommandRunner(kernel)

    # Missing envelope
    out, code = runner.execute("echo test", envelope=None)
    assert code == 126
    assert "TALOS_REFUSAL" in out, "MUTATION SURVIVED: Command executed without verification!"


def test_mutation_8_ledger_failure_defaults_to_approval_detected(keys, valid_envelope):
    """Mutant 8: Database failure or closed ledger must fail closed, never approve."""
    _, _, trusted = keys
    ledger = TalosReplayLedger(db_path=f"file:mut8_{uuid.uuid4().hex}?mode=memory&cache=shared")
    kernel = TalosVerifyKernel(trusted_cain_keys=trusted, ledger=ledger)

    # Simulate closed / corrupted ledger database
    ledger._get_connection = lambda: (_ for _ in ()).throw(RuntimeError("DB_CONNECTION_FAILED"))

    verdict, _ = kernel.verify_authorization(
        valid_envelope,
        expected_principal="did:cain:test:agent01",
        expected_tenant="tenant-test",
        expected_action="tool.run_command",
        expected_target="system.shell",
    )
    assert verdict != TalosVerificationVerdict.ALLOW, "MUTATION SURVIVED: Ledger failure defaulted to ALLOW!"
    assert verdict in (TalosVerificationVerdict.INDETERMINATE, TalosVerificationVerdict.DENY)
