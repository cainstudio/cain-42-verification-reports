# PROJECT IRONCLAD — PROMPT 7 ARCHITECTURE
## Architecture of the CAIN-42 Independent Human & AI Verification Center

**System Identifier:** CAIN-42 Trust Fabric Runtime  
**Release Candidate Commit:** `fe250a86f91751bc9eb9881fa24172f3e82aafe9` (Parent: `6ffbe2e06c1fed431832267c8b58e8f12665797d`)  
**Branch:** `ironclad-prompt7`  
**Kit Version:** `7.0.0`  
**Authoritative Verdict:** `RELEASE_GATE_BLOCKED` (`production_ready: false`)  
**Verification Kit State:** `KIT_RELEASE_READY`  

---

### 1. The Governing Invariants & Core Doctrine

The CAIN-42 Independent Verification Center operates strictly under three canonical non-negotiables:

```
AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS
NO AUTHORIZATION → NO EXECUTION
WE ARE NO LONGER SELF-ATTESTED
```

1. **Dual-Channel Execution Monopoly:** Traditional AI security only inspects conversational prompt text. CAIN-42 governs the *execution channel* (Model Context Protocol tool calls, system shell operations, cloud infrastructure, vector memories, and financial transactions).
2. **Fail-Closed Runtime Semantics:** In the event of network disruption, signature mismatch, untrusted key presentation, schema invalidity, or unfulfilled policy, the runtime evaluates strictly to `DENY` / `BLOCKED`. `UNKNOWN` or `ERROR` never convert into `ALLOW` or `TRUSTED`.
3. **No Self-Attestation:** Internal developer assertions, self-signed claims, and green dashboards are not proof. All evidence must be externally verifiable by clean-room third parties without special credentials or trust in CAIN marketing.

---

### 2. Dual-Verdict Segregation Architecture

A fundamental architectural principle implemented in Prompt 7 is the **strict separation between the verification kit release decision and the platform production release decision**:

```mermaid
graph TD
    subgraph Decisions["Segregated Release Decisions"]
        A["Verification Kit Release"] -->|"Status"| B["KIT_RELEASE_READY"]
        C["Platform Production Readiness"] -->|"Status"| D["RELEASE_GATE_BLOCKED"]
    end
    subgraph Kit["Independent Verification Kit (Ready)"]
        B --> B1["Standalone verify.py (48/48 checks, 0.05s)"]
        B --> B2["Offline Package cain42-verify.zip"]
        B --> B3["Interactive Web UI & WCAG 2.2 AA Center"]
        B --> B4["Finding Submission & Secret Scrubbing API"]
    end
    subgraph Platform["Platform Production Gates (Blocked)"]
        D --> D1["GATE-1: PBFT Quorum Consensus (PASS)"]
        D --> D2["GATE-2: Multi-Cloud Provider Isolation (BLOCKED)"]
        D --> D3["GATE-3: Execution Boundary Enforcement (PASS)"]
        D --> D4["GATE-4: Ephemeral Tokens & Anti-Replay (PASS)"]
        D --> D5["GATE-5: RFC 6962 Merkle Audit Proofs (PASS)"]
        D --> D6["GATE-6: Independent Third-Party Audit (BLOCKED)"]
        D --> D7["GATE-7: Public Truth & Parity (PASS)"]
    end
```

The Independent Human Verification Kit can be release-ready and fully functional while the underlying platform remains blocked for production use. Conflating these two decisions is an architectural violation.

---

### 3. Subsystem Architecture

The Verification Center spans three integrated layers:

#### Layer 1: Public Interface & Auditor Experience (`platform-gateway/frontend/`)
- **Homepage Auditor Banner (`index.html`):** Prominently situated at top of homepage with direct primary action (`OPEN VERIFICATION KIT`) and 5 secondary actions (Verify Evidence, Download Offline Package, Inspect Production Gates, Submit Finding, View Methodology). Full WCAG 2.2 AA accessibility with high contrast, keyboard focus rings, and reduced-motion compliance.
- **Interactive Verification Center (`evidence/verify/index.html`):** Comprehensive auditor portal featuring:
  - *Section A: Executive Verification Dashboard:* Live cryptographic identities, trust anchor status, and in-browser 12-second WebCrypto verification engine.
  - *Section B: Cryptographic Evidence Explorer:* Bitwise artifacts (`manifest.json`, `manifest.json.sig`, `certificate.json`, `merkle_fixtures.json`, `release_gate_policy.json`).
  - *Section C: Production Gate Explorer:* Deep-dive into all 7 release gates with exact blocking rationale for GATE-2 (Vultr provider concentration) and GATE-6 (external audit pending).
  - *Section D: Human Auditor Workspace:* 5-minute terminal runbook for air-gapped, zero-network reproducibility.
  - *Section E: AI Auditor Interface:* Explicit untrusted-evidence mandate, schema references, and automated assessment endpoints.
  - *Section F: Finding Submission & Responsible Disclosure Form:* Live submission portal wired to `/api/v1/audit/findings`.

#### Layer 2: Finding Submission & Responsible Disclosure API (`routers/audit_findings.py`)
- **Route `POST /api/v1/audit/findings`:**
  - Automated Secret Scrubbing Guard: Rejects submissions containing private keys (`BEGIN PRIVATE KEY`), AWS access tokens (`AKIA...`), GitHub personal access tokens (`ghp_...`), or JWTs fail-closed with `HTTP 400 Bad Request`.
  - Canonical Deduplication: Normalizes `affected_component` and `finding_title` via SHA-256 to detect duplicate reports, returning `HTTP 200 OK` with `is_duplicate: true` and linking to the original report.
  - Receipt Generation: Issues unique tracking identifier (`FINDING-<timestamp>-<hash>`) with atomic disk persistence.
- **Route `GET /api/v1/audit/findings/{finding_id}`:**
  - Public status lookup returning triage status while redacting sensitive reproduction steps to protect auditors prior to coordinated disclosure.
- **Route `GET /api/v1/audit/disclosure-policy`:**
  - Coordinated vulnerability disclosure policy, SLA response times (Critical: 24h, High: 72h), and PGP contacts.

#### Layer 3: Offline Standalone Verification Engine (`cain42-human-verification-kit/`)
- Packaged as `cain42-verify.zip` (SHA-256: `521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae`).
- Zero external dependencies beyond the Python standard library.
- Completely air-gapped; enforces socket disconnection.
- Evaluates 48 distinct mathematical, cryptographic, and structural checks in <0.10s.

---

### 4. Cross-Surface Topology

```
cainstudio.online (Hosted Runtime & Verification Center)
├── /                                            -> Main homepage with auditor banner
├── /evidence/verify/index.html                  -> Interactive Verification Center
├── /evidence/verify/cain42-verify.zip           -> Offline package
├── /.well-known/cain-verification.json          -> RFC discovery metadata
├── /api/v1/audit/findings                       -> Audit finding ingestion API
└── /api/v1/audit/disclosure-policy              -> Coordinated disclosure policy

mcpgate.online (Enforcement Boundary Appliance)
├── /mcp                                         -> Protected tool gateway
├── /verifygate                                  -> ActionCapabilityToken validation
└── /health                                      -> Appliance status

clawx.click (Integration & Proof Surface)
├── /evidence/                                   -> Published soak & BFT bundles
└── /clawx-status.json                           -> Multi-site health probe
```
