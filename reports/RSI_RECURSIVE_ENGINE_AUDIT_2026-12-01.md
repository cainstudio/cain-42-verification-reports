# CAIN-42 RSI — recursive discovery engine campaign, 2026-12-01

**Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL.**
No external reproduction has been obtained. Evidence is record-level unless stated.

## 1. Evidence audit (reconciliation, not a count)

- **15 public squares**, all `VERIFIED` at their last clean-copy check; they map to **14 bundles plus one index**, so they are **not 15 independent experiments**. SQ15 is the study index (a count, not a run).
- Three squares are older lines on different substrates: SQ08 (E95 composition, 0→79/90), SQ09 (E135 tier-8, 35/48), SQ10 (E129 compounding library, 8→35→35). SQ11–SQ14 are the 2026-11-30 RSI line (second-order null, headroom, capability acquisition, improver).
- **Correlated evidence is common.** SIA-7C, SIA-7F, SIA-8C, SIA-9C, SIA-10C, SIA-11R, SIA-13R, SIA-17S and SIA-18C share one sparse-discovery simulator, one SESOI convention and one team; OEL-1/OEL-1R share the SAME engine and a fresh salt, not two engines. XLT-1 and CLT-1 audit different design spaces. The RL-2D line now has three records: the original UNDERPOWERED pilot, a powered replication (OMEGA-000001377), a second powered replication (OMEGA-000001483), and PDI-1 (OMEGA-000001486).
- **Level E has four independent negatives, not one.** LEV-1 (NOT_SUPPORTED, one meta-step n.s.), LEV-2 (IMPROVER_NOT_IMPROVED, self-rewrite −0.016/−0.020), LEVEL-E-1 (exact tie, fixed point), LEVEL-E-3 (Δ 0.0000, product ceiling). LEV-3 (this campaign) adds a fifth: at equal compute, fidelity lowers regret and improves ordering but misses its preregistered gates. **The Level E barrier is not broken.** The convergent explanation is that the selection signal and the saturated product space bind before the research process does.
- **Known statistical weaknesses.** RSD-1 found 80.0% of 50 matched contrasts underpowered (median MDE 16.4 points); its own square page carries a warning that one verifier invocation checked 0 items before a later hardening. Several squares report "internal replication" only. **External reproductions: 0.**
- **Websites.** All three roots serve the same 15-square registry and the same evidence bundles. The public counts are deduplicated by bundle, not by test case or verifier check.

## 2. New sealed evidence

### PDI-1 — ambiguity-aware primitive identification (OMEGA-000001486, SUPPORTED)

Question: the powered RL-2D replication confirmed joint primitive scoring but solved only 0.792 on its original family. Why, and can it be repaired at bounded cost?

- Mechanism: the true primitive is **always** exactly consistent with the labels. At **32 rows**, **3.78** primitives are exactly consistent on F1 (4.0 on the unseen F3); a first-index tie-break is therefore a guess. At 64 rows the set is 1.05; at 96 it is 1.00.
- Repair: buy fresh rows until the consistent set is a singleton (cap 96). Mean cost **43 rows**.
- Result (2 cold salts × 96 worlds × 3 families; 576 rows re-derived by an independent verifier):
  - F1: joint32 **0.729**, joint64 **0.990**, joint96 **1.000**, disamb96 **1.000**, agreement32 **0.167**.
  - Held-out F3: joint32 **0.359**, disamb96 **0.964**.
  - Held-out F2 (XOR alone): **1.000** for every joint arm (control).
  - Identification F1: joint32 **0.729** → disamb96 **1.000**.
- Hypotheses H1–H7 all supported; verifier 26/26; tamper suite; no model calls.
- Limit: constructed Boolean microcosm; the 16-literal + 28-pair alphabet is operator-declared; the consistency test is exact only for this disjunctive class.

### LEV-3 — breadth or fidelity in the selection signal? (OMEGA-000001488, NOT_SUPPORTED)

- 40 cold lineages, equal 18 world-evaluations per arm: WIDE 18×1, DEEP 6×3, DEEPER 3×6, WIDE6 control.
- Mean sealed AUC: WIDE **0.3995**, DEEP **0.4074**, DEEPER **0.3876**; oracle regret **0.063 → 0.023**; rank fidelity **0.608 → 0.702**.
- Preregistered gates missed: H1 p=0.714, H2 p=0.090, H4 p=0.066. DEEPER is worse than DEEP, so there is an interior optimum, not "more averaging is better".
- **Verdict NOT_SUPPORTED.** The near-miss and the full curve are published.

## 3. Acceptance criteria

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Existing evidence audited and reconciled | **PARTIAL** | 15 squares reconciled in this report; a machine-readable parent/child graph is not yet published. |
| 2 | Working recursive discovery architecture | **PARTIAL** | Research director/hypothesis/evaluator/auditor/adversary/lineage components exist across the line; no single organism wires all ten. |
| 3 | Preregistered Level E campaign | **PASS (executed)** | LEV-1/2, LEVEL-E-1/3, LEV-3 all preregistered; all report Level E not established. |
| 4 | Matched-compute baselines | **PASS** | LEV-3 equal 18 world-evaluations per arm; PDI-1 equal row budget; RL-2D powered arms share 32 rows. |
| 5 | Fresh held-out evaluation | **PASS (bounded)** | PDI-1 F2/F3 held out; LEV-3 eval world disjoint; two cold salts each. |
| 6 | Multi-generation lineage tracking | **PARTIAL** | LEV-3 is one generation of selection; E129/META-1/OEL carry multi-generation curves, but no six-generation Level E campaign exists. |
| 7 | Adversarial evaluation | **PARTIAL** | Tamper suites and poison controls exist per study; no single adversarial RSI suite attacks every claim. |
| 8 | Independently executable verification | **PASS (record-level)** | PDI-1 26/26 and LEV-3 26/26 from clean copies; no CAIN import. |
| 9 | Public research records | **PASS** | Both pages, snapshots, claims, bundles, squares and blocks live on 3 sites + HF mirror. |
| 10 | Three-site synchronization | **PASS** | Same registry, claims and blocks on cainstudio.online, mcpgate.online, clawx.click. |

**Strongest newly demonstrated capability:** PDI-1 turns a 27% identification failure into an exact one at a measured mean cost of 43 rows, and explains the failure mechanistically (exactly-consistent ambiguity), rather than adding a search budget.

**Most important remaining limitation:** **Level E is not established.** Four independent designs converge on no measured improvement of the improver. The binding constraint is the quality of the evidence signal used to promote a process, not the amount of search or the depth of recursion. Until a design makes the *produced process* the endpoint across a generation boundary and clears a powered, held-out, replicated gate, CAIN-42 has ordinary recursive improvement and no proven meta-improvement.

## 4. Artifacts

- PDI-1: `https://clawx.click/evidence/e485-pdi1-primitive-identification-2026-12-01/` · `/pdi1.html` · `verify_pdi1_offline.py`
- LEV-3: `https://clawx.click/evidence/e486-lev3-selection-fidelity-2026-12-01/` · `/lev3.html` · `verify_lev3_offline.py`
- Code: `cain/pdi/`, `cain/level_e2/`, `scripts/evolution_pdi/`, `scripts/evolution_lev3/`
- All negatives retained; no claim upgraded.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL.** Team: Vincent Noriega (founder) and his two co-founders.
