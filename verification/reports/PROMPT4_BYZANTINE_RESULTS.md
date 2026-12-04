# Prompt 4 Byzantine Results (reference model)

n=4 f=1 quorum=3 intersection=True

| Config | Trials | Safety violations | Liveness rate |
|---|---|---|---|
| clean | 500 | 0 | 1.0 |
| one_byzantine_equivocates | 500 | 0 | 1.0 |
| one_crash | 500 | 0 | 0.0 |
| two_crash | 500 | 0 | 0.0 |
| message_loss_20 | 500 | 0 | 0.934 |
| duplicate_and_reorder | 500 | 0 | 1.0 |
| partition_1 | 500 | 0 | 0.0 |
| partition_2 | 500 | 0 | 0.0 |
| invalid_signatures | 500 | 0 | 1.0 |
| replay_stale | 500 | 0 | 1.0 |

**Modeled, not production.** Uses the real threshold/canonicalization functions from
`cain_pbft_engine_33`; the networked engine was not run. Safety held in all configs;
liveness dropped under partition/quorum loss, as expected. No BFT proof is claimed.
