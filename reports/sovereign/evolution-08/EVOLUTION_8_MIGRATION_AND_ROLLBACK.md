# Sovereign Evolution 8 — Migration and rollback

Nothing below has been done. (The code itself is in the live gateway since a peer session deployed commit cfc3c5a1; with no configuration it changes no behaviour.) Each step needs the owner's go-ahead (deployment is outside this evolution).

## Migration
1. Review commit 4352a650. Note the gate's policy digest changes (the rule set is now built from the tool registry).
2. Install a tool registry at `/etc/cain-talos/mcp_tools.json` (schema `cain42.talos.mcp_tool_registry.v1`, root-owned,
   mode 0644): one entry per tool with `code`, `impl_sha256`, `tenants`. With no file, every MCP call is refused.
3. Give each client its own uid and grant operations with `TALOS_GATE_CLIENTS='{"<uid>": ["tools_list","mcp_call"]}'`
   in the unit file. The talos-coder uid keeps `run,status` (default).
4. Re-export the gate for -72's pinned unit, restart `cain-talos-gate.service`, check `op status` (tools_registered, policy digest).
5. Run MCPGate stdio proxies with `CAIN_STDIO_TALOS_GATE=1` and `CAIN_STDIO_REQUIRE_TALOS=1`; mount `/run/cain-talos` into their environment.
6. Catalog: rebuild cain-sandbox and visual-ide images (they now COPY talos_exec.py), mount `/run/cain-talos:ro`, give each
   its own uid, set `TALOS_GATE_ENABLE_CATALOG_PYTHON=1` on the gate and grant the uid `python`. Until then their
   runs are refused (503 / error), which is the intended fail-closed behaviour.
7. Evidence: live tools/call through the gate, ledger rows for it, `CAIN_STDIO_REQUIRE_TALOS` observed refusing a child (G12).

## Rollback
- Proxies: unset `CAIN_STDIO_TALOS_GATE` / `CAIN_STDIO_REQUIRE_TALOS` → legacy child route (Evolutions 1–3 controls).
- Catalog: `CAIN_CODE_EXECUTION=local` → previous in-container execution (explicit, logged in config).
- Gate: re-export 310cf992 (Evolution 7) and restart. The ledger schema did not change, so consumed nonces remain valid.
- Code: `git revert 4352a650`.
