# CAIN-42 Threat Model and Security Boundaries

**Document Version:** `4.2-ironclad-prompt4`  
**Security Classification:** Public Verification Specification  

---

## 1. System Overview & The Dual-Channel Monopoly

Autonomous AI systems operate across two distinct channels:
1. **Conversational Channel:** Natural language prompts and responses exchanged between humans and LLMs.
2. **Execution Channel:** Machine-level consequential actions executed by agents via tools, APIs, shell environments, databases, and network sockets (Model Context Protocol / MCP, shell tools, cloud APIs, database mutations, financial transfers).

**Threat Premise:** Prompt firewalls, LLM guardrails, and conversational filters inspect only the conversational channel. They fail to protect the execution channel because an agent can be manipulated via indirect prompt injection, multi-step goal drift, memory tampering, or tool hijacking to execute catastrophic real-world operations.

**CAIN's Role:** CAIN operates as the runtime trust and control infrastructure sitting directly at the execution boundary between the autonomous AI agent and the consequential real-world action.

```
Agent Proposes Action
         │
         ▼
[ CAIN Trust Control Plane ] (Moats 1-7)
  ├── 1. Trust State Engine (Evidence-derived trust score)
  ├── 2. Security Context Continuity (Authority tracking across hops)
  ├── 3. Trust Graph (Multi-tenant relationship & reachability)
  ├── 4. Provenance & Attestation (Ed25519 node signatures, Merkle chains)
  ├── 5. Predictive Trust & Blast Radius (Pre-execution impact simulation)
  ├── 6. Adversarial Engine (Continuous attack injection)
  └── 7. Autonomous Trust Control Loop (Quarantine & adaptive policy)
         │
         ▼
[ BFT Consensus Quorum Notary ] (N=4, f=1, Q=3)
         │
         ▼
[ MCPGate Enforcement Boundary ] (Physical gate: ephemeral capability tokens)
         │
         ▼
Consequential Real-World Effect (File system, DB, API, Shell)
```

---

## 2. Threat Actors & Capabilities

| Threat Actor | Capabilities | Target Assets |
|--------------|--------------|---------------|
| **Malicious External Prompt Injector** | Injects untrusted payloads via documents, emails, web pages, or tool inputs. Attempts indirect prompt injection. | Agent intent, capability escalation, tool abuse. |
| **Rogue / Hallucinating Agent** | Generates unintended high-blast-radius actions (e.g. `rm -rf /`, exfiltration, large fund transfers). | Production databases, infrastructure, sensitive data. |
| **Byzantine Consensus Node** | Up to $f=1$ compromised validator node in a 4-node cluster ($N=3f+1$). Capable of equivocation, selective message dropping, delay, or corrupted votes. | State machine replication consistency, quorum safety. |
| **Adversarial Tool / Downstream Service** | Tries to replay expired capability tokens, manipulate parameters post-authorization, or bypass the MCPGate boundary. | Downstream resources, execution state. |
| **Memory / Vector Injector** | Injects toxic memory vectors into persistent agent context to cause sleeper-agent activations. | Agent decision context, continuous trust state. |

---

## 3. Formal Security Invariants & Defensive Guarantees

### Invariant 1: No Authorization $\rightarrow$ No Execution (`FAIL-CLOSED`)
- **Rule:** If an action proposal lacks a cryptographically signed, unexpired `ActionCapabilityToken` authorized for the exact target resource and action verb, the execution adapter MUST refuse execution.
- **Enforcement:** Tested in `tests/test_ironclad_phase4_enforcement.py` and `verification/tests/test_security_invariants.py`.

### Invariant 2: Unknown / Error Never Permits
- **Rule:** Unregistered tools, invalid tokens, parsing errors, system timeouts, or consensus failures MUST resolve strictly to `DENY` or `QUARANTINE`.
- **Enforcement:** Tested across unit and integration suites; verified fail-closed.

### Invariant 3: Single-Use Ephemeral Capability Tokens (Anti-Replay)
- **Rule:** Every token contains a high-entropy UUID nonce and a bounded TTL ($\le 30$ seconds). Upon presentation at the execution boundary, the nonce is atomically recorded in the consumed nonce registry.
- **Enforcement:** Any subsequent presentation of the same nonce is rejected immediately with zero effect.

### Invariant 4: Byzantine Fault Tolerant Agreement ($N \ge 3f + 1, Q = 2f + 1$)
- **Rule:** With $N=4$ nodes, the cluster tolerates $f=1$ Byzantine node. Quorum size is $Q = 2(1) + 1 = 3$.
- **Intersection Property:** Any two quorums of size $Q$ overlap by at least $2Q - N = 6 - 4 = 2$ nodes. In the worst case where $f=1$ node is Byzantine, the intersection contains at least $2 - 1 = 1$ honest node, mathematically precluding conflicting commits.

### Invariant 5: WORM Evidence & Merkle Chain Integrity
- **Rule:** All decisions, quorum certificates, and execution receipts are recorded with SHA-256 hash chaining ($H_k = \text{SHA256}(H_{k-1} \parallel \text{Event})$) and RFC 6962 binary Merkle trees.
- **Enforcement:** Retroactive modifications invalidate the root digest and are detected in clean-room verification (`verify.py`).

---

## 4. Residual Risks & Trust Assumptions

1. **Host Trust Root:** The local node keys and runtime environment assume that the underlying operating system kernel is not root-compromised.
2. **Current Infrastructure Failure Domain:** Live cluster `cain-mr-01` currently co-locates Node-2 and Node-3 on host `vultr-lax-1`. A physical host outage on `vultr-lax-1` would drop 2 nodes simultaneously ($2 > f=1$), stalling consensus liveness. Remediation is fully blueprinted in `deploy/multi-region/terraform/multicloud_mesh.tf` but awaits multi-cloud credential provisioning.
3. **External Review Dependency:** Self-attestation is forbidden. Production release remains blocked until independent external audit completion.
