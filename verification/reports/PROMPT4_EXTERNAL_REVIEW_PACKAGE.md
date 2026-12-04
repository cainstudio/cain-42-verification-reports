# Prompt 4 External Review Package

Self-contained: the release ZIP contains everything below.

- Source/artifacts: `verification/` tree; source commit recorded in the manifest.
- Dependencies: Python 3.8+; `cryptography==46.0.5` (Ed25519 only).
- Reproduction: extract ZIP; `python3 reproduce.py`; `python3 -m pytest verification/tests -q`;
  `python3 verification/scripts/mutation_test.py`; `python3 verification/scripts/benchmark_components.py`.
- Expected: reproduce.py PASS (tamper -> FAIL); 55 tests pass; mutation 9/9 killed; benchmarks as reported.
- Fixtures/counterexamples: `evidence/prompt4_counterexamples/`, `evidence/prompt4_fault_matrix.json`.
- Known limitations: model/mock only; no production observation; no independent reproduction.

**This package is NOT independently reproduced.** No reviewer results are filled in.
