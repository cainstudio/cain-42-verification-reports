# CAIN-42 Residual Risk Register
**Document ID:** `PROMPT3-RESIDUAL-RISK-REGISTER`  
**Execution Context:** Project Ironclad — Prompt 3 of 7  
**Status:** ACTIVE REGISTER  

---

## 1. Executive Summary

In adherence to Ironclad Rule 3 ("Distinguish VERIFIED_LOCAL_TEST, VERIFIED_PRODUCTION, REPORTED_UNREPRODUCED, CONTRADICTED, NOT_ASSESSED, and NOT_IMPLEMENTED"), this register frankly discloses all known security boundaries, infrastructure limitations, and residual risks in CAIN-42.

---

## 2. Active Residual Risks & Open Dependencies

### RISK-01: Single-Provider Concentration (GATE-2 Blocker)
- **Severity**: HIGH
- **Description**: Both live deployments (`cain-mr-01` and `cain-mr-02`) are hosted 100% on a single cloud provider (Vultr). Furthermore, `cain-mr-01` co-locates Node-2 and Node-3 on `vultr-lax-1`.
- **Impact**: Single host loss at LAX halts consensus on `cain-mr-01`. Provider-wide network or administrative failure halts both clusters.
- **Remediation Prerequisite**: Provisioning validator nodes across AWS, GCP, and Azure using multi-cloud Terraform templates (`deploy/multi-region/terraform/main.tf`).
- **Status**: **OPEN / BLOCKS GATE-2**.

### RISK-02: Absence of Independent Third-Party Review (GATE-6 Blocker)
- **Severity**: HIGH
- **Description**: All test runs, fault matrices, and verifications have been conducted by system developers and automated tools. No external, independent human auditor has conducted an audit or signed an attestation.
- **Impact**: Self-attestation cannot establish general release trust.
- **Remediation Prerequisite**: Formal engagement of an external security audit firm to execute the procedures in [`PROMPT3_HUMAN_REVIEW_PACKAGE/`](file:///root/cain-studio-platform/verification/ironclad/PROMPT3_HUMAN_REVIEW_PACKAGE).
- **Status**: **OPEN / BLOCKS GATE-6**.

### RISK-03: Proprietary Model Weights & Source Code Withheld
- **Severity**: MEDIUM
- **Description**: Proprietary models and the complete internal test suite (1,963 tests) are not distributed in open-source archives. The human verification kit verifies cryptographic proofs, test count arithmetic, and Merkle logs, not the proprietary runtime weights.
- **Status**: **DISCLOSED LIMITATION**.

### RISK-04: Non-TEE Hardware Attestation Fallback
- **Severity**: MEDIUM
- **Description**: Confidential computing hardware enclave features (`cain_enclave_attestation.py`) operate in software-emulated mode in standard cloud environments without physical AMD SEV-SNP or AWS Nitro Enclaves.
- **Status**: **DISCLOSED LIMITATION / PROTOTYPE**.
