# Sovereign Evolution 9 — Change ledger

Start: `d7987bcf` on `ironclad-prompt8-qualification`. Source commit: `b0c21e60`. The evidence commit follows it.

Peers' uncommitted work in the shared tree was not touched. That includes `cain/mcpgate_guard_stack.py`, which was modified by another session during this run and left out of every commit. No push, no deploy, no publish, no DNS, key or workflow change.

| File | Change | Security effect | Tests | Remaining limitation |
|---|---|---|---|---|
| `cain/talos/talos_receipts.py` (new) | signed decision receipts: build, sign, verify | verifiable record of each decision; cannot authorize | E9-R-001..008 | key in the gate process |
| `cain/talos/talos_policy_governance.py` (new) | proposal → invariants → threshold approvals → versioned bundle → engine; rollback; lineage | a model's policy text cannot take effect alone | E9-G-001..010, 014 | no loader in the gate |
| `cain/talos/cain_jit_engine.py` | `impact_tier`; emergency denies; `rules=[]` is deny-all (was: permissive defaults) | high-impact needs approval; a fail-open path closed | E9-G-006/011/012 | tiers assigned manually |
| `cain/talos/cain_talos_protocol.py` | `ExecutionRequest.if_match_sha256` (signed; omitted when None); `PRECONDITION_ABSENT` | TOCTOU on write content | E9-T-001..006 | FS_WRITE only |
| `cain/talos/talos_sandbox_launcher.py` | FS_WRITE precondition on one descriptor under `flock`; O_EXCL for ABSENT; `fcntl`/`hashlib`/`stat` imported before Landlock | write fails if the content changed | E9-T-002/003, L01-L03 | advisory lock |
| `cain/talos/talos_ledger.py` | `audit_head()` | receipts cite the audit chain head | E9-R-007 | — |
| `cain/talos/talos_gate_service.py` | receipt key (separate), receipts on every result, `fs_write` `if_match`, op `shell` with gate allowlist, rule OPENSHELL-RUN, status shows receipt kid and public key | — | E9-R, E9-T, E9-O | policy digest changed (new rule): re-export needed on deploy |
| `cain/talos/talos_gate_client.py` | `fs_write(if_match=)`, `run_shell()` | — | E9-T, E9-O | — |
| `platform-gateway/cain_openshell_gateway.py` | `CAIN_OPENSHELL_EXECUTOR` = local (default) / talos / disabled, no fallback | OpenShell can run in the TALOS worker | E9-O-001..002; existing vetting tests | default unchanged |
| `tests/sovereign/evolution_07/test_e7_enforcement.py` | inventory lists the two new modules (asserted sink-free) | keeps the inventory guard meaningful | E7 suite | — |
| `tests/sovereign/evolution_08/test_e8_mcp_talos_enforcement.py` | `shell` is now a real op; the bare request must still be refused (MALFORMED, no worker) | no lost coverage | E8-M-032 | — |
| `tests/sovereign/evolution_09/*` (new) | 68 tests, threat-labelled | — | — | fixtures are harmless tools in a temporary gate |
| `verification/sovereign/e9_governance_receipts_z3.py` (new) | 12 properties with controls and mutants | — | E9-L-001 | ideal digests/signatures |
| `scripts/sovereign/{e9_routes,evidence_pipeline_e9,mutation_e9,benchmark_e9,sample_receipts_e9,verify_evolution_09}.py`, `cleanroom_e9.sh` (new) | registry, pipeline, mutation (HARNESS_ERROR never counts as KILLED), benchmark, stdlib verifier with pure-Python Ed25519, clean room | — | — | — |
| `reports/sovereign/evolution-09/*` (new) | baseline, reports, evidence, bundle | — | — | unsigned |

Found and fixed during the work (not in the prompt):
- `rules=[]` fail-open in the JIT engine.
- The launcher's post-Landlock imports, which made the precondition path fail with EACCES.
- The mutation plugin for launcher mutants crashed (frozen dataclass), which would have produced three false KILLED results. The harness now records such runs as HARNESS_ERROR, and all three mutants were then killed by named tests.
