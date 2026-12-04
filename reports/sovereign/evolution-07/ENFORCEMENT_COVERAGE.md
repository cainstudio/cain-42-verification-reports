# Evolution 7 — Enforcement coverage

Data: `enforcement_inventory.json` (regenerated on every run by scanning the checkout).

## Inside the boundary

`cain/talos` is the only declared TALOS-protected path. Within it:

* One function starts a process: `talos_worker.run_confined` (one `Popen`, argv vector, `python -I`, empty
  environment, `close_fds`, new session). One file runs the workload: `talos_sandbox_launcher.py`.
* One function calls `run_confined`: `TalosVerifyKernel.execute`, after `verify_authorization` returned ALLOW
  and the execution intent was recorded.
* The adapters (`TalosGovernedCommandRunner`, `TalosGovernedPythonRunner`, `TalosGovernedFilesystem`,
  `TalosWorkerBoundary`) call `kernel.execute` and have no file or process access of their own.

Tests E7-E-050 and E7-E-051 check this statically (AST) on every run and fail if a new module or a new
process-start site appears in the package.

| Action path | Verified by TALOS before execution | Bound to the exact request | Runs in the sandbox | Refusal leaves no side effect |
|---|---|---|---|---|
| command (`COMMAND`) | yes | argv, cwd, env | yes | yes (canary) |
| Python tool (`PYTHON_CODE`) | yes | code, cwd, env | yes | yes |
| file read (`FS_READ`) | yes | path == signed target | yes, rule for that file only | yes |
| file write (`FS_WRITE`) | yes | path == signed target, content | yes, rule for that file or its parent | yes |

`verify_authorization` without a request verifies and consumes an envelope but starts nothing; a caller that
verified this way and then ran something itself would be outside the boundary. Nothing in the package does.

## Production path governed by TALOS (deployed 2026-10-12)

talos-coder's commands — the agent's `run_command` tool, the session `lint_cmd`/`test_cmd` checks, and
`POST /v1/coder/sessions/{id}/check` — now take this route, live on cainstudio.online and mcpgate.online
(clawx.click does not proxy catalog services):

    public gateway /talos-coder/...  (API key, entitlement)
      -> talos-coder container: starts no process at all (E7-G-008); argv only, no shell
      -> Unix socket /run/cain-talos/gate.sock (SO_PEERCRED: container uid only)
      -> cain-talos-gate.service on the host:
           CAIN-42 command policy (token-wise argv allowlist, forbidden arguments)
           -> JIT issuer signs an envelope bound to this exact argv and session directory
           -> TALOS kernel verifies it with the PUBLIC key only, consumes it in /var/lib/cain-talos/ledger.db
           -> sandbox: uid 64100 (no host account), read-only session dir, private scratch dir, no network

Evidence: `production_path.json` (public requests, ledger rows, file hashes of what is running) and tests
E7-G-001..008. `unrestricted_shell` is withdrawn (403). Before this change any free sign-up key could request an
unrestricted shell in that container, and the default "allowlist" was a string prefix on a `shell=True`
command (`cat x; anything` passed).

Limits of this path: issuer and verifier run in one service process (separate keys; the verifier has only the
public key); the owner hash and session id are asserted by the container; the gate runs from the working tree,
identified by file hashes. Session data moved from Docker's volume (root-only 0710) to
`/srv/cain-talos-coder/data`; the old volume `cain-cat-talos-coder-data` is left in place, unused.

## Outside the boundary — not governed by TALOS

| Path | State |
|---|---|
| `cain/mcp_proxy.py` stdio tool servers | governed by MCPGate's own capability tokens with optional Landlock/seccomp (Sovereign Evolutions 1–3). A different boundary with its own evidence. |
| gateway request handlers and in-process tool bodies | run inside the gateway process. |
| the other catalog services | their own containers; none is routed through TALOS. |
| every other Python file that can start a process | see the per-area counts in `enforcement_inventory.json`; mostly scripts, benchmarks and tests. |
| any agent that can reach tools without going through an adapter | not governed, by definition. |

Gate G03 covers the declared paths only: the four TALOS action paths and talos-coder's command paths. Release
statements must name those paths; never "tool execution", "MCPGate" or "the gateway".

## What it would take to move a path inside

1. An issuer deployment (who holds the CAIN signing key, separate from the process that runs TALOS).
2. TALOS trust roots, audience name, pinned policy digest and a durable ledger path in the gateway configuration.
3. The path's call site replaced by an adapter call, and a test that the old call site is gone.
4. A worker uid, and a decision on the sandbox's host requirements (root or user namespaces, x86_64).
