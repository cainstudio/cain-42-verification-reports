# Sovereign Evolution 9 — Research and IP ledger

This ledger records engineering contributions that were implemented and tested in this evolution. It holds no prior-art search results (none was run beyond general knowledge), makes no novelty, patentability or freedom-to-operate statement, and assigns no monetary value. Everything here is a candidate for qualified counsel review, nothing more.

| # | Candidate | Problem | Mechanism | Closest known alternatives | Difference (as far as known) | Implementation | Experiment | Limits |
|---|---|---|---|---|---|---|---|---|
| C1 | Precondition-bound execution envelope | An authorised file write can overwrite content changed after the decision | The SHA-256 of the expected content (or ABSENT) is a field of the signed request digest. The sandboxed worker compares it on the same descriptor it then writes, under an exclusive lock | HTTP `If-Match`/ETags; compare-and-swap in databases; capability systems with object versions | Combines an optimistic-concurrency precondition with a single-use, signature-bound authorization checked inside an isolated worker. Each piece alone is well known | `ExecutionRequest.if_match_sha256`, launcher FS_WRITE | E9-T-001..006; mutants P01, L01-L03 | Files only; advisory lock |
| C2 | Decision receipts that are provably not authorizations | Evidence objects get confused with permissions | Separate key and signing domain, an exact field set, refusal/execution consistency, a ledger audit-head anchor, output as digests only | Signed audit logs, Certificate Transparency, SCITT receipts | Mostly an engineering composition. The "receipt cannot be presented as an envelope" property is tested and modelled | `talos_receipts.py` | E9-R-001..008; E9-F01/F02 | Key in the gate process; no transparency log |
| C3 | Model-proposed policy under threshold approval with load-time invariant re-check | An LLM-suggested policy change bypassing review | Literal-name rule grammar (no regex), stale-base refusal, proposer-excluded threshold signatures, invariants at activation and at load, parent-chained versions, rollback as a new version | Policy-as-code review (OPA bundles with signing), GitOps with required reviewers, TUF threshold signatures | The re-check at load and proposer exclusion are applied to a JIT authorization engine whose output the verifier pins by digest. Similar ideas exist in TUF/GitOps | `talos_policy_governance.py` | E9-G-001..014; V01-V13 | No loader in the running gate |
| C4 | Impact-tier escalation to human-signed approval | High-impact actions authorized by a rule alone | Tier on the rule; ALLOW in a high tier becomes REQUIRE_APPROVAL, enforced by an approver signature over the exact envelope | Step-up authentication; two-person rules | Engineering application | `cain_jit_engine.py` | E9-G-012; J02/J05 | Tier assignment is manual |

Hypotheses not demonstrated (future research):
- Multi-host linearizable nonce store (G10).
- Instrumented trace comparison between the model and the implementation.
- Receipts anchored in an external transparency log.

Rejected as contributions: the empty-rule-set fix (a bug fix) and the OpenShell executor switch (integration work).

## Owner register (kept separate)
The owner's standing directive asks for a new internal IP-register version and founder record for each evolution. The Evolution 9 prompt says not to assign monetary values in this research ledger, so this file contains none. Where the register is updated, it is labelled an internal analytical scenario, not an appraisal (see the executive report).
