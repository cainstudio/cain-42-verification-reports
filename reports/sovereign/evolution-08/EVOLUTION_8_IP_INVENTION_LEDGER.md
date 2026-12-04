# Sovereign Evolution 8 — Invention ledger

Prior-art basis: **no external literature or patent search was run in this evolution** (no web search was performed).
The overlaps listed below come from known public systems and from earlier CAIN register entries. Novelty is open in
every case, and patentability and ownership need counsel.

Register: `artifacts/valuation/CAIN_IP_VALUE_RECALC_V51.json` (built on v50, 214 families). This is an internal
analytical scenario, not an appraisal.

## TIB-ADM — tool-implementation-identity-bound execution admission (UNUSUAL, E4) — strongest candidate
- **Problem.** An MCP tool's name and description are what the client sees. The code that runs can change under the same name between discovery and execution (a rug pull).
- **Mechanism.**
  - The gate's registry pins each tool's code by SHA-256 and rejects any entry whose code does not hash to its pin.
  - Discovery hands the client the digest, and the client pins it.
  - The call carries the digest back. The gate refuses it if the digest differs and re-hashes the code at call time.
  - The CAIN authorization target is `mcp.tool/<name>@<sha256>`.
  - The envelope signs the exact program: the prelude, the arguments as a JSON string literal, and the code.
- **Measured.**
  - Swap between list and call: refused, nothing ran (E8-M-022).
  - Code edited in memory: refused (E8-M-023).
  - Hostile argument text stays data (E8-M-002).
  - The responsible mutants are all killed: G04–G07, G14 and D03.
- **Closest known art (not searched).** Sigstore/cosign and TUF (content-addressed artifacts); MCP tool pinning (CAIN carve-out #4 pins metadata hashes); TALOS v3 parameters digest.
- **Possible difference.** The implementation digest is carried from the MCP discovery reply into the signed authorization target and into the executed program text.
- **Alternatives.** OCI image digests instead of code text; per-tool WASM modules.
- **Limits.**
  - The registry is trusted content.
  - Same host.
  - No signature on the registry itself, only file ownership.
- **Counsel questions.**
  - Is binding a discovery-time digest into the authorization target non-obvious over TUF plus capability tokens?
  - Who owns contributions written by AI sessions?

## PPD-GTW — protocol-preserving MCP dispatch through a host enforcement gate (ENGINEERING, E4)
- The stdio MCP server holds no tool code and starts no process.
- Outcomes map to the MCP result, isError and error forms, with an explicit NOT_EXECUTED or UNKNOWN and no retry.
- The same no-fallback client replaces in-container execution in two catalog services.
- It is an integration of existing parts.

## PCB-OPS — kernel-attested client identity and a closed request schema at the gate (ENGINEERING, E4)
- SO_PEERCRED operation sets per uid, with the uid placed in the principal.
- Unknown request fields are refused, so a client cannot choose its scope or profile.
- The client checks the server uid.
- These are standard techniques.

## Rejected as families
- **The route model linked to the implementation:** this is the E7 formal-link method applied to more stages.
- **NOT_EXECUTED/UNKNOWN reporting:** already covered by E18 RCV-DRV.
- **Argument literal escaping:** this is part of TIB-ADM.

## Not counted
The route registry and scanner, the tests, the mutation runner and the benchmark.

## Commercial mapping
- The MCPGate appliance (channel 3): "tools run in a governed worker, not in the proxy."
- Agent/MCP security audits (Tier 1): the route registry and scanner as an audit deliverable.
