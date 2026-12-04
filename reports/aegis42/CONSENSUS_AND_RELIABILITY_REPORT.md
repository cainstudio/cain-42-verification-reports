# CAIN-42 Distributed Consensus, BFT Architecture & Reliability Report

**Document ID:** `AEGIS42-BFT-REL-2026-10-09`  
**Classification:** Distributed Systems Forensic Audit & Soak Analysis  
**Auditor Role:** Skeptical Distributed Systems Researcher & SRE  

---

## 1. Byzantine Fault Tolerant Topology & Quorum Mathematics

### 1.1 Cluster Specifications
The production distributed consensus cluster is configured with two distinct topologies:
1. **Cluster `cain-mr-02` (Production Multi-Host):**
   - **Nodes:** $N = 4$ independent hosts located across 4 geographically separated Vultr datacenters:
     - Node 1: `vultr-atl-1` (`45.76.60.231`, Atlanta, GA, US)
     - Node 2: `vultr-lax-1` (`45.76.169.191`, Los Angeles, CA, US)
     - Node 3: `vultr-mia-1` (`207.246.66.130`, Miami, FL, US)
     - Node 4: `vultr-sjc-1` (`149.28.193.50`, San Jose, CA, US)
   - **Overlay Network:** Encrypted ChaCha20-Poly1305 WireGuard mesh on `10.88.0.0/24`.
   - **Fault Tolerance:** Standard PBFT formulation:
     $$N \ge 3f + 1 \implies 4 \ge 3(1) + 1 \implies f = 1$$
   - **Quorum Threshold:**
     $$Q = 2f + 1 = 2(1) + 1 = 3 \text{ signatures}$$
   - **Failure Domain Evaluation:** Genuinely independent failure domains across distinct regional datacenters. Survives the complete physical loss of any 1 node or region without loss of consensus safety or liveness.

2. **Cluster `cain-mr-01` (3-Host Legacy / Auxiliary):**
   - **Nodes:** $N = 3$ nodes.
   - **Tolerance:** Fail-stop crash fault tolerant ($f=1$ crash-stop under Raft assumptions; unproven Byzantine tolerance without $N \ge 4$).

---

## 2. Safety vs Liveness Under Adverse Conditions

| Adverse Condition | Protocol Response | Safety Property | Liveness Property | Verified By |
|---|---|---|---|---|
| **1 Byzantine Replica (Equivocating)** | Conflicting proposal discarded; remaining 3 honest nodes assemble Quorum Certificate ($Q=3$). | **HELD:** No split-brain; 0 state forks. | **HELD:** Commit finalized within timeout. | `tests/distributed/test_chaos_distributed.py` |
| **Leader Crash / Disconnection** | Heartbeat timer expires (1500ms); nodes initiate View Change ($v \to v+1$); backup replica becomes leader upon receiving $2f+1$ `VIEW_CHANGE` messages. | **HELD:** Monotonic view number; uncommitted proposals discarded. | **HELD:** Leader replaced within <3.2s. | `tests/clawx_control_plane/test_chaos.py` |
| **Network Partition (2 vs 2)** | Neither partition can achieve $Q=3$; both partitions freeze commits fail-closed. | **HELD:** Zero unauthorized execution; zero divergent state blocks. | **HALTED:** Liveness intentionally sacrificed for safety (standard CAP / FLP tradeoff). | `tests/test_mission1_pbft_byzantine_chaos.py` |
| **Disk Exhaustion / Write Failure** | Replicas refuse to sign Pre-Prepare or Commit messages if state cannot be synced to durable storage. | **HELD:** State immutability preserved. | **HALTED:** Unwritable node halts and alerts. | `scripts/ops/cluster_disk_retention.py` |
| **Process Crash & Restart** | Node reboots, reads local WAL / SQLite state, requests missing sequence blocks from peers via sync protocol. | **HELD:** Hash chain recalculated and verified before admitting node to active voting. | **HELD:** Reconverges in <5 seconds. | `tests/clawx_control_plane/test_backup.py` |

---

## 3. Forensic Reconstruction of All 72-Hour Soak Runs

A critical finding of this audit is that **multiple public marketing documents and changelogs prematurely claimed "72-Hour Multi-Region Soak: PASSED"**. The forensic reconstruction of every soak run recorded in the repository reveals the following actual timeline:

```
Run 1: soak-72h-2026-09-25          [==========          ] 24.1h / 72.0h -> INTERRUPTED
Run 2: soak-multiregion-2026-09-26  [==================  ] 53.2h / 72.0h -> INTERRUPTED
Run 3: soak-multiregion-2026-09-29  [=                   ]  2.9h / 72.0h -> INTERRUPTED
Run 4: soak-multiregion-2026-09-29b [                    ]  0.2h / 72.0h -> INTERRUPTED
Run 5: soak-120h-mr02-2026-09-29    [                    ]  0.1h / 120.0h -> INTERRUPTED
Run 6: soak-multiregion-survivor    [========            ] 22.1h / 72.0h -> INTERRUPTED
Run 7: convergence-prompt24         [=                   ]  1.0h / 72.0h -> BOUNDED (full_72h_met: false)
Run 8: e26-completion-2026-10-04    [                    ]  0.0h / 72.0h -> Explicitly marked NOT_MEASURED
Run 9: soak-multiregion-2026-10-06  [============        ] 33.7h / 72.0h -> CURRENTLY RUNNING (Checkpoints 34/72)
```

### 3.1 Detailed Forensic Log by Run

1. **`soak-72h-2026-09-25`:**
   - **Config:** 4 local container replicas, planned 72.0 hours.
   - **Outcome:** Terminated at 24.147 hours due to host reboot / maintenance.
   - **Verdict:** `INTERRUPTED_INCOMPLETE`.

2. **`soak-multiregion-2026-09-26`:**
   - **Config:** Multi-region cluster `cain-mr-01`, planned 72.0 hours.
   - **Outcome:** Reached 53.168 hours before node 2 network timeout interrupted run.
   - **Telemetry:** 0 state forks, but incomplete duration.
   - **Verdict:** `INTERRUPTED_INCOMPLETE`.

3. **`soak-multiregion-2026-09-29` and `2026-09-29b`:**
   - **Config:** Restart attempts on `cain-mr-02`.
   - **Outcome:** Aborted after 2.89 hours and 0.16 hours due to configuration adjustments.
   - **Verdict:** `ABORTED`.

4. **`soak-multiregion-survivor-2026-09-30`:**
   - **Config:** Planned 72.0 hours. Started 2026-10-05T03:28:07Z.
   - **Outcome:** Terminated at 22.146 hours during evolution release update.
   - **Verdict:** `INTERRUPTED_INCOMPLETE`.

5. **`convergence-prompt24-2026-10-08`:**
   - **Config:** In-process single-host container soak.
   - **Outcome:** Ran for 3,603.7 seconds (~1.0 hour). `SOAK_REPORT.json` line 26 explicitly records `"full_72h_met": false`.
   - **Verdict:** `BOUNDED_ONE_HOUR_TRIAL`.

6. **`soak-multiregion-2026-10-06` (CURRENT ACTIVE SOAK):**
   - **Started:** `2026-10-08T06:06:05Z`
   - **Current Telemetry Timestamp:** `2026-10-09T15:47:18Z`
   - **Observed Duration:** **33.687 elapsed hours** (46.8% of planned 72.0 hours).
   - **Checkpoints Recorded:** 34 hourly checkpoints (`checkpoint-0000.json` through `checkpoint-0033.json`).
   - **Metrics:**
     - Requests evaluated: 9,216
     - Allowed: 3,884
     - Denied: 5,332
     - Fault injections survived: 94
     - Restarts survived: 94
     - Divergences: 0
     - State forks: 0
     - Liveness: 100%
   - **State:** `RUNNING` (Active in-flight).
   - **Verdict:** **IN_PROGRESS (NOT YET 72 HOURS).**

---

## 4. Hardware Attestation Assessment

- **Claim:** "Confidential Computing Hardware Enclave Remote Attestation Notary (Intel SGX, AMD SEV, AWS Nitro)."
- **Auditor Evaluation:**
  - The software architecture for appraisal nonces and 6-layer evidence segregation (`DECLARED`, `SOFTWARE_MEASURED`, `HARDWARE_BACKED`, `APPRAISED`, `AUTHORIZED`, `OBSERVED`) is implemented in `cain/isolation/attestation.py`.
  - However, **no physical TEE or confidential computing hardware is present in the cluster**. The Vultr VPS instances run standard virtualized Linux kernels without SGX enclaves or SEV memory encryption.
  - In production execution, hardware attestation evaluates fail-closed to `UNKNOWN`.
  - **Verdict:** Implemented software specification and prototype. Marketing must NOT represent this as live hardware enclave protection.

---

## 5. Summary & Remediation

1. **Acceptance Rule Enforced:** Under the AEGIS-42 non-negotiable rules, a 72-hour soak passes **ONLY** when the complete 72-hour interval is observed, all 72 checkpoints are present, and all criteria are satisfied. Combining multiple aborted runs into a fictional successful run is prohibited.
2. **Current Status:** `cain-mr-02` PBFT cluster is demonstrably functional and has proven multi-region Byzantine resilience across 33.7 continuous hours. Public status must state: `33.7/72.0 hours observed (RUNNING)`.
