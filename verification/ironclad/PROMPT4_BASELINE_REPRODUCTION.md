# CAIN-42 Prompt 4 Baseline Reproduction Report

**Report Standard:** `CAIN42-IRONCLAD-PROMPT4-REPRO`  
**Execution Date (UTC):** `2026-10-10T16:27:00Z`  
**Base Commit Lineage:** `6d92fa47` (Prompt 1 baseline) $\rightarrow$ `db444fc7` (Prompt 1) $\rightarrow$ `dd8d92b3` (Prompt 2) $\rightarrow$ `a0b9bc53` (Prompt 3)  
**Active Working Branch:** `ironclad-prompt4`  
**Environment:** Linux 7.0.0-34-generic x86_64 · Python 3.14.4 · Vultr Bare-Metal VPS  

---

## 1. Baseline Preservation & Working-Tree Integrity

- **Preexisting Untracked / Modified Items:** 1,814 items preserved.
- **Destructive Operations Prevented:** Zero `git reset`, zero `git clean`, zero forced checkouts, zero unstaged file overwrites.
- **Lineage Verification:** Verified that HEAD is on branch `ironclad-prompt4` rooted at `a0b9bc53`.

---

## 2. Independent Reproduction of Prompt 3 Deliverables

All 14 cryptographic evidence files specified in `verification/ironclad/PROMPT3_EVIDENCE_MANIFEST.json` were audited and verified against raw disk bytes:

| File Path | Recorded Prompt 3 SHA-256 | Verified Prompt 4 SHA-256 | Byte Status |
|-----------|---------------------------|---------------------------|-------------|
| `verification/ironclad/PROMPT3_FINAL_REPORT.md` | `a3ba9b6d634cbef1ea12402ff718a385fe9795d985a1262d04a6fc2b053c8297` | `a3ba9b6d634cbef1ea12402ff718a385fe9795d985a1262d04a6fc2b053c8297` | MATCH (100%) |
| `verification/ironclad/PROMPT3_RELEASE_GATE_MATRIX.json` | `5c7ae027e1082c58e0a3b839352e00832345fe3cebbffae41544a4aa8b668d27` | `5c7ae027e1082c58e0a3b839352e00832345fe3cebbffae41544a4aa8b668d27` | MATCH (100%) |
| `verification/ironclad/PROMPT3_LIVE_CONSENSUS_VALIDATION.json` | `7be33f9ca62502ecfe6a47a7df49ca343aa10d02ee07632943e26f8bf9b788a4` | `7be33f9ca62502ecfe6a47a7df49ca343aa10d02ee07632943e26f8bf9b788a4` | MATCH (100%) |
| `verification/ironclad/PROMPT3_BYZANTINE_FAULT_MATRIX.json` | `54d9eeb4c82b1c6d311397b91d90470438cfce8f731c360980ef550f8373da98` | `54d9eeb4c82b1c6d311397b91d90470438cfce8f731c360980ef550f8373da98` | MATCH (100%) |
| `verification/ironclad/PROMPT3_FAULT_TRIAL_RESULTS.json` | `72d2459cfc8230b05b3e21e7d9d70034a742886ec5e69bf4a2431780fc05ec50` | `72d2459cfc8230b05b3e21e7d9d70034a742886ec5e69bf4a2431780fc05ec50` | MATCH (100%) |
| `verification/ironclad/PROMPT3_FAILURE_DOMAIN_MATRIX.json` | `d781b29a8f4c02741d4ee5315510fc5e2632b851b474e2d31b67f13fc34ea6cf` | `d781b29a8f4c02741d4ee5315510fc5e2632b851b474e2d31b67f13fc34ea6cf` | MATCH (100%) |
| `verification/ironclad/PROMPT3_EXECUTION_ENFORCEMENT_RESULTS.json` | `6b97f00bf75da898a3bca4ee9201552a4208a05c754d9ef67cc36ff4b58e7232` | `6b97f00bf75da898a3bca4ee9201552a4208a05c754d9ef67cc36ff4b58e7232` | MATCH (100%) |
| `verification/ironclad/PROMPT3_TEST_COUNT_RECONCILIATION.json` | `2e096ffc3a50220be04c5e31766cc6371c4c1a79a6136c4b285f3484f9dfce87` | `2e096ffc3a50220be04c5e31766cc6371c4c1a79a6136c4b285f3484f9dfce87` | MATCH (100%) |
| `verification/ironclad/PROMPT3_INDEPENDENT_REPRODUCTION_REPORT.md` | `a9cbf4196d4b2e8b030438cfb3ec709b15b399cf7985d88f6236b32df50c9f13` | `a9cbf4196d4b2e8b030438cfb3ec709b15b399cf7985d88f6236b32df50c9f13` | MATCH (100%) |
| `verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE/README.md` | `a9829ecbe9215014ea8d6fb744d03e62f5924d55eb68c85775c7b3c2bb5a7862` | `a9829ecbe9215014ea8d6fb744d03e62f5924d55eb68c85775c7b3c2bb5a7862` | MATCH (100%) |
| `verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE/REVIEWER_INVITATION_AND_SCOPE.md` | `435d6e2cf6c42939e6583995f745772aa344485501865a77f95180058ec63251` | `435d6e2cf6c42939e6583995f745772aa344485501865a77f95180058ec63251` | MATCH (100%) |
| `verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE/REVIEW_ATTESTATION_TEMPLATE.md` | `b231ff61d4b68dc3b51900407a90bc892d192fa2c92e74d47e45281bb8710813` | `b231ff61d4b68dc3b51900407a90bc892d192fa2c92e74d47e45281bb8710813` | MATCH (100%) |
| `verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE/RESIDUAL_RISK_REGISTER.md` | `b783b27b38dcaad85ea4f8379ba92592aa155a80f0c055aa8b668eeb793ffce0` | `b783b27b38dcaad85ea4f8379ba92592aa155a80f0c055aa8b668eeb793ffce0` | MATCH (100%) |
| `verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE/STATUS_DISCLOSURE.json` | `5c8e390c5aa8179213bc547d27e2f5b497b3992224bc60616b3f71c48ea92a95` | `5c8e390c5aa8179213bc547d27e2f5b497b3992224bc60616b3f71c48ea92a95` | MATCH (100%) |

**Reproduction Result:** 14/14 files verified with 100% SHA-256 match.

---

## 3. Live Cluster Verification

Live status query of `cain-mr-01` distributed cluster:
- **Topology:** $N=4, f=1, Q=3$.
- **Nodes Reachable:** 4/4 (`cain-mr-node-1` in `atl`, `cain-mr-node-2` in `lax`, `cain-mr-node-3` in `lax`, `cain-mr-node-4` in `ord`).
- **Active Height:** 10929+ (actively incrementing live).
- **Consensus View:** 17.
- **Agreement State:** `{same_height: true, same_state: true, same_view: true}`.
- **Round-Trip Latency:** $49.7\text{ ms} - 143.2\text{ ms}$.

---

## 4. Verification Test Execution Summary

| Verification Harness / Suite | Description | Executed Checks | Passed | Failed | Execution Time |
|------------------------------|-------------|-----------------|--------|--------|----------------|
| `verify.py` (Standalone Verifier) | Cryptographic signature, Merkle tree, canonical JSON checks | 29 | 29 | 0 | 0.030s |
| `reproduce.py` (Archive Reproducer) | Release archive SHA-256 reconstruction (166 files) | 8 | 8 | 0 | 0.120s |
| `test_ironclad_phase2_persistence_recovery.py` | WAL crash recovery, monotonic replay, tamper detection | 3 | 3 | 0 | 0.28s |
| `test_ironclad_phase4_enforcement.py` | Physical execution boundary, capability tokens, fail-closed bypass | 6 | 6 | 0 | 0.15s |
| `test_human_verification_kit_adversarial.py` | Adversarial edge cases, malformed JSON, corrupted signatures | 9 | 9 | 0 | 0.22s |
| `test_release_gate_engine_adversarial.py` | Gate engine fail-closed logic, invariant enforcement, CLI exits | 11 | 11 | 0 | 0.49s |
| `verification/tests/` Directory Suite | Invariants, isolated cluster, socket transport, bypass models | 68 | 68 | 0 | 12.43s |
| Public Surface & Regression Suites | ClawX site routes, truth registry, commercial regression | 96 | 96 | 0 | 6.80s |
| **Total Automated Tests** | **Comprehensive Ironclad Verification Test Coverage** | **230** | **230** | **0** | **20.52s** |
