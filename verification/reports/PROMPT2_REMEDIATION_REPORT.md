# Prompt 2 Remediation Report

Generated 2026-10-09T18:04:13Z · commit `b6bac3280f4695d3a7ca47cbbf39269d4bc0804b`.

- Revalidated Prompt 1: baseline kit hash unchanged, registry counts reconcile, validators fail closed.
- Reproduced the historical zero-valid-signature defect against the published pre-fix verifier and
  confirmed the current verifier rejects it; mutation-tested the suite.
- Built claim-to-evidence paths for all 30 original claims (evidence.json, CLAIM_TRACEABILITY.md).
- Enumerated 8324 catalog records and 1680 atlas entries with hashes; recorded the 1,686 vs 1,680 discrepancy.
- Proposed (not deployed) public-claim corrections.
- Deterministic archive build with a double-build hash comparison.

Deployment scope of the historical fix: **HISTORICAL_SCOPE_UNRESOLVED** — the offline verifier fix is
in-tree; the action-proof fix is a library; whether any live deployment was affected is not established.
