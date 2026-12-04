# Evolution 7 — deliverables index

The brief "Operation Verifiable Sovereignty" names deliverables `EVOLUTION_7_*`. The repository's convention
(Evolutions 1–6) is a folder per evolution with plain names, and the first Evolution 7 brief asked for those
names. To keep one source of truth, each requested deliverable maps to one artifact here; only the artifacts
that did not exist under another name carry the `EVOLUTION_7_` prefix.

| Requested deliverable | Artifact in this folder |
|---|---|
| EVOLUTION_7_EXECUTIVE_REPORT.md | `FINAL_REPORT.md` |
| EVOLUTION_7_BASELINE.md | `BASELINE_RECONCILIATION.md`, `baseline.json` |
| EVOLUTION_7_THREAT_MODEL.md | `THREAT_MODEL.md` |
| EVOLUTION_7_IMPLEMENTATION_TO_CLAIM_GRAPH.json | `EVOLUTION_7_IMPLEMENTATION_TO_CLAIM_GRAPH.json` (also `claim_evidence_matrix.json`) |
| EVOLUTION_7_SECURITY_GAP_REGISTER.json | `EVOLUTION_7_SECURITY_GAP_REGISTER.json` (prose: `RESIDUAL_RISKS.md`) |
| EVOLUTION_7_TEST_RESULTS.json | `test_results.json`, `mutation_results.json`, `ADVERSARIAL_RESULTS.md` |
| EVOLUTION_7_FORMAL_ASSURANCE.md | `FORMAL_VERIFICATION.md`, `formal_results.json` |
| EVOLUTION_7_CONTAINMENT_REPORT.md | `WORKER_ISOLATION_REVIEW.md`, `ENFORCEMENT_COVERAGE.md`, `enforcement_inventory.json` |
| EVOLUTION_7_JIT_PROTOCOL.md | `JIT_PROTOCOL_REVIEW.md`, `REPLAY_LEDGER_REVIEW.md` |
| EVOLUTION_7_IHVRK_AUDITOR_GUIDE.md | `IHVRK_REPRODUCTION.md`, `TRUST_MODEL.md` |
| EVOLUTION_7_EVIDENCE_MANIFEST.json | `manifest.json`, `evidence_index.json` (the manifest does not hash itself; its hash is in `bundle/seal_record.json`) |
| EVOLUTION_7_RELEASE_GATES.json | `release_gate.json`, `RELEASE_GATE.md` |
| EVOLUTION_7_IP_INVENTION_LEDGER.md | `EVOLUTION_7_IP_INVENTION_LEDGER.md` |
| EVOLUTION_7_BENCHMARK_REPORT.md | `EVOLUTION_7_BENCHMARK_REPORT.md`, `benchmark_results.json` |
| Reproducible verification script | `verify_evolution_07.py` (bundle); `scripts/sovereign/evidence_pipeline_e7.py` (source, private) |
| Clean-room auditor bundle | `bundle/ihvrk-sovereign-evolution-07.tar.gz` |
| Implementation and tests of the strongest improvement | `cain/talos/talos_sandbox_launcher.py`, `talos_worker.py`, `talos_gate_service.py`; `tests/sovereign/evolution_07/` (private source; hashes in `baseline.json`) |
| Migration and rollback plan | `EVOLUTION_7_MIGRATION_AND_ROLLBACK.md` |
| Production path evidence | `production_path.json` |

Gate numbering: the 14 gates in `release_gate.json` follow the first brief. The second brief's list maps as:
local verification = G01–G02, security test coverage = G07, formal = G06, traceability =
`EVOLUTION_7_IMPLEMENTATION_TO_CLAIM_GRAPH.json`, worker containment = G04 (+G03), JIT correctness = G01,
replay/revocation = G05, IHVRK = G08–G09, cross-site = G10, hosted CI = G11, live routing = G12,
hardware attestation = G13, independent review = G14, production operational readiness = the production
release gate (BLOCKED).
