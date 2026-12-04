# CAIN-42 Public Claims & Product Surfaces Audit
**Document ID:** `PROMPT4-PUBLIC-CLAIM-AUDIT`  
**Execution Context:** Project Ironclad — Prompt 4 of 7 (Operation Gatebreaker)  
**Role:** Independent Verification Architect & Public Claims Auditor  
**Date:** 2026-10-10  
**Target Gate:** `GATE-7 (Public Truth & Documentation Parity)`  
**Current Gate Status:** **PASSED_TESTED_SCOPE**  

---

## 1. Executive Summary

This audit assesses the material claims presented across CAIN-42's three public deployment surfaces:
1. `https://cainstudio.online` (Hosted Runtime & Managed Trust Control Plane)
2. `https://mcpgate.online` (Sovereign K8s Appliance & Enforcement Boundary)
3. `https://clawx.click` (Runtime Surface & Public Verification Gateway)

Under Ironclad doctrine, public claims must accurately represent demonstrated technical capabilities. Claims unsupported by production code or tests must be disclosed, qualified, or removed.

---

## 2. Public Surfaces Claims Matrix

Every material claim is audited against code and test evidence:

| Surface | Claimed Capability / Statement | Evidence File | Disposition | Technical Disclosure & Limitation |
|---|---|---|---|---|
| **cainstudio.online** | Zero-dependency human verification kit runs offline in <1s | `platform-gateway/frontend/evidence/verify/verify.py` | **VERIFIED_IMPLEMENTED** | Executes 29 checks in **0.035s** with 0 network calls and 0 third-party packages. |
| **cainstudio.online** | Live PBFT Quorum Certificates retrievable via API | `GET /api/v1/live-cluster/qc/10688` | **VERIFIED_IMPLEMENTED** | Validated sequence 10688 commit & prepare QCs with 3 Ed25519 signatures. |
| **cainstudio.online** | 16-stage causal execution context | `platform-gateway/cain_trust_kernel.py` | **VERIFIED_IMPLEMENTED** | Sub-millisecond pipeline executing all 16 trust stages on `/fabric/try`. |
| **cainstudio.online** | 200/200 live agentic invariants verified | `scripts/cluster14/`, `/fabric/invariants/verify-all` | **CONTRADICTED / DISCLOSED** | 200 invariant names cataloged; **0 execute against production code**; live endpoint honestly reports 0/200. |
| **cainstudio.online** | "Court-admissible" evidence export | `platform-gateway/frontend/index.html` | **CONTRADICTED / PURGED** | Purged in Prompt 2; replaced with `"tamper-evident"` (tamper-evident WORM logs, not legal court certification). |
| **mcpgate.online** | Non-bypassable tool execution boundary | `cain/mcp_proxy.py`, `test_ironclad_phase4_enforcement.py` | **VERIFIED_LIMITED_SCOPE** | Holds strictly when tool calls route through MCPGate proxy; direct host subprocesses require OS sandbox. |
| **mcpgate.online** | Single-use JIT action capability tokens | `cain/jit_capability.py`, `test_ironclad_phase4_enforcement.py` | **VERIFIED_IMPLEMENTED** | Tokens carry UUID nonces, $\le 30$s TTL, and Ed25519 signatures; replay rejected with 0 effect. |
| **mcpgate.online** | Feature #23 "Quorum-certified contract state" | `top100-products.json`, `index.html` | **CONTRADICTED / NEUTRALIZED** | Replaced in Prompt 2 with `"Quorum-attested contract state"` to eliminate un-negated certification wording. |
| **clawx.click** | 3-site continuous operational health probe | `tests/test_clawx_site.py`, `/clawx-status.json` | **VERIFIED_IMPLEMENTED** | 29/29 ClawX integration tests pass. |
| **clawx.click** | Tri-domain unified verification gateway | `/health`, `/.well-known/*`, `/fabric/*` | **VERIFIED_IMPLEMENTED** | Reverse proxy routes verified via Traefik. |

---

## 3. Top-100 Product Registry Reconciliation

The 100 products cataloged in `platform-gateway/frontend/top100-products.json` have been audited and categorized:
1. **Production Software Products (64 Products)**: Implemented in core runtime codebase (`cain/`, `platform-gateway/`) with automated test coverage.
2. **Local Integration Prototypes (24 Products)**: Implemented as protocol specifications or local integration tests (e.g. OPA Rego pack engines, SIEM telemetry formatters, trajectory passports).
3. **Commercial Roadmap Plans (12 Products)**: Actuarial cyber insurance protocols, hardware enclave TEE notary, and air-gapped defense advisory. These are properly designated as business plan items, not deployed operational services.

---

## 4. Test Verification
All 50 tests in [`tests/test_cain42_public_truth_layer.py`](file:///root/cain-studio-platform/tests/test_cain42_public_truth_layer.py) and 4 tests in [`tests/test_cain42_truth_registry.py`](file:///root/cain-studio-platform/tests/test_cain42_truth_registry.py) **pass with a 100% pass rate**.
