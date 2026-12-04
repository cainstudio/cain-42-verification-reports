# Prompt 4 Security Invariants

Executable in `verification/tests/test_security_invariants.py` (10 tests). Passing a test does
NOT prove the invariant; it exercises one implementation path.

| ID | Invariant | Implementation | Test | Limitation |
|---|---|---|---|---|
| I-01 | No execution without authorization | action proof / gate | test_I01 | mock + library, not production |
| I-02 | Signature only under authorized key over exact payload | Ed25519 verify | test_I02 | — |
| I-03 | Threshold integrity | `verify_e13.qc_ok` | test_I03 | direct call |
| I-04 | Identity uniqueness (no duplicate inflation) | `qc_ok` `seen` set | test_I04 | — |
| I-05 | Request/policy binding | gov reference model | test_I05 | model only |
| I-06 | Replay resistance | single-use nonce | test_I06 | engine-enforced; model also |
| I-07 | Conflicting decisions recorded | gov reference model | test_I07 | model records conflict, does not resolve |
| I-08 | Fail-closed authorization | gate exception path | test_I08 | mock |
| I-09 | Evidence consistency | audit records | test_I09 | mock |
| I-10 | Revocation semantics | engine + model | test_I10 | — |
