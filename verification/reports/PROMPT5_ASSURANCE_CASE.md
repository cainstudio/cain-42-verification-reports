# Prompt 5 Assurance Case

CLAIM -> ASSUMPTIONS -> IMPLEMENTATION -> TEST -> EVIDENCE -> RESULT -> LIMITATIONS

- **No two correct replicas commit conflicting values (tested scope)** — SUPPORTED_WITHIN_TESTED_SCOPE (not a proof; not production)
- **Invalid/placeholder signatures are rejected** — SUPPORTED_WITHIN_TESTED_SCOPE
- **Rejected requests cause no execution effect** — PARTIALLY_SUPPORTED (mock target, not production)
- **Production enforcement is bypass-resistant** — BLOCKED_BY_MISSING_EVIDENCE (no isolated production adapter)
- **Deployment exposure of historical defects** — BLOCKED_BY_MISSING_EVIDENCE
- **72h soak passed** — NOT_ASSESSED
- **Independent external reproduction** — NOT_IMPLEMENTED
