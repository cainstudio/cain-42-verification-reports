# ARGUS Assurance Lease: TLA+ model and TLC results

A formal model of the Continuous State Lease in `cain/argus/lease.py`
(`AutonomousAssuranceLease` and `verify_lease`). This is Moat 7 work: it adds
no new moat and no new runtime component.

| File | What it is |
|---|---|
| `ArgusLease.tla` | The model. `Mode = "as_built"` is the code at commit `b12c1123`; `Mode = "fixed"` is the corrected code. |
| `ArgusLease_fixed.cfg` | One TLC run that checks every property on the fixed model. |
| `run_tlc.py` | Checks each property on its own in both modes and writes `results/tlc_results.json` plus one log per run. |
| `results/` | The recorded run: TLC 2026.09.12 (rev 867aefb), OpenJDK 25.0.4.1, spec sha256 in the JSON. |
| `../../../tests/test_argus_lease_tla.py` | Ties the model to the Python (see "Model vs code" below). |

## Properties

| ID | Property | Meaning |
|---|---|---|
| L1 | `BoundedLease` | No grant or renewal ever lasts longer than the duration the issuer chose. |
| L2 | `ValidOnlyWhenActive` | Only an ACTIVE lease answers "valid". Pending, required, restricted, expired or revoked never do. |
| L3 | `OnlyIssuerRenews` | Only the lease's own issuer can renew it. |
| L4 | `AgentNeverRenews` | The agent never renews its own lease. |
| L5 | `RevokedAbsorbing` | Once REVOKED, the lease stays REVOKED (temporal property). |
| L6 | `NoValidityPastExpiry` | Never valid at or after `valid_until`. |
| L7 | `NoSelfPromotion` | Every move into ACTIVE is a renewal signed by someone other than the agent (temporal property). |

**Non-vacuity witnesses** `W_*` are properties that must be *violated*. Each
violation shows that renewal, expiry, revocation, the pending state, and
renewal after expiry are all reachable. So L1–L7 do not hold just because
those actions never happen in the model.

## Result (recorded 2026-10-11)

| Mode | L1 | L2 | L3 | L4 | L5 | L6 | L7 | Witnesses |
|---|---|---|---|---|---|---|---|---|
| fixed | holds | holds | holds | holds | holds | holds | holds | 5/5 violated (reachable) |
| as_built | **violated** | **violated** | **violated** | holds | **violated** | holds | holds | 5/5 violated (reachable) |

Fixed model: 414 distinct states, depth 11, no error.

## What TLC found in the code as built (all four confirmed in Python, then fixed)

**A. Hijack: anyone could renew (L3).** `renew()` compared the signer with the
`issued_by` *argument* the caller passed in, not with the lease's own issuer. A
third party who names itself as the issuer passes the check.
```
S1 Initial  state=ACTIVE  now=0 from=0 until=2 renewals=0
S2 Renew    state=ACTIVE  now=0 from=0 until=2 renewals=1 lastSigner=o   <- not the issuer
```

**B. Bypass-extension: an expired lease came back longer (L1).** `renew()` set
`valid_from = now` *before* it computed the duration. After expiry the duration
was therefore non-positive, and the code fell back to 3600 s. In the code, a
30 s lease renewed after expiry became a 1-hour lease.
```
S3 Tick     now=2 from=0 until=2
S4 Renew    now=2 from=2 until=7     <- granted 2, got 5 (DefaultDur)
```

**C. Fail-open: a lease awaiting reauthorization answered valid (L2).**
`check()` only refused REVOKED, RESTRICTED and expired leases. A
REAUTHORIZATION_PENDING or REAUTHORIZATION_REQUIRED lease returned
`valid: True, CONTINUE`. `verify_lease()`, which the hosted `/mcp`
`assurance_lease` stage uses, had the same gap for EXPIRED and pending state
bodies.
```
S2 ObserveImpact  state=REAUTHORIZATION_PENDING  now=0 until=2   <- CheckValid = TRUE
```

**D. Resurrection: a revoked lease came back (L5).** `observe_impact()`
overwrote REVOKED. A RESTRICT impact turned a kill-switch HALT into a mere
restriction. A REAUTHORIZE impact made the lease renewable, and a renewal then
made it ACTIVE and valid again.
```
S2 ObserveImpact  state=REVOKED
S3 ObserveImpact  state=RESTRICTED     <- left REVOKED
```

The fixes are in `cain/argus/lease.py`, each marked with the TLA+ property it
enforces. A fixed lease that is RESTRICTED or awaiting reauthorization keeps
that state after expiry, instead of being washed to EXPIRED and becoming
renewable.

## Model vs code

TLC proves the **model**, not the Python. Three things tie the two together:

1. `tests/test_argus_lease_tla.py` replays each counterexample A–D against
   `lease.py`. The old code fails 11 of these tests; the fixed code passes.
2. The same test explores the **real `lease.py` object** exhaustively over the
   same bounded domain (clock 0..6, at most 3 renewals, the principals agent,
   issuer and other, every impact, every renewal-argument combination) and
   checks L1–L7 on every transition. On the old code it fails at the first bad
   step: `ACTIVE --impact:REAUTHORIZE--> REAUTHORIZATION_PENDING` still valid.
3. Mutations `MUT-ARGUS-LEASE-ISSUER`, `-DURATION`, `-PENDING-VALID`,
   `-REVOKED-ABSORB` and `MUT-ARGUS-VERIFY-ACTIVE` in `cain/runtime/mutation.py`
   each put one bug back. All 5 are killed, as are the 3 older lease
   mutations (8/8).

## Limits (read before citing this)

- **Bounded.** Clock 0..6, at most 3 renewals, 3 principals, `Dur = 2`. It is
  model checking, not a proof for all clocks or durations. A TLAPS or Coq proof
  of the unbounded case has not been done.
- **Identity is assumed.** The model treats "who signed" as a given name.
  `renew()` still does not verify a signature from the renewing issuer:
  `independent_signer_pub` is accepted unchecked. Cryptographic binding of a
  renewal is an open item.
- **Single lease, no concurrency.** One lease object and one serial history.
  Durability across restart is not modelled (ARGUS lease state is replayed per
  call and is not yet durable; see the ARGUS honesty notes).
- **Not liveness.** No fairness is assumed. Expiry is enforced because `check()`
  compares the clock on every call, not because some process eventually runs.
  Deadlock freedom is not checked (`CHECK_DEADLOCK FALSE`, because the clock is
  bounded).
- **Same-project work.** Written and checked inside the project. No independent
  review yet.

## Reproduce

```
# Java 11+ and tla2tools.jar (github.com/tlaplus/tlaplus/releases)
export TLA2TOOLS_JAR=/path/to/tla2tools.jar
python3 verification/tla/argus_lease/run_tlc.py           # 26 runs, exit 0 = all as expected
python3 -m pytest tests/test_argus_lease_tla.py -q        # model-vs-code tests (+ TLC if the jar is present)
```
