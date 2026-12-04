# Prompt 3 Deployment Scope

**Conclusion: NO_EXPOSURE_EVIDENCE_FOUND** (not a proof of absence).

| Live component | imports verify_e13 | imports action-proof |
|---|---|---|
| platform-gateway/main.py | False | False |
| cain_cluster.py | False | False |
| cain_pbft_engine_33.py | False | False |

The E13 verifier is an offline clean-room tool; the action-proof is imported by CLI/benchmark
modules only. No local deployment manifest links a built artifact to these modules.

**Evidence needed to resolve:** image build file lists, deployed image layers/SBOM, and whether
any CLI/benchmark process ran in production. Until then the deployment-scope gate is **PARTIAL**.
