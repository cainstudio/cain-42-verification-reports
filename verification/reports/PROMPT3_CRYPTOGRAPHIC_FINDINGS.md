# Prompt 3 Cryptographic Findings

## F-01 — E13 verifier accepted a threshold-0, unsigned bundle (historical)
- Invariant: quorum must require >= threshold distinct valid signatures with threshold in 1..n.
- Vulnerable: `verification/…/e13-…/verify_e13.py.txt` (pre-fix). Reproduced: threshold-0 empty bundle -> INTACT.
- Corrected: `verification/govbpf/verify_e13.py` validates genesis and rejects. 
- Deployment scope: NO_EXPOSURE_EVIDENCE_FOUND.

## F-02 — Epoch-6 action proof counted placeholder signatures (historical)
- Invariant: >= 3 distinct trusted keys must cryptographically sign the signing digest.
- Vulnerable: pre-fix counted `len(proof_signatures) >= 3` over placeholder strings.
- Corrected: `platform-gateway/cain_action_proof_epoch6.py` verifies real Ed25519 signatures.
- Deployment scope: NO_EXPOSURE_EVIDENCE_FOUND.

Mutation testing: 6 mutations attempted, 5 killed, 1 survived (E2: the threshold-0 fixture does not
exercise `qc_ok`; closed at unit level by `test_qc_ok_directly_rejects_insufficient_signatures`).
See `evidence/prompt3_mutation_results.json`.
