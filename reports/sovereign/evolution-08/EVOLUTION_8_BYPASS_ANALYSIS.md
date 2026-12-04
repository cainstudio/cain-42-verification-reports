# Sovereign Evolution 8 — Bypass analysis

How each protected side effect could be reached without the TALOS gate before this evolution, what changed,
and what is still open. Route ids refer to EVOLUTION_8_EXECUTION_ROUTE_REGISTRY.json.

## Closed in source (with side-effect tests)

| Id | Bypass | Before | Now | Proof |
|---|---|---|---|---|
| B1 | MCP stdio `tools/call` ran in a child tool server MCPGate started (R04) | MCPGate decision + capability, then the child did anything | TALOS mode: no child; the call runs only in the gate's worker under an envelope bound to implementation + arguments (R01) | E8-M-001..092, E8-L (15 stages) |
| B2 | legacy child route still selectable (R04) | always available | `CAIN_STDIO_REQUIRE_TALOS=1` makes `run()` refuse to start a child | E8-M-041, mutant P03 |
| B3 | tool swapped under the same name between discovery and call | n/a | digest pinned at discovery, carried in the call, in the authorization target, re-hashed at call time | E8-M-022/023, mutants G05-G07, D03 |
| B4 | arguments become code in the tool program | n/a (agy version used `str.format` into code) | arguments are a JSON string literal; the envelope signs the whole program | E8-M-002, mutant G14 |
| B5 | caller-supplied Python through the gate (A3) | open to any socket client | op off unless `TALOS_GATE_ENABLE_CATALOG_PYTHON=1`; peer uid must be granted `python` | E8-M-061, E8-M-070, mutant G09 |
| B6 | file ops outside a session (A4, A5) | any path | path canonicalised inside `<sessions>/<12 hex>/`; JIT rule limited to that pattern | E8-M-070, mutant G10 |
| B7 | client chooses its tenant / principal / scope | tenant from request (A2) | principal = `did:cain:mcp:uid<peer uid>:<tenant>` from SO_PEERCRED; unknown fields refused; tenant grant is a policy rule | E8-M-030/032/061, mutants G03, G08, G16 |
| B8 | another local process impersonates the gate | client trusted any listener | client checks the server uid; gate refuses a socket dir it does not own | E8-M-040, E8-M-091, mutants C01, G20 |
| B9 | gate outage leads to direct execution | MCP: n/a; catalog: code always ran locally | no fallback anywhere; outage is a refusal with `downstream_effect: NOT_EXECUTED` | E8-M-040, E8-C-002/011, mutants P05, S01 |
| B10 | cain-sandbox ran submitted code in its container (R09) | container + rlimits | gate op `python` by default; `CAIN_CODE_EXECUTION=local` is the explicit opt-out | E8-C-001..003 |
| B11 | visual-ide WebSocket run had **no authorization step** and ran the code in the container (R10) | ActionProof check on POST only; WebSocket none | both paths share one function that sends the code to the gate | E8-C-010/011 |
| B12 | malformed / truncated / duplicate-key / oversized / silent IPC | partial | each refused before policy; silent peers dropped | E8-M-060, mutants G11-G13, G18 |
| B13 | a failed or crashed tool reported as success | n/a | only COMPLETED + exit 0 + untruncated gives `isError: false` | E8-M-051, mutants D01/D02 |

## Still open (blocks G03 and G12)

| Id | Route | State | Needed |
|---|---|---|---|
| O1 | R04 legacy stdio child route | still the default when no gate is configured | set `CAIN_STDIO_REQUIRE_TALOS=1` in each deployment; move wrapped servers' tools into the gate registry |
| O2 | R05 MCP HTTP reverse proxy to remote servers | execution happens on a host CAIN does not control | receiver-side verification of the CAIN authorization (F2 receipts) |
| O3 | R11 sparselogic-compiler runs yosys/nextpnr on caller Verilog in its container | UNPROTECTED | run the toolchain in the worker (COMMAND policy) or disable the endpoint |
| O4 | R12 gateway openshell `execute-sandboxed` | own allowlist + rlimits in the gateway process tree | replace its Popen with a gate COMMAND request |
| O5 | R15 governance differential `exec`s repository code from a caller-named git ref in the gateway | NOT_TESTED | trace callers; allowlist refs or run in the worker |
| O6 | R17 the ~100 other catalog containers | handlers not read one by one | per-service review (the static scan found no other process / dynamic-code sink in their source) |
| O7 | R18 untracked modules written by other agents (extension hypervisor, mediated launcher, plugin sentinel, ...) | NOT_TESTED, unknown callers | owner decision: review or delete |
| O8 | R19/R20 infrastructure adapters and older sandboxes | NOT_TESTED | trace; they need network/credentials, so a different enforcement profile |
| O9 | production | nothing deployed; live visual-ide image still runs code in the container | authorized deployment (G12) |
| O10 | visual-ide shares uid 1000 with talos-coder | if granted `python`, talos-coder's uid would get it too | give each catalog client its own uid before granting ops |

## Not inventoried

HTTP clients and model-provider adapters (network egress), browser automation (none found in serving code),
shell scripts, the Rust enforcer, code inside container images that is not in this repository.
