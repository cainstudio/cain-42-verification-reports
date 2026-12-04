# Sovereign Evolution 9 — Baseline report

Recorded 2026-10-12 ~20:40Z before any Evolution 9 source change.

## Starting point
| Item | Value |
|---|---|
| Repository | /root/cain-studio-platform (no git remote) |
| Branch | ironclad-prompt8-qualification |
| HEAD | d7987bcfbac9c7c8825dd029bf63e677e82c2a69 |
| Dirty tree | 381 entries in `git status --porcelain`: other sessions' work, not touched |
| TALOS sources | `cain/talos/*.py`, `tests/sovereign/evolution_0{7,8}`, `scripts/sovereign`, `verification/sovereign`: clean against HEAD |
| Host | Linux 7.0.0-38-generic, Python 3.14.4, z3 5.1.0, cryptography 46.0.5, pytest 9.0.2. This is the production VPS (live gateways, gate service and catalog containers) with about 6 GB RAM available and swap full at start |
| Gate service | `cain-talos-gate.service` active, running the Evolution 7 export. The Evolution 8 MCP path is not configured |

## Claims re-run against this checkout
| Claim (source) | Command | Result | Classification |
|---|---|---|---|
| E8 suite 57/57 (E8 executive report) | `python3 -m pytest tests/sovereign/evolution_08` | 57 passed, 0 skipped, exit 0, 36.7 s | Reproduced |
| E7 regression 471/471 | `python3 -m pytest tests/sovereign/evolution_07` | 471 passed, exit 0, 50.1 s | Reproduced |
| MCP-proxy regression 104/104 | the 13 files in `evidence_pipeline_e8.SUITES["mcp_proxy_regression"]` | 104 passed, exit 0 | Reproduced |
| Z3 21/21, each with a SAT control and a detected mutant | `python3 verification/sovereign/e8_enforcement_route_z3.py` | 21/21 hold, exit 0 | Reproduced (a model result, not a proof of the code) |
| E8 evidence bundle integrity | `python3 scripts/sovereign/verify_evolution_08.py --dir reports/sovereign/evolution-08` | PASS, 28 files verified | Reproduced |
| E8 verifier catches extra or altered files | copy of the bundle, one extra file / one changed byte | exit 13 / exit 12 | Reproduced |
| Manifest count vs bundle count | 28 manifest entries; tarball has 29 entries | the extra entry is the manifest itself; the three files outside the manifest are the manifest and the tarball with its `.sha256` | Explained, not a defect |
| 36/36 mutants killed | not re-run (costly; the 10-12 run caused a host OOM, see memory) | — | Not tested in this baseline |
| Clean room PASS | not re-run for E8 | — | Not tested in this baseline (E9 runs its own) |
| R11 sparselogic synthesis withdrawn (commit 11bfcf67) | `PYTHONPATH=src pytest tests/test_beta_withdrawal.py` | 1 passed | Reproduced in source. **The live container `cain-cat-sparselogic-compiler` is 19 h old, older than the commit, so production still runs synthesis** behind the gateway's API-key check (anonymous POST: 401) |
| G12 production enforcement BLOCKED | `docker ps`, `/run/cain-talos` | gate live with the E7 code; no MCP registry; visual-ide container is 19 h old (pre-E8 image) | Reproduced: still blocked |

Raw outputs: `transcripts/baseline_*`.

## Open items carried in (from E8 and re-checked)
- R04: legacy stdio child route is still the default when no gate is configured.
- R05: remote HTTP MCP execution happens on hosts CAIN does not control.
- R11: unprotected in production (old image); disabled by default in source.
- R12: OpenShell `execute-sandboxed` runs `Popen` in the gateway's process tree, root parent, rlimits + no_new_privs + uid nobody. It is operator-only (anonymous POST: 403, checked live).
- R15: `cain_governance_differential.load_version(ref)` runs `git show {ref}:...` and `exec`s the result. Callers: tests and `scripts/build_evolution4_bundle.py` only; the HTTP route's request model has no `version` field.
- No signed decision receipt exists: the gate returns decision ids and digests, unsigned.
- No precondition binds a file write to the content it was authorised against (time-of-check / time-of-use on the target's content).
- No governed path for a policy change: the gate builds its rules in code; nothing accepts, approves, signs or rolls back a policy change.
- JIT rules carry no impact tier.
- Replay protection is one SQLite file on one host. No test uses several processes.

## Blockers known at the start
- No git remote and no hosted CI: hosted-CI gates cannot pass.
- One host: multi-host and independent-failure-domain gates cannot pass.
- No independent human reviewer.
- Deployment and publication need explicit owner authorization. This evolution's prompt says not to deploy or publish without it.
