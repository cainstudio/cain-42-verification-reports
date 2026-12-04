# Sovereign Evolution 9 — Supply chain and reproducibility

## What exists
| Item | State |
|---|---|
| Source binding | the IHVRK manifest records the commit (`lineage.head`), dirty-tree counts, and SHA-256 of every Evolution 9 source file |
| Dependency versions | recorded in `environment.json` (cryptography 46.0.5, z3 5.1.0, pytest 9.0.2, Python 3.14.4); `ihvrk/requirements.lock` pins the same versions without hashes |
| Evidence integrity | every bundle file hashed and sized; unlisted, missing and altered files fail the verifier; negative controls prove each failure is detected |
| Verifier dependencies | `IHVRK_VERIFY.py` is stdlib-only and carries its own Ed25519 verification and canonical encoding, so integrity and receipt checks need no third-party package |
| Clean-room reproduction | `git archive` export, manifest verified first, run under `unshare --net` with `env -i` and `python3 -I` |

## What does not exist (no claim is made)
- No SBOM for the gate, no signed build provenance, and no SLSA level. The bundle is unsigned: no release key was used, and Evolution 9 did not touch signing keys.
- No hashed lockfile (`--require-hashes`) for the gate's dependencies.
- The packages on this host are distribution packages in `/usr/lib/python3/dist-packages`, not wheels from PyPI.
- Builds are not reproducible bit for bit. The tarball is created with `tarfile` (file mtimes included), so its digest changes on every pipeline run; the manifest digests of the files inside are stable for identical content.
- Hosted CI has not run. The repository has no remote.

## Vulnerability scan (pip-audit, OSV, run 2026-10-12; raw: `pip_audit_gate_deps.json`)
| Package | Advisories reported | Relevance to the gate |
|---|---|---|
| cryptography 46.0.5 | PYSEC-2026-35, -36 (non-contiguous buffer to `Hash.update`), -3552/-3553/-3554 (X.509, PKCS7), GHSA-537c-gmf6-5ccf (bundled OpenSSL in wheels) | the gate uses only Ed25519 sign/verify and serialization; hashing uses `hashlib`. The installed copy is the distribution package, which links the system OpenSSL and may carry backported fixes that pip-audit cannot see. **Action:** confirm the distribution's patch status or move the gate to a pinned venv with cryptography ≥ 50.0.0 (owner/operator decision: this is a shared production host) |
| pytest 9.0.2 | PYSEC-2026-1845 (`/tmp/pytest-of-{user}` local DoS/privilege) | test-time only, run as root on a shared host: upgrade to 9.0.3 before using this host for further test runs by other users |
| z3-solver 5.1.0.0 | none | — |

The scan used the network to query the OSV database. It is not part of the offline clean room.

## CI workflow review
| Workflow | Trigger and permissions | Notes |
|---|---|---|
| `.github/workflows/ci.yml` | no `permissions:` block (inherits repository default) | add `permissions: contents: read`; never executed (no remote) |
| `.github/workflows/sovereign_evolution_06.yml` | untracked, no `permissions:` block | another session's file; not reviewed further |
| `.github/workflows/publish-pypi.yml` | has permissions (OIDC) | publishing is forbidden by owner directive; the script refuses without explicit approval |

No `pull_request_target` or `workflow_run` triggers were found. Evolution 9 did not modify any workflow, so no existing protection was weakened. A proposed CI job for Evolution 9 is described in the executive report; it was not added to `ci.yml`, because that file holds other sessions' uncommitted edits.
