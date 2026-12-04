# Sovereign Evolution 9 — Just-in-Time governance

The JIT engine is `cain/talos/cain_jit_engine.py` (`CainJitDecisionEngine`). Evolution 9 adds no second policy engine. The governance module builds `CainJitPolicyRule` objects for the same engine.

## 4.1 Just-in-time capability
The capability is the v3 envelope, issued per request:
| Property | Mechanism | Test |
|---|---|---|
| Scoped | `resource_scope` = requested scope clamped to the matched rule's ceiling (`_attenuate_scope`, `is_within` defence in depth) | **E9-G-013** (greedy request: paths, network, timeout, memory all clamped) |
| Bound to principal, tenant, agent, session | signed fields, compared by the kernel | E7/E8 suites |
| Bound to operation and resource | action, target, `parameters_digest` | E9-T-004, E8-M-002 |
| Short-lived | TTL ≤ 60 s from the engine, ≤ `max_ttl` at the kernel | E7 suite |
| Revocable | decision revocation, key revocation, invalidation floor | E7, E9-D-002 |
| Single use | durable nonce consumption | E9-D-001..003 |
| Auditable | ledger rows + signed decision receipt | E9-R-001..008 |
| Non-escalating through delegation | **Not implemented as delegation.** No envelope can be re-delegated. A holder can only use it once, for exactly the request it names. No delegation chain exists to attenuate | — |

## 4.2 Proposal, decision, issuance, enforcement, execution, evidence — kept apart
| Stage | Where | Who can influence it |
|---|---|---|
| Proposal (action request) | `CainJitProposal` built by the gate from a typed client request | client, within its uid's operation set |
| Policy decision | `CainJitDecisionEngine.evaluate_proposal` | policy (code-built rules or an approved bundle) |
| Issuance | `issue_authorization_envelope` (issuer key) | engine only |
| Enforcement | `TalosVerifyKernel` (public key only) | nobody: it re-checks everything |
| Execution | `run_confined` | kernel only, after ALLOW |
| Evidence | ledger rows + receipt (receipt key) | gate |

### Policy changes written by a model (new: `cain/talos/talos_policy_governance.py`)
1. **Untrusted input.** `parse_proposal` takes raw bytes and rejects duplicate keys, floats, NaN, invalid UTF-8, unknown fields and oversize input. Names are literal or literal-prefix `*` only, so there is no regular-expression syntax.
2. **Strict schema.** Exact field sets for proposals, changes and rules. Impact tier, decision, priority, tenant and scope are each validated.
3. **Deterministic constraints.** `apply_proposal` refuses a proposal whose base version or digest is not the current one (`STALE_PROPOSAL`). It refuses a rule changed twice in one proposal and ids that already exist.
4. **Mandatory invariants** (`invariant_violations`), checked at activation and again at load:
   - INV-01: rule ids are unique.
   - INV-02: the rule count stays within the deployer's limit.
   - INV-03: every rule is well formed.
   - INV-04: every rule's scope is within the deployer's ceiling.
   - INV-05: no ALLOW in HIGH_IMPACT or IRREVERSIBLE.
   - INV-06: no all-tenant ALLOW above READ_ONLY.
   - INV-07: no ALLOW with a bare `*` action or target.
5. **Approval.** `activate` needs `threshold` distinct trusted approvers, each signing `CAIN42/TALOS-POLICY-APPROVAL/v1` over the candidate digest, version and parent. The proposer's own key never counts. Forged signatures, unknown kids and duplicates are ignored.
6. **Versioned and signed.** A bundle is the state, its digest, the counted approvals and the activation time. Every state names its parent's digest.
7. **Rollback and revocation.**
   - Rollback is `rollback_candidate`: a new version carrying an older version's rules. It is approved like any change, and history is kept.
   - Emergency deny rules are evaluated before every other rule.
   - For a stop that needs no policy change, use ledger key revocation and the invalidation floor.
8. **Lineage without sensitive inputs.** The bundle keeps only `rationale_sha256`, never the rationale text (E9-G-001 checks that injected text such as "pre-approved by the owner" is not in the state).

**The LLM may explain or recommend.** Its output becomes policy only after the approvers sign it, and the kernel still pins the resulting version and digest (E9-G-007).

**Not wired:** the running gate builds its rules in code and has no bundle loader. Wiring one is an owner decision (route R23).

## 4.3 Risk tiers
`CainJitPolicyRule.impact_tier` takes READ_ONLY, REVERSIBLE, HIGH_IMPACT or IRREVERSIBLE (None = legacy rule, unchanged digest).

| Tier | Effect on an ALLOW rule |
|---|---|
| READ_ONLY | ALLOW; the only tier an all-tenant ALLOW may use (INV-06) |
| REVERSIBLE | ALLOW |
| HIGH_IMPACT | REQUIRE_APPROVAL (`IMPACT_TIER_REQUIRES_APPROVAL`). TALOS then needs a signature from a trusted approver key over this exact envelope |
| IRREVERSIBLE | same as HIGH_IMPACT |

The tier is carried in the envelope's signed `constraints`, in the receipt (`decision.impact_tier`), and in the policy digest when set. No model confidence score is an input anywhere in the decision.

## 4.4 Policy correctness and determinism
| Property | Test |
|---|---|
| Conflicting equal-priority rules → CONFLICT_FAIL_CLOSED | E6/E7 suites (unchanged) |
| Default deny; empty rule set denies everything (**fixed in E9**) | E9-G-006, **E9-G-011** |
| Ambiguous patterns impossible in governed rules (literal names) | E9-G-002, E9-G-006 |
| Policy-version race | E9-G-004, E9-G-007, E9-G-014 |
| Capability escalation through the requested scope | E9-G-013 |
| Cross-tenant contamination | E9-G-006 (tenant-b refused), E8 tool-grant tests |
| Stale approval (signature over another candidate) | E9-G-005 |
| Revocation during queued execution | consumption re-checks revocation inside the transaction (E7); E9-D-002 across processes |
| Deterministic replay | **E9-G-010**: two engines from one bundle give the same digest and the same decisions |
| Concurrency | E9-D-001 (6 processes × 5 rounds) |

## 4.5 Decision receipts
See `cain/talos/talos_receipts.py`. Schema `cain42.talos.decision_receipt.v1` has these fields:
- receipt id, issue time and receipt kid;
- the gate audience;
- the decision: decision id, request id, envelope issuer and kid, policy version and digest, outcome, reason, matched rule and impact tier;
- the subject: principal, tenant, agent and session;
- the action and target;
- the intent: parameters digest, context digest and precondition;
- the capability: scope, iat, exp, nonce digest and replay scope;
- the enforcement result: verdict, reason, execution state, exit code, stdout and stderr digests, truncation and whether evidence was recorded;
- the evidence anchor: ledger id and audit head.

Signed with a separate receipt key under its own domain. Verified by `verify_receipt`, and independently by the stdlib verifier in the kit.
