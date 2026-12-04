# Sovereign Evolution 8 — Benchmark

`python3 scripts/sovereign/benchmark_e8.py --n 200 --json benchmark_results.json` (root). This is a synthetic, local,
sequential run on the production VPS (6 CPUs, Linux 7.0.0-38, Python 3.14.4, SQLite 3.46.1) under its normal load.
There were 200 samples per measurement and 10 warm-up runs, with 0 errors. It is not a deployment measurement.

Every end-to-end sample keeps every control turned on:
- MCPGate decision and capability
- SO_PEERCRED checks on both ends
- schema check
- registry digest
- JIT policy and Ed25519 sign
- the 34 kernel checks and Ed25519 verify
- SQLite synchronous=FULL consume
- intent record
- measured sandbox handshake
- outcome record

| Stage | p50 ms | p90 ms | p99 ms | throughput /s |
|---|---|---|---|---|
| MCP request parse | 0.002 | 0.002 | 0.004 | — |
| MCPGate decision + single-use capability | 0.41 | 0.45 | 0.46 | 2,421 |
| tool + policy resolution | 0.004 | 0.004 | 0.006 | — |
| JIT decision + Ed25519 sign | 0.31 | 0.34 | 0.40 | 3,142 |
| TALOS verify + durable ledger consume | 1.43 | 1.60 | 1.93 | 682 |
| gate IPC round trip (status) | 2.86 | 3.65 | 9.67 | 319 |
| tools/list through the gate | 0.39 | 1.70 | 3.97 | 1,341 |
| worker launch + containment handshake + tool | 63.3 | 70.3 | 96.5 | — |
| **gate mcp_call end to end** | **67.5** | **74.7** | **138.3** | **14.3** |
| MCP stdio tools/call through TALOS (mean = wall / n) | mean 79.7 | | | 12.6 |
| legacy route: same call to a long-lived child, no TALOS | mean 0.83 | | | 1,201 |

## What this means

- About 94% of a governed call is starting the worker and proving its sandbox: the new namespaces, Landlock, seccomp, the denial self-tests and a fresh interpreter.
- The cryptography and the ledger take about 2 ms together.
- The governed route is roughly 95 times slower than the legacy route on this trivial tool. The legacy route runs every call in one unsandboxed, long-lived process with no TALOS check, so the two routes do not buy the same thing.
- Evolution 7's figures timed a pytest run, which is a different operation, so the two sets of numbers are not compared.

## Safe optimisation, not done

A pre-forked worker pool could hide interpreter start-up. It has to preserve three properties:
1. Each request gets a fresh process and namespace set.
2. No state carries over between requests.
3. The containment handshake is still measured per request.

None of that was implemented or measured here, and no security control was removed to speed anything up.
