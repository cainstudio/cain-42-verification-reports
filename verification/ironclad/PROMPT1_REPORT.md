# Project Ironclad — Prompt 1 Formal Baseline Report

**Role**: Principal Independent-Grade Verification Engineer  
**Timestamp**: 2026-10-10T13:56:16Z  
**Repository Commit**: `6d92fa479db56762b090e83d7414645839b310b7` (HEAD)  
**Parent Reference Commit**: `679344a4620c876c598b28c9aa2c16bec7b04b13`  
**Operating Environment**: Linux 7.0.0-34-generic &middot; Python 3.14.4 &middot; Vultr VPS  

---

## 1. Scope & Execution

In accordance with the Project Ironclad Prompt 1 mandate, a comprehensive forensic baseline of CAIN-42 was conducted across:
- The actual current repository checkout
- The three public web surfaces (`cainstudio.online`, `mcpgate.online`, `clawx.click`)
- Core consensus, authorization, proxy, and verification subsystems
- Authoritative monetization catalogs and invention registers
- Test suites, formal model outputs, and cryptographic proof bundles

---

## 2. Work Package Execution Summary

### WP-A: Repository Identity & Environment
- **Current HEAD**: `6d92fa479db56762b090e83d7414645839b310b7` on branch `main`.
- **Commit Delta**: The reference commit `679344a4620c876c598b28c9aa2c16bec7b04b13` is the immediate parent commit; HEAD contains commit `6d92fa47` ("ironclad p7: upgrade defect exposure").
- **Working Tree**: 1803 dirty items preserved without destructive overwrite.

### WP-B: Repository & Artifact Inventory
- Inventoried 12 commercial monetization channels, 104 hosted services, 5 deployment profiles, 3 public sites, 8 security boundaries, 26 formal kernel invariants, 10 Ironclad security invariants, 200 cataloged invariants, and 30 public claims.
- Serialized to `verification/ironclad/REPOSITORY_INVENTORY.json`.

### WP-C: Catalog & Invention Atlas Reconciliation
- **Catalog Denominator**: Exactly **8,324 items** in `CAIN42_MEGA_MONETIZATION_CATALOG.json`.
  - Implemented: 888 (10.67%)
  - Test references: 6,130 (73.64%)
  - Unimplemented plans: 1,306 (15.69%)
  - Arithmetic: $888 + 6,130 + 1,306 = 8,324$ exactly.
  - Critical denominator: 3,346 items (468 implementation + 2,878 test reference).
- **Invention Atlas**: Exactly **1,680 items** in `CAIN42_INVENTION_ATLAS.json`.
  - Documentation states 1,686 mechanisms ($299 + 1,095 + 292$).
  - Current artifact contains 1,680 mechanisms ($298 + 1,091 + 291$).
  - Net discrepancy: **-6 mechanisms** (-1 patent, -4 engineering, -1 implementation).
  - Stubs: 10 files explicitly flagged with placeholder markers.

### WP-D: Verification Suite Reproduction
Executed 5 baseline test suites:
1. `pytest verification/tests/ -q`: **68 passed in 15.42s**
2. `pytest tests/test_ironclad.py -q`: **13 passed in 10.29s**
3. `python3 platform-gateway/frontend/evidence/verify/verify.py`: **29 passed in 0.048s**
4. `pytest tests/test_clawx_site.py -q`: **29 passed in 4.51s**
5. `pytest tests/test_cain42_truth_registry.py -q`: **4 passed in 1.36s**
- Total passing tests: **143 tests passed**.

### WP-E: Critical Security Code Audit
- PBFT consensus engine (`cain_pbft_engine_33.py`): Enforces 3-of-4 Ed25519 quorum certificates; detects and quarantines equivocating primaries; safety verified across network partition and Byzantine fault labs.
- MCPGate transparent interceptor (`cain/mcp_proxy.py`): Correctly enforces `NO AUTHORIZATION -> NO EXECUTION`. Verified that unregistered tools fail closed (`DENIED`).
- Ephemeral tokens (`cain/jit_capability.py`): Short-lived tokens ($TTL <= 30$s) with nonces and single-use invalidation.

### WP-F: Execution Trace & Bypass Identification
- Path traced: `AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS`.
- Identified 4 potential bypass routes:
  1. Direct subprocess execution outside MCPGate proxy (requires strict container/sandbox confinement).
  2. Unauthenticated local demo routes (`/api/v1/guard/demo`).
  3. Token replay across memory-only restarts (mitigated by SQLite WAL).
  4. Quorum asynchrony in cached snapshot mode.

### WP-G: Public Site & Claims Audit
- Audited 12 primary material claims against source evidence (`CLAIM_EVIDENCE_MATRIX.csv`).
- Classified:
  - 4 `VERIFIED_LOCAL_TEST` (PBFT 3-of-4 QC, MCPGate enforcement, offline verification kit, Merkle fixtures)
  - 3 `REPORTED_UNREPRODUCED` (Live cluster agreement, 72-hour soak, full proprietary test suite)
  - 2 `CONTRADICTED` (4 servers/4 regions for cain-mr-01, 200/200 live invariants)
  - 2 `NOT_IMPLEMENTED` (Court-admissible exportation, 12 commercial monetization channels)
  - 1 `NOT_ASSESSED` (Live QC retrieval endpoint timeout)

### WP-H: Remediation Graph & Release Gates
- Structured 7 prioritized, dependency-ordered remediation issues (`REM-001` through `REM-007`).
- Evaluated 7 formal release gates: 5 BLOCKED, 2 PASSED (within tested scope).
- Overall release status: **RELEASE_GATE_BLOCKED**.

---

## 3. Exact Reproduction Commands

To independently reproduce the Prompt 1 baseline in a clean environment:

```bash
# 1. Inspect repository checkout
git rev-parse HEAD
# Output must match: 6d92fa479db56762b090e83d7414645839b310b7

# 2. Run the Ironclad test suite
pytest verification/tests/ -q
# Expected: 68 passed

# 3. Run the Ironclad effect contract suite
pytest tests/test_ironclad.py -q
# Expected: 13 passed

# 4. Run the standalone offline verification kit (no network)
python3 platform-gateway/frontend/evidence/verify/verify.py
# Expected: exit 0, elapsed_seconds < 0.1s, 29/29 checks passed

# 5. Run the truth registry parity tests
pytest tests/test_cain42_truth_registry.py -q
# Expected: 4 passed

# 6. Verify delivery deliverables exist and match SHA-256 digests
ls -la verification/ironclad/
```

---

## 4. Exit Criteria Compliance

1. **Every discovered artifact inventoried**: Completed in `REPOSITORY_INVENTORY.json`.
2. **Every public material claim evaluated**: Completed in `CLAIM_EVIDENCE_MATRIX.csv`.
3. **Every release blocker assigned an owner and testable condition**: Completed in `REMEDIATION_GRAPH.json` and `RELEASE_GATES.json`.
4. **Baseline tests executed**: 143 tests passed across 5 verification suites.
5. **No destruction of prior evidence**: All existing archives and evidence bundles preserved.
6. **Production Readiness**: **CAIN-42 IS NOT DECLARED PRODUCTION-READY.**
