# Claim Traceability

Generated 2026-10-09T18:04:13Z · commit `b6bac3280f4695d3a7ca47cbbf39269d4bc0804b` · claims: 30

| ID | Disposition | Impl | Tests run | Artifacts | Contradictions |
|---|---|---|---|---|---|
| C-001 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_observed | 2 | 1 |
| C-002 | CONTRADICTED | NOT_ESTABLISHED | source_review | 1 | 1 |
| C-003 | VERIFIED_LOCAL_TEST | NOT_ESTABLISHED | local_execution | 1 | 1 |
| C-004 | NOT_ASSESSED | NOT_ESTABLISHED | operator_attempt | 0 | 0 |
| C-005 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_run | 1 | 1 |
| C-006 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_run | 1 | 1 |
| C-007 | CONTRADICTED | NOT_ESTABLISHED | operator_run | 0 | 0 |
| C-008 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_run | 0 | 0 |
| C-009 | NOT_ASSESSED | NOT_ESTABLISHED | operator_run | 1 | 1 |
| C-010 | VERIFIED_PRODUCTION | NOT_ESTABLISHED | operator_observed | 1 | 1 |
| C-011 | PARTIAL | NOT_ESTABLISHED | source_review | 1 | 1 |
| C-012 | NOT_ASSESSED | NOT_ESTABLISHED | not_run | 0 | 0 |
| C-013 | NOT_ASSESSED | NOT_ESTABLISHED | none | 0 | 1 |
| C-014 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_run | 0 | 0 |
| C-015 | NOT_IMPLEMENTED | NOT_ESTABLISHED | none | 0 | 1 |
| C-016 | NOT_IMPLEMENTED | NOT_ESTABLISHED | none | 0 | 0 |
| C-017 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | attestation | 0 | 0 |
| C-018 | CONTRADICTED | NOT_ESTABLISHED | source_review | 0 | 1 |
| C-019 | CONTRADICTED | NOT_ESTABLISHED | source_review | 0 | 1 |
| C-020 | NOT_IMPLEMENTED | NOT_ESTABLISHED | none | 0 | 0 |
| C-021 | NOT_IMPLEMENTED | NOT_ESTABLISHED | none | 0 | 0 |
| C-022 | CONTRADICTED | NOT_ESTABLISHED | source_review | 0 | 1 |
| C-023 | CONTRADICTED | NOT_ESTABLISHED | source_review | 1 | 1 |
| C-024 | VERIFIED_LOCAL_TEST | NOT_ESTABLISHED | local_execution | 1 | 0 |
| C-025 | CONTRADICTED | NOT_ESTABLISHED | source_review | 1 | 1 |
| C-026 | NOT_IMPLEMENTED | NOT_ESTABLISHED | source_review | 0 | 1 |
| C-027 | VERIFIED_SOURCE | NOT_ESTABLISHED | source_review | 1 | 0 |
| C-028 | NOT_IMPLEMENTED | NOT_ESTABLISHED | source_review | 0 | 1 |
| C-029 | PARTIAL | NOT_ESTABLISHED | source_review | 0 | 0 |
| C-030 | REPORTED_UNREPRODUCED | NOT_ESTABLISHED | operator_run | 0 | 1 |

## Per-claim evidence paths

### C-001 — REPORTED_UNREPRODUCED
- Claim: Every hosted decision is ordered by a live 4-replica PBFT quorum.
- Source: homepage + /fabric/status consensus stage
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_observed)
- Raw result: 4/4 reachable but agreement false; node-2 quarantined; hourly verdict NOT_OPERATIONAL
- Artifacts: ['https://cainstudio.online/api/v1/live-cluster/status', 'https://cainstudio.online/proof/bundle/hourly-proof/latest.json']
- Contradictions: ['hourly-proof latest verdict NOT_OPERATIONAL']
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-002 — CONTRADICTED
- Claim: 4 replicas on 4 servers across 4 regions.
- Source: homepage ticker
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: cain-mr-01 = 3 hosts / 3 regions (node-2 and node-3 share a host); cain-mr-02 = 4 hosts / 4 regions
- Artifacts: ['verification/registry/deployments.json']
- Contradictions: ['two replicas share vultr-lax-1 on cain-mr-01']
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-003 — VERIFIED_LOCAL_TEST
- Claim: A 4-node PBFT cluster produces 3-of-4 Ed25519 quorum certificates.
- Source: pbft-evolution2 bundle + verifier
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: local_execution)
- Raw result: ALL_CHECKS_PASSED 29/29, 160 certificates, 7 negative controls
- Artifacts: ['https://cainstudio.online/proof/bundle/review-core-2026-10-09/PBFT_QC_BUNDLE.json']
- Contradictions: ['disposable single-host cluster, not live']
- To advance: obtain independent reproduction.

### C-004 — NOT_ASSESSED
- Claim: Live quorum certificates are retrievable from the running cluster.
- Source: /api/v1/live-cluster/qc/{seq}
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_attempt)
- Raw result: request timed out during audit
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: obtain the missing access/evidence and run the verification procedure.

### C-005 — REPORTED_UNREPRODUCED
- Claim: TLA+ models checked ~7.3 million states with 0 violations.
- Source: formal-2026-09-27 bundle
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: operator reports 7,305,092 distinct states across 5 runs; not re-run here
- Artifacts: ['https://cainstudio.online/proof/bundle/formal-2026-09-27/REPRODUCE.txt']
- Contradictions: ['no model-to-code refinement proved']
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-006 — REPORTED_UNREPRODUCED
- Claim: 1,963 of 1,978 tests pass.
- Source: proof-fabric TEST_MANIFEST
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: 1963 passed + 7 skipped + 8 xfail = 1978; 0 failed; not re-run (source not public)
- Artifacts: ['https://cainstudio.online/proof/bundle/proof-fabric/TEST_MANIFEST.json']
- Contradictions: ['2026-10-02 audit could not reproduce full suite']
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-007 — CONTRADICTED
- Claim: 870 tests passed, 0 failed.
- Source: test-report-2026-09-26
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: historical; different scope
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-008 — REPORTED_UNREPRODUCED
- Claim: 1,857 tests (1,842 passed, 0 failed, 7 skipped, 8 xfail).
- Source: artifacts/e42 claim audit
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: reconciles: 1842+7+8=1857
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-009 — NOT_ASSESSED
- Claim: The 72-hour multi-region soak passed.
- Source: AGENTS.md / soak bundle
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: RUNNING ~34h/72h, 0 divergences; prior soaks failed/stopped
- Artifacts: ['https://cainstudio.online/proof/bundle/soak-multiregion-2026-10-06/heartbeat.json']
- Contradictions: ['prior soak failures; run not finished']
- To advance: obtain the missing access/evidence and run the verification procedure.

### C-010 — VERIFIED_PRODUCTION
- Claim: The hosted Fabric runs in enforce mode.
- Source: /fabric/status
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_observed)
- Raw result: mode=enforce; intent/approval/evidence stages off by default
- Artifacts: ['https://cainstudio.online/fabric/status']
- Contradictions: ['master switch != every stage']
- To advance: obtain independent observation or an independent reproduction.

### C-011 — PARTIAL
- Claim: A tool call routed through MCPGate runs only with an authorization; bypassing the gate is not governed.
- Source: /fabric/status + docs
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: stated as opt-in by CAIN itself; no bypass test published
- Artifacts: ['https://cainstudio.online/fabric/status']
- Contradictions: ['boundary is opt-in']
- To advance: supply the missing material evidence (benchmark code, bypass evidence, etc.).

### C-012 — NOT_ASSESSED
- Claim: Ten controlled bypass-resistance demonstrations pass.
- Source: review request
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: not_run)
- Raw result: not run (no isolated tenant; side-effecting)
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: obtain the missing access/evidence and run the verification procedure.

### C-013 — NOT_ASSESSED
- Claim: Verification completes in under 15 ms (browser demo under 2 ms).
- Source: marketing/commercial docs
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: none)
- Raw result: no public benchmark matching the statement located
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['performance index marks benchmarks incomplete']
- To advance: obtain the missing access/evidence and run the verification procedure.

### C-014 — REPORTED_UNREPRODUCED
- Claim: ~2,269 ms fresh consensus is reduced to ~0.83 ms on the snapshot path.
- Source: CAIN42_IP_REGISTER.md
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: operator document only; different measurement boundaries
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-015 — NOT_IMPLEMENTED
- Claim: Independent external review or audit exists.
- Source: homepage banners
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: none)
- Raw result: no named external reviewer or report found
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ["'0 independently verified' on all three sites"]
- To advance: implement the feature, then add a source citation and an executed test.

### C-016 — NOT_IMPLEMENTED
- Claim: The company/IP has been appraised.
- Source: site text
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: none)
- Raw result: only internal analytical scenarios
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: implement the feature, then add a source citation and an executed test.

### C-017 — REPORTED_UNREPRODUCED
- Claim: CAIN-42/FIRME AI has 2 paying customers, first revenue $97.
- Source: AGENTS.md founder attestation
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: attestation)
- Raw result: founder-attested only; no processor record published
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: publish reproducible inputs, or have a third party reproduce it.

### C-018 — CONTRADICTED
- Claim: CAIN is 'no longer self-attested' and 'now remotely verified'.
- Source: all three homepages
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: contradicted by the same sites' 'self-attested, pre-production' and '0 independently verified'
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ["'remotely verified' refers to CAIN's own replicas"]
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-019 — CONTRADICTED
- Claim: 200/200 formal invariants are verified.
- Source: CAIN 14.0 memory
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: live route reports 0/200; validators hash a self-declared dict
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['LIVE_VALIDATORS empty']
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-020 — NOT_IMPLEMENTED
- Claim: CAIN's own servers are hardware/TEE-attested.
- Source: evolution-6 memory
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: none)
- Raw result: marked SIMULATED; no hardware provider
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: implement the feature, then add a source citation and an executed test.

### C-021 — NOT_IMPLEMENTED
- Claim: SOC 2 / ISO 27001 / ISO 42001 certified.
- Source: site cards
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: none)
- Raw result: site states no auditor has examined the platform
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: implement the feature, then add a source citation and an executed test.

### C-022 — CONTRADICTED
- Claim: pip install cain-trust works from public PyPI.
- Source: AGENTS.md
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: a prior audit recorded PyPI 404; wheel exists in dist/
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['PyPI 404 (prior audit)']
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-023 — CONTRADICTED
- Claim: A verifier could accept a proof/bundle with zero valid signatures.
- Source: CAIN42_REMEDIATION_LOG #44/#83
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: reproduced historical defect; fixed with real Ed25519 verification and threshold validation
- Artifacts: ['https://cainstudio.online/proof/bundle/top100-remediation-2026-10-07/REMEDIATION_LOG.md']
- Contradictions: ['pre-fix verifier preserved in the e13 bundle (superseded)']
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-024 — VERIFIED_LOCAL_TEST
- Claim: E42 verifier findings F1-F7 are fixed.
- Source: external review
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: local_execution)
- Raw result: 15/15 adversarial cases caught; behavioural_pass false for a fully-true report
- Artifacts: ['https://cainstudio.online/proof/bundle/review-core-2026-10-09/E42_VERIFIER_ASSURANCE.json']
- Contradictions: none recorded
- To advance: obtain independent reproduction.

### C-025 — CONTRADICTED
- Claim: cainstudio.online, mcpgate.online and clawx.click are three independent security boundaries.
- Source: branding
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: all three resolve to one IP; cainstudio and mcpgate are the same backend service
- Artifacts: ['verification/registry/deployments.json']
- Contradictions: ['same host, same backend, one operator']
- To advance: publish corrected wording or new primary evidence that resolves the contradiction.

### C-026 — NOT_IMPLEMENTED
- Claim: A multi-cloud Terraform BFT cluster (AWS/GCP/Azure/Vultr) is provisioned.
- Source: pbft_cluster_manifest.json
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: manifest says DECLARED_NOT_PROVISIONED; keys null; never applied
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['no tfstate']
- To advance: implement the feature, then add a source citation and an executed test.

### C-027 — VERIFIED_SOURCE
- Claim: Both live clusters run on a single infrastructure provider.
- Source: deploy records
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: all replicas provider=vultr
- Artifacts: ['verification/registry/deployments.json']
- Contradictions: none recorded
- To advance: add an executed test or an independent reproduction.

### C-028 — NOT_IMPLEMENTED
- Claim: The deployed implementation is formally verified (model-to-code refinement proved).
- Source: marketing
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: no refinement proof exists; models are abstract and bounded
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['REPRODUCE.txt states not a proof of the Python code']
- To advance: implement the feature, then add a source citation and an executed test.

### C-029 — PARTIAL
- Claim: A quorum-committed authorization snapshot path exists.
- Source: changelog
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: source_review)
- Raw result: described in changelog; not demonstrated in this audit
- Artifacts: MISSING/UNRESOLVED
- Contradictions: none recorded
- To advance: supply the missing material evidence (benchmark code, bypass evidence, etc.).

### C-030 — REPORTED_UNREPRODUCED
- Claim: The CAIN-42 invention atlas contains 1,686 implemented mechanisms.
- Source: invention atlas
- Implementation: NOT_ESTABLISHED
- Tests: [] (provenance: operator_run)
- Raw result: breadth count; not re-run; no prior-art/novelty review
- Artifacts: MISSING/UNRESOLVED
- Contradictions: ['explicitly a breadth count, not a valuation']
- To advance: publish reproducible inputs, or have a third party reproduce it.

