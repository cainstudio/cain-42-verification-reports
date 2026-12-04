# PROJECT IRONCLAD — PROMPT 7
## Independent Human Auditor Guide: Zero-Trust Verification in 5 Minutes

**Target Audience:** Independent security auditors, enterprise procurement evaluators, cryptographers, regulators, and AI safety researchers.  
**Objective:** Reproduce all 48 cryptographic, consensus, boundary enforcement, and gate verification checks on your own local workstation with zero trust, zero accounts, and zero network egress.  

---

### Step 1: Download & Verify the Offline Package Digest

Download the authoritative verification package directly from the hosted repository or via curl:

```bash
# 1. Download verification package
curl -sSL https://cainstudio.online/evidence/verify/cain42-verify.zip -o cain42-verify.zip

# 2. Verify exact SHA-256 cryptographic digest
echo "521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae  cain42-verify.zip" | sha256sum -c -
```

**Expected Result:**
```
cain42-verify.zip: OK
```
*Security Invariant:* If the hash does not match, stop immediately. Do not extract or execute.

---

### Step 2: Extract to an Isolated Clean-Room Directory

Extract the package into a newly created temporary directory without environment inheritance:

```bash
mkdir -p ./cain42-audit-workspace
unzip -q cain42-verify.zip -d ./cain42-audit-workspace
cd ./cain42-audit-workspace
ls -la
```

**Contents Inventory:**
- `verify.py`: Standalone zero-dependency Python 3 verification script.
- `manifest.json` & `manifest.json.sig`: Canonical RFC 8785 manifest and detached Ed25519 signature.
- `trust_anchors.json`: Root Ed25519 release verification key.
- `certificate.json` & `certificate_negatives.json`: 3-of-4 PBFT quorum certificate and negative test fixtures.
- `merkle_fixtures.json`: RFC 6962 binary Merkle proof verification fixtures.
- `release_gate_policy.json`: The formal 7-gate release evaluation policy.

---

### Step 3: Physically Sever Network Connection (Air-Gap Test)

To prove that verification does not phone home, report telemetry, or fetch dynamic unverified state:

```bash
# Disable Wi-Fi/Ethernet or run inside a network-isolated container:
# e.g., docker run --net=none -v $(pwd):/audit -w /audit python:3-slim python3 verify.py --human
```

---

### Step 4: Execute the Independent Verifier

Run the verifier using standard Python 3 (3.8+):

```bash
python3 verify.py --human
```

**Execution Budget:** Standard completion time is **0.05 to 0.10 seconds** (enforced ceiling: 42.0 seconds).

---

### Step 5: Interpret the Verification Output

The verifier executes 48 distinct automated checks:

| Check Category | Checks | Description | Result |
|---|---|---|---|
| **1. TRUST_ANCHORS** | 2/2 | Validates root Ed25519 public key format and unrevoked status | **PASS** |
| **2. MANIFEST_SIGNATURE** | 1/1 | Cryptographically verifies detached root Ed25519 signature over canonical RFC 8785 JSON | **PASS** |
| **3. ARTIFACT_INTEGRITY** | 18/18 | Recomputes SHA-256 for all 18 packaged files against manifest hashes | **PASS** |
| **4. CERTIFICATE** | 9/9 | Validates 3-of-4 PBFT quorum signatures ($N=4, f=1, Q=3$) and rejects negative fixtures | **PASS** |
| **5. MERKLE** | 8/8 | Verifies RFC 6962 binary Merkle leaf hashes, audit paths, and consistency proofs | **PASS** |
| **6. RELEASE_GATES** | 9/9 | Evaluates all 7 release gates against hard evidence; enforces fail-closed blocking | **PASS** |
| **7. TEST_COUNT** | 1/1 | Validates test count manifest integrity | **PASS** |

**Authoritative Exit Summary:**
```
======================================================================
AUTHORITATIVE VERDICT:
  🚫 STATUS: RELEASE_GATE_BLOCKED
  - GATE-2: Multi-cloud infrastructure unprovisioned
  - GATE-6: Independent external third-party audit pending
  CAIN-42 IS NOT DECLARED PRODUCTION READY.
======================================================================
```

**Understanding the Verdict:**
- The verification suite itself executed 100% cleanly (48/48 checks pass).
- The platform release decision evaluates to `RELEASE_GATE_BLOCKED` (`production_ready: false`) because two physical gates remain unfulfilled:
  1. `GATE-2`: Live nodes are 100% concentrated on Vultr AS20473. No AWS/GCP/Azure validator nodes have been provisioned.
  2. `GATE-6`: No accredited external third-party cybersecurity firm has conducted a formal assessment and signed an attestation certificate.

---

### Step 6: Submitting an Independent Finding

If your audit uncovers a discrepancy, vulnerability, edge case, or claim violation:

1. **Via Web Interface:** Navigate to `https://cainstudio.online/evidence/verify/#section-submit-finding` and complete the submission form.
2. **Via REST API (curl):**

```bash
curl -X POST https://cainstudio.online/api/v1/audit/findings \
  -H "Content-Type: application/json" \
  -d '{
    "finding_title": "Consensus Leader Failover Latency Edge Case",
    "affected_component": "GATE-1 PBFT Consensus",
    "affected_release": "fe250a86",
    "severity": "MEDIUM",
    "reproduction_steps": "1. Run multi-region probe with netem simulated loss 40%\n2. Measure failover timeout",
    "expected_behavior": "Election completes within 1000ms",
    "observed_behavior": "Observed round timeout taking 1450ms",
    "disclosure_mode": "COORDINATED",
    "submitter_contact": "auditor@independent-firm.example"
  }'
```

*Automated Security Note:* Submissions are checked by an automated secret-scrubbing filter. Do not include live private keys, cloud tokens, or API secrets. Submissions containing sensitive secrets will be rejected with HTTP 400.
