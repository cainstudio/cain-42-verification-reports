# PROJECT IRONCLAD — PROMPT 6: GATE-2 INFRASTRUCTURE EVIDENCE
## Empirical Forensic Audit of Consensus Failure Domains & Multi-Cloud Topology

**Audit Date:** October 10, 2026  
**Auditor:** Principal Distributed Systems & Infrastructure Security Engineer  
**Gate Target:** `GATE-2` (Multi-Cloud / Failure-Domain Isolation)  
**Evaluated Status:** **`BLOCKED`**  
**Production Ready:** **`false`**  

---

## 1. Executive Summary

GATE-2 mandates verifiable proof of physical failure-domain isolation across genuinely independent cloud infrastructure providers. Under the CAIN doctrine **"We are no longer self-attested"**, infrastructure independence cannot be declared through configuration files, JSON metadata, or single-provider multi-region arrangements.

This audit conducted live network probes, ASN lookups, routing inspections, and credential verifications. The physical findings prove:
1. **Multi-Cloud Topology (`AWS + GCP + Azure + Vultr`):** Formally documented in `deploy/multi-region/pbft_cluster_manifest.json` as **`DECLARED_NOT_PROVISIONED`**. No Terraform state (`terraform.tfstate`) exists. No cloud credentials (`AWS_ACCESS_KEY_ID`, `GOOGLE_APPLICATION_CREDENTIALS`, `ARM_CLIENT_ID`, `VULTR_API_KEY`) exist in the execution environment.
2. **Multi-Region WireGuard Mesh (`cain-mr-02`):** Actively established across 4 live hosts (Atlanta, Los Angeles, Miami, San Jose). However, **100% of these nodes belong to a single autonomous system: AS20473 (The Constant Company, LLC / Vultr)**.
3. **Local Docker Cluster:** 4 local validator containers (`cain-sbx-node-1` through `cain-sbx-node-4`) run concurrently on the primary host (`45.76.60.231`), sharing kernel, memory, network namespace, and physical host hardware.

**Conclusion:** GATE-2 **MUST REMAIN BLOCKED**. A single cloud provider outage affecting Vultr would compromise all live multi-region nodes. True cross-cloud resilience has not been provisioned.

---

## 2. Infrastructure Inventory & Topology Audit

### A. Provider Credential & Terraform State Audit

| Check | Path / Variable | Finding | Security Impact |
|:---|:---|:---:|:---|
| AWS Credentials | `AWS_ACCESS_KEY_ID` / `~/.aws` | **NOT PRESENT** | Cannot provision AWS validator |
| Google Cloud Credentials | `GOOGLE_APPLICATION_CREDENTIALS` / `~/.config/gcloud` | **NOT PRESENT** | Cannot provision GCP validator |
| Azure Credentials | `ARM_CLIENT_ID` / `~/.azure` | **NOT PRESENT** | Cannot provision Azure validator |
| Vultr API Key | `VULTR_API_KEY` | **NOT PRESENT** | Cannot provision dynamic Vultr hosts |
| Terraform State | `deploy/multi-region/terraform/terraform.tfstate` | **DOES NOT EXIST** | Terraform has never been applied |
| Manifest Declaration | `deploy/multi-region/pbft_cluster_manifest.json` | `DECLARED_NOT_PROVISIONED` | Publicly declared as unprovisioned |

### B. WireGuard Mesh Cryptographic Interface (`cain42`)

Inspection of live WireGuard interface via `wg show cain42`:
- **Interface Name:** `cain42`
- **Public Key:** `MFFrapYbUOquvVjWGpJrBic1EnJw+jDYw31QgBPfuUM=`
- **Listen Port:** `51820` (UDP)
- **Overlay Protocol:** ChaCha20-Poly1305 authenticated encryption

Live peer handshakes and transfer statistics:

| Peer Identity | Public Endpoint | Overlay IP | Latest Handshake | Data Transferred | Host Location |
|:---|:---|:---:|:---:|:---:|:---|
| Peer 1 (`vultr-lax-1`) | `45.76.169.191:51820` | `10.42.0.2`, `10.88.0.2` | < 2 min ago | 10.25 GiB recv / 4.47 GiB sent | Los Angeles, CA |
| Peer 2 (`vultr-mia-1`) | `207.246.66.130:51820` | `10.42.0.3`, `10.88.0.3` | < 2 min ago | 3.76 GiB recv / 2.60 GiB sent | Miami, FL |
| Peer 3 (`vultr-sjc-1`) | `149.28.193.50:51820` | `10.88.0.4` | < 2 min ago | 1.23 GiB recv / 1.29 GiB sent | Santa Clara, CA |
| Local Node (`vultr-atl-1`)| `45.76.60.231:51820` | `10.42.0.1`, `10.88.0.1` | Local | Local | Atlanta, GA |

---

## 3. Autonomous System (ASN) & Failure Domain Analysis

Public IP ownership was queried against WHOIS/IPinfo registries for every node in the mesh:

| Public IP | Organization / Autonomous System | City | State | Country | Cloud Provider |
|:---|:---|:---:|:---:|:---:|:---:|
| `45.76.60.231` | **AS20473 The Constant Company, LLC** | Atlanta | GA | US | Vultr |
| `45.76.169.191` | **AS20473 The Constant Company, LLC** | Los Angeles | CA | US | Vultr |
| `207.246.66.130` | **AS20473 The Constant Company, LLC** | Miami | FL | US | Vultr |
| `149.28.193.50` | **AS20473 The Constant Company, LLC** | Santa Clara | CA | US | Vultr |

### Failure Domain Analysis:
- **Cloud Provider Concentration:** 100% of nodes share the exact same provider (Vultr).
- **ASN Concentration:** 100% of nodes route through AS20473.
- **Correlated Failure Risk:** A billing disruption, credential compromise, hypervisor zero-day, BGP routing issue, or regional control-plane failure within Vultr can simultaneously compromise all 4 consensus validators.
- **Architecture Requirement:** The CAIN 7-moat and $1B architecture requirements dictate $N = 3f + 1 = 4$ validators distributed across **at least 3 independent cloud providers** (e.g. AWS, GCP, Azure).

---

## 4. Live Consensus Node Responses

Direct HTTP probes across the authenticated WireGuard overlay (`10.88.0.0/24`) verified that all 4 nodes are running the platform gateway service:

```
cain-mr2-node-1 (10.88.0.1:29811) -> OPEN | HTTP 200 {"status":"healthy","service":"platform-gateway"}
cain-mr2-node-2 (10.88.0.2:29812) -> OPEN | HTTP 200 {"status":"healthy","service":"platform-gateway"}
cain-mr2-node-3 (10.88.0.3:29813) -> OPEN | HTTP 200 {"status":"healthy","service":"platform-gateway"}
cain-mr2-node-4 (10.88.0.4:29814) -> OPEN | HTTP 200 {"status":"healthy","service":"platform-gateway"}
```

While cross-region network connectivity and node health are operational on Vultr, this satisfies **geographic multi-region latency distribution only**, not **cross-provider failure domain isolation**.

---

## 5. GATE-2 Acceptance Criteria Evaluation

| Criterion | Requirement | Empirical Result | Gate Status |
|:---|:---|:---:|:---:|
| Independent Cloud Providers | $\ge 3$ distinct cloud providers | 1 provider (Vultr only) | **FAILED** |
| Physical Failure Domains | Independent data center backbones & control planes | Shared AS20473 infrastructure | **FAILED** |
| Deployed Terraform Infrastructure | Real multi-cloud infrastructure provisioned | No tfstate; manifest declared only | **FAILED** |
| Overlay Network Mesh | Authenticated WireGuard ChaCha20-Poly1305 | Active across 4 Vultr hosts | **PASSED (PARTIAL)** |
| Single Provider Outage Immunity | Cluster survives complete shutdown of any 1 provider | Single provider shutdown halts cluster | **FAILED** |

**Authoritative Gate Verdict: `BLOCKED`**  
**Remediation Required:** Safe execution of multi-cloud provisioning using verified credentials across AWS, GCP, Azure, and Vultr.
