# Evolution 7 — Benchmark report

Command: `python3 scripts/sovereign/benchmark_e7.py --json reports/sovereign/evolution-07/benchmark_results.json`
Kind: local microbenchmarks and local end-to-end; single thread; not production. Host: Linux-7.0.0-38-generic-x86_64-with-glibc2.43, 6 CPUs, Python 3.14.4,
cryptography 46.0.5; load average at start 4.33, 5.22, 6.65
(the host also runs the live services, so results are noisy). Warm-up: 50 issues, 5 sandbox runs. Workload: `true` (boundary cost only).

| Stage | Samples | p50 µs | p90 µs | p99 µs | ops/s (1 thread, mean) | Errors |
|---|---|---|---|---|---|---|
| consume_durable_ledger | 2000 | 534.3 | 588.0 | 962.6 | 1,799.1 | 0 |
| end_to_end_execute_true | 100 | 65,059.4 | 68,728.9 | 71,404.9 | 15.3 | 0 |
| issue | 2000 | 248.9 | 303.9 | 1,495.4 | 3,355.1 | 0 |
| sandbox_true | 100 | 62,775.1 | 66,729.0 | 71,679.2 | 15.8 | 0 |
| verify_excluding_ledger | 2000 | 227.4 | 266.4 | 677.2 | 4,031.2 | 0 |

* `issue` = policy evaluation + envelope construction + structural validation + Ed25519 signature.
* `verify_excluding_ledger` = every TALOS check (structure, signature, time, identity, binding, request digest)
  with the ledger stubbed to answer instantly.
* `consume_durable_ledger` = the real single-transaction consumption on a WAL ledger with `synchronous=FULL`.
* `sandbox_true` = launching the sandbox, proving every control, running `true`, tearing down.
* `end_to_end_execute_true` = `TalosVerifyKernel.execute` (all of the above plus intent and outcome records).

**The sandbox is about 97% of the governed path.** Authorization (issue + verify + consume) costs about 1 ms;
launching a proven sandbox costs about 63 ms. Safe optimisation directions, none implemented: a pool of
pre-launched, pre-proven sandboxes per scope (must still prove controls before each delivery), and moving the
Landlock binding load out of the per-launch path.

## Comparison with Evolution 6

The Evolution 6 code was replaced in place, so its benchmark cannot be re-run on the same code. Its report gave
policy evaluation 29 µs, issuance 114 µs, verification 342 µs, ledger commit 56 µs, worker launch 57 ms (p50).
Differences explained by what is measured now: issuance adds strict validation of every field; the ledger
commit now writes the intent row and a hash-chained audit entry in the same `synchronous=FULL` transaction
(Evolution 6 measured an in-memory or lighter commit); the worker launch now proves 14 controls before
delivery, which Evolution 6 did not do. No security check was removed to improve a number.
