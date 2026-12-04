# Prompt 4 Trust Architecture

Source-grounded map of AGENT PROPOSES -> CAIN DECIDES -> MCPGATE ENFORCES -> SYSTEM EXECUTES ->
EVIDENCE REMEMBERS. See `registry/prompt4_security_boundaries.json` for the structured form.

| Stage | Component | Enforcement | Status |
|---|---|---|---|
| Agent proposes | caller | none (untrusted) | — |
| CAIN decides | `platform-gateway/main.py` (`/fabric/try`, `/api/v1/decision`) | policy/authorization/risk stages | source present |
| MCPGate enforces | `cain/mcp_proxy` boundary | opt-in; bypasses not governed | documented, not reproduced |
| System executes | execution adapter | CAIN does not observe the result | **NOT_VERIFIED** |
| Evidence remembers | SQLite + `/proof/bundle` | recording, not a control | source present |
| Consensus | `cain_pbft_engine_33.py` via `cain_cluster.py` | quorum commit on recorded decisions | source present; network engine not run here |
| Action proof | `cain_action_proof_epoch6.py` | library | **NOT on the live gateway path** |
| E13 governance | `cain/govbpf/*`, `verify_e13.py` | offline verifier | offline tool |

**Unverified integrations:** production execution adapter; live MCPGate traversal by customer tools;
the networked PBFT engine under fault injection. **Alternate paths:** direct tool access outside the
gate; CLI/benchmark use of the action proof; shadow stages off by default.
