# Evolution 7 — Migration and rollback plan

## What changed in deployed systems (2026-10-12)

| Change | Where | Rollback |
|---|---|---|
| `cain-talos-gate.service` (new, root, enabled) | `/etc/systemd/system/`, state `/var/lib/cain-talos/`, issuer key `/root/.cain42-talos/issuer_ed25519.pem` (0600), socket `/run/cain-talos/gate.sock` | `systemctl disable --now cain-talos-gate`. Keep the ledger and key (evidence); do not delete. |
| talos-coder container rebuilt; starts no process; `unrestricted_shell` → 403; new `/check` endpoint | image `cain-catalog/talos-coder:local`, previous image tagged `cain-catalog/talos-coder:pre-e7` | `docker tag cain-catalog/talos-coder:pre-e7 cain-catalog/talos-coder:local && git checkout <prev> -- deploy/catalog/catalog_deploy.py && python3 deploy/catalog/catalog_deploy.py run --live talos-coder`. **Rolling back restores the unrestricted shell exposure**; do it only to recover service, and take the service offline instead if the gate is the problem. |
| talos-coder session data moved | from Docker volume `cain-cat-talos-coder-data` to `/srv/cain-talos-coder/data` | Sessions are ephemeral (evicted when stale); nothing to migrate. The old volume is left intact. |
| clawx.click serves `.gz` under `/evidence/` | `clawx-site/server.py` | revert the one line, restart `clawx-site.service`. |
| Evidence published | `evidence/sovereign-evolution-07*` on both web roots; Verification Center cards and changelogs | remove the folders and the card/section ids `sovereign-evolution-07-2026-10-12`. |

## Protocol migration

`cain42.talos.v1` and `v2` are withdrawn: verifiers refuse them (`UNSUPPORTED_PROTOCOL_VERSION`). No v1/v2
envelope was ever issued outside tests and no production caller existed, so there is nothing to migrate and no
dual-stack window. A future v4 must: add `cain42.talos.v4` to `SUPPORTED_PROTOCOL_VERSIONS` on every verifier
first, then switch issuers, then remove v3 — never accept a lower version an attacker can choose.

## Ledger migration

Schema `cain42.talos.ledger.v2`; a ledger of another schema is refused at open. A new ledger quarantines
envelopes for skew + 1 s. After restoring a ledger from backup run `raise_invalidation_floor(reason="RESTORE")`.
Multi-host deployment is not supported: the ledger refuses to open on another host.

## Key rotation

Add the new key as a second `TalosTrustRoot` with `not_before`; switch the issuer; set `not_after` on the old
root; revoke it in the ledger if compromised; `raise_invalidation_floor()` for an emergency.
