# Clean-Room Air-Gapped Isolation Runbook (CAIN-42)

**Document Reference:** `CAIN42-SOP-ISOLATION-001`  
**Purpose:** Standard operating procedure for verifying CAIN-42 in a strictly isolated, air-gapped clean-room environment with zero external dependencies and zero network egress.

---

## 1. Principles of Clean-Room Verification

In accordance with independent verification standards:
1. **Zero External Network Egress:** The verification environment must function completely with network interfaces disabled or restricted to loopback (`127.0.0.1`).
2. **Zero Third-Party SaaS Calls:** No runtime calls to OpenAI, Anthropic, cloud APIs, telemetry hubs, or remote key management services.
3. **Deterministic Reproducibility:** Every cryptographic calculation, Merkle proof traversal, and test execution must yield identical deterministic bitwise results.
4. **Hermetic Packaging:** All required verification code, test fixtures, and cryptographic keys are contained within the repository or release archive.

---

## 2. Environment Setup & Hardware Isolation

### Step 2.1: Host Environment Preparation
1. Provision a clean Linux virtual machine or bare-metal host (Debian 12+, Ubuntu 22.04+, or Alpine Linux).
2. Install standard Python 3.10+ (tested on Python 3.14.4).
3. Disable all external network adapters:
   ```bash
   sudo ip link set eth0 down
   # or run within an unshare/docker network-isolated namespace:
   # docker run --network none -v /path/to/cain-checkout:/workspace -it ubuntu:24.04 bash
   ```

### Step 2.2: Extract Repository or Release Archive
```bash
# Verify archive checksum before extraction
sha256sum cain42-verification-ironclad-prompt4-2026.10.09.zip
unzip cain42-verification-ironclad-prompt4-2026.10.09.zip -d /workspace/cain
cd /workspace/cain
```

---

## 3. Step-by-Step Clean-Room Execution Protocol

### Step 3.1: Execute Standalone Zero-Dependency Cryptographic Verifier
Run the standalone verifier (`platform-gateway/frontend/evidence/verify/verify.py`):
```bash
python3 platform-gateway/frontend/evidence/verify/verify.py
```
**Verification Points:**
- Execution completes in $<50$ milliseconds.
- 29 discrete checks evaluated across Ed25519 signatures, RFC 6962 Merkle tree proofs, RFC 8785 canonical JSON digests, and SHA-256 evidence chains.
- Return code: `0` (Success).

### Step 3.2: Verify Archive Reproducibility Engine
Run the release reproducer (`verification/reproduce.py`):
```bash
python3 verification/reproduce.py
```
**Verification Points:**
- Reconstructs and verifies cryptographic hashes for 166 tracked files across 8 archives.
- Matches `MANIFEST.json` entries bit-for-bit.
- Return code: `0` (PASS).

### Step 3.3: Execute Adversarial Kit Test Suite
Run the adversarial verification suite:
```bash
pytest tests/test_human_verification_kit_adversarial.py -v
```
**Verification Points:**
- Evaluates 9 adversarial failure injection tests:
  1. Clean kit validation
  2. Missing file fail-closed behavior
  3. Tampered manifest hash rejection
  4. Tampered certificate signature rejection
  5. Tampered Merkle proof fixture rejection
  6. Mismatched test count arithmetic rejection
  7. Malformed JSON harness error handling
  8. Unsupported fixture handling (exit code 2)
  9. Missing manifest fail-closed behavior
- All 9 tests PASS.

### Step 3.4: Verify Consensus WAL Persistence & Tamper Detection
```bash
pytest tests/test_ironclad_phase2_persistence_recovery.py -v
```
**Verification Points:**
- Evaluates WAL crash recovery with uncommitted rollback and monotonic replay.
- Evaluates state checkpointing and post-checkpoint replay.
- Evaluates SHA-256 Byzantine evidence log tamper detection.
- All 3 tests PASS.

### Step 3.5: Verify Execution Boundary & Anti-Replay
```bash
pytest tests/test_ironclad_phase4_enforcement.py -v
```
**Verification Points:**
- Evaluates downstream execution contract:
  - Authorized request $\rightarrow$ exactly 1 effect applied.
  - Replay of consumed token $\rightarrow$ 0 second effect.
  - Tampered signature $\rightarrow$ 0 effect.
  - Expired token $\rightarrow$ 0 effect.
  - Revoked principal $\rightarrow$ 0 effect.
  - Scope mismatch $\rightarrow$ 0 effect.
- All 6 tests PASS.

### Step 3.6: Execute Authoritative Release Gate Evaluator
```bash
python3 scripts/ironclad/release_gate_engine.py
```
**Verification Points:**
- Programmatic evaluation of all 7 release gates.
- Strictly fail-closed: outputs `RELEASE_GATE_BLOCKED` and `production_ready: false`.
- Verifies that unprovisioned external dependencies cannot be bypassed.

---

## 4. Remediation in Case of Discrepancies

If any check fails in clean-room execution:
1. Check that file permissions and Python environment match expected standard (no modified libraries).
2. Record exact standard output, error output, and SHA-256 digest of failing files.
3. Note discrepancies in the Reviewer Worksheet and notify the CAIN security team.
