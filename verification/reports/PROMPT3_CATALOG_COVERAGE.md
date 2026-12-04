# Prompt 3 Catalog Coverage

- Catalog total: **8324**
- Security-critical domain records: **3346**
- Mapped in this pass: **400** (cap 400, deterministic: critical domains sorted by way_id)
- Classifications: {'TEST_REFERENCE_FOUND': 400}

Denominator is explicit: coverage is 400/3346 of critical-domain records and
400/8324 of the full catalog. `TEST_REFERENCE_FOUND` means a referenced
test file exists, **not** that the test was executed or passes.

## Atlas reconciliation

Docs state 1,686 (299+1095+292); the file contains 1680 (1680). Delta 6. Status: **UNRESOLVED** (no earlier atlas artifact retained). See `registry/atlas_reconciliation.json`.
