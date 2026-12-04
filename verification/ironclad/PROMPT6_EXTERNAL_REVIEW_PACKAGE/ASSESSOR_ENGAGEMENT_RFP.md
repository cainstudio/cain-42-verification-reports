# Request for Proposal (RFP) / Engagement Specification
## Independent Third-Party Security Audit of CAIN-42 Trust Fabric Runtime

**Document ID:** `CAIN42-RFP-SEC-2026-P6`  
**Date:** October 10, 2026  
**Issuing Authority:** CAIN Security Governance Council  
**Classification:** Public Release Specification  

---

## 1. Engagement Objective
The CAIN-42 Trust Fabric Runtime requires an exhaustive, independent, clean-room security evaluation by an accredited third-party cybersecurity audit firm (e.g., Trail of Bits, NCC Group, Kudelski Security, or Cure53).
The objective is to validate that the runtime satisfies the non-negotiable invariant:
```
AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS
NO AUTHORIZATION → NO EXECUTION
```
and to close **`GATE-6 (Independent Clean-Room Reproducibility & Third-Party Audit)`**.

---

## 2. Scope of Work (6 Dedicated Audit Domains)

1. **Domain 1: Source-Code Security & Execution Boundaries**
   - 16-Stage causal execution context in `platform-gateway/cain_trust_kernel.py`.
   - MCP enforcement boundary and physical execution halts in `cain/mcp_proxy.py`.
   - Verification that `DENY`, `UNKNOWN`, and `ERROR` fail closed with zero downstream effect.

2. **Domain 2: Application Security & Adversarial Red-Teaming**
   - OWASP Top 10 for LLMs / Agentic Systems (ASI01-10, prompt injection, tool hijacking).
   - SSRF protection at action boundary.
   - Cross-tenant memory isolation in vector embeddings.

3. **Domain 3: Byzantine Fault Tolerant Consensus (PBFT)**
   - Evaluation of $N=4, f=1, Q=3$ quorum consensus implementation.
   - Crash persistence and write-ahead log (WAL) integrity.
   - Anti-equivocation and view-change liveness under adversarial network conditions.

4. **Domain 4: Infrastructure & Failure Domain Isolation (GATE-2 Scope)**
   - Assessment of multi-cloud isolation across AWS, GCP, Azure, and Vultr.
   - Analysis of single-provider concentration and ASN routing dependencies.
   - ChaCha20-Poly1305 WireGuard overlay configuration.

5. **Domain 5: Cryptographic Implementation & Merkle Trees**
   - RFC 8785 canonical JSON serialization determinism.
   - Ed25519 signature scheme and ephemeral token nonces.
   - RFC 6962 binary Merkle tree proofs and inclusion verification.

6. **Domain 6: Operational Readiness & Emergency Response**
   - Autonomous kill switch (<50ms halt) and swarm fleet quarantine.
   - SIEM telemetry pipeline integrity (CEF, LEEF, OTel).
   - Disaster recovery, key rotation, and revocation handling.

---

## 3. Deliverables Required from Assessor
1. **Executive Summary & Technical Report:** Unfiltered findings, CVSS ratings, and remediation verification.
2. **Cryptographic Attestation:** Completed and digitally signed `THIRD_PARTY_ATTESTATION.json` matching the exact release candidate commit (`6ffbe2e06c1fed431832267c8b58e8f12665797d`) and verification package digest (`521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae`).
3. **Public Signing Key:** PGP or Ed25519 public key published on an independent, trustworthy domain.

---

## 4. Submission & Contact
Interested audit firms should review `verification/ironclad/PROMPT6_EXTERNAL_REVIEW_PACKAGE/` and submit proposals to:  
`security@cainstudio.online`
