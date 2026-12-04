# Sovereign Evolution 9 — Bypass Analysis and Remediation Plan

## Threat Principle
**NO AUTHORIZATION → NO EXECUTION**
An execution path is considered a bypass if an agent, tool, client, or unprivileged process can cause a side effect without passing through the authoritative TALOS verification kernel and JIT governance engine.

---

## Part 1: Bypasses Analyzed and Closed in Evolution 9

### B14: Time-of-Check / Time-of-Use (TOCTOU) on Written File Content
- **Vulnerability:** Previously, when a client requested a file write, authorization was granted based on the filename and destination path. If another process or concurrent task modified the file between authorization issuance and physical write execution, the worker would unconditionally overwrite the file, potentially destroying newly committed data or overwriting state that contradicted the premise of the authorization decision.
- **Root Cause:** Absence of state preconditions in the authorization envelope and lack of descriptor-bound atomicity during worker execution.
- **Closed Implementation:**
  - Added `if_match_sha256` to `cain_talos_protocol.ExecutionRequest` (bound inside the signed parameters digest).
  - Implemented `PRECONDITION_ABSENT` for new file creation (enforcing `O_EXCL`).
  - In `talos_sandbox_launcher.py`, the worker opens the file descriptor, applies `fcntl.flock(LOCK_EX)`, re-reads the descriptor to compute its SHA-256 digest, and aborts with `PRECONDITION_FAILED` before writing a single byte if the content does not match.
- **Evidence & Tests:** E9-T-001 (matching hash succeeds), E9-T-002 (changed content fails and preserves existing data), E9-T-003 (absent precondition), E9-T-004 (envelope tampering fails), mutants L01, L02, L03 killed; formal property E9-F03.

### B15: Silent Fallback to Permissive Defaults on Empty Rule Set
- **Vulnerability:** Initializing `CainJitDecisionEngine(rules=[])` previously evaluated `self.rules = rules or self._build_default_rules()`, causing an explicitly cleared rule set to silently load the permissive built-in rules (allowing arbitrary local shell execution, Python execution, and file writes under the repository).
- **Root Cause:** Pythonic truthiness idiom `rules or default` treating an empty list `[]` as falsy instead of an intentional empty policy.
- **Closed Implementation:** Modified `cain_jit_engine.py` line 67 to `self.rules = list(rules) if rules is not None else self._build_default_rules()`. If `rules=[]` is provided, zero rules match and every action fails closed with `DENY`.
- **Evidence & Tests:** E9-G-011 (`test_empty_rule_set_denies_everything`), mutant J01 killed; formal property E9-F08.

### B16: Ungoverned Model-Generated Policy Mutation
- **Vulnerability:** Autonomous AI agents proposing policy alterations could inject permissive rules (e.g., wildcard matching, excessive resource ceilings) without structured schema checks, independent human sign-off, or cryptographic lineage tracking.
- **Root Cause:** Lack of an explicit proposal validation and threshold approval protocol for policy lifecycle.
- **Closed Implementation:** Created `cain/talos/talos_policy_governance.py`:
  1. Strict JSON RFC 8785 schema parsing rejecting duplicate keys, floats, and unknown fields.
  2. Mandatory invariant enforcement (`INV-01` through `INV-07`) at activation and load time.
  3. Quorum threshold approval requiring $\ge 2$ distinct registered approver keys; the proposer's own key is strictly excluded.
  4. Parent-chained cryptographic bundles with hash-linked version history.
  5. Rollback candidates implemented as forward-moving approved states preserving audit lineage.
- **Evidence & Tests:** E9-G-001..010, mutants V01..V13 killed; formal properties E9-F05, E9-F06, E9-F09, E9-F10.

### B17: High-Impact Autonomous Action Execution by Rule Alone
- **Vulnerability:** High-consequence side effects (e.g., production database drops, infrastructure destruction) could be executed autonomously if any pattern rule matched with `ALLOW`.
- **Root Cause:** Flat authorization model without risk-sensitive classification tiers.
- **Closed Implementation:** Introduced `impact_tier` on `CainJitPolicyRule`: `READ_ONLY`, `REVERSIBLE`, `HIGH_IMPACT`, and `IRREVERSIBLE`. Rules with `HIGH_IMPACT` or `IRREVERSIBLE` tiers are structurally prohibited from issuing `ALLOW` verdicts; they mandate `REQUIRE_APPROVAL`, halting execution until an out-of-band Ed25519 signature over the exact execution envelope is supplied.
- **Evidence & Tests:** E9-G-012, mutants J02, J05 killed; formal property E9-F07.

### B18: OpenShell Execution in Gateway Process Tree
- **Vulnerability:** OpenShell commands executed via `execute-sandboxed` ran directly in the platform gateway's process tree as root's child process with basic Linux resource limits and `nobody` user drop, bypassing TALOS worker containment.
- **Root Cause:** Missing integration adapter between OpenShell and the TALOS gate IPC.
- **Closed Implementation:** Added `talos` and `disabled` executor modes in `cain_openshell_gateway.py`. In `talos` mode, OpenShell delegates execution to TALOS gate op `shell`, which validates the command against `SHELL_ALLOWED_PROGRAMS`, acquires a signed JIT envelope, executes inside the isolated TALOS worker sandbox, and returns a signed receipt. Fallback to `local` on failure is strictly prohibited (fails closed with code 126).
- **Evidence & Tests:** E9-O-001..004; formal property E9-F12.

### B19: Decisions Lacking Verifiable Execution Receipts
- **Vulnerability:** Decisions executed or denied by the gate left state in the local SQLite ledger but gave calling clients no portable, cryptographically verifiable proof of authorization outcome.
- **Root Cause:** Absence of an independent receipt signing primitive.
- **Closed Implementation:** Implemented `cain/talos/talos_receipts.py` producing `cain42.talos.decision_receipt.v1` receipts signed with a dedicated receipt key in domain `CAIN42/TALOS-DECISION-RECEIPT/v1`. Receipts include request digests, impact tiers, execution outcomes, and anchors to the durable audit chain head. Refusal receipts cannot claim execution, and receipts cannot be presented as authorizations.
- **Evidence & Tests:** E9-R-001..008, all negative controls pass; formal properties E9-F01, E9-F02.

---

## Part 2: Remaining Open Bypasses Blocking Release Gate G03

The following execution paths remain partially enforced or unprotected and explicitly prevent Release Gate G03 from attaining `PASS` status:

| Route ID | Route Description | Current Root Cause | Security Risk | Exact Engineering Remediation |
|---|---|---|---|---|
| **R04** | MCPGate Stdio Legacy Child | Default configuration spawns child process directly if `CAIN_STDIO_REQUIRE_TALOS` is unset | Child tools execute without TALOS namespace and Landlock isolation | Configure `CAIN_STDIO_REQUIRE_TALOS=1` on all runtime gateway instances and populate the gate tool registry. |
| **R05** | MCPGate HTTP Remote Execution | Proxies tool execution requests to unverified remote servers | Actions occur on hosts outside local containment boundary | Implement receiver-side Proof-Carrying Action (PCA) attestation verification before dispatch. |
| **R12** | OpenShell Execution | Default executor is `local` in production configuration | Commands execute within gateway process tree rather than TALOS worker | Operator action: set `CAIN_OPENSHELL_EXECUTOR=talos` in systemd unit definitions and redeploy. |
| **R10** | visual-ide Catalog Service | Live container running in production is 19 hours old (predates E8 gate mount) | Live traffic still uses legacy container without TALOS gate IPC socket | Rebuild and redeploy `cain-cat-visual-ide` container image with `/run/cain-talos/gate.sock` mounted. |
| **R11** | sparselogic-compiler Service | Live container running in production predates commit `11bfcf67` withdrawal switch | Synthesize endpoint remains reachable in production behind API key | Rebuild and redeploy `cain-cat-sparselogic-compiler` container image to activate HTTP 403 response. |
| **R17-R20** | Catalog Proxy & Misc Infrastructure | Heterogeneous routes that have not been individually instrumented | Potential undiscovered side effects | Perform per-service route audits and map each service to TALOS gate clients or mark permanently disabled. |
| **Static AST Sinks** | 73 Untraced Files | Legacy helper scripts and untraced modules containing `os.system` / `subprocess` / `exec` | Confused deputy or direct execution if reachable from agent context | Audit and either refactor to use `TalosGateClient` or remove untraced legacy files. |

---

## Part 3: Release Verdict Impact
Because R04, R05, R12, R10, and R11 retain open bypasses in production environments:
- **Release Gate G03 (Enforcement-Path Parity) MUST REMAIN PARTIAL.**
- **Release Gate G12 (Production-Path Enforcement) MUST REMAIN BLOCKED.**
- **Local Engineering Status:** `LOCAL_ENGINEERING_PARTIAL`.
- **Production Status:** `PRODUCTION_RELEASE_BLOCKED`.
No bypass is concealed or artificially downgraded.
