# PROJECT IRONCLAD — PROMPT 6: BASELINE VERIFICATION AUDIT
## Establishing True Starting State, Git Lineage, and Release Candidate Identity

**Audit Date:** October 10, 2026  
**Auditor:** Principal Verification & Release-Gate Engineer  
**Working Branch:** `ironclad-prompt6` (branched directly off `ironclad-prompt5`)  
**Parent Lineage:**  
- Prompt 5 Candidate: `6ffbe2e06c1fed431832267c8b58e8f12665797d`
- Prompt 4 Candidate: `6085b69b5f0ea302be0728f8b34a72ea1e71afb9`
- Prompt 3 Candidate: `a0b9bc53e5e40e2e9c1c4fdf43fcf31ef78fef85`
- Prompt 2 Candidate: `dd8d92b3efbe834ef19a86a603ecaa0cb59f7df8`
- Prompt 1 Baseline: `db444fc7647496d2cf13190ef350e3540123ac85` / `6d92fa479db56762b090e83d7414645839b310b7`

---

## 1. Repository Inventory & Worktree Hygiene

- **Repository Root:** `/root/cain-studio-platform`
- **Current HEAD Hash:** `6ffbe2e06c1fed431832267c8b58e8f12665797d`
- **Tracked Modifications:** `0` (clean tracked tree on branch initialization)
- **Untracked / Dirty Files:** Exactly preserved without deletion or disruption.
- **Git Remotes:** No remote configured (local authoritative repository checkout).
- **Submodules:** None active.

---

## 2. Verification Package Integrity Recalculation

The Prompt 5 release archive `platform-gateway/frontend/evidence/verify/cain42-verify.zip` was subjected to independent cryptographic recalculation:

| Field | Value |
|:---|:---|
| **File Path** | `platform-gateway/frontend/evidence/verify/cain42-verify.zip` |
| **Actual SHA-256 Digest** | `521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae` |
| **Claimed Digest in Report** | `521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae` |
| **Verification Match** | **100% MATCH (BITWISE IDENTICAL)** |
| **Package File Size** | 21,717 bytes (21.2 KB) |
| **Published Checksum File** | `cain42-verify.zip.sha256` matching |

---

## 3. Offline Verifier Inspection (48 Discrete Checks)

The standalone offline verifier (`cain42-human-verification-kit/verify.py`) was executed in full offline mode:
- **Command:** `python3 cain42-human-verification-kit/verify.py`
- **Exit Code:** `0` (Clean execution)
- **Reported Status:** `BLOCKED` (Production Ready: `false`)
- **Execution Time:** `0.0466s` (Target: `< 42.0s`)

### Breakdown of Category Verifications & Trust Anchors:
1. **`TRUST_ANCHORS` (2 checks):**
   - Anchor: Root release public key `cain-root-release-key-2026` (`n8Pgu+TSnO0D81myJKzkVxM2GBJl4rivPM1oiFrhihw=`).
   - Confirms key is present in `trust_anchors.json` and not listed in revocation list.
2. **`MANIFEST_SIGNATURE` (1 check):**
   - Verifies Ed25519 signature over canonical RFC 8785 JSON representation of `manifest.json`.
3. **`ARTIFACT_INTEGRITY` (18 checks):**
   - Recalculates SHA-256 digests of all 18 packaged files against `manifest.json`.
4. **`CERTIFICATE` (9 checks):**
   - Validates PBFT 3-of-4 quorum certificate against pinned replica public keys (`public_keys.json`).
   - Validates 6 negative attack vectors (`changed_payload`, `changed_signature`, `duplicate_signer`, `two_of_four`, `unauthorized_signer`, `wrong_cluster`).
5. **`MERKLE` (8 checks):**
   - RFC 6962 binary Merkle tree inclusion proofs and consistency proofs.
6. **`RELEASE_GATES` (9 checks):**
   - Validates existence and structure of all 7 release gates in `release_gate_policy.json`.
   - Specifically enforces that GATE-2 and GATE-6 are marked `BLOCKED`.
7. **`TEST_COUNT` (1 check):**
   - Validates arithmetic self-consistency of test report numbers (`passed + failed + skipped + xfailed == tests`).

### Assessment of Fixture Dependencies vs. Live Properties:
> [!IMPORTANT]
> The offline verifier proves that the **packaged evidence fixtures are authentic, untampered, and correctly signed**. However, the offline verifier **cannot observe live remote infrastructure**. Its outputs reflect the state of the release candidate at build time and do not prove that multi-cloud instances are currently running across AWS/GCP/Azure.

---

## 4. Live Public Deployment Baseline

The three target public surfaces were retrieved and audited via live HTTPS requests:

| Target Surface | HTTP Status | Server Header | TLS Issuer | Valid Until | HSTS | CSP |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| `https://cainstudio.online` | 200 | Traefik | Let's Encrypt | Dec 19, 2026 | `max-age=31536000` | Strict |
| `https://mcpgate.online` | 200 | Traefik | Let's Encrypt | Dec 27, 2026 | `max-age=31536000` | Strict |
| `https://clawx.click` | 200 | clawx | Let's Encrypt | Dec 19, 2026 | `max-age=31536000` | Strict |

- **Live Evidence Endpoint:** `https://cainstudio.online/evidence/verify/manifest.json` serves the exact manifest.
- **Live Verifier in Browser:** `https://cainstudio.online/index.html` loads the client-side WebCrypto engine. It dynamically downloads `release_gate_policy.json` and renders `RELEASE_GATE_BLOCKED` due to GATE-2 and GATE-6.

---

## 5. Comprehensive Test Count Reconciliation

To prevent artificial inflation or conflation of distinct test metrics, the test numbers from prior prompts are formally reconciled below:

| Suite / Evaluation Scope | Unit of Measure | Count | Overlap / Disclosure Notes |
|:---|:---|:---:|:---|
| **Prompt 5 Adversarial Pytest Suite** (`test_human_verification_kit_prompt5_adversarial.py`) | Pytest test cases | **25** | Distinct negative security and adversarial test cases |
| **Prompt 4 Adversarial Pytest Suite** (`test_human_verification_kit_adversarial.py`) | Pytest test cases | **9** | Distinct baseline adversarial tests |
| **ClawX Surface Pytest Suite** (`test_clawx_site.py`) | Pytest test cases | **29** | Distinct HTTP routing and security header tests |
| **16-Stage Pipeline Test** (`test_canonical_16_stage_pipeline.py`) | Pytest test cases | **9** | Distinct core invariant execution pipeline tests |
| **Enterprise Wedge Test** (`test_phase3_enterprise_wedge.py`) | Pytest test cases | **5** | Distinct enterprise wedge boundary tests |
| **Multi-Region PBFT Manifest Test** (`test_multi_region_pbft.py`) | Pytest test cases | **5** | Manifest and config structure tests |
| **Ironclad Verification Tests** (`verification/tests/`) | Pytest test cases | **68** | Internal invariant, socket transport, bypass models |
| **Public Surface & Regression Tests** | Pytest test cases | **96** | Historical surface and regression suites |
| **Prompt 5 Offline Kit In-Process Checks** (`verify.py`) | Internal Assertions | **48** | In-process programmatic checks evaluated during single `verify.py` run |
| **Historical Manifest Count** (`test_counts.json`) | Static manifest claim | **1,978** | Arithmetic count from earlier commit `068b7983`; NOT executed on this host |

**Reconciliation Rule:**  
The reported 230 checks in Prompt 4 were a sum of 29 in-process checks, 8 reproduce checks, 9 adversarial tests, 11 gate tests, 68 verification tests, and 96 regression tests.
In Prompt 5, the in-process verifier expanded to 48 discrete checks, and 25 new adversarial pytest cases were added. These are distinct measurement surfaces and must not be blindly summed together into an ungrounded total.

---

## 6. Release Candidate Identity

- **Release Candidate Commit:** `6ffbe2e06c1fed431832267c8b58e8f12665797d`
- **Release Version:** `v5.0.0-ironclad`
- **Target Branch:** `ironclad-prompt6`
- **Build Timestamp:** 2026-10-10T17:03:29Z
- **Authoritative Gate Verdict:** **`RELEASE_GATE_BLOCKED`** (`production_ready: false`)
- **Blockers:** GATE-2 (Physical Multi-Cloud Topology Unprovisioned) & GATE-6 (Independent External Audit Attestation Pending)
