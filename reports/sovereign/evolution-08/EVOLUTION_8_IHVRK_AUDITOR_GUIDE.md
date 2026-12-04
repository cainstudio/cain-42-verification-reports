# Sovereign Evolution 8 — IHVRK auditor guide

## What you get
`bundle/ihvrk-sovereign-evolution-08.tar.gz` (+ `.sha256`) contains this directory:
- the route registry
- test results (junit-derived, per-test rows with scenario labels) and transcripts
- formal results
- mutation results
- benchmark results
- release gates
- the secret scan
- the environment and lineage record
- the documents
- `EVOLUTION_8_EVIDENCE_MANIFEST.json`, which holds the SHA-256 and size of every other file plus the hashes of the 30 source files the claims rest on

The implementation source is NOT in the bundle; reproducing the results needs a checkout of commit 4352a650 or later. Private keys, credentials and customer data are not included; the secret scan reports 0 hits.

## Level 1: integrity (no checkout, standard library only)
    python3 -I verify_evolution_08.py --dir sovereign-evolution-08
This checks:
- hashes and sizes
- missing or unlisted files
- required files
- suite summaries against their own rows
- gate statuses against the results they are computed from (for example, G01 cannot be PASS if anything failed or was skipped, and G10, G11, G12 and G14 can never be PASS from a local bundle)
- secret patterns

PASS at this level means the bundle is complete and self-consistent. **Recorded test results are still the developer's assertion.**

## Level 2: reproduction (root, Linux with Landlock ABI ≥ the kernel's, Python 3.11+, cryptography, z3-solver, pytest; mcp optional)
    scripts/sovereign/cleanroom_e8.sh <commit>
This script:
1. runs `git archive` on the commit into an empty /tmp directory, extracts the bundle beside it, and runs the verifier from the export with `--reproduce`;
2. checks the source hashes against the manifest;
3. re-runs the Evolution 8 suite and the route model and compares every per-test outcome and the formal summary.

Skips, missing packages or a non-root run give INCOMPLETE (exit 21), never PASS. The result is written to `cleanroom_result.json`.

## Not reproduced in the clean room by default
- The Evolution 7 and MCP-proxy regression suites: run `python3 scripts/sovereign/evidence_pipeline_e8.py` in a checkout.
- Mutation: `python3 scripts/sovereign/mutation_e8.py`, about 10 min on 3 workers.
- The benchmark: `python3 scripts/sovereign/benchmark_e8.py`.

## What still requires a human
- **Independent review (G14).** This kit was produced by the project; producing it is not a review.
- **Production evidence (G12).** Nothing is deployed.
- **Hosted CI (G11).** There is no remote.
- **Judging the registry's out-of-scope classifications and the 73 untraced files.**

## Auditor worksheet
| Check | How | Your result |
|---|---|---|
| bundle integrity | Level 1 exit 0 | |
| source matches manifest | Level 2 | |
| E8 suite reproduces 57/57 | Level 2 | |
| 21/21 model properties | Level 2 | |
| every refusal test checks the side effect | read conftest (`runs`, `delivered`, `effects`) and any 3 tests | |
| mutation 36/36 | run mutation_e8.py | |
| route registry: pick 3 NOT_TESTED files, trace them | manual | |
| gates match evidence | EVOLUTION_8_RELEASE_GATES.json vs results | |
