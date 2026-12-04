# Gap Register (prioritized)

| Sev | Gap | Impact | Prerequisite |
|---|---|---|---|
| Critical | No independent review (C-015); contradictory banners (C-018) | trust/claim accuracy | external reviewer + homepage correction |
| Critical | Zero-valid-signature verifier defect (C-023) | historical proof integrity | production-affected determination |
| High | Soak not passed (C-009) | reliability claim unsupported | complete 72h run |
| High | Enforcement bypass not demonstrated (C-012) | boundary claim unsupported | isolated demo tenant + authorization |
| High | Test suite not reproducible (C-006) | implementation correctness unverifiable externally | source publication or independent run |
| High | 4 servers/4 regions contradicted (C-002) | placement claim false | corrected public wording |
| High | Live QC retrieval unavailable (C-004) | live crypto claim unverified | endpoint fix + retry |
| Medium | Performance claims unreproducible (C-013, C-014) | perf claims unsupported | public benchmark code/conditions |
| Medium | PyPI install contradicted (C-022) | developer usability | publish to PyPI or correct docs |
| Medium | 200/200 invariants contradicted (C-019) | formal claim false | remove/correct claim |
| Low | 1,686 atlas unreproduced (C-030) | IP breadth count unverified | re-run atlas builder |
