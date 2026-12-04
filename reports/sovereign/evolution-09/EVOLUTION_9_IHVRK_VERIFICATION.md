# Sovereign Evolution 9 — IHVRK verification record

| Check | Command | Result |
|---|---|---|
| Integrity (hashes, sizes, file set, tarball, sample receipts) | `python3 IHVRK_VERIFY.py --dir .` | exit 0 |
| Negative controls on copies | `--negative-controls` | altered file → 12, missing → 11, extra → 13, wrong manifest hash → 12, forged refusal receipt → 15: all detected (`verifier_negative_controls.json`) |
| Sample receipts | pure-Python Ed25519 + canonical JSON in the verifier (no `cryptography` import) | 2/2 verify; an edited receipt fails |
| Clean room | `scripts/sovereign/cleanroom_e9.sh cb2b0456` (git archive → empty dir; manifest checked first; `unshare --net`, `/proc/net/dev` = `lo` only; `env -i`; `python3 -I`) | PASS: 69/69 tests match per test, 12/12 properties, 25 s (`cleanroom_result.json`) |

## Order of sealing (so the record is exact)
1. The pipeline ran the suites (at source `b0c21e60`; `61caa98f` and `cb2b0456` changed only the pipeline and the clean-room script) and sealed the manifest.
2. The verifier's negative controls were stored in `verifier_negative_controls.json`, and the bundle was sealed again.
3. The clean room verified **that** manifest, then re-ran.
4. The bundle was sealed a last time so `cleanroom_result.json` and the final reports are listed.

The manifest the clean room checked therefore differs from the final one only in:
- `cleanroom_result.json`;
- the regenerated gates, manifest and slot draft;
- the narrative `.md` files and `IHVRK_FINDINGS.json` written after it.

All test, formal, mutation and benchmark outputs are byte-identical between the two.

During sealing the verifier caught a real inconsistency: the pipeline's own console log had been redirected into the evidence directory and changed after the manifest was written. The log is now kept outside the bundle.

## Limits
- Same host, same interpreter and packages: local reproducibility, not independent reproduction.
- Unsigned bundle.
- Mutation and benchmark runs are not repeated in the clean room.
