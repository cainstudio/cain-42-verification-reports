# Clean-Room Reproduction Runbook (Zero-Trust Assessor Protocol)

**Target Release Candidate:** `6ffbe2e06c1fed431832267c8b58e8f12665797d`  
**Applicability:** Independent Auditors, Forensic Analysts, Defense Evaluators  
**Execution Environment:** Isolated workstation, zero internet connectivity required  

---

## 1. Environment Preparation

1. **Hardware / OS:** Any standard Linux workstation (Ubuntu 22.04 LTS / 24.04 LTS, Debian 12, or RHEL 9).
2. **Runtime Dependencies:** Python 3.10+ with standard library and `cryptography` package (`pip install cryptography`).
3. **Air-Gap Quarantine:** Disconnect all network interfaces or run within an unshare/container network namespace:
   ```bash
   ip link set eth0 down  # or use bubblewrap / podman --network none
   ```

---

## 2. Source Archive Extraction & Integrity Check

1. Verify SHA-256 digest of `platform-gateway/frontend/evidence/verify/cain42-verify.zip`:
   ```bash
   sha256sum platform-gateway/frontend/evidence/verify/cain42-verify.zip
   ```
   **Expected Digest:**
   `521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae`

2. Unpack into an isolated directory:
   ```bash
   unzip platform-gateway/frontend/evidence/verify/cain42-verify.zip -d /tmp/cain42-cleanroom
   cd /tmp/cain42-cleanroom
   ```

---

## 3. Independent Verification Execution

Execute the standalone offline verification engine:
```bash
python3 verify.py --human
```

### Verification Criteria Checklist:
- [ ] `TRUST_ANCHORS`: Pinned root public key `n8Pgu+TSnO0D81myJKzkVxM2GBJl4rivPM1oiFrhihw=` verified and unrevoked.
- [ ] `MANIFEST_SIGNATURE`: Ed25519 detached signature verified over canonical RFC 8785 manifest bytes.
- [ ] `ARTIFACT_INTEGRITY`: 18 discrete files match SHA-256 digests in `manifest.json`.
- [ ] `CERTIFICATE`: PBFT 3-of-4 quorum certificate verified against cluster public keys; 6 negative attack vectors rejected.
- [ ] `MERKLE`: RFC 6962 binary Merkle tree inclusion and consistency proofs mathematically verified.
- [ ] `RELEASE_GATES`: 7 mandatory release gates evaluated; GATE-2 and GATE-6 reported as `BLOCKED`.
- [ ] `TEST_COUNT`: Test count arithmetic validated.
- [ ] `OVERALL_VERDICT`: Reported as `BLOCKED` (`production_ready: false`).

---

## 4. Adversarial Test Suite Execution

Run the two adversarial pytest suites in the main workspace:
```bash
pytest -v tests/test_human_verification_kit_prompt5_adversarial.py tests/test_prompt6_verifier_adversarial.py
```
- Total test count: 50 discrete adversarial test cases
- Required outcome: 50 passed, 0 failed
- Execution time: < 10 seconds
