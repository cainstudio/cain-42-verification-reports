# Sovereign Evolution 9 — Threat model

Scope: the TALOS gate on one host (issuer, verify kernel, durable ledger, confined worker), its clients (MCPGate stdio dispatcher, talos-coder, catalog services, OpenShell), and the new Evolution 9 pieces: decision receipts, write preconditions, policy-change governance, impact tiers, emergency denies, the OpenShell executor switch.

## Assets
| Asset | Why it matters |
|---|---|
| Issuer key (`issuer_ed25519.pem`) | Signs authorizations. Whoever holds it can authorize anything the kernel's other checks allow |
| Receipt key (`receipt_ed25519.pem`, new) | Signs statements about decisions. Holding it lets someone forge history, not grant authority |
| Durable ledger | Single use, revocation, invalidation floor, execution intents, audit chain |
| Policy (rule set, pinned digest/version) | Decides what can be authorized |
| Protected resources | Files in session directories, tool side effects, commands |
| Evidence bundle | What auditors rely on |

## Attackers and what they can do
| Id | Attacker | Capability assumed |
|---|---|---|
| A1 | Agent / model output | Controls tool arguments, retrieved text, proposed policy text, request fields it can reach |
| A2 | Malicious or compromised tool | Runs inside the worker sandbox with whatever the scope allows |
| A3 | Local unprivileged process | Can connect to sockets it has permission for; can change files it owns (for example a session file) |
| A4 | Compromised client service (talos-coder, catalog container) | Can send any request its uid is granted; asserts tenant labels |
| A5 | Insider proposing policy | Can write proposals and may hold one approver key |
| A6 | Evidence tamperer | Can edit files in a copy of the bundle |
| A7 | Root on the gate host | Out of scope: defeats every control here |

## Threats and Evolution 9 controls
| Id | Threat | Attacker | Control | Evidence | Residual |
|---|---|---|---|---|---|
| T1 | A receipt or other signed statement replayed as an authorization | A1, A4 | Separate receipt key, separate domain `CAIN42/TALOS-DECISION-RECEIPT/v1`; the kernel never holds the receipt key | E9-R-004, E9-F01, mutant G01 | Receipt key and issuer key live in the same process |
| T2 | Decisions that cannot be checked afterwards | A6 | Signed receipt for every issued decision (ALLOW, DENY, REQUIRE_APPROVAL) and every kernel outcome | E9-R-001/003/007 | No external transparency log; receipts are returned, not archived |
| T3 | Receipt edited, extended or made inconsistent | A6 | Exact field set; all fields signed; refusal receipts may not claim a run | E9-R-002/006/008, R01-R06 | — |
| T4 | Receipt leaks output or secrets | A1 | Output, stderr and nonce only as SHA-256 | E9-R-005, mutant R04 | Principal and tenant identifiers are disclosed by design |
| T5 | Target file changed between authorization and write (TOCTOU) | A3 | `if_match` (SHA-256 or ABSENT) inside the signed request digest; the launcher compares on the descriptor it writes through, under `flock` | E9-T-001..006, E9-F03/F04, L01-L03, P01 | Optional per request; a writer that ignores advisory locks can interleave after the check |
| T6 | A model's policy proposal takes effect | A1 | Proposal is data; activation needs a threshold of distinct trusted approver signatures over the exact candidate; proposer never counts | E9-G-001/005, E9-F05, V01-V03 | Approver keys are only as safe as their holders |
| T7 | An approved policy that is dangerous anyway | A5 | Mandatory invariants at activation AND at load: scope ceiling, no high-impact ALLOW, no all-tenant ALLOW above READ_ONLY, no bare-wildcard ALLOW | E9-G-003/009, E9-F06, V05-V09 | Invariants cover these four shapes, not every bad policy |
| T8 | Pattern smuggling (regex, ReDoS, over-broad match) | A1, A5 | Names are literal or literal-prefix `*`, escaped before use | E9-G-002/006, V10, V13 | — |
| T9 | Policy-version race / stale approval | A5 | Proposal names base version and digest; activation names its parent; kernel pins version and digest | E9-G-004/007/014, E9-F09, V04, V12 | — |
| T10 | History rewritten (rollback that deletes, edited past version) | A5, A6 | Rollback is a new approved version; lineage verification over parent digests | E9-G-008, E9-F10, V11 | No external anchoring of the lineage |
| T11 | High-impact action authorized by policy alone | A1 | HIGH_IMPACT and IRREVERSIBLE ALLOW rules yield REQUIRE_APPROVAL; TALOS needs an approver signature over the exact envelope | E9-G-012, E9-F07, J02/J05 | Tiers are assigned by policy authors |
| T12 | Empty rule set treated as "use defaults" (fail open) | — | `rules=[]` is deny-all (found and fixed in Evolution 9) | E9-G-011, E9-F08, J01 | — |
| T13 | Stop a class of actions quickly | — | Emergency deny rules evaluated first (needs approval); key revocation / invalidation floor need none | E9-G-006, J03 | — |
| T14 | OpenShell command runs outside TALOS / falls back on gate failure | A4 | Executor `talos` or `disabled` never falls back; gate allowlist is a ceiling the client cannot widen; no path arguments | E9-O-001..004, E9-F12, O01/O02, G04/G05 | Default executor is still `local` (R12 PARTIAL) |
| T15 | Same authorization consumed by two gate processes | A4 | BEGIN IMMEDIATE single-use consumption; tested with separate OS processes | E9-D-001..003, E9-F11 | One host only (G10) |
| T16 | Evidence bundle altered, file removed or added | A6 | Manifest of every file (hash and size), unlisted-file failure, tarball digest; negative controls | verifier exit codes 11-16 | Unsigned bundle |
| T17 | Code from a caller-chosen git ref executed | A4 | `load_version` reachable from no HTTP route; option-shaped refs refused | E9-S-001 | Operator CLI can still run any ref |

Carried over unchanged (Evolutions 7-8): structural envelope validation, protocol/algorithm allowlists, audience/identity/scope checks, durable single use, worker sandbox (namespaces, Landlock, seccomp, capability drop), peer-credential checks on the gate socket, tool implementation pinning.
