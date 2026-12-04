# Prompt 5 Real-Engine Byzantine Results

n=4 f=1 quorum=3 · real HardenedPBFTEngine, in-process transport

| Scenario | Trials | Safety violations | Rounds with commits |
|---|---|---|---|
| clean | 1 | 0 | 1 |
| primary_crash | 1 | 0 | 0 |
| one_replica_crash | 1 | 0 | 1 |
| two_replicas_crash | 1 | 0 | 0 |
| drop_one_prepare | 1 | 0 | 1 |
| primary_equivocation | 1 | 0 | 1 |

**Real engine protocol code, but in-process transport (not sockets) and a finite campaign.**
Safety held in all scenarios; liveness was lost without a quorum (primary/two-replica crash),
as expected. This is NOT a proof of Byzantine fault tolerance and NOT production observation.
