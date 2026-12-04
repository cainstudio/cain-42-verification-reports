# CAIN-42 Threat Model & Security Boundaries (Prompt 6 Lineage)

## 1. System Identity & Mission
CAIN-42 is the runtime trust and control infrastructure that sits between autonomous AI systems and consequential real-world actions.
Core Invariant:
```
AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS
NO AUTHORIZATION → NO EXECUTION
```

## 2. Threat Actors & Adversary Models

| Adversary Class | Capabilities | Mitigation |
|:---|:---|:---|
| **Compromised AI Agent** | Submits malicious tool calls, executes indirect prompt injections, attempts salami exfiltration | Causal trajectory engine, cumulative budget limits, strict policy evaluation |
| **Byzantine Consensus Node** | Equivocates, delays messages, signs conflicting proposals, goes silent | PBFT consensus quorum ($N=4, f=1, Q=3$), anti-equivocation checks, view changes |
| **Network Eavesdropper / MitM** | Intercepts traffic, replays tokens, attempts MitM on inter-node traffic | ChaCha20-Poly1305 WireGuard overlay mesh, single-use action capability tokens with UUID nonces |
| **Malicious Cloud Provider / Hypervisor** | Compromises single provider, suspends account, reboots instances | Multi-cloud distribution requirement (GATE-2), Byzantine fault tolerance |
| **Insider / Developer Operator** | Attempts to self-sign releases, modify evidence logs, forge audit status | Detached Ed25519 root signatures, RFC 6962 binary Merkle trees, anti-self-attestation doctrine |

## 3. Security Boundaries

```
[ Untrusted AI Model / Agent ]
             │
             ▼ (Agent Proposes)
┌────────────────────────────────────────────────────────┐
│  CAIN-42 Trust Runtime Boundary                        │
│  - 16-Stage Causal Execution Context                   │
│  - Neural Bayesian Governance & Temporal Decay         │
│  - Policy & Risk Evaluation                            │
└────────────────────────────────────────────────────────┘
             │
             ▼ (Cain Decides: ActionCapabilityToken issued)
┌────────────────────────────────────────────────────────┐
│  MCPGate Physical Enforcement Boundary                 │
│  - Atomic Nonce Invalidation                           │
│  - Signature Verification & TTL Check (<= 30s)         │
│  - Fail-Closed Gate: DENY / UNKNOWN / ERROR -> HALT    │
└────────────────────────────────────────────────────────┘
             │
             ▼ (System Executes)
[ Real-World Resource: API / Shell / DB / Infrastructure ]
             │
             ▼ (Evidence Remembers)
┌────────────────────────────────────────────────────────┐
│  Immutable Evidence Fabric                             │
│  - RFC 6962 Binary Merkle Trees                        │
│  - Multi-Node Byzantine Quorum Certificates            │
│  - WORM Storage & Court-Admissible Provenance          │
└────────────────────────────────────────────────────────┘
```

## 4. Residual Risks & Current Blockers
1. **GATE-2:** Live validator nodes are concentrated on Vultr (AS20473). Multi-cloud deployment across AWS, GCP, and Azure is declared in Terraform IaC but unprovisioned due to absence of cloud credentials.
2. **GATE-6:** Independent third-party audit firm engagement is pending. No external signature has been executed.
