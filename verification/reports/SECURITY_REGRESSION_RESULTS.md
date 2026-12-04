# Security Regression Results

Generated 2026-10-09T18:04:13Z.

Suite: `verification/tests/test_signature_regression.py` (14 tests, all passing locally).

| Case | Result |
|---|---|
| Pre-fix verifier accepts threshold-0 empty bundle | reproduced (INTACT) |
| Current verifier rejects threshold-0 empty bundle | PROBLEMS |
| Invalid thresholds (0,-1,"2",99,True,{}) | all PROBLEMS |
| Non-list events | PROBLEMS |
| Mutation: neuter threshold validation + quorum check | mutant accepts forgery (negative test is sensitive) |
| Action proof valid | VALID |
| Action proof placeholder signatures | rejected at SIGNATURES |
| Action proof empty signatures | rejected |
| Action proof wrong-key signatures | rejected |

Run: `python3 -m pytest verification/tests/test_signature_regression.py -q`
Raw output: `verification/evidence/` (see manifest).
