# Prompt 3 Threat Model (verification scope)

Assets: the verification kit's integrity; the correctness of quorum/authorization decisions;
the honesty of published claims.

Adversaries:
- A tamperer modifying a released artifact (mitigated: manifest SHA-256; reproduce.py detects).
- A forger presenting certificates with zero/placeholder/duplicate/wrong-key signatures
  (mitigated by the corrected verifiers; tested).
- A replayer resubmitting a valid authorization (single-use nonce; tested at mock level).
- An operator over-claiming (mitigated by explicit dispositions and preserved contradictions).

Out of scope / not covered: production network boundaries, live key custody, hardware attestation,
and any real deployment behavior. A passing mock or unit test does not establish production security.
