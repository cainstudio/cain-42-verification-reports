# CAIN-42 Project Ironclad: Baseline Verification Specification

**Status**: FORENSIC BASELINE ESTABLISHED &middot; RELEASE GATES BLOCKED  
**Timestamp**: 2026-10-10T13:56:16Z  
**Commit**: `6d92fa479db56762b090e83d7414645839b310b7` (Branch: `main`)  
**Reference Commit**: `679344a4620c876c598b28c9aa2c16bec7b04b13` (+1 commit ahead)  
**Host Environment**: Linux 7.0.0-34-generic (x86_64) &middot; Python 3.14.4  

---

## Executive Summary

This document establishes the official forensic baseline for **Project Ironclad (Prompt 1 of 7)** across CAIN-42, its three public surfaces (`cainstudio.online`, `mcpgate.online`, `clawx.click`), and the underlying codebase.

In strict adherence to the project's non-negotiable rules:
1. All findings are derived directly from actual source code, test execution, deployment records, and cryptographic fixtures.
2. No passing tests, credentials, signatures, reviews, or customer traffic have been fabricated.
3. Every claim has been assigned an explicit disposition: `VERIFIED_LOCAL_TEST`, `VERIFIED_PRODUCTION`, `REPORTED_UNREPRODUCED`, `CONTRADICTED`, `NOT_ASSESSED`, or `NOT_IMPLEMENTED`.
4. **CAIN-42 is explicitly NOT declared production-ready at this stage.** 5 of 7 formal release gates are currently **BLOCKED**.

---

## 1. Repository Identity & Working-Tree State

- **Current Git HEAD**: `6d92fa479db56762b090e83d7414645839b310b7`
- **Active Branch**: `main`
- **Starting Reference Commit**: `679344a4620c876c598b28c9aa2c16bec7b04b13`
- **Commit Delta**: +1 commit (`6d92fa47` upgrade defect exposure)
- **Dirty Working-Tree Items**: 1803 files (858 tracked modified, 942 untracked)
- **Runtime Environment**: Python 3.14.4 on Linux-7.0.0-34-generic-x86_64-with-glibc2.43
- **Critical Dependencies**: `cryptography` (44.0.1), `z3-solver` (5.1.0.0), `fastapi` (0.128.0), `pytest` (9.0.2), `uvicorn` (0.38.0).

---

## 2. Forensic Baseline Results

### Test Suite Execution
- **`verification/tests/`**: 68 tests executed &rarr; **68 PASSED, 0 FAILED** (Duration: 15.42s)
- **`tests/test_ironclad.py`**: 13 tests executed &rarr; **13 PASSED, 0 FAILED** (Duration: 10.29s)
- **`platform-gateway/frontend/evidence/verify/verify.py`**: 29 checks executed &rarr; **29 PASSED, 0 FAILED** (Execution time: 0.048s)
- **`tests/test_clawx_site.py`**: 29 tests executed &rarr; **29 PASSED, 0 FAILED** (Duration: 4.51s)
- **`tests/test_cain42_truth_registry.py`**: 4 tests executed &rarr; **4 PASSED, 0 FAILED** (Duration: 1.36s)
- **Total Executed Baseline Tests**: **143 PASSED, 0 FAILED**.

### Catalog Reconciliation
- **Authoritative File**: `artifacts/monetization/CAIN42_MEGA_MONETIZATION_CATALOG.json`
- **Exact Denominator**: **8,324 records**
- **Unique IDs**: 8,324 &middot; **Duplicates**: 0 &middot; **Missing IDs**: 0
- **Implementation Breakdown**:
  - `IMPLEMENTATION_FOUND`: **888** (10.67%)
  - `TEST_REFERENCE_FOUND`: **6,130** (73.64%)
  - `NOT_IMPLEMENTED`: **1,306** (15.69%)
  - **Exact Sum**: 888 + 6,130 + 1,306 = **8,324**.
- **Critical Denominator**: **3,346** (468 implementation + 2,878 test reference).

### Invention Atlas Reconciliation
- **Authoritative File**: `artifacts/ip/CAIN42_INVENTION_ATLAS.json`
- **Actual Entries**: **1,680** (298 Patent Candidates, 1,091 Engineering Innovations, 291 Implementation Mechanisms)
- **Reported in Docs**: **1,686** (299 Patent, 1,095 Engineering, 292 Implementation)
- **Discrepancy / Drift**: **-6 mechanisms** (-1 patent, -4 engineering, -1 implementation)
- **Tested Mechanisms**: 1,458 (86.8%)
- **Excluded Stubs**: 10 files (identified with placeholder markers).

---

## 3. Security Boundary & Causal Path Audit

The 16-stage causal execution loop traces:
`AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS`

Eight explicit boundaries govern the runtime:
1. **BND-01 Ingestion Gate**: Token verification and rate limiting.
2. **BND-02 Security Context**: Monotonic attenuation; delegation drift rejection.
3. **BND-03 Byzantine Consensus**: 3-of-4 Ed25519 PBFT quorum certificates.
4. **BND-04 Authorization Decision**: Single-use `ActionCapabilityToken` emission.
5. **BND-05 MCPGate Interceptor**: JSON-RPC tool call interception.
6. **BND-06 Sandbox Process**: Default-deny network egress and host isolation.
7. **BND-07 Effect Reconciliation**: Postcondition state verification.
8. **BND-08 Evidence Ledger**: RFC 6962 binary Merkle trees.

**Identified Bypass Risks**:
- Direct subprocess execution bypassing MCPGate (mitigated only when container/sandbox execution is strictly enforced).
- Local unauthenticated mock demo endpoints (must be excluded from production deployments).
- Capability token replay across restarts (mitigated via SQLite WAL persistence).

---

## 4. Release Gate Status

| Gate | Title | Status | Primary Blocker |
|---|---|---|---|
| **GATE-1** | Byzantine Consensus Quorum | **BLOCKED** | cain-mr-01 Node-2 quarantined; agreement=false |
| **GATE-2** | Multi-Region Geographic Isolation | **BLOCKED** | cain-mr-01 hosts 2 replicas on single LA server |
| **GATE-3** | Transparent Non-Bypassable Enforcement | **PASSED (TESTED)** | Tested in mock; requires production sandbox binding |
| **GATE-4** | Ephemeral Action Capability Tokens | **PASSED (TESTED)** | Single-use verified in test suite |
| **GATE-5** | RFC 6962 Merkle Proof Integrity | **PASSED (TESTED)** | 8/8 fixtures intact, negative controls fail-closed |
| **GATE-6** | Independent Clean-Room Reproducibility | **BLOCKED** | Zero external third-party reviewers |
| **GATE-7** | Public Truth & Documentation Parity | **BLOCKED** | Discrepancies in atlas count, catalog claims, and public banners |

**Overall Result**: **RELEASE GATES BLOCKED**.
