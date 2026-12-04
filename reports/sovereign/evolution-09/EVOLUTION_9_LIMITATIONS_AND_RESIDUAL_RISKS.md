# Sovereign Evolution 9 — Limitations and residual risks

| Id | Risk | Impact | Owner / subsystem | Prerequisite | Next engineering action |
|---|---|---|---|---|---|
| RR1 | Nothing from Evolutions 8-9 is enforced in production (G12) | live MCP calls, OpenShell commands, sparselogic synthesis and visual-ide runs do not cross TALOS | owner (deployment) | authorization to deploy | install the gate tool registry; set `CAIN_STDIO_REQUIRE_TALOS=1`, `CAIN_OPENSHELL_EXECUTOR=talos`; redeploy the gate export and the sparselogic / visual-ide images; capture live ledger evidence |
| RR2 | R12 default executor is `local` | operator-triggered commands run in the gateway's tree with rlimits only | platform-gateway | RR1 | flip the default to `talos` once the gate runs Evolution 9 |
| RR3 | R04/R05 | legacy child route; remote execution | MCPGate | owner decision; receiver support | require TALOS on stdio; F2 receiver receipts for remote servers |
| RR4 | One host, one ledger (G10) | a second gate with the same audience would allow replay across hosts | TALOS ledger | a second failure domain | linearizable shared store (see DISTRIBUTED_CONSISTENCY) |
| RR5 | Issuer key, receipt key and verifier in one process | a gate compromise forges authorizations and receipts | gate service | — | separate issuer and verifier processes/hosts; external transparency log for receipts |
| RR6 | Receipt failure does not stop execution (`receipt: null`) | a decision can lack a receipt | gate | — | decide whether a receipt must exist before release of the result (the ledger row always exists) |
| RR7 | Write precondition is optional and advisory-locked | callers that omit it keep the old behaviour; non-cooperating writers can interleave after the check | callers / launcher | — | make `if_match` mandatory for fs_write from clients that read first |
| RR8 | Governed policy bundles are not loaded by the gate | the governance pipeline protects nothing in production | owner decision | RR1 | add a bundle loader with approver keys outside the gate host |
| RR9 | Tenant is a label asserted by client services | a compromised client can act for any tenant its uid serves | client services | — | per-tenant uids or signed tenant assertions |
| RR10 | No hosted CI (G11), no independent review (G14) | results are the project's own | owner | a git remote; a reviewer | push and run CI; engage a reviewer with this kit |
| RR11 | cryptography 46.0.5 advisories (distribution package) | likely not on the Ed25519 path; unconfirmed | operator | — | check distribution patch status or move the gate to a pinned venv |
| RR12 | pytest 9.0.2 `/tmp/pytest-of-*` advisory | local DoS/privilege on this shared host during test runs | operator | — | upgrade to 9.0.3 |
| RR13 | Memory pressure on the shared production host | at 20:58Z a global OOM killed a cron python3 job (5.9 GB RSS, not ours) while this evolution's first mutation run was active; the gateways stayed up | test operations | — | run heavy suites with `--jobs 1`, or on another host |
| RR14 | No delegation chain in envelopes | "non-escalating delegation" is untested, because delegation does not exist | JIT | design | define delegation before claiming attenuation through it |
| RR15 | Static scan leaves untraced execution sinks | unknown routes may exist | route inventory | — | trace or remove (see registry count) |
| RR16 | Verification Center not updated (G20) | the public page does not show Evolution 9 | owner | authorization | publish the prepared slot (VERIFICATION_CENTER_REPORT) |
| RR17 | Canonical JSON is not RFC 8785 | another implementation using JCS could compute different bytes for non-ASCII input | protocol | — | only ASCII is accepted in signed values today; document or switch to JCS before an external implementation exists |
