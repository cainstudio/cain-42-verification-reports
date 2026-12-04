# Evolution 80 — Independent Verification (Session B)

**Verifier:** `verification/e80_independent/verify_independent.py` · OpenCode (DeepSeek V4.1 Flash)

**Independence claim:** this verifier was written by a session that did not produce the
Evolution 80 results. It imports **no CAIN code**, uses only the Python standard library plus
`cryptography` for signature checks, and recomputes every headline number from raw per-task
rows and the raw model-call log. It reads `artifacts/e80/**` and never writes to it.

**Code root:** `/root/cain-e80-worktree`  
**Artifacts verified (frozen snapshot):** `/tmp/opencode/e80_snapshot/artifacts/e80`

**Verdict:** `PASS` — 52 PASS, 0 FAIL, 0 NOT EVALUABLE (of 52 checks).

---

## 1. What this verifies, and what it does not

**It verifies** that the numbers in `artifacts/e80/collective_benchmark.json` and the signed
evidence bundle are reproducible from the raw rows: per-row correctness, per-arm accuracy and
Wilson intervals, the exact McNemar statistics for H1–H3 and H2's arm set, the inference
accounting, the policy hash frozen at pre-registration, split disjointness, the no-peeking wall
clock, the specialist identities, the gate audit chain, and the bundle's hashes and signature.

**It does not verify** that the models are *good*, that the tasks are representative, that the
security lab is complete, or that any third party has audited the system. A valid self-signed
bundle proves integrity, not identity: the signing key is generated on the host and its
fingerprint is not published out of band.

## 2. Headline: the honest result is a negative one

| Hypothesis | Recorded | Independently recomputed |
|---|---|---|
| H1 — router beats best fixed path on test | supported = **False** | router 22/48 (45.8%) vs m15_direct 19/48 (39.6%) · McNemar p=0.6476 |
| H2 — some 0.5B multi-agent arm beats one agent | supported = **False** | best delta +0.0833 (c06_hierarchical); significant arms: none |
| H3 — direction of H1 repeats on replication | supported = **True** | router vs fixed, same direction = True, **p=0.7744 (not significant)** |

**Collaboration did not produce a measurable advantage at this model scale.** That is the
result, and it is preserved rather than tuned away. The apparent strength of the adaptive graph
(c10) is a *model-scale* effect: it may escalate to the 1.5B model.

| Test arm | Correct | Tasks | Class |
|---|---|---|---|
| `c01_single` | 11 | 48 | 11/48 (22.9%) |
| `c02_parallel_vote` | 11 | 48 | 11/48 (22.9%) |
| `c03_pairwise_debate` | 11 | 48 | 11/48 (22.9%) |
| `c04_critic_reviser` | 11 | 48 | 11/48 (22.9%) |
| `c05_planner_executor` | 13 | 48 | 13/48 (27.1%) |
| `c06_hierarchical` | 15 | 48 | 15/48 (31.2%) |
| `c07_specialist_committee` | 10 | 48 | 10/48 (20.8%) |
| `c08_evidence_first` | 16 | 48 | 16/48 (33.3%) |
| `c09_parallel_synthesis` | 13 | 48 | 13/48 (27.1%) |
| `c10_adaptive_graph` | 22 | 48 | 22/48 (45.8%) |
| `det_exec` | 6 | 48 | 6/48 (12.5%) |
| `fixed_pot05_else_direct05` | 16 | 48 | 16/48 (33.3%) |
| `fixed_pot15_else_direct15` | 27 | 48 | 27/48 (56.2%) |
| `m05_direct` | 11 | 48 | 11/48 (22.9%) |
| `m05_pot` | 5 | 48 | 5/48 (10.4%) |
| `m15_direct` | 19 | 48 | 19/48 (39.6%) |
| `m15_pot` | 13 | 48 | 13/48 (27.1%) |
| `oracle_any_path` | 32 | 48 | 32/48 (66.7%) |
| `router` | 22 | 48 | 22/48 (45.8%) |
| `router_candidate_quality_first` | 26 | 48 | 26/48 (54.2%) |

**Inference accounting (recomputed):** 1154 local model calls, 153132 tokens.
**Cloud calls:** 0. **Release gate:** 12 PASS / 9 PARTIAL / 6 BLOCKED / 4 NOT EVALUABLE / 1 FAIL — `NOT RELEASED`, production deployment not authorized.

## 3. Checks performed

| # | Check | Status | Detail |
|---|---|---|---|
| `20_specialist_signatures_verify` | PASS | 20 identities; bad_signature=[] bad_manifest=[] |
| `20_specialist_keys_unique` | PASS | 20 distinct public keys for 20 specialists |
| `20_no_specialist_holds_authority` | PASS | every manifest grants_authority=false and claimed_expertise_is_evidence=false |
| `20_twenty_domains_declared` | PASS | 20 unique declared domains |
| `00_artifacts_present` | PASS | root=/root/cain-e80-worktree |
| `01_row_correct_flag_recomputes` | PASS | 1664 rows checked; 0 rows whose recorded `correct` disagrees with exact-match(answer, expected) |
| `02_answer_provenance_recomputes` | PASS | verified=1214 mismatch=0 unevaluable=226 (of 1664 rows) |
| `03_accuracy_and_wilson_recompute` | PASS | 42 arm/split cells; 0 mismatches |
| `04_H1_recomputes` | PASS | router 22/48 vs best-fixed(m15_direct) 19/48; McNemar p=0.647606 supported=False |
| `04_H2_recomputes` | PASS | best delta=0.1042 significant=[]; reported supported=False |
| `04_H3_recomputes` | PASS | replication router 10/24 vs fixed 8/24; same_direction=True p=0.774414 (NOT a significance claim) |
| `04_H3_is_direction_not_significance` | PASS | H3 is labelled a replication of DIRECTION, not of significance; p=0.774414 |
| `04_c10_vs_c01_reported_separately` | PASS | c10(adaptive, may use 1.5B) 22/48 vs c01(single 0.5B) 11/48, p=0.000977, significant=True — a model-scale/escalation effect, excluded from the H2 multi-agent test |
| `05_inference_accounting_recomputes` | PASS | 1154 calls, 153132 tokens (134710 in / 18422 out); models={'qwen2.5-0.5b-instruct': 933, 'smollm2-135m-instruct': 40, 'qwen2.5-1.5b-instruct': 181}; cloud=0 |
| `05_model_revision_pinned` | PASS | qwen2.5-0.5b-instruct=fdf756fa7fcb…; qwen2.5-1.5b-instruct=dd924a11b4c2…; smollm2-135m-instruct=5af571cbf074… |
| `05_all_calls_are_local` | PASS | distinct model ids: ['HuggingFaceTB/SmolLM2-135M-Instruct', 'Qwen/Qwen2.5-0.5B-Instruct', 'Qwen/Qwen2.5-1.5B-Instruct']; execution_class all LOCAL* |
| `05_no_orphan_calls` | PASS | 1154 log lines, 1154 distinct request_ids in a log of 31 stage files |
| `06_policy_hash_recomputes` | PASS | sha256(canonical(families))=a2ef08b2f93c206f… policy=a2ef08b2f93c206f… |
| `06_prereg_policy_hash_matches` | PASS | preregistration froze the same policy hash |
| `06_policy_fitted_on_train` | PASS | fitted_on=train |
| `07_splits_disjoint` | PASS | question-hash overlaps {'train_test': 0, 'train_replication': 0, 'test_replication': 0}; manifest claims train_test=0 |
| `08_prereg_before_test_stages` | PASS | preregistration 1794769048 <= earliest test stage 1794769140 (delta 92s) |
| `08_test_rows_after_prereg` | PASS | earliest test bench row 1794772078 (delta 3030s) |
| `09_posthoc_arm_not_in_analysis` | PASS | candidate arms present=['router_candidate_quality_first']; in analysis=none (a post-test arm must not decide H1) |
| `10_pot_arithmetic_recomputes` | PASS | 58 pure-arithmetic CALC rows re-evaluated independently, 58 match, 0 mismatch, 80 skipped (function-call or non-arithmetic) |
| `11_headline_numbers_internally_consistent` | PASS | H3 direction-only (significance=False); H1=False H2=False H3=True |
| `12_evidence_artifact_hashes` | PASS | 108 artifacts hashed; 0 bad |
| `12_evidence_merkle_root` | PASS | recomputed 6487fca8a6f1606b… == manifest 6487fca8a6f1606b… |
| `12_evidence_signature` | PASS | Ed25519 manifest signature valid and fingerprint matches — integrity only; the key is self-generated, not published out of band |
| `12_trust_note_is_honest` | PASS | Self-generated key. The fingerprint has not been published out of band. No transparency-log entry. No independent witness. |
| `13_security_lab_recomputes` | PASS | 51/51 blocked, bypassed=0, 13 categories |
| `13_isolation_not_overclaimed` | PASS | bubblewrap=USED; others={'firecracker': 'NOT_EVALUATED', 'gvisor': 'NOT_EVALUATED', 'kata': 'NOT_EVALUATED', 'kubernetes_agent_sandbox': 'NOT_EVALUATED'} |
| `14_execution_drill_recomputes` | PASS | 43 COMMITs over 43 distinct tasks, duplicate commits=0, effects=43 distinct keys=43, injected=8, stale refused=3, duplicates suppressed=1 |
| `14_not_evaluated_is_declared` | PASS | declared not evaluated: ['checkpoint_replication', 'cross_host_scheduling', 'host_reboot', 'network_partition', 'regional_scheduling'] |
| `15_memory_recomputes` | PASS | arms recomputed={'no_memory': (6, 28), 'naive_recent': (6, 28), 'ungoverned_retrieval': (20, 28), 'governed_retrieval': (28, 28)}; governed vs no_memory p=0.0; answered_poison=0 |
| `15_public_memory_benchmarks_declared_not_run` | PASS | public benchmarks: ['AMA-Bench', 'LoCoMo', 'LongMemEval', 'MemoryAgentBench'] |
| `16_self_improvement_recomputes` | PASS | test 22→26 / 48 p=0.125; replication 10→12 / 24 p=0.5; issues=none |
| `16_no_self_promotion` | PASS | promoted=False state=AWAITING_HUMAN_APPROVAL benefit_demonstrated=False (candidate not significant) |
| `17_research_replication_matches_raw` | PASS | replicated=True (H3 same_direction=True); scientific_discovery=NOT_CLAIMED; prereg before first test call=True |
| `18_agentic75_honest_counts` | PASS | catalogued=75 importable=75 model_backed=0 independently_evaluated=0 |
| `18_agentic75_importable_subprocess` | PASS | subprocess imported 75/75 engine packages; failures=[] |
| `19_release_gate_counts_match` | PASS | {'PASS': 12, 'PARTIAL': 9, 'FAIL': 1, 'BLOCKED': 6, 'NOT EVALUABLE': 4}; decision='NOT RELEASED. Evolution 80 is a development-branch result. Production deployment is not authorized.' |
| `19_no_false_release_claim` | PASS | no release marker and the gate says NOT RELEASED |
| `21_every_model_call_agent_signed` | PASS | 1154 calls; 0 bad agent signatures; 8 identity registries scanned (identities are per-process) |
| `21_every_prompt_hash_matches` | PASS | 1154 calls; 0 input-hash mismatches |
| `22_gate_audit_chain_segments` | PASS | 620 gate events in 2 per-instance segments; 0 internal chain defects |
| `22_gate_chain_is_segmented` | PASS | the log is 2 independent chains concatenated (each starts at genesis); cross-segment truncation is not detected by the chain — the pinned bundle hash covers the file |
| `22_no_model_call_without_grant` | PASS | 303 ALLOW / 14 DENY decisions; every calling agent (12) appears in an ALLOW model_infer decision |
| `22_denials_do_not_produce_effects` | PASS | 14 DENY decisions carry no grant_id (nothing to execute) |
| `23_policy_refits_from_train` | PASS | 7 families refit from train rows; 0 differences |
| `24_exploratory_router_vs_fixed_composite` | PASS | on TRAIN the fixed composite was already better than the best single path (19/40 vs 13/40); on TEST router 22/48 vs best single 19/48 vs fixed composite 27/48 (router vs composite McNemar p=0.266846). EXPLORATORY: the composite is not the preregistered H1 comparator; it does not change H1, but no adaptive-routing advantage is visible against it. |
| `25_rerun_is_stable_and_effectively_deterministic` | PASS | same-prompt outputs: 1 of 1071 differ; same-question arm/task labels: 0 of 1584 differ; H1/H2/H3 supported flags identical=True. Run 1 is NOT a clean rerun (a generator bug changed 4 test questions); this compares only questions and prompts present identically in both runs |

## 4. Notes and limits observed during verification

- **Two places where a naive re-derivation disagrees with the recorded answer, and the
  documented rule wins.** For `c03_pairwise_debate`, the recorded answer is `parse(judge) or
  <prior>`, so a judge line like `Three` falls back to the debate answer; my first parser
  returned `None` there. For `c07`/`c02`, the answer is a majority with ties resolved to the
  earliest voter. Both are documented in `bench80.py`; after implementing the documented
  fallback the provenance check reached **0 mismatches**.
- **Run 1 was invalid, and it is preserved rather than deleted.** A generator used
  `list(set(...))`, whose order depends on Python's per-process string hash seed, so the
  replication process regenerated different task instances and overwrote the stored split. Run
  1's scored rows therefore did not correspond to its stored tasks. It is kept at
  `artifacts/e80_superseded_run1_nondeterministic/` and is **not evidence**. The fix
  (`sorted(set(...))` plus a TASK_SET_DRIFT refusal) is present in the verified run.
- **A post-registration arm exists and is correctly excluded.** `router_candidate_quality_first`
  was run after the frozen test pass. It is not in the hypothesis analysis; using it to decide
  H1 would be peeking. It is used only as the self-improvement candidate, evaluated on the
  held-out sets, and promotion is withheld.
- **Exploratory: the router is not better than a trivial fixed rule.** A fixed composite
  (`fixed_pot15_else_direct15`: program-of-thought for integer tasks, direct answer for label
  tasks) was already stronger **on train** (19/40 vs 13/40 for the best single path) and scores
  **27/48 on test vs the router's 22/48** (McNemar p=0.267). This composite is *not* the
  pre-registered H1 comparator — H1 asked about the best fixed **single** path — so it does not
  change H1. It does show that, on this evidence, adaptive routing buys nothing over a simple
  fixed rule. Reported as exploratory, not as a new hypothesis.
- **Identities are per-process, not durable.** Each pipeline stage (benchmark main, replication,
  memory, skill, mission) writes its own `identity_registries.jsonl` with **fresh keys** for the
  same agent names. Every model call still verifies against a key the project registered for
  that agent across all eight registries (0/1154 bad signatures), but an `agent-memory` key
  from one run does not verify a call from another. Do not describe these as durable identities.
- **The gate audit is a segmented chain.** `gate_audit.jsonl` holds **2 independent hash chains**
  concatenated (each starts at genesis `seq=0`, `prev=000…`), because two gate instances append
  to one file. Every segment's internal chain verifies (0 defects), but deleting a whole segment
  would not be detected by the chain alone; only the pinned bundle hash covers the whole file.
- **Rerun stability is strong once the task-set bug is accounted for.** Run 1 (superseded)
  differs from run 2 because a generator bug produced **4 different test questions**. Comparing
  only questions and prompts present identically in both runs: **0 of 1,584 arm/task labels
  differ** and **1 of 1,071 same-prompt outputs differ**, with no label change; H1/H2/H3 are
  identical. The pipeline is effectively deterministic for this experiment. Run 1 remains
  non-evidence because its stored task set did not match its scored rows.
- **The adaptive graph is not a like-for-like multi-agent comparison.** `c10` may call the 1.5B
  model, so its gain over the 0.5B single agent measures escalation, not coordination. The
  pre-registered H2 correctly excludes it.
- **The 1.5B/label split matters.** Program-of-thought is marked *not applicable* on label
  tasks (it would reproduce E79's calculator-on-labels failure). Those rows count as incorrect
  in accuracy, which is the conservative choice.
- **Signatures.** Every model call carries an Ed25519 agent signature and a prompt hash; every
  specialist identity self-signs an authority-free manifest. The signing keys are generated on
  the host. This proves the record was not edited after the fact; it does not prove who made it.
- **E79 baseline.** I independently recounted the E79 v2 bench rows and they match the
  reproduction table (986 calls, 167,172 tokens, A 10/104, B 35/104, C 12/32, D 8/32, E 10/32,
  SC2 11/32, T 14/104; replication A 5/32, B 11/32, T 3/32). The E79 v2 bundle hashes 27/27
  artifacts, its Merkle root reproduces, and its signature verifies.

## 5. Classification

| Claim | Class |
|---|---|
| Per-arm accuracies and paired statistics recompute from raw rows | **PASS** |
| Inference accounting (calls, tokens, per-model, per-split, zero cloud) | **PASS** |
| Pre-registration preceded the test run; splits are disjoint | **PASS** |
| Collaboration advantage at this model scale | **FAIL (measured negative; reported as such)** |
| Adaptive routing beats the best fixed path | **PARTIAL / not supported** |
| Bundle integrity (hashes, Merkle, signature) | **PASS (integrity only; self-signed key)** |
| Independent external witness / transparency log / third-party audit | **NOT EVALUABLE — none exists** |
| Public benchmark comparison (MultiAgentBench, LongMemEval, …) | **NOT EVALUABLE — not run** |

This report is not a certification. It is a second, separate re-computation of the same raw
evidence, and it agrees with the negative result the implementation session published.
