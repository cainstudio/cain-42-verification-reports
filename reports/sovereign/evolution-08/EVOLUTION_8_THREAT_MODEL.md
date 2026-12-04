# Sovereign Evolution 8 — Threat model of the gate route

## Assets
The host (the gate runs as root to build sandboxes), the tool registry, the issuer key
(`/root/.cain42-talos/issuer_ed25519.pem`), the replay ledger, other tenants' data, other sessions' scratch.

## Actors and what each is assumed to control

| Actor | Controls | Does not control |
|---|---|---|
| MCP client / agent | every byte on stdin of the MCPGate proxy | the proxy's tenant/agent identity (set by whoever launched the proxy), the gate |
| tool implementation (registered) | its own code inside the worker | anything outside the worker sandbox |
| catalog service process (uid N) | requests it sends on the socket | ops not granted to uid N; its principal (from SO_PEERCRED) |
| other local unprivileged process | can try to connect | the socket (dir 0750 root:client-gid, socket 0660); replacing the socket dir |
| root / host kernel | everything | — (out of model) |

## Threats and controls (tests in brackets)

| Threat | Control |
|---|---|
| unauthorized execution | MCPGate decision + capability, then CAIN envelope verified by the TALOS kernel (34 checks) [E8-M-010/011, E8-L] |
| parameter / target / implementation tampering between decision and run | envelope binds program digest, target tool@sha256 [E8-M-020..023] |
| replay, concurrent replay, restart replay | durable single-use nonce (SQLite BEGIN IMMEDIATE) [E8-M-026/027/080] |
| expired or revoked authorization | kernel clock; revocation in the consume transaction [E8-M-024/025] |
| cross-tenant | one JIT rule per tool and tenant; principal includes the tenant [E8-M-030] |
| confused deputy: a client asks the root gate to act on a resource it chose | closed request schema; registry and scope are the gate's own; fs paths confined to a session dir [E8-M-032/070] |
| client impersonation | SO_PEERCRED per-uid operation sets [E8-M-061] |
| gate impersonation / socket redirection | client checks server uid; gate requires a root-owned socket dir [E8-M-040/091] |
| weaker enforcement profile requested | no profile field exists in requests; unknown fields refused [E8-M-032] |
| resource exhaustion | 64 open connections, 16 concurrent workers, 64 KiB requests, 10 s read timeout, per-tool timeout ceiling, rlimits in the worker [E8-M-060, E8-M-051] |
| hostile tool | worker: no network, no Unix sockets, Landlock read/write limits, no root, no view of the scratch root [E8-M-071] |
| ambiguous outcome retried | no automatic retry; lost reply = UNKNOWN; STARTED rows become UNCERTAIN at start-up [E8-M-052/054/080] |
| evidence loss reported as complete | `evidence_recorded` reflects the ledger write [E8-M-054] |
| error disclosure | gate never returns tracebacks (GATE_INTERNAL_ERROR); client errors carry only the exception type |

## Residual risks (not addressed)
- Issuer and verifier share one process (R8 from Evolution 7): a compromise of the gate process is a compromise of both.
- Root or a kernel exploit defeats the sandbox and the ledger. The ledger is a local file root can edit.
- The tenant the MCPGate proxy sends is the proxy's configured identity; the gate binds it to the proxy's uid but cannot authenticate the end user.
- One host, one ledger (G10).
- Per-uid profiles are only as good as uid separation; catalog containers sharing uid 1000 cannot be told apart.
- The registry is trusted content: a malicious registered tool runs with the worker's grant.
- Single request per stdio line, so `notifications/cancelled` cannot interrupt a running call; the per-tool timeout bounds it.
