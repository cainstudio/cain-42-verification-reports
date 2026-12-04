# Sovereign Evolution 9 — Distributed consistency

## Does the system need cross-host replay protection today?
**No — and no claim of it is made.** There is exactly one TALOS gate, on one host (`cain-talos-gate.service`), with one ledger file (`/var/lib/cain-talos/ledger.db`). Each envelope's `audience` names that gate, and the kernel refuses envelopes addressed to another audience. A second gate on another host would have its own audience and keys. Replay across gates is therefore refused by audience, not by a shared ledger.

That changes as soon as anyone runs **two gates with the same audience** (for availability), and then cross-host replay protection is required. Release gate G10 stays BLOCKED until that design exists and has been tested in two failure domains.

## What is guaranteed on one host
| Property | Linearization point | Evidence |
|---|---|---|
| A (decision, nonce) is consumed at most once by any number of processes | `consume_authorization_atomic`: one SQLite `BEGIN IMMEDIATE` transaction that checks revocation, floor and prior use and inserts the nonce and intent row (WAL, synchronous=FULL) | **E9-D-001**: 6 OS processes × 5 rounds, exactly one success each round; E9-F11 (model) |
| Revocation recorded by one process is seen by another's consumption | same transaction reads the revocation tables | **E9-D-002** |
| A restart does not forget consumed nonces | durable file; new process | **E9-D-003**; E8 restart test |
| Crash after authorization, before or during execution | intent row STARTED → start-up reconciliation to UNCERTAIN (never re-run) | E7/E8 reconciliation tests |
| Crash after the side effect, before the outcome record | row remains STARTED → UNCERTAIN; the caller was told UNKNOWN, never retried | E8-M-05x |

Measured throughput: 4 processes × 100 distinct consumptions on one file, ≈ 1,775 consumptions/s (EVOLUTION_9_BENCHMARKS.json). This is not a capacity claim.

## What a multi-host design would need (not built)
- **Smallest adequate option:** one strongly consistent store for nonces, revocations and the invalidation floor, shared by gates with the same audience. Examples: PostgreSQL with `SERIALIZABLE`, or an `INSERT … ON CONFLICT DO NOTHING` on a primary key with synchronous replication, or etcd/Consul transactions.
  - Linearization point: the store's commit of the nonce row.
  - On a partition, a gate that cannot reach the store refuses (availability is sacrificed, authorization integrity kept).
- **Not recommended:** a custom consensus protocol. The project's PBFT cluster notarizes evidence. Putting it on the per-call authorization path costs a consensus round per call (the hosted path measured p50 ≈ 2.3 s earlier) and gains nothing over a single linearizable store.
- **Clock skew:** iat/exp are checked against each gate's own clock with a 5 s tolerance. A multi-host deployment needs bounded skew (NTP/chrony with monitoring), or expiry checked against the store's clock.
- **Revocation propagation:** with a shared store, revocation takes effect at the next consumption and needs no propagation. With partitioned stores it would need it, which is a reason not to partition.
- **Duplicate queue delivery / external side effects:** nothing in TALOS can make an external system's effect exactly-once.
  - What exists: single-use authorization, durable intent rows, UNKNOWN replies that are never retried automatically, and per-write preconditions (`if_match`) for files.
  - What is missing: idempotency keys forwarded to external APIs. Delivery semantics are therefore at most once per authorization, and a crash can leave UNCERTAIN.

## Release gate
G10 Multi-host consistency: **BLOCKED** — one host, no shared store, no second failure domain to test in.
