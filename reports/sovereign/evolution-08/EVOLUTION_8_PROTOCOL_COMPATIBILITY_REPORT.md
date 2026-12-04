# Sovereign Evolution 8 — MCP protocol compatibility (TALOS mode)

Reference implementation used to judge it: the `mcp` Python SDK 2.2.0 installed on this host (latest protocol
2025-11-25), driving the real proxy as a child process over stdio (test E8-P-001).

| Behaviour | Result | Test |
|---|---|---|
| initialize: version negotiation | echoes a supported client version, else the newest supported (2024-11-05, 2025-03-26, 2025-06-18, 2025-11-25) | E8-P-001, E8-P-002 |
| capabilities | `tools` only (no resources/prompts advertised) | E8-P-001 |
| ping | `{}` result | E8-P-001/002 |
| tools/list | from the gate registry, tenant-filtered, passed through MCPGate's tool-metadata guard; `_meta` carries the implementation digest; runs nothing | E8-P-003 |
| tools/call success | `result.content`, optional `structuredContent`, `isError: false` | E8-P-001 |
| tool failure / crash / timeout | `result` with `isError: true` (MCP tool-error form), not a protocol error | E8-P-001, E8-M-051 |
| refusal | JSON-RPC `error` -32000 with `data.downstream_effect` NOT_EXECUTED or UNKNOWN; never a result | E8-M-* |
| id types | string and integer ids echoed unchanged | E8-P-002 |
| notifications | no response; `tools/call` without an id is not executed | E8-P-002 |
| replies to server requests | ignored (the server sends none) | E8-P-002 |
| parse error | -32700, id null | E8-P-002 |
| batches | refused, -32600 | E8-P-002 |
| resources/*, prompts/*, unknown methods | -32601 | E8-P-002 |
| stdout framing | only JSON-RPC lines on stdout; logs go to stderr | E8-P-001 (the SDK would fail otherwise) |
| cancellation | not interruptible (one request at a time); bounded by the per-tool timeout; never retried | E8-M-052 |
| progress notifications | not emitted | — |
| shutdown | EOF on stdin ends the loop, exit 0; no child to reap | E8-P-001 |

Legacy mode (no gate configured) is unchanged; its 104 existing tests pass (EVOLUTION_8_END_TO_END_TEST_RESULTS.json,
suite `mcp_proxy_regression`). Note: the mcp SDK 2.x renamed result fields (`protocol_version`, `is_error`); the
test reads either spelling.
