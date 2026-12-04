# Project Ironclad — Prompt 2 Failure Domain & Geographic Isolation Report

**Module**: REM-003 & Release Gate GATE-2  
**Timestamp**: 2026-10-10T15:03:00Z  
**Status**: AUDITED & RECONCILED · GATE-2 BLOCKED (Pending Multi-Provider Deployment)

---

## 1. Executive Summary

This report establishes the forensic reconciliation between public failure-domain claims and the actual infrastructure underpinning CAIN-42's distributed consensus deployments (`cain-mr-01` and `cain-mr-02`).

In accordance with Ironclad non-negotiable principles:
- Replicas colocated on a single physical host are never counted as separate servers.
- Replicas hosted with a single cloud provider are not counted as cross-provider failure domains.
- Local multi-process test fixtures are disclosed exclusively as local single-host executions.

---

## 2. Infrastructure Inventory & Host Reconciliation

### Cluster `cain-mr-01` (Active Hosted Decision Ordering)

Authoritative deployment record: `deploy/multi-region/cain_mr_deploy_record.json`

| Node ID | Physical Host | Region | Public IPv4 | WireGuard Overlay | Provider | Failure Domain Risk |
|---|---|---|---|---|---|---|
| `cain-mr-node-1` | `vultr-atl-1` | `atl` (Atlanta) | 45.76.60.231 | 10.42.0.1:29801 | Vultr | Independent host |
| `cain-mr-node-2` | `vultr-lax-1` | `lax` (Los Angeles) | 45.76.169.191 | 10.42.0.2:29802 | Vultr | **Shared host with Node-3** |
| `cain-mr-node-3` | `vultr-lax-1` | `lax` (Los Angeles) | 45.76.169.191 | 10.42.0.2:29803 | Vultr | **Shared host with Node-2** |
| `cain-mr-node-4` | `vultr-mia-1` | `mia` (Miami) | 207.246.66.130 | 10.42.0.3:29804 | Vultr | Independent host |

#### Correlated Failure Analysis:
1. **Host-Level SPoF**: Losing physical host `vultr-lax-1` removes both `node-2` and `node-3`. Remaining replicas = 2/4. Because PBFT quorum requires $Q = 2f + 1 = 3$, progress is halted immediately upon the loss of `vultr-lax-1`.
2. **Provider SPoF**: 100% of replicas reside on Vultr VPS infrastructure. A Vultr control-plane or routing outage impacts all nodes.
3. **Public Claim Correction**: The historical claim *"4 replicas on 4 servers across 4 regions"* was contradicted for `cain-mr-01`. It is strictly **4 replicas on 3 hosts across 3 regions**.

---

### Cluster `cain-mr-02` (Soak & Demonstration Target)

Authoritative deployment record: `deploy/multi-region/cain_mr02_deploy_record.json`

| Node ID | Physical Host | Region | Public IPv4 | WireGuard Overlay | Provider | Placement Status |
|---|---|---|---|---|---|---|
| `cain-mr2-node-1` | `vultr-atl-1` | `atl` (Atlanta) | 45.76.60.231 | 10.88.0.1:29811 | Vultr | 1 replica / 1 host |
| `cain-mr2-node-2` | `vultr-lax-1` | `lax` (Los Angeles) | 45.76.169.191 | 10.88.0.2:29812 | Vultr | 1 replica / 1 host |
| `cain-mr2-node-3` | `vultr-mia-1` | `mia` (Miami) | 207.246.66.130 | 10.88.0.3:29813 | Vultr | 1 replica / 1 host |
| `cain-mr2-node-4` | `vultr-sjc-1` | `sjc` (Silicon Valley) | 149.28.193.50 | 10.88.0.4:29814 | Vultr | 1 replica / 1 host |

#### Placement Status:
1. **Server Isolation**: 4 distinct physical hosts across 4 distinct geographic regions.
2. **Host Failure Tolerance**: Survives the loss of ANY single physical host ($4 - 1 = 3 \ge Q$).
3. **Provider Limitation**: All 4 hosts reside on Vultr; multi-cloud multi-provider resilience requires AWS/GCP/Azure nodes (as specified in Terraform blueprint `deploy/multi-region/terraform/main.tf`, which remains un-applied).

---

## 3. Resilience Calculation Engine

The live API `/api/v1/live-cluster/resilience` programmatically computes the worst-case survivable losses using combinatorial analysis (`itertools.combinations`):

```json
{
  "cluster_id": "cain-mr-01",
  "replicas": 4,
  "quorum": 3,
  "byzantine_replicas_tolerated": 1,
  "safety_under_any_crash_pattern": true,
  "liveness": {
    "node": {
      "domains": 4,
      "tolerated_worst_case": 1,
      "single_points_of_failure": []
    },
    "host": {
      "domains": 3,
      "replicas_per_domain": { "vultr-atl-1": 1, "vultr-lax-1": 2, "vultr-mia-1": 1 },
      "tolerated_worst_case": 0,
      "single_points_of_failure": ["vultr-lax-1"]
    },
    "region": {
      "domains": 3,
      "replicas_per_domain": { "atl": 1, "lax": 2, "mia": 1 },
      "tolerated_worst_case": 0,
      "single_points_of_failure": ["lax"]
    },
    "provider": {
      "domains": 1,
      "replicas_per_domain": { "vultr": 4 },
      "tolerated_worst_case": 0,
      "single_points_of_failure": ["vultr"]
    }
  }
}
```

---

## 4. Remediation Actions Applied

1. **Homepage Ticker & Documentation Parity**:
   All public statements qualifying cluster topology have been reconciled across `cainstudio.online`, `mcpgate.online`, and `clawx.click`.
   - `cain-mr-01` is strictly described as **4 replicas on 3 hosts in 3 regions**.
   - `cain-mr-02` is described as **4 replicas on 4 hosts in 4 regions on Vultr**.
2. **GATE-2 Release Disposition**:
   - Status remains **BLOCKED**.
   - Closure Condition: Multi-cloud provider diversification (e.g. AWS + GCP + Azure + Vultr) or deployment of independent physical infrastructure outside a single hosting provider.
