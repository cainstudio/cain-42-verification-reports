# Evolution 7 — IP invention ledger

Generated 2026-10-12 from the implemented code in `cain/talos/` and `talos-coder/`. Prior-art searches were
real web searches run on 2026-10-12 (five queries, results listed per candidate); no patent database was
queried directly, and no counsel has reviewed anything here. Nothing below is a claim of patentability,
exclusivity or value. Inventorship and ownership questions are flagged for counsel. The dollar figures in the
IP register (v48) are unchanged by this document.

Classification used: **prior art exists** · **common practice** · **new combination worth investigating** ·
**potentially novel mechanism** · **novelty not established**.

## C1 — Measured-control handshake before workload delivery (strongest; implemented, deployed)

* **Problem.** A sandbox launcher that applies Landlock, seccomp, namespaces and capability drops can fail
  silently (an ABI too old, a no-op call, a wrapper that catches the error), and the workload then runs with
  less containment than the caller believes. Evolution 6 had exactly this: a Landlock setup error fell back to
  an unconfined child.
* **Mechanism.** The launcher applies each control to itself, then proves it: reads back `/proc/self/status`
  (capabilities zero, NoNewPrivs 1), reads back rlimits, attempts a denied open (must be EACCES), attempts
  `socket(AF_UNIX)` (must be EAFNOSUPPORT), checks the network namespace has only `lo`, and confirms it is
  pid 1 of a new PID namespace. It reports the measured set on a separate status pipe. The parent compares it
  with the required set derived from the signed scope, independently verifies the PID namespace in
  `/proc/<pid>/status` (NSpid, PPid), and only then writes the request, whose digest the authorization signed.
  Before READY, no process holds the request bytes.
* **Code.** `cain/talos/talos_sandbox_launcher.py` (`_setup`), `cain/talos/talos_worker.py` (`run_confined`,
  `required_controls_missing`, `_pid_namespace_verified`).
* **Evidence.** E7-E-034 (11 controls each removed: request never delivered), E7-E-039 (7 controls turned
  into silent no-ops: each detected), E7-E-036 (launcher lying about its PID namespace), mutants W01, W03, W11,
  L03, L09; formal F7-14. Deployed in the talos-coder production path.
* **Prior art examined.** Mermaid CLI sandbox (probe checks a seccomp filter assembles, fails closed with exit 126
  when no backend exists) — docs.rs/mermaid-cli; mcpproxy-go (Landlock applied in a re-exec wrapper);
  Codex linux-sandbox (no_new_privs + seccomp in-process); a write-up on containment tests that skip instead of
  fail when Landlock/seccomp are missing (dev.to "the program said the cage was locked"); Landlock
  `RESTRICT_SELF_NNP_ON_EXEC` patch thread (kernsec.org, July 2026). nsjail and bubblewrap self-tests not found.
* **Assessment.** **New combination worth investigating; possibly a novel mechanism** in the combination of
  (a) per-control effect verification by attempted violation, (b) a separate status channel, (c) parent-side
  independent namespace verification, (d) withholding a signed, request-bound payload until (a)–(c) succeed.
  Individual pieces (fail-closed probes, re-exec wrappers) are prior art.
* **Measured advantage.** Converts a silent containment downgrade into a refused execution; cost is included in
  the 63 ms p50 sandbox launch (BENCHMARK_REPORT).
* **Alternatives.** Attestation by a separate verifier process; eBPF-LSM check of the child's credentials;
  microVM with a measured boot.
* **Possible claim elements for counsel.** launcher self-restriction → per-control attempted-violation test →
  measured-control report on an out-of-band channel → parent-side namespace verification → release of a
  request whose digest is bound in a signed authorization only on complete match.
* **Open questions.** Prior art in container runtimes' internal checks (runc, crun, gVisor) not searched;
  claim scope if the "attempted violation" step is broadly known.

## C2 — Exact-request-bound authorization envelope with a separate unbound hash domain

* **Mechanism.** The signed envelope carries SHA-256 over a domain-separated canonical form of mode, argv,
  code, path, content, working directory and environment; an envelope issued without a request uses a
  different hash domain and can never match any request. Verified at the final boundary by recomputation.
* **Code / evidence.** `cain_talos_protocol.ExecutionRequest`, `unbound_parameters_digest`; E7-E-010..016,
  E7-A-095, mutants K24, P04–P06, P11, P13.
* **Prior art found.** IETF draft-lee-wimse-local-tool-call-proof (single-use proof bound to the exact tool name
  and arguments, issued by a Call Authority outside the agent); IETF draft-das-agentic-execution-finality
  (argument-digest check at dispatch); a capability-token design with `args_hash` over canonical arguments
  (DEV Community); aiAuthZ preprint (per-message HMAC with nonce and argument-level policy).
* **Assessment.** **Prior art exists** for the core idea. Binding cwd and environment, and the separate unbound
  domain, are engineering details. Not a strong candidate.

## C3 — Execution-intent ledger in the consumption transaction, with crash reconciliation

* **Mechanism.** One SQLite transaction checks the nonce, revocation, invalidation floor and clock high-water
  mark, inserts the nonce and an AUTHORIZED intent row; STARTED/terminal states follow; at start-up,
  STARTED rows of dead processes become UNCERTAIN and are never retried.
* **Evidence.** E7-L-001..006, E7-L-010..013; formal F7-19..F7-22.
* **Prior art found.** arXiv 2608.01710 "Beyond Single-Use Tokens: Durable Authorization State for
  Replay-Resistant LLM Agent Actions" (Issued → Prepared → Committed, missing acknowledgement = unknown);
  arXiv 2606.20520 "Sovereign Execution Broker" (certificate treated as consumed after a crash past the
  invocation point); Attesto nonce store (atomic take); ATP intent nonce + idempotency key; USPTO 10339132
  (single-use op nonce with crash flush).
* **Assessment.** **Prior art exists**, very close. Overlaps the register's own WAD-AUTH (v47).

## C4 — Skew-aware invalidation floor and new-ledger quarantine

* **Mechanism.** A ledger that cannot vouch for earlier nonces refuses envelopes whose issue stamp minus the
  verifier's skew allowance precedes its creation; found by a failing test in this evolution (F7-B13).
* **Prior art found.** MIT krbdev "dynamic skew" proposal after replay-cache recovery; SAML replay-cache sizing
  by validity window; Keycloak DPoP replay issue (RHBK-4017); GHSA-v2jf-442r-6mjh (nonce eviction → replay after
  restart; fix: persist nonces for the skew window).
* **Assessment.** **Common practice / prior art.** Not a candidate.

## C5 — Model-to-code differential link with reason-code bijection

* **Mechanism.** One ordered table builds the SMT term and predicts the real verifier's verdict; tests drive the
  implementation into single and seeded multi-failure states and require agreement, and require every reason
  code in the source to map to a modelled check and the reverse.
* **Prior art found.** SMT-based MCDC test generation from decision models (TU Graz/NXP); symbolic conformance
  testing with SMT (KIT); mutation-based conformance of action systems (Jöbstl dissertation); RTT-MBT.
* **Assessment.** **Common practice** (model-based testing); the reason-code bijection as a drift detector is a
  small engineering detail. Not a candidate.

## Selected candidate

**C1** is the only one where the searches did not find the combination. It is implemented, tested, deployed on
the talos-coder production path, and measured. Recommended next steps for counsel: search runc/crun/gVisor and
patent databases for "verify sandbox restrictions before executing workload"; establish dated provenance from
commit `310cf992` (first commit of the implementation) and this session's transcript; settle inventorship (the
code was written by an AI assistant under the owner's direction — a question counsel must answer).

## Sources

- https://datatracker.ietf.org/doc/draft-lee-wimse-local-tool-call-proof/00/
- https://ftp.kaist.ac.kr/ietf/draft-das-agentic-execution-finality-01.xml
- https://dev.to/whatsonyourmind/a-capability-token-for-agent-tool-calls-one-signed-object-that-is-both-the-gate-and-the-audit-2k8
- https://docshare.wps.com/document/aiauthz-off-host-identity-bound-authorization-for-ai-agents/82958/_payload.json
- https://docs.rs/mermaid-cli/0.19.1/mermaid_cli/runtime/sandbox/
- https://pkg.go.dev/github.com/smart-mcp-proxy/mcpproxy-go/internal/sandbox
- https://forge.lthn.ai/core/core-agent-ide/src/commit/143daadb318853b10c81d40b43e2b976fe14a4d1/codex-rs/linux-sandbox
- https://dev.to/yeriahz/the-program-said-the-cage-was-locked-i-asked-the-kernel-42a0
- https://kernsec.org/pipermail/linux-security-module-archive/2026-July/058510.html
- https://arxiv.org/pdf/2608.01710
- https://arxiv.org/pdf/2606.20520
- https://attesto.hexdocs.pm/Attesto.CodeStore.html
- https://cdn.jsdelivr.net/npm/web-agent-bridge@3.20.0/public/atp-semantics.html
- https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10339132
- https://mailman.mit.edu/pipermail/krbdev/2008-December/007302.html
- https://issues.redhat.com/browse/RHBK-4017
- https://www.wiz.io/vulnerability-database/cve/ghsa-v2jf-442r-6mjh
- https://graz.elsevierpure.com/files/2776377/valid_2013_1_10_40062.pdf
- https://formal.kastel.kit.edu/teaching/Seminar-WS1112/lehre_279.phtml
- https://graz.elsevierpure.com/files/1452163/joebstl_dissertation.pdf
