# Sovereign Evolution 9 — Formal verification

Model: `verification/sovereign/e9_governance_receipts_z3.py` (Z3 5.1.0). Results: `EVOLUTION_9_FORMAL_RESULTS.json`. Link test: `tests/sovereign/evolution_09/test_e9_formal_link.py` (E9-L-001).

Each property is checked three ways:
1. **Query:** the counterexample; UNSAT is wanted.
2. **Control:** the guarded behaviour must be reachable (SAT), so the property is not vacuous.
3. **Mutant:** the model with the control removed or weakened must be SAT. Its satisfying assignment is stored as `mutant_counterexample`: the concrete attack a test should reproduce.

| Id | Property | Weakened model (mutant) | Implementation | Tests | Code mutants |
|---|---|---|---|---|---|
| E9-F01 | A receipt never authorizes execution | receipt key = issuer key and same domain | `talos_receipts.signing_input`, gate receipt key, kernel steps 4-5 | E9-R-004 | G01 |
| E9-F02 | A verified refusal receipt never claims a run | verifier without the consistency rule | `verify_receipt` | E9-R-003/006 | R03 |
| E9-F03 | A precondition write replaces only the authorised content, even if the file changes after authorization | compare the content seen at authorization (time of check) | launcher FS_WRITE | E9-T-001..003 | L01, L02, L03 |
| E9-F04 | The precondition is inside the signed digest | digest without the precondition | `ExecutionRequest.to_dict/digest`, kernel step 16 | E9-T-004/005 | P01 |
| E9-F05 | Activation needs two distinct trusted approvers other than the proposer | proposer's signature counted | `counted_approvers`, `activate` | E9-G-001/005 | V01, V02, V03 |
| E9-F06 | No active policy contains a forbidden ALLOW | INV-05 removed | `invariant_violations`, `activate`, `verify_bundle` | E9-G-003/009 | V05-V09 |
| E9-F07 | HIGH_IMPACT / IRREVERSIBLE never yields an ALLOW envelope | tier ignored | `evaluate_proposal` | E9-G-012 | J02, J05 |
| E9-F08 | Emergency deny dominates; an empty rule set allows nothing | empty → defaults | `evaluate_proposal`, `__init__` | E9-G-006/011 | J01, J03 |
| E9-F09 | Kernel accepts only its pinned policy version; proposals apply only to their base version | version unchecked | kernel step 13, `apply_proposal` | E9-G-004/007 | V04 |
| E9-F10 | Lineage verifies only with every parent digest correct | only the root link checked | `verify_lineage` | E9-G-008 | V11 |
| E9-F11 | Concurrent consumers in separate processes: at most one success | readers without the write lock | `consume_authorization_atomic` | E9-D-001/003 | — (SQLite, not mutated) |
| E9-F12 | OpenShell runs locally only when the executor is `local` | gate failure falls back to local | `execute_sandboxed_command` | E9-O-001/002 | O01, O02 |

**Result: 12/12 hold, 12/12 controls SAT, 12/12 mutants detected with a recorded counterexample.** The Evolution 8 route model (21 properties) was re-run as a regression and still holds (`transcripts/formal_e8_regression.log`).

## Modelling notes
Two properties first returned `unknown` because universally quantified injectivity axioms timed out. They were rewritten so injectivity holds by construction: an algebraic datatype constructor for the request digest, and the state itself as its digest. A solver `unknown` is never counted as holding.

## What the linkage does and does not establish
- The model states decision structure with ideal digests and signatures, and SQLite's write lock as a total order of transactions. It does not prove the Python, SQLite, Ed25519, Landlock or the Linux kernel.
- The link test checks that each property names implementation locations present in this checkout and test ids defined and passing in the suite.
- The behavioural link is the mutation run. For 11 of 12 properties, the same control was removed in the **code**, and a named test failed (37/37 mutants killed, `EVOLUTION_9_MUTATION_RESULTS.json`).
- E9-F11 is linked only through tests, because SQLite's locking was not mutated.
- No model transitions were compared with instrumented implementation traces. That remains future work.
