# PROJECT IRONCLAD — PROMPT 7
## Security Architecture & Threat Model

**Subject:** CAIN-42 Independent Human & AI Verification Center  
**Threat Modeling Standard:** STRIDE + OWASP Top 10 for LLMs / Agentic Systems (ASI01-10)  
**Security Boundary:** Public untrusted internet to CAIN Decision & MCPGate Enforcement Core  

---

### 1. Trust Boundaries & Asset Register

| Boundary | Description | Trust Level |
|---|---|---|
| **Boundary 0 (Internet)** | Public web visitors, independent auditors, autonomous bots | **Untrusted** |
| **Boundary 1 (Edge Proxy)** | Traefik / TLS 1.3 reverse proxy & static asset delivery | **DMZ** |
| **Boundary 2 (Public Gateway)** | FastAPI `platform-gateway` (`/evidence/verify`, `/api/v1/audit/*`) | **Semi-Trusted** |
| **Boundary 3 (Enforcement)** | MCPGate boundary proxy (`/verifygate`, ActionCapabilityToken check) | **Enforcement Core** |
| **Boundary 4 (Consensus)** | PBFT Validator Cluster ($N=4, Q=3$) with WireGuard overlay mesh | **Core Trust Anchor** |

**Protected Security Assets:**
1. Root Ed25519 Signing Key (`cain-root-release-key-2026`).
2. ActionCapabilityTokens (ephemeral authorization capability tokens).
3. Byzantine Distributed Ledger State & Merkle Audit Logs.
4. Coordinated Disclosure Finding Database (`data/audit_findings.json`).
5. Execution channel integrity (ensuring no tool runs without valid CAIN token).

---

### 2. STRIDE Threat Analysis & Implemented Mitigations

#### 1. Spoofing Identity
- **Threat:** Malicious actor submits forged PBFT quorum certificates or masquerades as a validator node.
- **Mitigation:**
  - Strict Ed25519 public key pinning in `trust_anchors.json`.
  - Quorum certificate requires 3 distinct cryptographic signatures matching registered validator keys.
  - WireGuard overlay mesh enforces mutual peer public-key authentication on `10.42.0.0/24`.

#### 2. Tampering with Data
- **Threat:** Attacker modifies `release_gate_policy.json` to flip GATE-2 or GATE-6 from `BLOCKED` to `PASSED`.
- **Mitigation:**
  - Detached root Ed25519 signature over canonical RFC 8785 JSON (`manifest.json.sig`).
  - Bitwise SHA-256 verification of all 18 files before evaluation.
  - Any single-byte modification invalidates the package and terminates with exit code 1.

#### 3. Repudiation
- **Threat:** Compromised agent denies initiating a destructive tool action or claims output was simulated.
- **Mitigation:**
  - Unbroken 16-stage causal execution context with RFC 6962 binary Merkle leaf hashing.
  - ActionCapabilityTokens bind agent identity, tool name, parameter hash, and timestamp.
  - Evidence fabric persists cryptographic execution receipts immutable to disk (WORM architecture).

#### 4. Information Disclosure
- **Threat:** Attacker exploits finding submission API to extract unpatched 0-day reports or leaks live API keys into public logs.
- **Mitigation:**
  - Automated Secret-Scrubbing Guard: Rejects submissions containing AWS tokens (`AKIA...`), GitHub PATs, JWTs, or private keys with `HTTP 400 Bad Request`.
  - Public Finding Status Redaction: `GET /api/v1/audit/findings/{id}` explicitly strips `reproduction_steps` and submitter IP.

#### 5. Denial of Service (DoS)
- **Threat:** Resource exhaustion via oversized finding submissions, infinite loops in regex parsing, or heavy Merkle trees.
- **Mitigation:**
  - Strict Pydantic max-length constraints (`reproduction_steps` max 8,000 chars; `finding_title` max 150 chars).
  - Verifier execution budget strictly enforced (<42.0s ceiling; actual runtime ~0.05s).
  - Atomic temporary file replacement (`.tmp` -> replace) preventing database corruption during concurrent writes.

#### 6. Elevation of Privilege
- **Threat:** AI agent uses tool hijacking or prompt injection to bypass CAIN decision gate and call system tools directly.
- **Mitigation:**
  - MCPGate physical boundary proxy isolates tool execution behind ActionCapabilityTokens.
  - Tokens have TTL $\le 30$s, single-use UUID nonces, and zero inheritance.
  - Salami attack defense aggregates sub-threshold resource mutations over a sliding window.

---

### 3. Agentic & LLM Specific Threat Model (OWASP ASI01-10)

| Vector | Description | CAIN-42 Defense |
|---|---|---|
| **ASI01: Prompt Injection** | Trajectory instructions contain meta-overrides | Decoupled execution channel; text cannot grant capabilities |
| **ASI02: Insecure Output** | LLM outputs malicious shell syntax | Strict schema validation; parameter mutation invalidates token |
| **ASI03: Training Poisoning** | Malicious data in agent memory | Vector sanitization; governed memory layers |
| **ASI04: Model DoS** | Complex recursive delegation trees | Max delegation depth enforced; monotonic authority attenuation |
| **ASI05: Supply Chain** | Tampered packages or plugins | SLSA Level 3 provenance attestation; offline verified ZIP |
| **ASI06: Permission Flaws** | Agent escalates access via peer agent | Zero delegation elevation; child authority $\subseteq$ parent authority |
| **ASI07: Plugin Execution** | Tool executes without authorization | MCPGate proxy halts execution; fail-closed `DENY` |
| **ASI08: Excessive Agency** | Agent acts outside assigned envelope | Ephemeral tokens restrict scope to single action |
| **ASI09: Overreliance** | Trusting agent self-reports | "We are no longer self-attested"; external BFT consensus required |
| **ASI10: Indirect Injection** | Web content poisons agent intent | 5-layer fact segregation (`OBSERVED`, `VERIFIED`, `DERIVED`, etc.) |
