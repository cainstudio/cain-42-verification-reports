# Sovereign Evolution 9 — Executive report (Operation Verifiable Autonomy)

## A. Verdict
**LOCAL_ENGINEERING_PARTIAL · PRODUCTION_RELEASE_BLOCKED · INDEPENDENT_REVIEW_PENDING**

What improved, in source, tested on one host:
- **Signed decision receipts.** Every decision the TALOS gate issues, allowed or refused, returns a receipt signed with a separate key in its own domain. Tests and a formal property show a receipt can never be presented as an authorization.
- **Write preconditions.** A file write can name the content it was authorised against. The sandboxed worker checks it on the descriptor it writes through. A change between decision and write makes the write fail and leaves the other writer's content intact.
- **Governed policy change.** A policy change written by a model (or anyone) becomes active only after a threshold of distinct approvers, never the proposer, signs the exact candidate. Mandatory invariants are re-checked when a bundle is loaded. Rollback is a new approved version. The kernel pins the version.
- **Impact tiers.** HIGH_IMPACT and IRREVERSIBLE actions are never authorized by policy alone; they need an approver signature over the exact envelope.
- **Fail-open bug fixed.** An empty rule set loaded the permissive built-in rules; it now denies everything.
- **OpenShell can run through TALOS.** `CAIN_OPENSHELL_EXECUTOR=talos|disabled`, with no fallback.

Local engineering is PARTIAL rather than PASS for three reasons:
- G03: routes R04, R05 and R12 still have an ungoverned default or a remote executor, and 73 files with execution sinks are untraced.
- G19: exactly-once external effects are impossible and are not claimed.
- G21: no SBOM, signing or SLSA.

Nothing was deployed or published.

## B. Repository integrity
| Item | Value |
|---|---|
| Branch | ironclad-prompt8-qualification (no remote; nothing pushed) |
| Start | d7987bcf |
| Commits | `b0c21e60` (source and tests), `61caa98f` (pipeline outputs), `cb2b0456` (clean-room probe fix), then the evidence commit |
| Preserved user work | 381 dirty entries from other sessions untouched; peer edit to `cain/mcpgate_guard_stack.py` excluded from every commit |
| Deploy / publish / DNS / keys / workflows | none |

## C. Implementation
See EVOLUTION_9_CHANGE_LEDGER.md, EVOLUTION_9_TALOS_VERIFY_KERNEL.md and EVOLUTION_9_JIT_GOVERNANCE.md. Key functions:
- `talos_receipts.build_receipt/sign_receipt/verify_receipt`;
- `Gate._receipt/_result/_refused_by_issuer`;
- `ExecutionRequest.if_match_sha256` and the launcher FS_WRITE precondition;
- `CainJitPolicyRule.impact_tier` and `CainJitDecisionEngine.emergency_denies`;
- `talos_policy_governance.parse_proposal/apply_proposal/invariant_violations/activate/verify_bundle/engine_from_bundle/rollback_candidate/verify_lineage`;
- `Gate.handle op shell` and `shell_decision`;
- `OpenShellGateway._execute_elsewhere`.

## D. Enforcement coverage
23 routes:
- 9 ENFORCED
- 2 READ_ONLY_VERIFIED
- 3 PARTIALLY_ENFORCED (R04, R05, R12)
- 1 DISABLED (R11, in source)
- 4 OUT_OF_SCOPE_WITH_JUSTIFICATION (R13, R14, R15, R21)
- 4 NOT_TESTED (R17-R20)

73 files with execution sinks remain untraced.

Production differs from source: R10 and R11 run pre-fix container images, OpenShell runs the local executor, and the gate runs the Evolution 7 export.

## E. Verification results (junit, this run)
| Suite | Passed | Failed | Errors | Skipped |
|---|---|---|---|---|
| Evolution 9 | 69 | 0 | 0 | 0 |
| Evolution 8 regression | 57 | 0 | 0 | 0 |
| Evolution 7 regression | 471 | 0 | 0 | 0 |
| MCP proxy + OpenShell + governance differential | 198 | 0 | 0 | 0 |

- **Formal:** 12/12 Evolution 9 properties hold, each with a SAT control and a mutant counterexample; the Evolution 8 model still holds 21/21.
- **Mutation:** 37/37 source mutants killed, each by a named failing test (the first run had 3 survivors; each got a test, none was declared equivalent).
- **Reproduce:**
  - `python3 scripts/sovereign/evidence_pipeline_e9.py`
  - `python3 scripts/sovereign/mutation_e9.py`
  - `scripts/sovereign/cleanroom_e9.sh <commit>`

## F. IHVRK
- Manifest: 48 files plus the manifest itself.
- Tarball `ihvrk-sovereign-evolution-09.tar.gz`: sha256 in `bundle/*.sha256`.
- Verifier `IHVRK_VERIFY.py`: stdlib only, with its own Ed25519. All five negative controls detected.
- Clean room PASS with no network.
- Unsigned. Same host, so this is local reproducibility, not independent reproduction.

## G. Verification Center
Not changed. The pages are served from the working tree, so editing them would publish, and the prompt requires authorization for that. A slot draft whose status labels are computed from the release gates is ready (`VERIFICATION_CENTER_SLOT_DRAFT.json`), with the publication steps in EVOLUTION_9_VERIFICATION_CENTER_REPORT.md. G20 is BLOCKED.

## H. Performance (EVOLUTION_9_BENCHMARKS.json; shared production VPS, 6 vCPU Cascadelake, Python 3.14.4)
| Measurement | p50 / p99 |
|---|---|
| Governed MCP call, receipts on | 70.4 / 87.3 ms |
| Governed MCP call, receipt stubbed (same run, alternating) | 70.0 / 126.4 ms |
| Receipt overhead at p50 | 0.41 ms |
| Receipt sign | 0.074 ms |
| Receipt verify | 0.174 ms |
| fs_write without / with precondition | 74.8 / 72.5 ms (the difference is noise) |
| Gate shell echo | 80.4 ms |
| Policy activation (50 rules, 2 approvals) | 1.9 ms |

Ledger consumption with 4 processes: ≈ 1,775/s. All measurements had 0 errors. No latency target is claimed.

## I. Release gates
| Status | Gates |
|---|---|
| PASS | G01, G02, G04, G05, G06, G07, G08, G09, G15, G16, G17, G18 |
| PARTIAL | G03, G19, G21 |
| BLOCKED | G10 (multi-host), G11 (hosted CI), G12 (production path), G14 (independent review), G20 (Verification Center) |
| NOT_APPLICABLE | G13 |

Details: EVOLUTION_9_RELEASE_GATES.json.

## J. Research and IP
Four implemented candidate contributions (C1-C4), with evidence and limits, and no novelty or value claims: EVOLUTION_9_RESEARCH_AND_IP_LEDGER.md.

## K. Remaining blockers
RR1-RR17 in EVOLUTION_9_LIMITATIONS_AND_RESIDUAL_RISKS.md, each with an owner and a next action. The first three:
1. **Owner:** authorize deployment of the Evolution 8/9 gate, the tool registry and the client flags, and rebuild the sparselogic and visual-ide images.
2. Flip the OpenShell default to `talos`.
3. Add a git remote and run CI.

## L. Recommendation
**LOCAL_ENGINEERING_PARTIAL, PRODUCTION_RELEASE_BLOCKED, INDEPENDENT_REVIEW_PENDING.** None of these labels implies another.
