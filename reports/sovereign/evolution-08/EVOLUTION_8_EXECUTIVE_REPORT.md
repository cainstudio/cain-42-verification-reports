# Sovereign Evolution 8 — Executive report (Operation Total Enforcement)

## Verdict
**PARTIAL. Not production-ready.**

What is now done and tested in source:
- MCPGate's stdio dispatcher can run every allowed tool call through the TALOS host gate and its confined worker, with no local fallback.
- Two catalog services that ran caller-supplied code in their own containers now send it to the gate.

What is still open:
- Several routes still do not cross the gate: R04 (legacy default), R05, R11 and R12.
- 73 files with execution sinks are untraced.
- Nothing is enabled in production. The source reached the live gateway in a peer's deploy of cfc3c5a1 (cb45acae); it is inert there because TALOS mode is not configured.

## Lineage
- Branch: ironclad-prompt8-qualification, base 310cf992 (Evolution 7, an ancestor).
- Commits: 4352a650 (source and tests), 57c078b6 and cfc3c5a1 (register v51 / founder v46), and the evidence commit that follows.
- The working tree still holds other sessions' uncommitted work, which was not touched.
- The repository has no remote; nothing was pushed or deployed.

## What a real MCP call does now (TALOS mode)
1. `StdioMCPProxy.run_talos` reads one JSON-RPC line.
2. MCPGate decides (capabilities, policy, guards) and consumes its single-use capability.
3. `TalosGateDispatcher.call_tool` sends {tenant, agent, session, tool, arguments, pinned impl digest} to `/run/cain-talos/gate.sock`.
4. The client first checks that the server uid is the gate's.
5. The gate checks the peer uid's operation set and the closed schema.
6. It looks the tool up in its own root-owned registry, compares the pinned digest and re-hashes the code.
7. It builds the program (prelude + arguments as a string literal + code).
8. CAIN JIT issues an Ed25519 envelope from a rule specific to this tool and tenant, targeting `tool@sha256`.
9. The TALOS kernel verifies all 34 checks with the public key only and consumes the nonce in the durable ledger.
10. It records the intent; the worker proves its sandbox (namespaces, Landlock, seccomp, no capabilities, no network) and only then receives the program.
11. The outcome goes to the hash-chained ledger.
12. The reply becomes an MCP result (`isError` for a failed tool) or a JSON-RPC error that states NOT_EXECUTED or UNKNOWN, and nothing is retried.

## Catalog migration
- **Migrated (default route):**
  - cain-sandbox `/v1/execute`.
  - visual-ide POST and WebSocket runs. Before this, the WebSocket run had no authorization step at all.
- **Explicit opt-out:** `CAIN_CODE_EXECUTION=local`.
- **Disabled by default at the gate:** caller-supplied code (`TALOS_GATE_ENABLE_CATALOG_PYTHON`).
- **Still bypassing:** sparselogic-compiler (yosys/nextpnr in its container, R11) and openshell (R12).
- **Not reviewed one by one:** the other ~100 catalog services, R17.

## The work another agent left
At 17:27Z an `agy` agent had left an unreviewed, uncommitted expansion of the gate. It contained:
- an `op python` that ran arbitrary code for any socket client;
- file operations on any path;
- a caller-chosen tenant;
- missing imports.

It was replaced in this evolution. None of it had gone live; the live gate runs the committed Evolution 7 code.

## Security evidence
| Item | Result |
|---|---|
| Evolution 8 suite | 57/57 passed, 0 skipped, run as root (`python3 -m pytest tests/sovereign/evolution_08`) |
| Evolution 7 regression | 471/471 |
| MCP-proxy regression | 104/104 |
| Scenarios | all 22 required scenarios have at least one passing test that checks the side effect (the worker never started / received the request, no file written) |
| Mutation | 36/36 source mutants killed (after adding a test for the one first-run survivor, G17) |
| Formal model | 21/21 properties hold, each with a SAT control and a detected mutant; 15/15 route stages matched against the implementation |
| Protocol | the reference `mcp` SDK 2.2.0 client completes a session against the real proxy process |

## Performance (synthetic, every control on, production VPS)
- Governed call: p50 67.5 ms, p90 74.7 ms, p99 138 ms, 14.3 calls/s sequential.
- About 63 ms of that is worker start-up plus the containment handshake; signing, verification and the ledger take about 2 ms.
- The legacy unsandboxed route takes 0.83 ms.

## IHVRK
- **Integrity check:** a standalone verifier (stdlib only).
- **Reproduction:** a clean-room script that runs `git archive` on the commit into an empty directory, re-runs the E8 suite and the model, and compares per-test outcomes. Result on this host: PASS — 57/57 tests and 21/21 properties reproduced, matching per test (`cleanroom_result.json`, G08 PASS).
- **Independence:** the reproduction is on the same host, so it is local reproducibility, not independent reproduction. No human outside the project has reviewed this.

## IP
Register v51 adds 3 families on top of v50:
- TIB-ADM (UNUSUAL), the strongest: tool-implementation identity carried from MCP discovery into the signed authorization and the executed program.
- PPD-GTW (ENGINEERING).
- PCB-OPS (ENGINEERING).

Totals: 214 families; BASE net IP $16,791,730 (+$60,720); founder base $19,273,730.

This is an internal analytical scenario. No prior-art search was run, and three candidates were rejected as duplicates.

## Release gates
| Gates | Status |
|---|---|
| G01, G02, G04, G05, G06, G07, G09 | PASS (local) |
| G03 | PARTIAL |
| G08 | PASS (local clean room, same host) |
| G10, G11, G12, G14 | BLOCKED |
| G13 | NOT_REQUIRED |

Details: EVOLUTION_8_RELEASE_GATES.json.

## Next critical blocker
G12, production enforcement. The gate route exists only in source. Deploying it is an owner decision and needs:
1. a gate tool registry;
2. separate uids per client;
3. `CAIN_STDIO_REQUIRE_TALOS=1` on MCPGate stdio deployments;
4. rebuilt catalog images.

After that, evidence from live traffic in the live ledger. Until then, every production MCP tool call still runs outside TALOS.
