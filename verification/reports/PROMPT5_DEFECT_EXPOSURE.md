# Prompt 5 Historical Defect & Deployment Exposure

Columns are separate and never collapsed. See `registry/prompt5_defect_exposure.json`.

| Finding | Source | Test present | Test executed | Test passed | In release | Linked to deployment | Deployed observed |
|---|---|---|---|---|---|---|---|
| #44 E13 verifier threshold | present (fix) + pre-fix fixture | yes | yes | yes | yes | **UNRESOLVED** | NOT_ASSESSED |
| #83 action proof placeholder sigs | present (fix) | yes | yes | yes | no | **UNRESOLVED** | NOT_ASSESSED |

**Conclusion: NO_EXPOSURE_EVIDENCE_FOUND, DEPLOYMENT_SCOPE_UNRESOLVED.** "Not found in available
evidence" is not "confirmed never deployed." Required to resolve: image build file lists, deployed
image layers/SBOM, and whether any CLI/benchmark process ran in production.
