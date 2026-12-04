# CAIN-42 Verification Infrastructure (Project Ironclad)

Machine-checkable evidence foundation for the CAIN-42 ecosystem. This is a
**bounded baseline**, not a verification of the ecosystem.

## Layout
- `registry/claims.json` — canonical claim registry with explicit dispositions.
- `registry/products.json`, `components.json`, `deployments.json`.
- `schemas/claim.schema.json`, `schemas/evidence.schema.json`.
- `reports/` — baseline, claim inventory, gap register, test reconciliation, reproducibility.
- `evidence/manifest.json` — hashes of referenced evidence artifacts.
- `scripts/validate_registry.py`, `scripts/verify_manifest.py`, `scripts/reconcile_test_results.py`.
- `tests/` — tests for this infrastructure.
- `baseline/` — the preserved original verification kit (byte-for-byte).

## Dispositions (entry criteria)
See `reports/CLAIM_INVENTORY.md`. In short: `VERIFIED_LOCAL_TEST` requires local
execution in this workspace; `VERIFIED_PRODUCTION` requires a live observation with
deployment and time window recorded; `REPORTED_UNREPRODUCED` is operator-reported and
not reproduced; `CONTRADICTED` means primary evidence contradicts the claim;
`NOT_ASSESSED` means the evidence/access was unavailable; `NOT_IMPLEMENTED` means no
implementation was found. Never use one generic PASS.

## Run
```
python3 scripts/ironclad/build_baseline.py
python3 verification/scripts/validate_registry.py
python3 verification/scripts/verify_manifest.py
python3 verification/scripts/reconcile_test_results.py
python3 -m pytest verification/tests -q
```

## Guarantees
Validators fail closed: missing evidence, invalid schemas, unknown dependencies and
inconsistent totals are failures, never passes. No reviewer identity, deployment,
signature or test result is fabricated. Independent review count: 0.
