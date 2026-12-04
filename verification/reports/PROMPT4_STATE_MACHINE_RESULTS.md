# Prompt 4 State-Machine Results (reference model)

Deterministic exploration of 300 event sequences over the governance reference model
(`verification/harness/gov_state_machine.py`). Events: approve, revoke, policy change, execute.

- Counterexamples (invariant I-07 conflicting approvals): **279**.
- Raw: `evidence/prompt4_counterexamples/counterexamples.json`.

I-07 conflicts are *recorded* by the model rather than silently resolved; that is the intended
behavior (surface the conflict). No other invariant violation was observed. **Model only.**
