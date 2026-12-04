# Prompt 4 Benchmark Report

Environment: Linux-7.0.0-34-generic-x86_64-with-glibc2.43 · Python 3.14.4 · single local process.
Method: warm-up 50; percentiles nearest-rank; no outliers excluded.

| Measurement | n | p50 ms | p95 ms | p99 ms |
|---|---|---|---|---|
| action proof verify (valid) | 2000 | 0.0013 | 0.0025 | 0.004 |
| action proof issue | 500 | 0.2995 | 0.3846 | 0.4773 |
| qc_ok reject path | 2000 | 0.0012 | 0.0013 | 0.0022 |
| mock E2E | 500 | 1.3015 | 2.2469 | 4.5157 |

Raw: `evidence/prompt4_benchmark_results.json`. **Microbenchmarks only**; no network, no consensus
round, not extrapolated to production capacity, no competitor baseline.
