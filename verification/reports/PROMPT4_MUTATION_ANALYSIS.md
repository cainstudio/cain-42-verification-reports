# Prompt 4 Mutation Analysis

Attempted 9, killed 9, survived 0, unevaluated 0.

| Mutation | Status |
|---|---|
| E1_remove_genesis_threshold_validation | KILLED |
| E3_remove_events_list_check | KILLED |
| E2_quorum_check_always_true | KILLED |
| A1_neuter_signature_stage | KILLED |
| A2_neuter_quorum_count_check | KILLED |
| A3_neuter_decision_check | KILLED |
| A4_neuter_digest_tamper_check | KILLED |
| A5_neuter_revocation_check | KILLED |
| E4_ed_ok_always_true | KILLED |

E2 (qc_ok->True) is now killed by a direct `qc_ok` negative test with valid keys and
insufficient signatures. The population is small and selected; this is NOT 100% mutation coverage.
Raw: `evidence/prompt3_mutation_results.json`.
