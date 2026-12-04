# PERFORMANCE & RELIABILITY BENCHMARK REPORT
## Project Sovereign — CAIN-42 × TALOS × IHVRK
### Evolution 6: Operation Absolute Sovereign

**Harness:** [`scripts/sovereign/benchmark_e6.py`](file:///root/cain-studio-platform/scripts/sovereign/benchmark_e6.py)  
**Measured Timestamp:** `2026-10-12T06:48:23Z`  
**Host Architecture:** Linux 7.0.0-38-generic x86_64  
**Python Runtime:** Python 3.14.4  

---

### Latency Percentiles & Operations/Sec

| Operation Stage | Samples | p50 (Median) | p90 | p99 | Min | Max | Throughput (p50) |
|---|---|---|---|---|---|---|---|
| **1. CAIN JIT Policy Evaluation** | 1,000 | **29.34 µs** | 30.98 µs | 42.59 µs | 28.60 µs | 307.94 µs | **34,083.2 ops/s** |
| **2. Envelope Issuance (RFC 8785 + Ed25519)** | 1,000 | **114.36 µs** | 126.49 µs | 234.44 µs | 110.93 µs | 367.12 µs | **8,744.3 ops/s** |
| **3. TALOS Independent Verification** | 1,000 | **342.04 µs** | 355.27 µs | 459.95 µs | 320.22 µs | 689.44 µs | **2,923.6 ops/s** |
| **4. Durable Ledger WAL Commit** | 500 | **55.66 µs** | 68.41 µs | 85.69 µs | 53.87 µs | 120.39 µs | **17,966.2 ops/s** |
| **5. Governed Worker Launch (Landlock ABI 8)** | 30 | **56.74 ms** | 59.81 ms | 60.47 ms | 52.75 ms | 60.47 ms | **17.6 ops/s** |

---

### Analysis & Separation of Concerns

1. **Microsecond Policy & Token Path:**
   - Pure cryptographic envelope evaluation and token issuance operates in **sub-120 microseconds**, allowing high-frequency agent tool authorization without pipeline bottlenecks.
2. **Sub-Millisecond Verification & Nonce Durability:**
   - TALOS independent cryptographic signature check and durable SQLite WAL nonce consumption completes in **~400 microseconds combined**.
3. **OS-Level Isolation Overhead:**
   - Full process-isolated worker execution (creating a fresh Python process, applying Landlock ABI 8 filesystem rules, disabling TCP sockets, applying `PR_SET_NO_NEW_PRIVS`, setting `RLIMIT_AS`, executing the tool, and communicating over stdin/stdout JSON IPC) incurs **~56 milliseconds** of operating-system spawn latency.
   - This overhead represents genuine operating-system boundary enforcement separating untrusted tool execution from gateway memory.
