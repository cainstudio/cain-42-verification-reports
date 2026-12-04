# Prompt 4 Research Brief (novelty readiness)

**Problem.** Autonomous AI agents take consequential actions through execution channels (MCP,
shells, APIs) that conversational guardrails do not govern.

**Established techniques (not novel):** Ed25519 signatures, PBFT (Castro-Liskov), RFC 6962 Merkle
trees, TLA+ model checking, replay nonces, fail-closed authorization, capability tokens.

**Implementations/integrations of established techniques:** quorum-certified decision receipts;
MCPGate boundary; governed memory; evidence chain.

**Potentially distinctive combinations (hypotheses, not novelty claims):** (1) binding an
authorization decision to a quorum certificate AND an execution receipt AND an evidence chain under
one canonical schema; (2) a fail-closed execution boundary for MCP tool calls; (3) authority
attenuation across delegation.

**Explicit assumptions:** the pinned membership keys are the trust root; the operator is honest;
the models are bounded.

**Testable hypotheses:** H1 quorum intersection prevents conflicting commits (model: supported);
H2 rejected requests never produce effects (mock: supported); H3 revocation prevents execution
(tested).

**Evaluation methodology:** bounded reference models + unit/integration tests + mock E2E; no
production observation.

**Limitations:** no independent reproduction; no peer review; no proved refinement between models
and code; novelty not established against prior art.

**Questions for reviewers:** is the combination distinguishable from existing agent-governance
systems? does the quorum-certificate binding add security over signed receipts alone?

**No claim** of patentability, academic priority, peer review, or commercial uniqueness.
