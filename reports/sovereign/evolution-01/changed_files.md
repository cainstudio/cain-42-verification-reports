# Sovereign Evolution 1 — changed files

## Code and tests (session -46)

| Commit | File | Why |
|---|---|---|
| c0b6a64b | `cain/continuum/hosted_pipeline.py` | `SovereignProofActionStage`: pinned signer and nonce ledger are now required; arguments, agent, tenant, validity and nonce bindings are mandatory; the nonce is consumed last (namespaced `pca:`). `default_stages_v28` supplies a `NonceLedger`. `HostedPipelineMiddleware` strict mode now requires the proof stage's own ALLOW (D-S46-01..08). |
| c0b6a64b | `tests/test_sovereign_e1_hosted_proof_stage_fail_closed.py` (new) | 25 tests; 14 fail on 6cfa3b9e. |
| c0b6a64b | `tests/test_sovereign_proof_properties.py`, `tests/test_sovereign_differential.py` | Pin the signer and ledger where they build the stage (assertions unchanged); autouse fixture stops writes to the live `/root/.cain` decision ledger (D-S46-09). |
| 3eff02c2 | `cain/mcp_proxy.py` | Capability-token branch checks containment (quarantine / kill switch) before consuming the token (D-S46-10). +11 lines. |
| 3eff02c2 | `tests/test_sovereign_e1_mcpgate_capability_boundary.py` (new) | 5 tests + 2 strict xfails for open D-S46-11; 4 fail on 6cfa3b9e. |

## Reports (this folder)

`baseline.md`, `repository_inventory.json`, `threat_register.json`, `traceability_matrix.json`, `SECURITY_INVARIANTS.md`,
`schemas/*.schema.json`, `formal/authorization_model.py` + `formal/z3_results.json`, `repro/*.py`, `release_gate.json`,
`FINAL_REPORT.md`, `EVOLUTION-02-SPEC.md`, `evidence_manifest.json`, `KIT_SLOT.json`, this file.

## Peer changes included in the evidence (not written by -46)

| Commit | Session | Files |
|---|---|---|
| 3537d76e | -17 | `cain/cain_z3_verifygate.py`, `platform-gateway/cain_z3_verifygate.py`, `tests/test_sovereign_e1_verifygate_fail_closed.py` (D-S17-01..04) |
| a098fa61 | -17 | `platform-gateway/routers/continuum_verify.py`, `tests/test_sovereign_e1_continuum_run_operator_only.py` (D-S17-05) |
| e6978002, b2d91354 | -17 | `s17/findings.json`, `s17/notes.md` |

Nothing under `ihvrk/` (session -98) was written by -46. No live policy, key, or deployment was changed by -46.

## Deployment

Deployed by session -17 with owner approval: tag `deploy/20261012T034805Z` at `bf225092` (provenance `9eab7550`),
containing c0b6a64b and 3eff02c2. -46 verified read-only that blue `:8088` and green `:8098` both started after
3eff02c2 and that the on-disk `cain/mcp_proxy.py` and `cain/continuum/hosted_pipeline.py` equal `bf225092`.
