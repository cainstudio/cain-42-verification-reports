# GATE-2 BLOCKER REPORT
## Multi-Cloud Infrastructure Prerequisites & Safe Path to Gate Closure

**Status:** `BLOCKED` (Fail-Closed)  
**Target Release Candidate:** `6ffbe2e06c1fed431832267c8b58e8f12665797d`  
**System Identity:** CAIN-42 Trust Fabric  

---

## 1. Exact Missing Prerequisites

To satisfy GATE-2 without simulation or paper passes, the following external physical prerequisites are required:

1. **Cloud Provider API Credentials:**
   - **AWS:** Access Key ID & Secret Access Key with permissions to provision EC2 instances, VPC peering, and Security Groups in `us-east-1`.
   - **Google Cloud:** Service Account JSON key with Compute Admin permissions in `europe-west1`.
   - **Microsoft Azure:** Subscription ID, Tenant ID, and Service Principal credentials with Contributor role in `centralus`.
   - **Vultr:** API Key with permission to provision instances in `sjc`.

2. **Allocated Cloud Compute Budget:**
   - Minimum 4 dedicated micro/small instances (1 per cloud provider) for continuous consensus validator execution.

3. **Provider Quotas & Approvals:**
   - Egress port 51820 (UDP) inbound/outbound authorization across security groups in AWS, GCP, and Azure.

---

## 2. Configuration Evidence

1. **Terraform IaC Configurations:**
   - `deploy/multi-region/terraform/main.tf` defines the multi-provider topology.
   - `deploy/multi-region/terraform/multicloud_mesh.tf` defines the overlay mesh topology.
   - Currently, `deploy/multi-region/terraform/terraform.tfstate` does not exist because credentials have never been supplied to execute `terraform apply`.

2. **Manifest Declaration:**
   - `deploy/multi-region/pbft_cluster_manifest.json` transparently documents:
     ```json
     "deployment_status": {
       "state": "DECLARED_NOT_PROVISIONED",
       "note": "Intended topology only. deploy/multi-region/terraform has never been applied (no tfstate) and no validator in this manifest exists."
     }
     ```

---

## 3. Safe Next Actions for Infrastructure Operators

1. **Step 1 — Secure Credential Ingestion:**
   - Configure AWS, GCP, Azure, and Vultr IAM roles with least-privilege scoping.
   - Inject credentials into local environment or CI/CD secrets store.

2. **Step 2 — Terraform Plan & Review:**
   - Run `terraform init` and `terraform plan -out=tfplan`.
   - Conduct peer review of proposed VPCs, security groups, and public IP allocations.

3. **Step 3 — Provisioning & WireGuard Key Exchange:**
   - Execute `terraform apply tfplan`.
   - Run `deploy/multi-region/wireguard/setup-mesh.sh` to generate mutual ChaCha20-Poly1305 keypairs.

4. **Step 4 — Consensus Deployment & Multi-Cloud Health Check:**
   - Deploy validator containers with pinned Ed25519 node identities.
   - Run `tests/test_multi_region_pbft.py` to confirm cross-cloud PBFT quorum.

---

## 4. Remaining Acceptance Tests to Unblock GATE-2

Once the infrastructure is provisioned, the following live tests must execute to close the gate:
- [ ] Fault injection: Terminate AWS node; confirm PBFT quorum committed height advances ($Q = 3/4$).
- [ ] Fault injection: Isolate GCP node; confirm zero conflicting proposals or split-brain states.
- [ ] Network partition test: Simulate transatlantic latency spike; confirm view-change stability.
- [ ] Monotonic ledger sync: Recover stopped node; confirm catch-up via Merkle proof sync.
