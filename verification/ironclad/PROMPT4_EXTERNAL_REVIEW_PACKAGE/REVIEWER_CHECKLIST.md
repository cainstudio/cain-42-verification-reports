# Independent Reviewer Verification Checklist (CAIN-42)

**Auditor Reference:** `CAIN42-AUDIT-2026-OCT`  
**Target Revision:** `ironclad-prompt4`  
**Applicable Scope:** CAIN-42 Core Trust Substrate, Distributed Consensus, Execution Boundary, Proof Verification, Public Interfaces  

This checklist must be executed sequentially by the independent auditor in a controlled clean-room environment.

---

## Stage 1: Environment & Supply-Chain Baseline

- [ ] **1.1 Clean-Room Isolation:** Verify host environment has no active internet connections during verification execution (or egress is strictly blocked via firewall).
- [ ] **1.2 Python Runtime Integrity:** Verify Python 3.10+ (tested on Python 3.14.4 Linux x86_64).
- [ ] **1.3 Dependency Audit:** Check dependencies against `requirements.txt` and verify zero unpinned or vulnerable third-party packages.
- [ ] **1.4 Repository Integrity:** Verify working-tree state and check commit SHA against the signed release manifest.
- [ ] **1.5 IP Exposure & Secret Hygiene:** Execute `python3 scripts/check_public_ip_exposure.py` to confirm zero live cluster private IPs or unredacted credentials exist in tracked files.

---

## Stage 2: Standalone Cryptographic Verification

- [ ] **2.1 Standalone Verifier Execution:** Execute `python3 platform-gateway/frontend/evidence/verify/verify.py`.
  - Expected: 29/29 checks PASS in under 0.05 seconds.
  - Verifies Ed25519 node signatures, SHA-256 Merkle inclusion proofs, RFC 6962 consistency proofs, and canonical RFC 8785 JSON digests.
- [ ] **2.2 Release Archive Reproducibility:** Execute `python3 verification/reproduce.py`.
  - Expected: PASS across all 8 release archives (166 files total).
- [ ] **2.3 Merkle Proof Tamper-Testing:** Introduce a 1-bit mutation into `merkle_fixtures.json` and verify `verify.py` exits with non-zero failure code.

---

## Stage 3: Consensus & Persistence Verification (GATE-1)

- [ ] **3.1 PBFT Write-Ahead Log (WAL) Crash Recovery:** Execute `pytest tests/test_ironclad_phase2_persistence_recovery.py -k test_wal_crash_recovery_monotonic_state -v`.
  - Verifies uncommitted operations roll back and committed operations replay monotonically.
- [ ] **3.2 Snapshot & Checkpoint Monotonicity:** Execute `pytest tests/test_ironclad_phase2_persistence_recovery.py -k test_wal_checkpoint_and_subsequent_replay -v`.
  - Verifies state truncation and correct post-checkpoint transaction sequencing.
- [ ] **3.3 Byzantine Evidence Log Tamper-Resistance:** Execute `pytest tests/test_ironclad_phase2_persistence_recovery.py -k test_byzantine_evidence_log_hash_chaining_and_tamper_detection -v`.
  - Verifies SHA-256 hash-chaining across evidence log entries and detection of retroactive modification.
- [ ] **3.4 Live Cluster Byzantine Fault Sweep:** Execute `python3 scripts/ironclad/run_byzantine_25_scenarios.py`.
  - Verifies 25 fault injection scenarios (equivocation, silent drop, replay, partition, view change) maintain safety invariant across all trials.

---

## Stage 4: Multi-Cloud Failure Domain Audit (GATE-2)

- [ ] **4.1 Failure Domain Topology Inspection:** Inspect `verification/ironclad/PROMPT4_FAILURE_DOMAIN_AUDIT.md`.
  - Confirm that current live cluster `cain-mr-01` has Node-2 and Node-3 co-located on `vultr-lax-1`.
  - Confirm single-provider concentration on Vultr.
- [ ] **4.2 Multi-Cloud Terraform IaC Validation:** Inspect `deploy/multi-region/terraform/multicloud_mesh.tf` and execute `python3 deploy/multi-region/validate_multicloud_config.py`.
  - Confirm that the multi-cloud topology covers AWS (`us-east-1`), GCP (`europe-west1`), Azure (`centralus`), and Vultr (`sjc`) with ChaCha20-Poly1305 WireGuard overlay mesh.
  - Confirm that under any single cloud outage or account freeze, $4 - 1 = 3 \ge Q=3$, guaranteeing uninterrupted quorum.
- [ ] **4.3 Gate Status Audit:** Verify that GATE-2 is **honestly recorded as BLOCKED** until multi-cloud provider instances are provisioned and live.

---

## Stage 5: Execution Enforcement & Anti-Replay (GATE-3 & GATE-4)

- [ ] **5.1 Enforcement Boundary Fail-Closed Test:** Execute `pytest tests/test_ironclad_phase4_enforcement.py -v`.
  - Verifies unauthorized requests, revoked principals, expired tokens, and tampered signatures produce zero downstream side effects.
- [ ] **5.2 Ephemeral Capability Token Nonce Invalidation:** Verify that token nonces are strictly single-use and invalidation occurs atomically upon first execution.
- [ ] **5.3 Adversarial Verification Kit Suite:** Execute `pytest tests/test_human_verification_kit_adversarial.py -v`.
  - Verifies 9/9 adversarial edge cases fail closed.

---

## Stage 6: Public Claims & Commercial Parity (GATE-7)

- [ ] **6.1 Public Claims Audit Inspection:** Inspect `verification/ironclad/PROMPT4_PUBLIC_CLAIM_AUDIT.md`.
  - Verify that claims across `cainstudio.online`, `mcpgate.online`, and `clawx.click` distinguish between production code (64 items), local integration prototypes (24 items), and commercial roadmap proposals (12 items).
- [ ] **6.2 Truth Layer & Parity Tests:** Execute `pytest tests/test_clawx_site.py tests/test_cain42_truth_registry.py tests/test_prompt3_commercial_regression.py -v`.
  - Confirm all web routes and truth registry checks pass cleanly.

---

## Stage 7: Authoritative Release Gate Decision

- [ ] **7.1 Authoritative Gate Engine Execution:** Execute `python3 scripts/ironclad/release_gate_engine.py`.
  - Confirm output:
    - GATE-1: `PASSED_TESTED_SCOPE`
    - GATE-2: `BLOCKED` (Unprovisioned multi-cloud infrastructure)
    - GATE-3: `PASSED_TESTED_SCOPE`
    - GATE-4: `PASSED_TESTED_SCOPE`
    - GATE-5: `PASSED_TESTED_SCOPE`
    - GATE-6: `BLOCKED` (Awaiting third-party external signature)
    - GATE-7: `PASSED_TESTED_SCOPE`
    - Overall Status: `RELEASE_GATE_BLOCKED`
    - `production_ready: false`
- [ ] **7.2 Attestation Execution:** If all audits are satisfactory and external clean-room reproduction matches, populate and sign [`REVIEW_ATTESTATION_TEMPLATE.md`](file:///root/cain-studio-platform/verification/ironclad/PROMPT4_EXTERNAL_REVIEW_PACKAGE/REVIEW_ATTESTATION_TEMPLATE.md).
