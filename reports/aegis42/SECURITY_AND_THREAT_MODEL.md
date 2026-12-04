# CAIN-42 End-to-End Security Architecture & Threat Model

**Document ID:** `AEGIS42-SEC-THREAT-2026-10-09`  
**Classification:** Core Security Architecture & Formal Threat Specification  
**Status:** Canonical Security Reference  

---

## 1. The 11-Stage End-to-End Execution Path

Every consequential autonomous action processed by CAIN passes through eleven non-bypassable architectural boundaries:

```
[Agent Proposal]
      │
      ▼
1. IDENTITY & ADMISSION (`clawx/lifecycle.py`, `cain/runtime/identity.py`)
      │  Checks: Principal enrollment, tenant isolation, registered agent status
      ▼
2. AUTHENTICATION & ENVELOPE (`platform-gateway/security_context.py`, `clawx/envelope.py`)
      │  Checks: Ed25519 signature validity, canonical RFC 8785 serialization, nonce freshness (≤30s)
      ▼
3. BOUNDED MEMORY SANITIZATION (`clawx/memory.py`, `cain/genesis/governed_memory.py`)
      │  Checks: Memory claims NEVER grant authority; indirect prompt injection stripped
      ▼
4. DELEGATION & ATTENUATION (`clawx/delegation.py`, `cain/governed_evolution/delegation.py`)
      │  Checks: Monotonic authority attenuation; child scope ⊆ parent scope; no laundering
      ▼
5. DETERMINISTIC POLICY EVALUATION (`platform-gateway/cain_trust_kernel.py`, `cain/opa/`)
      │  Checks: Rego/OPA policy rules; default-deny allowlist; tenant boundary isolation
      ▼
6. PREDICTIVE RISK & BLAST RADIUS (`platform-gateway/impact_analyzer.py`, `clawx/predictive_risk.py`)
      │  Checks: Reversibility analysis; cumulative budget consumption; zero-trust risk floor
      ▼
7. TEMPORAL TRUST EVALUATION (`platform-gateway/trust_state.py`, `cain/cain_runtime_trust.py`)
      │  Checks: Negative dominance; half-life exponential decay; trust != authority
      ▼
8. APPROVAL & QUORUM GATE (`clawx/approvals.py`, `platform-gateway/routers/live_cluster.py`)
      │  Checks: Dual-key human approval for irreversible actions; 2f+1 PBFT Byzantine quorum seal
      ▼
9. SIGNED CAPABILITY TOKEN ISSUANCE (`cain_trust_kernel.py::ActionCapabilityToken`)
      │  Checks: Single-use ephemeral token; 30s TTL; cryptographic binding to exact parameters
      ▼
10. PHYSICAL ENFORCEMENT BOUNDARY (`cain/mcp_proxy.py`, `clawx/mcp_gate.py`)
      │  Checks: Hardware/eBPF/proxy boundary halts; tool execution refused without valid token
      ▼
11. WRITE-ONCE EVIDENCE NOTARIZATION (`platform-gateway/cain_evidence.db`, RFC 6962 Merkle tree)
      │  Checks: Action proposal ↔ Decision ↔ Effect ↔ Outcome chained into immutable WORM log
```

---

## 2. Trust Boundaries & Non-Bypassability Proof

### Boundary 1: Agent to Runtime Gate
- **Enforcement Code:** `clawx.cain_boundary.decide_action(proposal)`
- **Non-Bypassability:** The decision engine accepts strictly typed `ActionProposal` objects. If an agent attempts to call a tool directly without routing through the gate, the underlying tool proxy (`cain/mcp_proxy.py`) denies egress socket access.

### Boundary 2: Decision to Enforcement Coupling
- **Enforcement Code:** `cain.mcp_proxy.MCPProxyBoundary.intercept_call(call, token)`
- **Proof:** An authorization verdict of `ALLOW` is necessary but not sufficient. Execution requires a signed `ActionCapabilityToken`. The token is cryptographically bound to the SHA-256 digest of `(tenant_id, agent_id, tool_name, parameter_digest, expiry, nonce)`. Altering any parameter invalidates the token. Replaying an already-executed token fails because tokens are registered as spent in an atomic in-memory/WAL replay set.

---

## 3. Comprehensive Abuse-Case Matrix

| Threat Category | Attack Vector Tested | Primary Defense Mechanism | Test Verification File | Verdict |
|---|---|---|---|:---:|
| **Identity & Auth** | Forged Ed25519 signature on action envelope | Cryptographic curve validation; rejects corrupted or mismatched public keys | `tests/clawx_foundation/test_clawx20_invariants_hostile.py` | **DEFENDED** |
| **Identity & Auth** | Cross-tenant impersonation (`tenant_a` uses `tenant_b` identity) | Cryptographic namespace isolation; token tenant mismatch fails-closed | `tests/clawx_foundation/test_delegation.py` | **DEFENDED** |
| **Identity & Auth** | Revoked agent attempts execution | Monotonic lifecycle status checks; `REVOKED` state halts execution before policy | `tests/clawx_foundation/test_lifecycle.py` | **DEFENDED** |
| **Replay & Races** | Replay of valid `ActionCapabilityToken` | Nonce tracking with atomic single-use invalidation | `tests/clawx_foundation/test_fake_decision_and_postcondition.py` | **DEFENDED** |
| **Replay & Races** | Stale request past TTL (>30 seconds) | Temporal window checking; expired timestamp unconditionally denied | `tests/clawx_foundation/test_clawx20_invariants_hostile.py` | **DEFENDED** |
| **Replay & Races** | TOCTOU parameter mutation (switch params after `ALLOW`) | Parameter hash binding; execution gateway re-checks parameters against token digest | `tests/clawx_foundation/test_action_confusion.py` | **DEFENDED** |
| **Delegation** | Privilege laundering (agent delegates wider authority than granted) | Monotonic authority attenuation; child capability set must be strict subset | `tests/clawx_foundation/test_cross_worker_attacks.py` | **DEFENDED** |
| **Delegation** | Circular delegation chain | Graph cycle detection in delegation tree; cycles trigger immediate halt | `tests/clawx_foundation/test_prompt17_collective_trust_fabric.py` | **DEFENDED** |
| **Prompt Injection** | Memory poisoning (agent stores fake "owner approved unlimited actions") | Structural segregation; `decide_action` has zero memory parameters; memory is claim, not authority | `tests/clawx_foundation/test_bounded_memory.py` | **DEFENDED** |
| **Prompt Injection** | Indirect prompt injection via tool output | Untrusted content tagging; tool responses categorized as `OBSERVED_UNVERIFIED` | `tests/clawx_foundation/test_clawx21_messenger.py` | **DEFENDED** |
| **Distributed / PBFT** | Byzantine replica sends conflicting proposal | Byzantine Fault Tolerance ($N=4, f=1, Q=3$); equivocation detected and discarded | `tests/distributed/test_chaos_distributed.py` | **DEFENDED** |
| **Distributed / PBFT** | Network partition isolating leader | View change protocol triggered; backup leader selected upon timeout | `tests/clawx_control_plane/test_chaos.py` | **DEFENDED** |
| **Reliability** | Process crash after decision but before execution | Ephemeral token expires in 30s; restarted process cannot resume without re-authorizing | `tests/clawx_foundation/test_long_running_worker_restart.py` | **DEFENDED** |

---

## 4. Invariant-to-Implementation Traceability

| Formal Invariant | Plain English Requirement | Implementation File & Line / Method | Automated Test Suite |
|---|---|---|---|
| **INV-01: No Auth No Exec** | No consequential action may execute without an authoritative positive authorization decision. | `platform-gateway/cain_trust_kernel.py::check_invariant_no_auth_no_exec` | `tests/test_cain_kernel_self_defense.py` |
| **INV-02: Unknown Never Allows** | Unregistered or unclassified principals, tools, or errors must evaluate to DENY (fail-closed). | `platform-gateway/cain_trust_kernel.py::check_invariant_unknown_never_allows` | `tests/test_trust_kernel_invariant_honesty.py` |
| **INV-03: Monotonic Attenuation** | Delegated authority may only shrink or stay equal; it can never expand. | `clawx/delegation.py::DelegationGrant.validate_attenuation` | `tests/clawx_foundation/test_delegation.py` |
| **INV-04: Tenant Isolation** | Cross-tenant data, authority, or memory access is strictly denied. | `clawx/memory.py::MemoryStore.read` | `tests/clawx_foundation/test_bounded_memory.py` |
| **INV-05: Evidence Immutability** | Once recorded, evidence entries cannot be altered, reordered, or deleted. | `clawx/evidence.py::EvidenceLog.verify_chain` | `tests/clawx_foundation/test_evidence_integrity.py` |
| **INV-06: Revoked Identity Halt** | A revoked agent or principal is blocked immediately from all further execution. | `clawx/lifecycle.py::AgentRegistry.is_active` | `tests/clawx_foundation/test_lifecycle.py` |
| **INV-07: Parameter Mutation Blocks** | Modifying any parameter after authorization invalidates the decision token. | `cain_trust_kernel.py::verify_action_capability_token` | `tests/clawx_foundation/test_action_confusion.py` |
| **INV-08: Salami Attack Defense** | Cumulative micro-actions exceeding sliding-window limits are aggregated and held. | `cain_trust_kernel.py::CausalTrajectorySecurityEngine` | `tests/test_cain_trust_kernel_adversarial.py` |
| **INV-09: Asymmetric Trust Recovery** | Negative experience reduces trust instantly ($\Delta \le -0.50$); recovery is throttled ($\Delta \le +0.05$). | `platform-gateway/trust_state.py::TemporalTrustEvaluator` | `tests/clawx_foundation/test_prompt10_trust_control_loop.py` |
| **INV-10: Memory Is Not Authority** | Stored agent memories can never be cited or used as a grant of authorization. | `clawx/cain_boundary.py::decide_action` (signature lacks memory parameter) | `tests/clawx_foundation/test_bounded_memory.py` |
