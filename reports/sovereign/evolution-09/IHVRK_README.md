# IHVRK — Sovereign Evolution 9 evidence kit

## 42-second orientation
This page takes 42 seconds to read. A real audit takes days.

1. **What CAIN-42 claims here.** An AI agent's protected action runs only through the TALOS gate: CAIN decides, TALOS verifies, and a sandboxed worker executes. New in this evolution:
   - every issued decision has a signed receipt;
   - a file write can be bound to the content it was authorised against;
   - a policy change, including one proposed by a model, takes effect only after approvers sign it.
2. **Where enforcement is implemented.** In `cain/talos/`, which is not in this kit (owner policy: source stays private; every source file is listed by SHA-256 in the manifest):
   - `talos_kernel.py`: verification;
   - `talos_sandbox_launcher.py`: isolation and the write precondition;
   - `talos_gate_service.py`: gate and receipts;
   - `cain_jit_engine.py` and `talos_policy_governance.py`: policy.
3. **What is verified.** On one host, by the project itself:
   - the tests (`EVOLUTION_9_TEST_RESULTS.json`);
   - 37/37 code mutants killed;
   - 12/12 formal properties with controls and mutants;
   - a clean-room re-run with no network.
4. **What is not verified.** Production use; multiple hosts; hosted CI; independent human review. See `EVOLUTION_9_RELEASE_GATES.json` (G10, G11, G12, G14) and `EVOLUTION_9_LIMITATIONS_AND_RESIDUAL_RISKS.md`.
5. **Command that checks this kit.** `python3 IHVRK_VERIFY.py --dir . --negative-controls` (stdlib only; exit 0 = PASS).
6. **Tests that show denied execution.** E9-R-003, E9-T-002, E9-T-004, E9-O-002 and E9-O-003, listed with their threats in `EVOLUTION_9_ADVERSARIAL_RESULTS.json`. Each one checks that no worker started, no file changed, or no local process was launched.
7. **What blocks production.** The `production_blockers` field in `EVOLUTION_9_RELEASE_GATES.json`.
8. **How to reproduce.** With a checkout of `lineage.head` (see the manifest), run `scripts/sovereign/cleanroom_e9.sh <commit>` as root. Or run `python3 IHVRK_VERIFY.py --dir . --reproduce --source <checkout>`.

## Prerequisites
- **Integrity check:** Python ≥ 3.8 and nothing else.
- **Reproduction:**
  - Linux with Landlock (ABI ≥ 4) and user namespaces;
  - root (the worker sandbox needs it);
  - Python 3.14, cryptography 46.0.5, z3-solver 5.1.0.0, pytest 9.0.2 (the recorded versions);
  - a checkout of the recorded commit.

## Trust model: what a PASS proves
| Check | Proves | Does not prove |
|---|---|---|
| Manifest hashes and sizes | the files are the ones the manifest lists; nothing was added or removed | that their contents are true |
| Tarball digest | the tarball matches its `.sha256` file | anything, if both were replaced together (the bundle is unsigned) |
| Sample receipts (pure-Python Ed25519) | the receipt key of a disposable gate signed exactly these fields | that the decision was correct; the key was deleted after signing, so it signs nothing else |
| `--reproduce` | the recorded tests and model give the same results again in your environment | that production runs this code; a run on the developer's host is not independent |
| Negative controls | the verifier detects an altered file, a missing file, an extra file, a wrong manifest hash and a forged receipt | that every possible tampering is detected |

**Signatures.** The bundle is not signed: Evolution 9 used no release key. To trust it, compare the tarball digest with the one published by the project through a channel you trust, or reproduce from source. The sample-receipt public key is in `receipt_samples.json` and belongs to a throwaway gate, not to production.

## Files
See `EVOLUTION_9_IHVRK_MANIFEST.json`: every file is listed exactly once, with its SHA-256 and size; the manifest and the tarball are the only exceptions. Unlisted, missing or altered files fail verification (exit codes 13, 11, 12).
