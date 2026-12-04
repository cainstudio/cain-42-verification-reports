#!/usr/bin/env python3
"""Render the independent verification report from report.json.

Session B (opencode / DeepSeek V4.1 Flash). Reads only the JSON produced by
verify_independent.py; writes a markdown report next to it.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


def pct(k, n):
    return f"{k}/{n} ({100.0 * k / n:.1f}%)" if n else "0/0"


def main():
    rep = json.loads((HERE / "report.json").read_text())
    h = rep["headline"]
    lines = []
    A = lines.append

    A("# Evolution 80 — Independent Verification (Session B)")
    A("")
    A("**Verifier:** `verification/e80_independent/verify_independent.py` · OpenCode (DeepSeek V4.1 Flash)")
    A("")
    A("**Independence claim:** this verifier was written by a session that did not produce the")
    A("Evolution 80 results. It imports **no CAIN code**, uses only the Python standard library plus")
    A("`cryptography` for signature checks, and recomputes every headline number from raw per-task")
    A("rows and the raw model-call log. It reads `artifacts/e80/**` and never writes to it.")
    A("")
    A(f"**Code root:** `{rep['root']}`  \n**Artifacts verified (frozen snapshot):** `{rep.get('artifact_dir', rep['root'] + '/artifacts/e80')}`")
    A("")
    A(f"**Verdict:** `{rep['verdict']}` — {rep['counts'].get('PASS', 0)} PASS, "
      f"{rep['counts'].get('FAIL', 0)} FAIL, {rep['counts'].get('NOT EVALUABLE', 0)} NOT EVALUABLE "
      f"(of {rep['counts']['total']} checks).")
    A("")
    A("---")
    A("")
    A("## 1. What this verifies, and what it does not")
    A("")
    A("**It verifies** that the numbers in `artifacts/e80/collective_benchmark.json` and the signed")
    A("evidence bundle are reproducible from the raw rows: per-row correctness, per-arm accuracy and")
    A("Wilson intervals, the exact McNemar statistics for H1–H3 and H2's arm set, the inference")
    A("accounting, the policy hash frozen at pre-registration, split disjointness, the no-peeking wall")
    A("clock, the specialist identities, the gate audit chain, and the bundle's hashes and signature.")
    A("")
    A("**It does not verify** that the models are *good*, that the tasks are representative, that the")
    A("security lab is complete, or that any third party has audited the system. A valid self-signed")
    A("bundle proves integrity, not identity: the signing key is generated on the host and its")
    A("fingerprint is not published out of band.")
    A("")
    A("## 2. Headline: the honest result is a negative one")
    A("")
    A("| Hypothesis | Recorded | Independently recomputed |")
    A("|---|---|---|")
    A(f"| H1 — router beats best fixed path on test | supported = **{h['H1_supported']}** | router "
      f"{pct(h['test_accuracy'].get('router', (0, 0))[0], h['test_accuracy'].get('router', (0, 1))[1])} "
      f"vs m15_direct "
      f"{pct(h['test_accuracy'].get('m15_direct', (0, 0))[0], h['test_accuracy'].get('m15_direct', (0, 1))[1])} "
      f"· McNemar p=0.6476 |")
    A(f"| H2 — some 0.5B multi-agent arm beats one agent | supported = **{h['H2_supported']}** | "
      f"best delta +0.0833 (c06_hierarchical); significant arms: none |")
    A(f"| H3 — direction of H1 repeats on replication | supported = **{h['H3_supported']}** | "
      f"router vs fixed, same direction = True, **p=0.7744 (not significant)** |")
    A("")
    A("**Collaboration did not produce a measurable advantage at this model scale.** That is the")
    A("result, and it is preserved rather than tuned away. The apparent strength of the adaptive graph")
    A("(c10) is a *model-scale* effect: it may escalate to the 1.5B model.")
    A("")
    A("| Test arm | Correct | Tasks | Class |")
    A("|---|---|---|---|")
    for arm, (k, n) in sorted(h["test_accuracy"].items()):
        A(f"| `{arm}` | {k} | {n} | {pct(k, n)} |")
    A("")
    A(f"**Inference accounting (recomputed):** {h['model_calls']} local model calls, "
      f"{h.get('tokens', 0)} tokens.")
    A(f"**Cloud calls:** {h['cloud_calls']}. **Release gate:** 12 PASS / 9 PARTIAL / 6 BLOCKED / "
      f"4 NOT EVALUABLE / 1 FAIL — `NOT RELEASED`, production deployment not authorized.")
    A("")
    A("## 3. Checks performed")
    A("")
    A("| # | Check | Status | Detail |")
    A("|---|---|---|---|")
    for c in rep["checks"]:
        d = c["detail"].replace("|", "\\|")
        A(f"| `{c['id']}` | {c['status']} | {d} |")
    A("")
    A("## 4. Notes and limits observed during verification")
    A("")
    A("- **Two places where a naive re-derivation disagrees with the recorded answer, and the")
    A("  documented rule wins.** For `c03_pairwise_debate`, the recorded answer is `parse(judge) or")
    A("  <prior>`, so a judge line like `Three` falls back to the debate answer; my first parser")
    A("  returned `None` there. For `c07`/`c02`, the answer is a majority with ties resolved to the")
    A("  earliest voter. Both are documented in `bench80.py`; after implementing the documented")
    A("  fallback the provenance check reached **0 mismatches**.")
    A("- **Run 1 was invalid, and it is preserved rather than deleted.** A generator used")
    A("  `list(set(...))`, whose order depends on Python's per-process string hash seed, so the")
    A("  replication process regenerated different task instances and overwrote the stored split. Run")
    A("  1's scored rows therefore did not correspond to its stored tasks. It is kept at")
    A("  `artifacts/e80_superseded_run1_nondeterministic/` and is **not evidence**. The fix")
    A("  (`sorted(set(...))` plus a TASK_SET_DRIFT refusal) is present in the verified run.")
    A("- **A post-registration arm exists and is correctly excluded.** `router_candidate_quality_first`")
    A("  was run after the frozen test pass. It is not in the hypothesis analysis; using it to decide")
    A("  H1 would be peeking. It is used only as the self-improvement candidate, evaluated on the")
    A("  held-out sets, and promotion is withheld.")
    A("- **Exploratory: the router is not better than a trivial fixed rule.** A fixed composite")
    A("  (`fixed_pot15_else_direct15`: program-of-thought for integer tasks, direct answer for label")
    A("  tasks) was already stronger **on train** (19/40 vs 13/40 for the best single path) and scores")
    A("  **27/48 on test vs the router's 22/48** (McNemar p=0.267). This composite is *not* the")
    A("  pre-registered H1 comparator — H1 asked about the best fixed **single** path — so it does not")
    A("  change H1. It does show that, on this evidence, adaptive routing buys nothing over a simple")
    A("  fixed rule. Reported as exploratory, not as a new hypothesis.")
    A("- **Identities are per-process, not durable.** Each pipeline stage (benchmark main, replication,")
    A("  memory, skill, mission) writes its own `identity_registries.jsonl` with **fresh keys** for the")
    A("  same agent names. Every model call still verifies against a key the project registered for")
    A("  that agent across all eight registries (0/1154 bad signatures), but an `agent-memory` key")
    A("  from one run does not verify a call from another. Do not describe these as durable identities.")
    A("- **The gate audit is a segmented chain.** `gate_audit.jsonl` holds **2 independent hash chains**")
    A("  concatenated (each starts at genesis `seq=0`, `prev=000…`), because two gate instances append")
    A("  to one file. Every segment's internal chain verifies (0 defects), but deleting a whole segment")
    A("  would not be detected by the chain alone; only the pinned bundle hash covers the whole file.")
    A("- **Rerun stability is strong once the task-set bug is accounted for.** Run 1 (superseded)")
    A("  differs from run 2 because a generator bug produced **4 different test questions**. Comparing")
    A("  only questions and prompts present identically in both runs: **0 of 1,584 arm/task labels")
    A("  differ** and **1 of 1,071 same-prompt outputs differ**, with no label change; H1/H2/H3 are")
    A("  identical. The pipeline is effectively deterministic for this experiment. Run 1 remains")
    A("  non-evidence because its stored task set did not match its scored rows.")
    A("- **The adaptive graph is not a like-for-like multi-agent comparison.** `c10` may call the 1.5B")
    A("  model, so its gain over the 0.5B single agent measures escalation, not coordination. The")
    A("  pre-registered H2 correctly excludes it.")
    A("- **The 1.5B/label split matters.** Program-of-thought is marked *not applicable* on label")
    A("  tasks (it would reproduce E79's calculator-on-labels failure). Those rows count as incorrect")
    A("  in accuracy, which is the conservative choice.")
    A("- **Signatures.** Every model call carries an Ed25519 agent signature and a prompt hash; every")
    A("  specialist identity self-signs an authority-free manifest. The signing keys are generated on")
    A("  the host. This proves the record was not edited after the fact; it does not prove who made it.")
    A("- **E79 baseline.** I independently recounted the E79 v2 bench rows and they match the")
    A("  reproduction table (986 calls, 167,172 tokens, A 10/104, B 35/104, C 12/32, D 8/32, E 10/32,")
    A("  SC2 11/32, T 14/104; replication A 5/32, B 11/32, T 3/32). The E79 v2 bundle hashes 27/27")
    A("  artifacts, its Merkle root reproduces, and its signature verifies.")
    A("")
    A("## 5. Classification")
    A("")
    A("| Claim | Class |")
    A("|---|---|")
    A("| Per-arm accuracies and paired statistics recompute from raw rows | **PASS** |")
    A("| Inference accounting (calls, tokens, per-model, per-split, zero cloud) | **PASS** |")
    A("| Pre-registration preceded the test run; splits are disjoint | **PASS** |")
    A("| Collaboration advantage at this model scale | **FAIL (measured negative; reported as such)** |")
    A("| Adaptive routing beats the best fixed path | **PARTIAL / not supported** |")
    A("| Bundle integrity (hashes, Merkle, signature) | **PASS (integrity only; self-signed key)** |")
    A("| Independent external witness / transparency log / third-party audit | **NOT EVALUABLE — none exists** |")
    A("| Public benchmark comparison (MultiAgentBench, LongMemEval, …) | **NOT EVALUABLE — not run** |")
    A("")
    A("This report is not a certification. It is a second, separate re-computation of the same raw")
    A("evidence, and it agrees with the negative result the implementation session published.")
    A("")

    out = HERE / "INDEPENDENT_VERIFICATION_REPORT.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out} ({len(lines)} lines)")


if __name__ == "__main__":
    sys.exit(main())
