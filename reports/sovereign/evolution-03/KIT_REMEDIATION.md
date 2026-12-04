# Sovereign Evolution 3 — auditor kit 8.3.0 remediation (verified)

The remediation was **executed by session -82 at the owner's decision** (commits 62abf1cb, b02ac9bd, 96d5c1d5). This
session independently verified the result. No file contents of the withdrawn source were printed or copied.

## Incident

Kit 8.3.0 (ZIP sha256 `8cc8816f5835d522f565f1e803c5f14285e71f5e1a9e9ce444cad29522219819`, published in commit
4dd79e48 on all three sites) contained `formal/authorization_model.py` from the Sovereign Evolution 1 slot. That
file is a hand-written model of MCPGate's decision logic. Session -46 had listed it in the slot as a "verifier",
and the stager accepted it. This violated the code-stays-secret directive.

## Verified state (2026-10-12, read-only HTTP GETs)

| Check | cainstudio.online | mcpgate.online | clawx.click |
|---|---|---|---|
| `/evidence/auditor-kit/8.3.0/cain42-auditor-kit-8.3.0.zip` | 404 | 404 | 404 |
| `/evidence/auditor-kit/8.3.0/WITHDRAWN.json` | 200 | 200 | 200 |
| `/evidence/auditor-kit/8.3.1/cain42-auditor-kit-8.3.1.zip` | 200 | 200 | 200 |
| served 8.3.1 sha256 | `7a42d690…f222d6` | same | same |

- `WITHDRAWN.json` names the reason, the replacement (8.3.1) and what cannot be recalled: the `.sha256`, Rekor
  logIndex 3220737978, and copies downloaded before withdrawal.
- 8.3.1 contents: 223 members, no `authorization_model.py`, no repro scripts. Its 11 `.py` members are the kit's
  own verifier and tooling (the stager now refuses any `.py` that isn't verifier-named; -82, abf85dcb). It carries
  the sovereign-evolution-01 and -02 slots.
- **Signature verified independently:** `python3 -I cain42_verify.py cain42-auditor-kit-8.3.1.zip --trust-anchor
  XhK+pwJlsTymjoA8rnJBiGP344rTKK1qD5xTtbkbZlY= --expect-sha256 7a42d690…f222d6 --expect-version 8.3.1` gives
  exit 0 and verdict **PASS_INTEGRITY**. Key `cain42-auditor-kit-release-2026-10`, fingerprint `d0f5f17c…afa20`,
  source commit b02ac9bd. The verifier was downloaded from the site and is byte-identical to the repo copy.
- **Trust anchor is operator-asserted:** it's published on the same sites, and the kit's own KEYS_AND_TRUST.md says
  continuity from the previous key is not cryptographically proven. PASS_INTEGRITY proves these bytes were signed
  by that key. It does not prove the reports' claims are true.

## Forensic preservation

The 8.3.0 ZIP is preserved byte-exact (sha256 `8cc8816f…219819`) in:
- git history (4dd79e48, `clawx-site/evidence/auditor-kit/8.3.0/…zip`);
- `auditor-kit/dist/8.3.0/` (not served: 404 on all three domains).

Nothing was deleted. The repository has no remote, so git history has not been distributed. Pushing the repository
anywhere would publish the ZIP inside the history (see CI_STATUS.md).

## Residual

Copies downloaded or crawled before withdrawal can't be recalled. The Rekor entry is permanent. Evolutions 1 and 2
are also carried in the IHVRK (`ihvrk/related_evidence/`, -98, bb8b313e): 14/14 and 9/9 files match the
manifests, and no model source is included.
