# Test-Total Reconciliation

| Figure | Commit | Scope | Passed | Skipped | Xfail | Failed | Disposition |
|---|---|---|---|---|---|---|---|
| 1,978 | 068b7983 (2026-09-28) | six named suites | 1,963 | 7 | 8 | 0 | REPORTED_UNREPRODUCED (C-006) |
| 1,857 | not published | six named suites | 1,842 | 7 | 8 | 0 | REPORTED_UNREPRODUCED (C-008) |
| 870 | 9baead0e (2026-09-26) | subset | 870 | 0 | 0 | 0 | CONTRADICTED/stale (C-007) |

Arithmetic: 1,963 + 7 + 8 = 1,978. The 7 skipped and 8 expected-failure outcomes are
exactly the 'remaining 15'. Skips are not passes; xfail are not passes. No run was
executed in this audit because the suite source is not public.
