# Sovereign Evolution 9 — Execution Route Coverage

## Executive Summary
This document provides an exhaustive inventory and coverage analysis of all agent, tool, service, plugin, and operator execution paths in the CAIN-42 platform. It formalizes the execution boundary under the operating invariant:
**NO AUTHORIZATION → NO EXECUTION**
**AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS**

Machine-readable source: `EVOLUTION_9_EXECUTION_ROUTE_REGISTRY.json` / `execution_route_registry.json`.
Trust boundary graph: `trust_boundary_graph.json`.

Total Cataloged Routes: 23
- **ENFORCED:** 9 routes (R01, R06, R07, R08, R09, R10, R22, R23, and internal gate channels in source)
- **READ_ONLY_VERIFIED:** 2 routes (R02, R16)
- **PARTIALLY_ENFORCED:** 3 routes (R04, R05, R12)
- **DISABLED:** 1 route (R11 in source)
- **OUT_OF_SCOPE_WITH_JUSTIFICATION:** 4 routes (R13, R14, R15, R21)
- **NOT_TESTED:** 4 routes (R17, R18, R19, R20)

In addition, an automated static AST analysis identified **73 untraced files with potential execution sinks** (`os.system`, `subprocess.Popen`, `exec`, `eval`, or socket writes) outside the verified TALOS boundary. These are explicitly cataloged in the registry and block release gate G03 from unconditional PASS.

---

## Detailed Route Coverage Inventory

### R01: MCP stdio tools/call (TALOS mode)
- **Classification:** ENFORCED (Source)
- **Deployed State:** NOT_DEPLOYED (Live gateway lacks gate tool registry)
- **Owner:** MCPGate stdio proxy + TALOS gate
- **Effect Category:** Tool code execution in confined worker
- **Required Identity:** `SO_PEERCRED` UID of proxy + MCPGate authenticated session
- **Tenant Boundary:** Tenant grant per tool in the gate registry
- **Policy Path:** MCPGate policy evaluation -> CAIN JIT rule `MCP-TOOL:<tool>:<tenant>`
- **Enforcement Point:** `TalosVerifyKernel.execute` -> `run_confined` (namespaces, Landlock, seccomp, cap drop)
- **Evidence Path:** TALOS durable ledger intent row + hash-chained audit + signed decision receipt
- **Tests:** E8-M-010..092, E9-R-003 (verifies zero worker processes, zero files on refusal)

### R02: TALOS gate tools_list discovery
- **Classification:** READ_ONLY_VERIFIED
- **Deployed State:** Live in production
- **Owner:** TALOS gate service
- **Effect Category:** None (tool metadata discovery)
- **Required Identity:** `SO_PEERCRED` UID
- **Tenant Boundary:** Tenant filter applied to returned tool list
- **Policy Path:** Per-UID permitted operation set
- **Enforcement Point:** `Gate.handle` op `tools_list`
- **Evidence Path:** None (strictly read-only)
- **Tests:** `test_discovery_runs_nothing`, E8 discovery suites

### R03: MCPGate stdio disabled methods
- **Classification:** READ_ONLY_VERIFIED
- **Owner:** MCPGate stdio proxy
- **Effect Category:** None (unsupported JSON-RPC methods rejected)
- **Policy Path:** Method allowlist (`tools/list`, `tools/call`)
- **Enforcement Point:** `StdioMCPProxy.run_talos`
- **Tests:** Protocol compatibility suites

### R04: MCPGate stdio legacy child process
- **Classification:** PARTIALLY_ENFORCED
- **Deployed State:** Default mode in production
- **Owner:** MCPGate stdio proxy (legacy mode)
- **Effect Category:** Subprocess child tool execution
- **Required Identity:** MCPGate session
- **Tenant Boundary:** MCPGate tenant isolation
- **Policy Path:** MCPGate policy + capability token
- **Enforcement Point:** `StdioMCPProxy.run` (ungoverned child spawn if `CAIN_STDIO_REQUIRE_TALOS` is unset)
- **Evidence Path:** MCPGate decision log
- **Tests:** E8-M-041 (refused when `CAIN_STDIO_REQUIRE_TALOS=1`)
- **Bypass Status:** Open bypass without environment variable; blocks G03.

### R05: MCPGate HTTP to remote server
- **Classification:** PARTIALLY_ENFORCED
- **Deployed State:** Live in production
- **Owner:** MCPGate HTTP proxy
- **Effect Category:** Remote network API tool execution
- **Required Identity:** Bearer API key
- **Tenant Boundary:** MCPGate tenant
- **Policy Path:** MCPGate policy + capability
- **Enforcement Point:** `mcp_proxy.handle_jsonrpc` (executes on unverified third-party host)
- **Evidence Path:** MCPGate local decision log
- **Tests:** Proxy regression tests
- **Bypass Status:** Remote host execution outside local isolation boundary; blocks G03.

### R06: talos-coder command execution
- **Classification:** ENFORCED (Source)
- **Deployed State:** Live in production (running Evolution 7 export)
- **Owner:** talos-coder daemon + TALOS gate
- **Effect Category:** Sandboxed command execution
- **Required Identity:** `SO_PEERCRED` UID 1000 + cryptographic owner hash
- **Tenant Boundary:** Session directory isolated per owner
- **Policy Path:** Gate command allowlist + JIT `TALOS-CODER-RUN`
- **Enforcement Point:** `TalosVerifyKernel.execute` -> `run_confined`
- **Evidence Path:** TALOS ledger + signed decision receipt
- **Tests:** E7-G-* suite

### R07: TALOS gate fs_read / fs_write
- **Classification:** ENFORCED (Source)
- **Deployed State:** Live in production (without write precondition)
- **Owner:** TALOS gate service
- **Effect Category:** Filesystem read/write
- **Required Identity:** `SO_PEERCRED` UID + owner hash
- **Tenant Boundary:** Single session directory
- **Policy Path:** JIT `FS-READ-SESSION` / `FS-WRITE-SESSION`; optional `if_match_sha256` precondition
- **Enforcement Point:** `TalosVerifyKernel.execute` -> `talos_sandbox_launcher` FS_WRITE with `flock` and descriptor-bound check
- **Evidence Path:** TALOS ledger + signed decision receipt
- **Tests:** E8-M-070, E9-T-001..006 (TOCTOU prevention verified)

### R08: TALOS gate caller Python execution
- **Classification:** ENFORCED (Source)
- **Deployed State:** Live behind gate export
- **Owner:** TALOS gate service
- **Effect Category:** Python code execution
- **Required Identity:** `SO_PEERCRED` UID with `python` op grant
- **Tenant Boundary:** Tenant in principal
- **Policy Path:** `TALOS_GATE_ENABLE_CATALOG_PYTHON` + JIT `CATALOG-PYTHON-RUN`
- **Enforcement Point:** `TalosVerifyKernel.execute` -> worker
- **Evidence Path:** TALOS ledger + signed decision receipt
- **Tests:** E8-C-* suites

### R09: cain-sandbox catalog service
- **Classification:** ENFORCED (Source)
- **Deployed State:** Live in container
- **Owner:** cain-sandbox service
- **Effect Category:** Sandboxed Python execution
- **Required Identity:** Gateway API key -> tenant header
- **Tenant Boundary:** Tenant header
- **Policy Path:** Delegates to R08
- **Enforcement Point:** Gate op `python`
- **Evidence Path:** TALOS ledger + receipt
- **Tests:** E8-C-* suites

### R10: visual-ide catalog service
- **Classification:** ENFORCED (Source)
- **Deployed State:** Live container is 19h old (predates E8 gate socket mount)
- **Owner:** visual-ide service
- **Effect Category:** Python execution
- **Required Identity:** Gateway API key / ActionProof
- **Tenant Boundary:** Project owner
- **Policy Path:** Delegates to R08
- **Enforcement Point:** Gate op `python`
- **Evidence Path:** TALOS ledger + receipt
- **Tests:** E8-C-* suites
- **Bypass Status:** Production image lag blocks G12.

### R11: sparselogic-compiler synthesis
- **Classification:** DISABLED (Source)
- **Deployed State:** UNPROTECTED in production (live container is 19h old, predates withdrawal switch)
- **Owner:** sparselogic-compiler service
- **Effect Category:** EDA toolchain execution on user input
- **Required Identity:** Gateway API key
- **Tenant Boundary:** None
- **Policy Path:** `SPARSELOGIC_SYNTHESIS_ENABLED` configuration switch
- **Enforcement Point:** `main.synthesize` returns HTTP 403 Forbidden
- **Evidence Path:** Service log
- **Tests:** `test_beta_withdrawal.py`
- **Bypass Status:** Production container must be rebuilt to close live vulnerability.

### R12: platform-gateway OpenShell execute-sandboxed
- **Classification:** PARTIALLY_ENFORCED (Source)
- **Deployed State:** Default `local` in production
- **Owner:** platform-gateway OpenShell
- **Effect Category:** Shell command execution
- **Required Identity:** Operator credential (frontier20 gate)
- **Tenant Boundary:** Agent policy row
- **Policy Path:** OpenShell agent policy; with `talos`: gate `SHELL_ALLOWED_PROGRAMS` + JIT `OPENSHELL-RUN`
- **Enforcement Point:** `local`: `Popen` in gateway tree (rlimits, no_new_privs, nobody); `talos`: TALOS gate op `shell` -> worker
- **Evidence Path:** `openshell_executions` table; with `talos`: gate ledger + receipt
- **Tests:** E9-O-001..004, `test_openshell_command_vetting.py`
- **Bypass Status:** Default `local` executor bypasses TALOS worker; blocks G03.

### R13: platform-gateway verification test runner
- **Classification:** OUT_OF_SCOPE_WITH_JUSTIFICATION
- **Justification:** Internal test execution triggered by authorized operator.

### R14: platform-gateway lab Docker controls
- **Classification:** OUT_OF_SCOPE_WITH_JUSTIFICATION
- **Justification:** Ephemeral lab node orchestration requiring operator credentials.

### R15: platform-gateway governance differential from git ref
- **Classification:** OUT_OF_SCOPE_WITH_JUSTIFICATION
- **Justification:** In-process code loader restricted to operator CLI and unit test runners; verified that no HTTP router exposes `ref` parameter (`test_governance_differential_versions_are_not_reachable_over_http`).

### R16: veritasengine AST parsing
- **Classification:** READ_ONLY_VERIFIED
- **Effect Category:** Static syntax validation using `ast.parse`; no evaluation or side effects.

### R17: platform-gateway catalog proxy (generic)
- **Classification:** NOT_TESTED
- **Justification:** Generic proxy routes to heterogeneous microservices; requires individualized tracing.

### R18: External untrusted agentic modules
- **Classification:** NOT_TESTED
- **Justification:** Third-party plugins and modules; untraced.

### R19: Infrastructure adapters (kubectl, docker exec)
- **Classification:** NOT_TESTED
- **Justification:** Host administration adapters.

### R20: Legacy runtime sandboxes
- **Classification:** NOT_TESTED
- **Justification:** Superseded execution sandboxes from early prototypes.

### R21: Background maintenance and soak jobs
- **Classification:** OUT_OF_SCOPE_WITH_JUSTIFICATION
- **Justification:** System cron, proof notaries, and multi-region soak probes running under systemd.

### R22: TALOS gate op shell (OpenShell worker execution, Evolution 9)
- **Classification:** ENFORCED (Source)
- **Deployed State:** NOT_DEPLOYED
- **Owner:** TALOS gate service
- **Effect Category:** Sandboxed command execution
- **Required Identity:** `SO_PEERCRED` UID + gate allowlist
- **Tenant Boundary:** Private scratch directory, no network, no filesystem outside runtime
- **Policy Path:** Gate allowlist + JIT `OPENSHELL-RUN`, envelope bound to exact argv
- **Enforcement Point:** `TalosVerifyKernel.execute` -> `run_confined`
- **Evidence Path:** TALOS ledger + signed decision receipt
- **Tests:** E9-O-001, E9-O-003, E9-O-004

### R23: Governed policy-change proposal pipeline (Evolution 9)
- **Classification:** ENFORCED (Source)
- **Deployed State:** NOT_DEPLOYED (Library implemented; gate service builds rules in code)
- **Owner:** TALOS policy governance (`cain/talos/talos_policy_governance.py`)
- **Effect Category:** JIT policy state transition
- **Required Identity:** Multiple distinct registered approver keys (threshold ≥ 2, proposer excluded)
- **Tenant Boundary:** Strict tenant scoping enforced by invariants INV-03 and INV-06
- **Policy Path:** Proposal parsing -> invariant checks -> threshold signatures -> activation
- **Enforcement Point:** `activate` + `engine_from_bundle` + kernel version pinning
- **Evidence Path:** Parent-chained bundle lineage with signed approval records
- **Tests:** E9-G-001..014
