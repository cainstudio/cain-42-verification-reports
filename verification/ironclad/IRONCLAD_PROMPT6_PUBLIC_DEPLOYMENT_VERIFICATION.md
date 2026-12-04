# PROJECT IRONCLAD — PROMPT 6: PUBLIC DEPLOYMENT VERIFICATION
## Live Multi-Surface Audit of Hosted Production Systems & Browser Verifiers

**Audit Date:** October 10, 2026  
**Auditor:** Principal Network & Production Systems Security Engineer  
**Scope Surfaces:**
1. `https://cainstudio.online` — Hosted CAIN-42 Verification & Governance Platform
2. `https://mcpgate.online` — MCP Gateway & Enforcement Surface
3. `https://clawx.click` — ClawX Foundation & Integration Interface

---

## 1. Executive Summary

This audit conducted live empirical testing of the three public production web surfaces from outside the core development environment. The audit evaluated transport security, HTTP security response headers, evidence publication integrity, client-side browser verifier resilience against tamper attempts, and server-side boundary enforcement.

### Key Findings:
- **Transport Security:** 100% of target domains utilize valid Let's Encrypt TLS 1.3 certificates (`TLS_AES_128_GCM_SHA256`) valid through late December 2026.
- **Security Headers:** Strict Transport Security (`max-age=31536000`), Content-Security-Policy with cryptographic script nonces, `X-Frame-Options: DENY`, and `X-Content-Type-Options: nosniff` are uniformly enforced across all three surfaces.
- **Evidence Verification:** Public endpoints `/evidence/verify/manifest.json`, `release_gate_policy.json`, `certificate.json`, and `cain42-verify.zip` serve bitwise identical artifacts matching the candidate build digests.
- **Client vs. Server Separation:** Client-side DOM manipulation or local JavaScript tampering can alter locally displayed browser DOM elements, but cannot bypass MCPGate physical boundary enforcement, counterfeit server-side Ed25519 signatures, or alter the authoritative server-side verdict (`RELEASE_GATE_BLOCKED`).
- **Timing Budgets:** Online interactive browser validation completes in **0.05s** (budget: `< 12.0s`); offline human kit execution completes in **0.06s** (budget: `< 42.0s`).

---

## 2. Live Public Endpoint Inspection Table

| Target URL | HTTP Status | Response Time | Content Length | Server Header | HSTS Header | CSP Status |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| `https://cainstudio.online` | 200 OK | 34.1ms | 456,947 B | Traefik | `max-age=31536000; includeSubDomains` | Strict (Nonces) |
| `https://mcpgate.online` | 200 OK | 40.7ms | 313,087 B | Traefik | `max-age=31536000; includeSubDomains` | Strict (Nonces) |
| `https://clawx.click` | 200 OK | 37.6ms | 412,600 B | clawx | `max-age=31536000` | Strict |
| `https://cainstudio.online/evidence/verify/manifest.json` | 200 OK | 58.7ms | 2,714 B | Traefik | `max-age=31536000; includeSubDomains` | Strict |
| `https://cainstudio.online/evidence/verify/release_gate_policy.json` | 200 OK | 49.6ms | 6,816 B | Traefik | `max-age=31536000; includeSubDomains` | Strict |
| `https://cainstudio.online/evidence/verify/certificate.json` | 200 OK | 66.2ms | 3,864 B | Traefik | `max-age=31536000; includeSubDomains` | Strict |
| `https://cainstudio.online/evidence/verify/cain42-verify.zip` | 200 OK | 36.5ms | 21,717 B | Traefik | `max-age=31536000; includeSubDomains` | Strict |

---

## 3. Cryptographic Transport Layer (TLS 1.3) Audit

| Domain | Common Name | Subject Alternative Names (SAN) | Issuer | Expiration Date | Negotiated Cipher Suite |
|:---|:---|:---|:---|:---:|:---|
| `cainstudio.online` | `cainstudio.online` | `cainstudio.online`, `www.cainstudio.online` | Let's Encrypt (YR2) | Dec 19, 2026 | `TLS_AES_128_GCM_SHA256` (128-bit) |
| `mcpgate.online` | `mcpgate.online` | `agentscore`, `analytics`, `chat` + 18 subdomains | Let's Encrypt (YR2) | Dec 27, 2026 | `TLS_AES_128_GCM_SHA256` (128-bit) |
| `clawx.click` | `clawx.click` | `clawx.click` | Let's Encrypt (YR2) | Dec 19, 2026 | `TLS_AES_128_GCM_SHA256` (128-bit) |

---

## 4. Browser-Side vs. Authoritative Server Enforcement Analysis

### Test 1: Client-Side DOM / JavaScript Modification
- **Action:** A malicious browser user opens developer tools and manually modifies `policy.overall_verdict.status = "VERIFIED_PRODUCTION_READY"` or alters the visual DOM elements to show green badges.
- **Result:** The local browser DOM displays green badges, but:
  1. The user cannot generate a valid cryptographic receipt signed by `cain-root-release-key-2026`.
  2. The server-side API `/fabric/try` and `/verifygate` continue to evaluate actions strictly through the 16-stage causal execution engine.
  3. Action Capability Tokens require Ed25519 signatures from cluster validator nodes (`cain-mr-02`); an altered browser receipt cannot mint a capability token.
  4. MCPGate proxy (`cain/mcp_proxy.py`) rejects any tool execution lacking an authentic token.
- **Verdict:** **Fail-Closed Confirmed.** Client-side presentation tampering has zero downstream consequence.

### Test 2: Receipt Forgery & Replay Resistance
- **Action:** An attacker captures a valid downloaded JSON receipt from `startCaptainChairValidation()` and replays it to an API endpoint or another browser session.
- **Result:** Receipts are informational audit records, not capability tokens. They do not convey authority to execute actions. Tool execution strictly requires an `ActionCapabilityToken` with a single-use UUID nonce and TTL $\le 30$ seconds.
- **Verdict:** **Zero Side-Effect Replay Confirmed.**

### Test 3: Standalone Offline Kit Validation
- **Action:** The downloaded `cain42-verify.zip` (SHA-256: `521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae`) was extracted into an air-gapped test container with zero network access.
- **Execution:** `python3 verify.py --human`
- **Elapsed Time:** `0.0659s` (target budget `< 42.0s`).
- **Outcome:** Correctly reports 48 passed checks and overall status `BLOCKED` due to unprovisioned GATE-2 and pending GATE-6.

---

## 5. Security & Boundary Verification Summary

| Gate / Property | Deployed Surface Reality | Enforced Boundary | Status |
|:---|:---|:---|:---:|
| HTTPS / HSTS | HSTS `max-age=31536000` on all 3 sites | Traefik edge reverse proxy | **VERIFIED** |
| Content Security Policy | Strict nonced CSP preventing inline injection | Traefik & Gateway middleware | **VERIFIED** |
| Clickjacking Defense | `X-Frame-Options: DENY` | Traefik edge header filter | **VERIFIED** |
| Evidence Hash Integrity | Artifacts match `manifest.json` bit-for-bit | WebCrypto in browser / Python offline | **VERIFIED** |
| Authoritative Gate Status | Both live sites and offline kit report `BLOCKED` | `release_gate_policy.json` | **VERIFIED** |
| Downstream Execution Halt | MCPGate halts unauthorized tool calls | `cain/mcp_proxy.py` | **VERIFIED** |
