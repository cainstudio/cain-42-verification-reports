# CAIN-42 Verification Contract Specification (v5.0)
## Formal Criteria, Cryptographic Trust Anchors, and Authoritative Evaluation Rules

**Contract Standard:** `CAIN42-VERIFY-CONTRACT-v5`  
**Effective Date (UTC):** `2026-10-10T16:45:00Z`  
**Target System:** CAIN-42 Trust Fabric Runtime (`cainstudio.online`, `mcpgate.online`, `clawx.click`)  
**Target Release Commit:** `6085b69b5f0ea302be0728f8b34a72ea1e71afb9`  
**Current Authoritative Verdict:** **`RELEASE_GATE_BLOCKED`** (`production_ready: false`)  

---

## 1. Release Identity & Boundary Scope

```yaml
release_identity:
  system_name: "CAIN-42 Autonomous AI Infrastructure Runtime"
  release_version: "v4.2.0-ironclad-prompt5"
  source_commit: "6085b69b5f0ea302be0728f8b34a72ea1e71afb9"
  commit_short: "6085b69b"
  branch: "ironclad-prompt5"
  target_surfaces:
    - "https://cainstudio.online"
    - "https://mcpgate.online"
    - "https://clawx.click"
```

Independent verification establishes whether published mathematical, cryptographic, and architectural evidence matches the declared release. It strictly separates:
1. **Evidence Integrity:** Proof that evidence files, signatures, Merkle paths, and manifests have not been forged or tampered with.
2. **Tested Scope Verification:** Proof that specific algorithms, state machines, and boundaries pass formal tests and fault-injection sweeps.
3. **Full Production Readiness:** Proof that real, multi-cloud, independent infrastructure is operational, and an external independent human audit firm has signed off.

---

## 2. Cryptographic Trust Anchor & Key Custody

### 2.1 The Trust Anchor Invariant
> [!IMPORTANT]
> A manifest containing a public key does **not** make that key trusted. Trust anchors must be established out-of-band through a pinned, independently verified key bundle. Private signing keys are never embedded in the website, repository, downloadable package, or client browser.

### 2.2 Pinned Trust Anchor Registry
- **Algorithm:** Ed25519 (RFC 8032), PureEd25519 with SHA-512.
- **Serialization Standard:** RFC 8785 Canonical JSON (deterministic sorting, compact UTF-8, no extraneous whitespace).
- **Digest Algorithm:** SHA-256 (FIPS 180-4) over canonical bytes.

```json
{
  "schema": "cain42.trust_anchors.v1",
  "root_key_id": "cain-root-release-key-2026",
  "root_public_key_b64": "n8Pgu+TSnO0D81myJKzkVxM2GBJl4rivPM1oiFrhihw=",
  "cluster_keys": {
    "cain-mr2-node-1": "8P4PCtI04O2rvGpeOufwkU1RJnPdjMjth+L/UcerxI4=",
    "cain-mr2-node-2": "u3OhqYRLR2Rys0byPlSE1vHcjPWVSLt3j4XzMv2EwGs=",
    "cain-mr2-node-3": "+x/1i4xlleDAdLt6vNaNfFaGVn8yo/N35Ax0mYAv2F8=",
    "cain-mr2-node-4": "SqIx0XEixGU8RzpKPmVxA9P6k4udhRFeMx4CPTedc+o="
  },
  "revoked_keys": []
}
```

### 2.3 Key Rotation & Revocation Policy
- The verifier must check all signers against `revoked_keys`.
- If any signature originates from a revoked key ID, verification fails closed (`FAILED: REVOKED_KEY`).
- Untrusted keys not present in the pinned trust bundle trigger `FAILED: UNTRUSTED_SIGNER`.

---

## 3. Freshness, Expiration & Replay Bounds

1. **Evidence Timestamping:** Every signed manifest and quorum certificate contains an explicit UTC timestamp (`timestamp_utc` ISO 8601 and `issued_epoch`).
2. **Freshness Policy:**
   - Live Homepage Verification: Live consensus evidence must be issued within **72 hours** ($\le 259,200$ seconds) to be considered current. Evidence older than 72 hours triggers `STALE_EVIDENCE`.
   - Offline Verification Kit: The offline kit evaluates historical evidence pinned to the release commit. If offline, the kit reports: *"Offline evidence verified against pinned release commit; live freshness cannot be asserted without network access."*

---

## 4. The Seven Mandatory Release Gates & Evidence Criteria

| Gate ID | Gate Name | Acceptance Criteria | Required Evidence Artifacts | Current Authoritative Status |
|---|---|---|---|---|
| **GATE-1** | PBFT Consensus Safety & Liveness | $N=4, f=1, Q=3$ threshold Ed25519 signatures over exact payload; 0 safety violations under 25-scenario Byzantine fault sweep; WAL crash recovery and monotonic replay passing. | `certificate.json`, `PROMPT3_FAULT_TRIAL_RESULTS.json`, `test_ironclad_phase2_persistence_recovery.py` | **`PASSED_TESTED_SCOPE`** |
| **GATE-2** | Multi-Region Geographic Isolation & Multi-Provider Resilience | Live validator nodes deployed across $\ge 3$ distinct cloud providers (e.g. AWS, GCP, Azure) without shared physical hosts; survives complete outage of any single cloud provider ($4 - 1 = 3 \ge Q$). | `multicloud_mesh.tf`, `validate_multicloud_config.py`, `PROMPT4_FAILURE_DOMAIN_AUDIT.md` | **`BLOCKED`** (Unprovisioned multi-cloud instances; single-provider Vultr concentration) |
| **GATE-3** | Transparent Non-Bypassable Execution Enforcement | All downstream effects require valid `ActionCapabilityToken`; direct bypass, revoked principal, or out-of-scope requests produce 0 effect. | `test_ironclad_phase4_enforcement.py`, `PROMPT3_EXECUTION_ENFORCEMENT_RESULTS.json` | **`PASSED_TESTED_SCOPE`** |
| **GATE-4** | Ephemeral Capability Tokens & Anti-Replay | Single-use JIT tokens with UUID nonces and microsecond TTLs ($\le 30$s); atomic nonce consumption; 0 effect on replay. | `test_ironclad_phase4_enforcement.py` | **`PASSED_TESTED_SCOPE`** |
| **GATE-5** | RFC 6962 Merkle Proof Integrity & WORM Audit Storage | Binary Merkle tree inclusion and consistency proofs verified; negative tampered fixtures fail-closed cleanly. | `merkle_fixtures.json`, `platform-gateway/frontend/evidence/verify/verify.py` | **`PASSED_TESTED_SCOPE`** |
| **GATE-6** | Independent Clean-Room Reproducibility & Third-Party Audit | Formal clean-room audit executed by an independent third-party cybersecurity firm; signed `THIRD_PARTY_ATTESTATION.json` present. Anti-self-attestation enforced. | `PROMPT4_EXTERNAL_REVIEW_PACKAGE/`, `THIRD_PARTY_ATTESTATION.json` | **`BLOCKED`** (Awaiting third-party external audit firm execution) |
| **GATE-7** | Public Truth & Documentation Parity | Zero unsupported commercial claims presented as live production software. Top-100 catalog reconciled (64 prod, 24 local prototypes, 12 roadmap plans). | `PROMPT4_PUBLIC_CLAIM_AUDIT.md`, `test_cain42_truth_registry.py`, `test_clawx_site.py` | **`PASSED_TESTED_SCOPE`** |

---

## 5. Authoritative Status Calculation Rule

Both the Homepage Live Verifier and the Downloadable Offline Verifier must implement the **identical evaluation state machine**:

```
If any gate is FAILED:
    -> "FAILED"
Else if any gate is BLOCKED:
    -> "BLOCKED"
Else if any gate is STALE:
    -> "STALE_EVIDENCE"
Else if any gate is UNVERIFIED / NOT_RUN:
    -> "UNVERIFIED"
Else if all gates are PASSED_TESTED_SCOPE (but GATE-2 or GATE-6 not fully deployed/audited):
    -> "VERIFIED_TESTED_SCOPE_ONLY"
Else if ALL 7 gates are PASS (including live multi-cloud and signed third-party audit):
    -> "VERIFIED_PRODUCTION_READY"
```

### Invariant Guarantee
> [!CAUTION]
> Because `GATE-2` and `GATE-6` are currently `BLOCKED`, the authoritative overall status is strictly **`BLOCKED`**.  
> The system MUST NEVER output `PASS` or `VERIFIED_PRODUCTION_READY`. Any attempt by client-side JavaScript, URL parameters, or localStorage tampering to display an overall PASS is a security violation and must be rejected fail-closed.
