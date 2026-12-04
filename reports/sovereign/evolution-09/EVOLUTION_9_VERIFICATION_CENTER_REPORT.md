# Sovereign Evolution 9 — Verification Center report

## Decision: prepared, not published
The Evolution 9 prompt says that no deployment or publication happens without explicit authorization (sections 0.5 and 10.5). The Verification Center pages (`platform-gateway/frontend/verification-center/index.html` and `clawx-site/verification-center/index.html`) are served directly from the working tree. Editing them **is** publishing to cainstudio.online and clawx.click, so they were not edited. The owner's standing request that every evolution updates the three sites is acknowledged; it needs a go-ahead for this evolution.

## What is ready
- **`VERIFICATION_CENTER_SLOT_DRAFT.json`.** A slot in the existing `cain42.kit_evidence_slot.v1` format used by `scripts/ironclad/prompt8/stage_slots.py` and `render_verification_center_slots.py`. Its `status_labels` are **computed by the evidence pipeline from the release gates**, so the page can never show a status the gates do not support. Examples:
  - `DEPLOYED` is G12 = BLOCKED;
  - `INDEPENDENT_REVIEW` is G14 = BLOCKED;
  - `SIGNED` is NO.
- **The kit itself.** `bundle/ihvrk-sovereign-evolution-09.tar.gz`, with `IHVRK_README.md` and `IHVRK_VERIFY.py`.

## Publication steps (after authorization)
1. Commit the evidence directory. Add `("reports/sovereign/evolution-09/KIT_SLOT.json", "<commit>")` to `SLOTS` in `stage_slots.py`, after copying `VERIFICATION_CENTER_SLOT_DRAFT.json` to `KIT_SLOT.json` with `draft` removed.
2. Run `stage_slots.py`, then `render_verification_center_slots.py`. Both copy from a pinned commit and re-hash.
3. Run `frontend_lock.py check` (expect INTACT) and `tests/test_cain42_public_truth_layer.py`.
4. Fetch the served files from all three sites and compare them with the manifest digests. This would be the evidence for gate G20.

## Public-surface review of the prepared content
| Concern | Status |
|---|---|
| Secrets or internal files in the kit | secret scan of every evidence file: see G09; sample receipts come from a deleted throwaway key; no implementation source in the kit |
| Status promotion | labels computed from gates; no "LIVE VERIFIED" wording; local results are labelled local |
| Missing evidence shown as PASS | impossible by construction: a missing input makes a gate NOT_TESTED |
| Script injection / unsafe URLs | the renderer HTML-escapes every value (`html.escape`) and uses only existing classes (clawx CSP forbids inline script and style) |
| Accessibility and mobile layout | not re-tested: no page change was made. No screenshot or visual regression was taken for the same reason |

Gate G20 (Public Verification Center evidence integrity): **BLOCKED** pending authorization.
