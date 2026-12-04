# Independent External Security Assessor Checklist

**Target Release Candidate:** `6ffbe2e06c1fed431832267c8b58e8f12665797d`  
**Review Standard:** Zero-Trust Clean-Room Evaluation  

---

## Domain 1: Source-Code & Boundary Review
- [ ] Verify `platform-gateway/cain_trust_kernel.py`: 16-stage causal execution context.
- [ ] Confirm invariant `NO AUTHORIZATION -> NO EXECUTION`: Downstream tool execution halted if decision is `DENY`, `UNKNOWN`, or `ERROR`.
- [ ] Audit `cain/mcp_proxy.py`: Atomic nonce validation for `ActionCapabilityToken`.
- [ ] Confirm no backdoors, debug bypass flags, or hardcoded pass credentials exist in codebase.

## Domain 2: Application Security & Red-Teaming
- [ ] OWASP Top 10 for Large Language Models (LLM01-LLM10) review.
- [ ] Evaluate prompt injection / indirect tool hijacking defenses.
- [ ] SSRF defense at enforcement boundaries (`cain.mcp_proxy`).
- [ ] Verify memory isolation and cross-tenant leakage prevention in vector stores.

## Domain 3: Consensus & Byzantine Fault Tolerance (PBFT)
- [ ] Verify BFT quorum threshold ($N = 4, f = 1, Q = 3$).
- [ ] Inspect view change protocol and timeout livelock prevention.
- [ ] Verify write-ahead logging (WAL) persistence and crash recovery.
- [ ] Verify anti-equivocation enforcement: single signature per sequence number.

## Domain 4: Infrastructure & Failure-Domain Isolation (GATE-2 Scope)
- [ ] Inspect cloud provider diversity: verify whether nodes run across >= 3 independent cloud providers (e.g. AWS, GCP, Azure).
- [ ] Audit ASN distribution: confirm nodes do not share a single ASN (e.g. AS20473 Vultr concentration).
- [ ] Verify WireGuard ChaCha20-Poly1305 mutual peer authentication parameters.
- [ ] Evaluate physical host isolation: confirm no two replicas share physical hardware.

## Domain 5: Cryptographic Implementation Review
- [ ] RFC 8785 canonical JSON serialization determinism (`cjb`).
- [ ] Ed25519 signature generation and verification compliance.
- [ ] RFC 6962 binary Merkle tree implementation: domain separation bytes (`\x00` leaf, `\x01` internal node).
- [ ] Ephemeral Action Capability Token UUID v4 nonces and TTL expiration.

## Domain 6: Operational Readiness & Incident Response
- [ ] Swarm quarantine and emergency kill-switch API (`cain.quarantine`).
- [ ] SIEM integration (ArcSight CEF, IBM QRadar LEEF, Sentinel OTel).
- [ ] Key rotation and revocation list processing.
- [ ] Fail-closed behavior under network partitions and service outages.
