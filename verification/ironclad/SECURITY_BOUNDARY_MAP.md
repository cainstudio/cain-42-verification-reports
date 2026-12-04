# CAIN-42 Security Boundary & Causal Execution Path Map

## 1. Causal Execution Trace

```
[AGENT PROPOSES]
       │
       ▼
 ┌─────────────┐
 │ Boundary 1  │ Ingestion & Context Continuity: Validates caller Identity & Token
 └──────┬──────┘
        ▼
 ┌─────────────┐
 │ Boundary 2  │ Trust & Context Computation: Evaluates Intent, Risk & Monotonic Leases
 └──────┬──────┘
        ▼
[CAIN DECIDES]
        │
        ▼
 ┌─────────────┐
 │ Boundary 3  │ Consensus Ordering: Live 4-node Byzantine (PBFT) Quorum Formation
 └──────┬──────┘
        ▼
 ┌─────────────┐
 │ Boundary 4  │ Authorization Decision: E8 Commit Boundary & ActionCapabilityToken Minting
 └──────┬──────┘
        ▼
[MCPGATE ENFORCES]
        │
        ▼
 ┌─────────────┐
 │ Boundary 5  │ Transparent Interceptor: Verifies Single-Use Token, Nonce & Digest
 └──────┬──────┘
        ▼
 ┌─────────────┐
 │ Boundary 6  │ Sandbox Isolation: Default-Deny Egress, Ephemeral Execution Environment
 └──────┬──────┘
        ▼
[SYSTEM EXECUTES]
        │
        ▼
 ┌─────────────┐
 │ Boundary 7  │ Effect Reconciliation: Compares Expected vs Observed Post-State
 └──────┬──────┘
        ▼
[EVIDENCE REMEMBERS]
        │
        ▼
 ┌─────────────┐
 │ Boundary 8  │ Causal Ledger: RFC 6962 Binary Merkle Trees & SHA-256 Hash Chaining
 └─────────────┘
```

## 2. Formal Security Boundary Specifications

| Boundary ID | Name | Substrate | Primary Security Function | Fail-Closed Rule |
|---|---|---|---|---|
| **BND-01** | Ingestion & Token Gate | `platform-gateway/main.py` | API Authentication & Rate Limiting | Refuses unauthenticated requests with HTTP 401/403. |
| **BND-02** | Security Context Continuity | `security_context.py` | Monotonic authority attenuation across delegation boundaries | Any delegation broadening halts with `DELEGATION_DRIFT_REFUSED`. |
| **BND-03** | Byzantine Consensus Ordering | `cain_pbft_engine_33.py` | Total ordering of state transitions via 3-of-4 Ed25519 PBFT QCs | Without quorum ($2f+1$), system refuses to commit (`LIVENESS_HALT`). |
| **BND-04** | E8 Commit Boundary | `cain_trust_kernel.py` | Mints single-use `ActionCapabilityToken` bound to action digest | Decision $≠$ ALLOW returns immediate denial receipt. |
| **BND-05** | MCPGate Proxy Boundary | `cain/mcp_proxy.py` | Intercepts JSON-RPC tool calls before execution | Missing or expired token drops call with JSON-RPC error -32000. |
| **BND-06** | Sandbox Process Boundary | `cain/isolation/sandbox.py` | Provider-neutral container/process sandbox with zero secret inheritance | Egress attempts without policy authorization are dropped. |
| **BND-07** | Effect Reconciliation | Moat 4 (`ProofCenter`) | Reconciles intent against physical/database outcome | Discrepancy marks trajectory `UNVERIFIED_EFFECT`. |
| **BND-08** | Evidence & Ledger Barrier | `cain/substrate/` | RFC 6962 Merkle tree insertion & Ed25519 node signing | Mutated records invalidate tree root check. |

## 3. Forensic Analysis of Potential Bypass Routes

### Bypass Vector 1: Direct OS / Subprocess Execution (Out-of-Band Tool Invocation)
- **Mechanism**: If an autonomous agent runtime (e.g. LangChain, CrewAI, AutoGen) is configured to invoke shell commands directly via `os.system` or `subprocess.Popen` rather than configuring MCPGate as its stdio/HTTP proxy, MCPGate is completely bypassed.
- **Current Mitigation**: MCPGate enforces strictly at the proxy boundary (`cain.mcp_proxy`). The system must enforce that agents execute inside an isolated sandbox (`cain/isolation/sandbox.py`) where direct shell access is disabled via seccomp/eBPF.
- **Disposition**: `HIGH_RISK_BYPASS_IF_UNCONFIGURED`.

### Bypass Vector 2: Unauthenticated Local Demo & Mock Endpoints
- **Mechanism**: Endpoints such as `/api/v1/guard/demo` execute in-process evaluation with hardcoded mock inputs and return synthetic decisions without consulting PBFT consensus or checking caller JWTs.
- **Current Mitigation**: Demo endpoints are separated from `/fabric/try` and `/fabric/contracts/*`.
- **Disposition**: `DIAGNOSTIC_ONLY_MUST_NOT_BE_MOUNTED_IN_PRODUCTION`.

### Bypass Vector 3: Action Capability Token Replay Across Process Restarts
- **Mechanism**: `ActionCapabilityToken` records nonces in memory. If an MCPGate instance restarts without SQLite WAL persistence enabled (`CAIN_TOKEN_PERSISTENCE=1`), an unexpired token (TTL <= 30s) could theoretically be presented again.
- **Current Mitigation**: Single-use tokens now have single-use consumption flags and replay caches backed by SQLite WAL sync.
- **Disposition**: `MITIGATED_VIA_WAL_PERSISTENCE`.

### Bypass Vector 4: Quorum Asynchrony in Cached Snapshot Mode
- **Mechanism**: When `CAIN_AUTH_SNAPSHOT=1` is active, sub-millisecond decisions use a local quorum-committed authorization snapshot. If a tenant revokes an agent's authority while an action is in flight, a sub-second race condition exists before the revocation gossip arrives.
- **Current Mitigation**: SQLite WAL instant-revocation channel triggers synchronous invalidation interrupt.
- **Disposition**: `ACCEPTABLE_WITH_WAL_SYNC`.
