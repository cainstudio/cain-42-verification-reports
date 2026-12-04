# Prompt 3 Handoff

Generated for the Ironclad program. This file is written after the deterministic
build inputs are otherwise complete; rebuild the release ZIP after any edit.

## Highest-priority remaining tasks
1. **Deployment scope of the historical signature defect** — determine whether any live
   deployment ever ran the pre-fix verifier or action-proof path (currently
   HISTORICAL_SCOPE_UNRESOLVED).
2. **Public-claim correction** — apply the proposed wording in `PUBLIC_CLAIM_REMEDIATION.md`
   to the three homepages (requires explicit operator authorization; not deployed).
3. **Soak completion** — finish the 72h run and publish the verdict, or withdraw the claim.
4. **Enforcement bypass / E2E** — provision an isolated synthetic tenant and run the ten
   controlled tests under authorization.
5. **Test reproducibility** — publish the suite source or arrange an independent run.
6. **Catalog/atlas mapping** — map each catalog record and atlas mechanism to an
   implementation + test, or classify as marketing-only/planned.
7. **Live QC retrieval** — fix and re-test `/api/v1/live-cluster/qc/{seq}`.

## Artifacts produced by Prompt 2
- `registry/evidence.json`, `registry/catalog_index.json`, `registry/mechanism_index.json`,
  `registry/test_totals.json`
- `reports/CLAIM_TRACEABILITY.md`, `reports/UNSUPPORTED_CLAIMS.md`,
  `reports/CATALOG_COVERAGE.md`, `reports/INVENTION_ATLAS_COVERAGE.md`,
  `reports/PUBLIC_CLAIM_REMEDIATION.md`, `reports/PROMPT2_REMEDIATION_REPORT.md`,
  `reports/SECURITY_REGRESSION_RESULTS.md`, `reports/RELEASE_READINESS.md`,
  `reports/EXTERNAL_REVIEW_GUIDE.md`
- `tests/test_signature_regression.py` (14 tests)
- `releases/cain42-verification-ironclad-prompt2-2026.10.09.zip` (deterministic)

## Next safe remediation tasks (Prompt 3)
- Independently reproduce the signature regression suite from the release ZIP.
- Resolve catalog/atlas coverage to a per-record implementation map (bounded, deterministic).
- Determine whether the historical defect ever affected a deployed artifact.
