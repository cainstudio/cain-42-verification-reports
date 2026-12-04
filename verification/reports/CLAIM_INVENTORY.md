# CAIN-42 Claim Inventory

Generated 2026-10-09T17:51:15Z · source commit `5538002f2ca37d478907cf0efba186896163df18` · claims: **30**

| ID | Disposition | Category | Claim |
|---|---|---|---|
| C-001 | REPORTED_UNREPRODUCED | deployment | Every hosted decision is ordered by a live 4-replica PBFT quorum. |
| C-002 | CONTRADICTED | deployment | 4 replicas on 4 servers across 4 regions. |
| C-003 | VERIFIED_LOCAL_TEST | cryptography | A 4-node PBFT cluster produces 3-of-4 Ed25519 quorum certificates. |
| C-004 | NOT_ASSESSED | cryptography | Live quorum certificates are retrievable from the running cluster. |
| C-005 | REPORTED_UNREPRODUCED | formal | TLA+ models checked ~7.3 million states with 0 violations. |
| C-006 | REPORTED_UNREPRODUCED | testing | 1,963 of 1,978 tests pass. |
| C-007 | CONTRADICTED | testing | 870 tests passed, 0 failed. |
| C-008 | REPORTED_UNREPRODUCED | testing | 1,857 tests (1,842 passed, 0 failed, 7 skipped, 8 xfail). |
| C-009 | NOT_ASSESSED | reliability | The 72-hour multi-region soak passed. |
| C-010 | VERIFIED_PRODUCTION | enforcement | The hosted Fabric runs in enforce mode. |
| C-011 | PARTIAL | enforcement | A tool call routed through MCPGate runs only with an authorization; bypassing the gate is  |
| C-012 | NOT_ASSESSED | enforcement | Ten controlled bypass-resistance demonstrations pass. |
| C-013 | NOT_ASSESSED | performance | Verification completes in under 15 ms (browser demo under 2 ms). |
| C-014 | REPORTED_UNREPRODUCED | performance | ~2,269 ms fresh consensus is reduced to ~0.83 ms on the snapshot path. |
| C-015 | NOT_IMPLEMENTED | review | Independent external review or audit exists. |
| C-016 | NOT_IMPLEMENTED | commercial | The company/IP has been appraised. |
| C-017 | REPORTED_UNREPRODUCED | commercial | CAIN-42/FIRME AI has 2 paying customers, first revenue $97. |
| C-018 | CONTRADICTED | review | CAIN is 'no longer self-attested' and 'now remotely verified'. |
| C-019 | CONTRADICTED | formal | 200/200 formal invariants are verified. |
| C-020 | NOT_IMPLEMENTED | cryptography | CAIN's own servers are hardware/TEE-attested. |
| C-021 | NOT_IMPLEMENTED | compliance | SOC 2 / ISO 27001 / ISO 42001 certified. |
| C-022 | CONTRADICTED | usability | pip install cain-trust works from public PyPI. |
| C-023 | CONTRADICTED | cryptography | A verifier could accept a proof/bundle with zero valid signatures. |
| C-024 | VERIFIED_LOCAL_TEST | verification | E42 verifier findings F1-F7 are fixed. |
| C-025 | CONTRADICTED | architecture | cainstudio.online, mcpgate.online and clawx.click are three independent security boundarie |
| C-026 | NOT_IMPLEMENTED | deployment | A multi-cloud Terraform BFT cluster (AWS/GCP/Azure/Vultr) is provisioned. |
| C-027 | VERIFIED_SOURCE | deployment | Both live clusters run on a single infrastructure provider. |
| C-028 | NOT_IMPLEMENTED | formal | The deployed implementation is formally verified (model-to-code refinement proved). |
| C-029 | PARTIAL | enforcement | A quorum-committed authorization snapshot path exists. |
| C-030 | REPORTED_UNREPRODUCED | ip | The CAIN-42 invention atlas contains 1,686 implemented mechanisms. |

## Disposition counts

- **CONTRADICTED**: 7
- **NOT_ASSESSED**: 4
- **NOT_IMPLEMENTED**: 6
- **PARTIAL**: 2
- **REPORTED_UNREPRODUCED**: 7
- **VERIFIED_LOCAL_TEST**: 2
- **VERIFIED_PRODUCTION**: 1
- **VERIFIED_SOURCE**: 1

## Disposition entry criteria

- **VERIFIED_SOURCE** — The claim is directly supported by accessible primary source, but was not executed.
- **VERIFIED_LOCAL_TEST** — The claim was reproduced by executing a test/verifier in this isolated workspace.
- **VERIFIED_STAGING** — The claim was observed in a staging environment, not production.
- **VERIFIED_PRODUCTION** — The claim was observed on a live production deployment, with the exact deployment and time window recorded. Observation may still be operator-run.
- **INDEPENDENTLY_REPRODUCED** — A named external party reproduced it and published results.
- **PARTIAL** — Some required evidence exists; material parts are missing or only mocked/simulated.
- **REPORTED_UNREPRODUCED** — The operator reports a result; this audit did not reproduce it.
- **CONTRADICTED** — Primary evidence contradicts the claim.
- **NOT_ASSESSED** — The evidence or access needed to assess it was unavailable.
- **NOT_IMPLEMENTED** — No implementation was found.
- **NOT_APPLICABLE** — The claim does not apply to this system.
