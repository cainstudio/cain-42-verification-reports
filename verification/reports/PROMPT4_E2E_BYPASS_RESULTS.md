# Prompt 4 E2E Bypass Results (MOCK)

`verification/tests/test_e2e_bypass.py` (7 tests) + Phase 4 tests (10). Every rejected request left
the mock effect counter at **0**; every accepted request produced exactly one effect.

Bypass paths evaluated: missing authorization metadata, verifier exception, stale/invalid decision,
identity mismatch, execution after revocation, duplicate/replay request, direct effect counter
inspection. All rejected with no mock effect.

**Mock only.** Production execution wiring is NOT_VERIFIED. A passing mock is not production enforcement.
