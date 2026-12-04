# CAIN-42 Multi-Cloud PBFT Deployment Runbook
**Document ID:** `PROMPT4-DEPLOYMENT-RUNBOOK`  
**Target Architecture:** Multi-Cloud BFT Consensus Mesh (AWS, GCP, Azure, Vultr)  
**Target Quorum:** $N=4, f=1, Q=3$  

---

## 1. Prerequisites

### 1.1 Tooling
- Terraform CLI $\ge 1.5.0$
- Python $\ge 3.10$ with `cryptography==46.0.5`
- WireGuard tools (`wg`, `wg-quick`)

### 1.2 Required Cloud Credentials
```bash
export AWS_ACCESS_KEY_ID="[AWS_KEY]"
export AWS_SECRET_ACCESS_KEY="[AWS_SECRET]"
export AWS_DEFAULT_REGION="us-east-1"

export GOOGLE_APPLICATION_CREDENTIALS="/etc/cain/gcp-credentials.json"
export GOOGLE_PROJECT="cain-production"

export ARM_CLIENT_ID="[AZURE_CLIENT_ID]"
export ARM_CLIENT_SECRET="[AZURE_CLIENT_SECRET]"
export ARM_TENANT_ID="[AZURE_TENANT_ID]"
export ARM_SUBSCRIPTION_ID="[AZURE_SUBSCRIPTION_ID]"

export VULTR_API_KEY="[VULTR_KEY]"
```

---

## 2. Infrastructure Provisioning

```bash
# 1. Navigate to multi-cloud IaC directory
cd deploy/multi-region/terraform

# 2. Validate configuration offline before provisioning
python3 ../validate_multicloud_config.py

# 3. Initialize Terraform providers (AWS, GCP, Azure, Vultr)
terraform init

# 4. Review deployment execution plan
terraform plan -out=tfplan-multicloud

# 5. Apply infrastructure provisioning
terraform apply tfplan-multicloud
```

---

## 3. Mesh & Node Bootstrapping

```bash
# 1. Generate WireGuard keys and configure mesh overlay (10.42.0.1 - 10.42.0.4)
bash ../wireguard/setup-mesh.sh --multicloud

# 2. Generate Ed25519 identity keypairs for each validator node
python3 -c "
import sys; sys.path.insert(0, 'cain/substrate')
from cain_cluster import generate_cluster_keys
generate_cluster_keys('deploy/multi-region/generated_keys')
"

# 3. Ship container images and start PBFT consensus service on port 8420
bash ../bootstrap_cluster.sh --config ../pbft_cluster_manifest.json
```

---

## 4. Operational Health & Outage Verification

```bash
# 1. Run multi-region verification probe
python3 ../pbft_multi_region_probe.py --cluster-id cain-mr-multicloud-01

# 2. Verify Quorum Certificate formation
curl -s http://10.42.0.1:8420/api/v1/cluster/status | jq '{agreement: .agreement, commit_index: .commit_index}'

# 3. Outage Drill: Terminate AWS Node 1 and observe 3-of-4 quorum continuation
aws ec2 stop-instances --instance-ids [NODE_1_ID]
curl -s http://10.42.0.2:8420/api/v1/cluster/status | jq '{can_reach_quorum: .can_reach_quorum, active_replicas: .replicas_reachable}'
# Expected: can_reach_quorum: true, active_replicas: 3
```

---

## 5. Rollback & Teardown

```bash
# In the event of provisioning failure or decommissioning:
terraform destroy -auto-approve
```
