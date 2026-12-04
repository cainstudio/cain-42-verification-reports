# Sovereign Evolution 8 — Baseline (before any Evolution 8 change)

Recorded 2026-10-12, session cain-studio-platform-6b. Host: Linux 7.0.0-38-generic x86_64, Python 3.14.4, euid 0,
z3 5.1.0, mcp SDK 2.2.0 (protocol 2025-11-25 latest), the production VPS (shared with live services).

## Lineage

| Item | Value |
|---|---|
| Repository | /root/cain-studio-platform (no git remote: `git remote -v` is empty) |
| Branch | ironclad-prompt8-qualification |
| HEAD at start | 310cf9920b6127e1e50977a17fdbb2cdc1c992d9 |
| Evolution 7 base 310cf992 is an ancestor of HEAD | yes (`git merge-base --is-ancestor` exit 0; it IS HEAD) |
| Working tree | not clean: about 395 changed/untracked paths from other sessions; none reset, cleaned or stashed |
| Evolution 8 commit | 4352a650 (source and tests); evidence and register files committed separately |

## Uncommitted work found in the tree (not written by this session)

At 17:22-17:27Z a non-Claude agent (`agy`, which stopped at its quota) had left uncommitted edits:
`cain/talos/talos_gate_service.py` (+318 lines: ops `mcp_call`, `tools_list`, `python`, `fs_read`, `fs_write`, a
hardcoded tool registry), a new untracked `cain/talos/talos_gate_client.py`, and a rewritten
`talos-coder/daemon/talos_gate_client.py`. Session -72, which owns Evolution 7, confirmed they were not its own.
Defects found by reading them, none of which was ever deployed:

| # | Defect | Effect |
|---|---|---|
| A1 | `hashlib`, `Dict`, `Any` used, never imported | op `python` always failed with GATE_INTERNAL_ERROR (fail-closed, by accident) |
| A2 | new ops took `owner`/tenant from the request, defaulting to "tenant-default", with no format check | caller-chosen tenant |
| A3 | tool `python_eval` ran caller-supplied code under the generic MCP allow rule | arbitrary code for any socket client |
| A4 | `mcp_call` FS_READ/FS_WRITE took `realpath` of any caller path | reads/writes anywhere the worker scope allowed |
| A5 | JIT rules FS-READ/FS-WRITE matched target `.*` | policy did not confine file targets |
| A6 | rule set changed the policy digest the live gate would pin on restart | unreviewed policy on next restart |
| A7 | the untracked client broke Evolution 7 static test E7-E-050 | E7 suite red |

The talos-coder client rewrite was restored to its committed version (a copy is kept outside the repository). The
gate service and the new client were rewritten in Evolution 8 (see EVOLUTION_8_BYPASS_ANALYSIS.md).

## Baseline tests (unmodified code)

| Suite | Command | Result |
|---|---|---|
| MCP proxy and MCPGate (15 files) | `python3 -m pytest -q tests/test_mcp_proxy_*.py tests/test_mcpgate_*.py tests/test_sovereign_e2_*.py tests/test_sovereign_e3_*.py tests/test_cain42_fabric_runtime_wiring.py tests/sovereign/test_mcp_integration.py ...` | 103 passed, 1 failed |
| the 1 failure | `test_sovereign_e3_resource_exhaustion.py::test_burst_of_unauthorized_requests_never_executes` | `RuntimeError: can't start new thread`, caused by the 3 GiB address-space cap this session used (`prlimit --as`). Without the cap: 11/11 passed. An environment artefact, not a code fault |
| Evolution 7 gate + enforcement | `python3 -m pytest -q tests/sovereign/evolution_07/test_e7_talos_gate.py tests/sovereign/evolution_07/test_e7_enforcement.py` | failed E7-E-050 (A7) until the inventory listed the new module; then 117 passed |
| Evolution 7 full (peer -6d's run) | `tests/sovereign/evolution_07` | 154 passed + the E7-E-050 failure |

## Execution paths identified at baseline (from Evolution 7's own inventory)

Only talos-coder's commands crossed the TALOS gate. Explicitly outside it: the MCPGate stdio tool servers
(`cain/mcp_proxy.py` forwarded every allowed call to a child process it started), the gateway's in-process
handlers, and every catalog service. Full list: EVOLUTION_8_EXECUTION_ROUTE_REGISTRY.json.

## Initial release gates

As at the end of Evolution 7: G03 PARTIAL (declared paths only), G10/G11/G12/G14 BLOCKED, G13 NOT_RUN.
