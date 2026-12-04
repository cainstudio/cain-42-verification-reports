# CAIN-42 forensic baseline (Project Sovereign 42, Phase 0)

Captured 2026-10-19 ~08:52–09:00Z. Read-only: nothing was changed, deployed, restarted, or signed. Raw outputs and
SHA-256 sums are in `reports/remediation/evidence/sovereign42_phase0/`.

Note: this file sits in `reports/remediation/`, next to `STATUS.md`. The 2026-10-02 `CAIN42_FORENSIC_BASELINE.json`
at the repo root is older and was left as it is.

## 1. Source control

| Item | Value |
|---|---|
| Branch | `ironclad-prompt8-qualification` |
| HEAD | `2cc7739c0ce2b9ebae9e054d003e33319a69d50c` |
| Ahead of `main` | 579 commits (`main` has 0 commits that are not on this branch) |
| Working tree | 418 dirty paths (304 modified, 114 untracked). They come from other sessions working at the same time and are not mine |
| Worktrees | 7: the main tree, `evolution19-cavk`, `f2-receiver-receipts`, `perf/mr02-wal-index` (prunable), and 3 detached |
| Latest deploy tag | `deploy/20261019T083624Z` → `cff881e8`, which is 4 commits behind HEAD (APPROVAL KEYSTONE is built but not deployed) |
| Recoverable checkpoint | `evidence/sovereign42_phase0/worktree.diff` (binary diff against HEAD) and `untracked_files.txt`. Made without touching the shared index and without stash |

**Finding B-01 (high, provenance):** deploys use `rolling_deploy.py --ship-pending --allow-uncommitted`, so the
running gateway contains uncommitted code from several sessions. **The deployed state cannot be identified by any
commit.** This also blocks reproducible builds and Gate C/E.

## 2. Deployment topology (observed)

- `cainstudio.online`, `mcpgate.online` and `clawx.click` all resolve to **45.76.60.231**. That is this VPS (Vultr,
  Atlanta; 30 GB RAM; load average 23.5 at capture).
- The same host also runs:
  - the gateway (blue on 8088 and green on 8098, both healthy) and Traefik;
  - OPA;
  - **PBFT replica `cain-mr2-node-1`**;
  - `cain-mr-node-1` (cluster mr-01);
  - 4 `cain-sbx-node-*` and a `cain-node`;
  - about 100 `cain-cat-*` catalog containers.

  112 containers were running in total.
- Live cluster `mr02`: 4 replicas on 4 Vultr hosts (atl, lax, mia, sjc), one replica per host, N=4, f=1, Q=3.

**Finding B-02 (critical, failure domain):** the public sites, the gateway and consensus replica 1 share one host.
Compromising that host consumes the whole f=1 Byzantine budget and also gives control of the gateway that submits to
the quorum. Every replica is on one provider, so provider-level independence is not met (this matches P8 GATE-2).

**Correction to earlier notes:** a memory note said DNS pointed to 149.28.193.50 (SJC). That is no longer true; SJC
is now replica 4.

## 3. Release verdicts on record (current, not re-run)

| Gate set | Verdict | Blockers |
|---|---|---|
| Platform (Ironclad P8 snapshot, 2026-10-11) | **RELEASE_GATE_BLOCKED**, `production_ready: false` | GATE-2 single provider; GATE-6 no independent review. GATE-1/3/4/5/7 are PASSED_TESTED_SCOPE (self-run) |
| IHVRK `release_gate.json` | **RELEASE_GATE_BLOCKED** (full scope); library scope RELEASE_CANDIDATE_WITH_OPEN_FINDINGS | G8: eBPF LSM not attachable on host. G12: not integrated into any live CAIN path, and keys are SOFTWARE_TEST. Open: L-DOS, L-INDEP |
| `CAIN42_FRONTIER_RELEASE_GATE.json` | **NO_GO** | — |
| `CAIN42_DEPLOY_GATE.json` | PASS_QUICK (states it is not a deploy verdict) | BFT suite not run |
| Root `CAIN42_RELEASE_GATE_RESULTS.json` | dated 2026-10-02, **stale** | — |

Baseline release verdict: **BLOCKED.**

## 4. Reliability

- The 72 h soak `soak-multiregion-2026-10-18` was at 24.03 of 72.0 h at capture, with every checkpoint valid so far.
- Counters: 11,087 checks, 0 divergences, 0 anomalies, 68 faults injected with 68 restarts, 265 view changes, and
  **197 check errors (1.8 %, ReadTimeouts that skipped the state comparison)**.
- Earlier notes record that no 72 h soak has ever completed (the longest run was 55.1 h).

## 5. Catalog

- `clawx-site/top100-products.json` has **106 entries, not 100**. There are no duplicate slugs.
- Statuses: 100 are `candidate-pre-prior-art;tested` and 6 are `live engine;tested`.
- None uses the status vocabulary required by the brief (PRODUCTION_VERIFIED, …, NOT_IMPLEMENTED).

## 6. Secrets (pattern scan of tracked files)

- No real private keys or API tokens were found.
- The hits for PEM headers, `AKIA…`, `ghp_…` and `sk_live_…` are detector fixtures and documentation examples.
- `config/cluster.env` contains only a `${…:-}` interpolation, not a key.
- Limit: this was a regex scan of HEAD only. Git history and container images were not scanned.

## 7. Tests

- There are 1,354 test files and about 15,828 `def test_` functions.
- **No suite was run in Phase 0.** The production host had a load average of 23.5 during an active soak, and a test
  run on 2026-10-12 caused an OOM on it. A trustworthy baseline run needs a disposable environment or must wait for the
  soak to finish (about 2026-10-21 08:30Z).
- Most recent saved product evidence: `evidence/products_1_4_pytest.txt` (79 passed).

## 8. Contradictions found in agent-facing records (AGENTS.md)

| # | Contradiction | AGENTS.md says | Other records say |
|---|---|---|---|
| C-01 | 72 h soak | "72-Hour Multi-Region Soak: PASSED & VERIFIED" (Evolution 6 section) | No 72 h run has completed. The current run is at 24 h |
| C-02 | Incorporation | "no incorporation record exists yet" | Another section: incorporated 2026-10-16 (founder-attested) |
| C-03 | Revenue | $97 from 2 customers | $193 from 3 customers |

These items are listed but not edited; AGENTS.md is owner-maintained.

## 9. Constraints on the next phases

- The soak is running until about 2026-10-21 08:30Z: no gateway rolls, no node restarts, no heavy tests, no crawls.
- The owner starts production deploys (`! bash /root/cg-deploy.sh`). Signing and changes to public copy also need the
  owner's approval.
- `STATUS.md` records that the owner chose products before the remediation brief. This brief reverses that order,
  which needs confirming.
- Owner-only items: an independent reviewer (Gate H), a second cloud provider (Gate D, B-02), and SEV-SNP/TDX hardware
  (attestation claims).
