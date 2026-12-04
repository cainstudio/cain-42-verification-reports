# Sovereign Evolution 9 — Enforcement parity, route coverage and bypass analysis

Machine-readable sources:
- `EVOLUTION_9_EXECUTION_ROUTE_REGISTRY.json`, built by `scripts/sovereign/e9_routes.py` and the Evolution 8 static scanner;
- `trust_boundary_graph.json`.

Classification describes the source in this checkout. `deployed_state` describes production, and **nothing from Evolution 9 is deployed**.

## Parity matrix (side-effecting routes)
| Route | Decision point | Gate | Executor | Evidence | Negative test (side effect observed) | Class |
|---|---|---|---|---|---|---|
| R01 MCP stdio tools/call (TALOS mode) | MCPGate + JIT `MCP-TOOL:<tool>:<tenant>` | TALOS gate | confined worker | ledger + **receipt** | E8-M-010..092, E9-R-003 (no worker start, no file) | ENFORCED |
| R04 MCP stdio legacy child | MCPGate | — | child process | MCPGate log | E8-M-041 (refused when `CAIN_STDIO_REQUIRE_TALOS=1`) | PARTIALLY_ENFORCED |
| R05 MCP HTTP to remote server | MCPGate | — | remote host | MCPGate log | proxy regression | PARTIALLY_ENFORCED |
| R06 talos-coder commands | gate allowlist + JIT | TALOS gate | worker | ledger + receipt | E7-G-* | ENFORCED |
| R07 gate fs_read / fs_write | JIT FS rules (+ **if_match**) | TALOS gate | worker | ledger + receipt | E8-M-070, **E9-T-002/003/004** (file content checked) | ENFORCED |
| R08-R10 caller Python (sandbox, visual-ide) | JIT CATALOG-PYTHON-RUN | TALOS gate | worker | ledger + receipt | E8-C-* | ENFORCED (source) |
| R11 sparselogic synthesis | switch | — | container | service log | test_beta_withdrawal (tool never started) | **DISABLED** (source); live container old |
| R12 OpenShell execute-sandboxed | OpenShell policy (+ gate allowlist with `talos`) | gate with `talos` | gateway tree (local) / worker (talos) | openshell table (+ receipt) | **E9-O-001..004** (local Popen replaced by a failing stub) | PARTIALLY_ENFORCED (default `local`) |
| R15 governance differential from a git ref | — | — | in-process | report | **E9-S-001** (no HTTP caller) | OUT_OF_SCOPE_WITH_JUSTIFICATION |
| R22 gate op shell (new) | gate allowlist + JIT OPENSHELL-RUN | TALOS gate | worker | ledger + receipt | E9-O-003/004 | ENFORCED |
| R23 policy-change proposals (new) | approvals + invariants | — | none until loaded | bundle lineage | E9-G-001..014 | ENFORCED (library; no loader in the gate) |

The other routes are unchanged from Evolution 8: R02/R16 READ_ONLY_VERIFIED; R13/R14/R21 OUT_OF_SCOPE; R17-R20 NOT_TESTED. See the registry.

## Remaining protected bypasses (each one blocks G03)
| Route | Why it is still a bypass | Exact next action |
|---|---|---|
| R04 | without `CAIN_STDIO_REQUIRE_TALOS=1` the proxy starts a child tool server | owner: set it on every `cain wrap` deployment and install a gate tool registry |
| R05 | execution happens on a remote host | receiver-side verification of CAIN authorization (F2 receipts) on remote servers |
| R12 | default executor `local` | owner: set `CAIN_OPENSHELL_EXECUTOR=talos` (or `disabled`) on both gateway units, redeploy; then flip the default |
| R11 (production only) | live container predates the 403 switch | rebuild and redeploy `cain-cat-sparselogic-compiler` |
| R10 (production only) | live visual-ide image predates E8 | rebuild and redeploy with the gate socket mounted |
| R17-R20 | not traced one by one | per-service review |
| static scan | files with execution sinks nobody traced (count in the registry) | trace or remove |

## Bypass analysis: what Evolution 9 closed
| Id | Bypass | Before | Now |
|---|---|---|---|
| B14 | write after the target changed (TOCTOU on content) | the authorised write overwrote whatever was there | `if_match` checked on the written descriptor; PRECONDITION_FAILED, other writer's content kept |
| B15 | empty rule set → permissive defaults | `rules or defaults` | deny-all |
| B16 | policy change by an unreviewed actor | no governed path existed; any edit was a code change | proposal → invariants → threshold approvals → versioned bundle |
| B17 | high-impact actions authorized by a rule alone | possible | tier forces REQUIRE_APPROVAL + approver signature |
| B18 | OpenShell commands in the gateway process tree | only path | `talos` executor runs them in the worker; `disabled` runs nothing; no fallback |
| B19 | a refused / executed decision with no verifiable record outside the gate's ledger | none | signed receipt per decision |

## Not inventoried
HTTP clients and model-provider adapters (network egress), browser automation, shell scripts, the Rust enforcer, and code inside container images that is not in this repository.
