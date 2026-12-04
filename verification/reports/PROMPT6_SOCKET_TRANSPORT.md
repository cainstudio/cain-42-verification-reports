# Prompt 6 Socket Transport

## Transport-level test (EXECUTED, real TCP)
`verification/harness/socket_transport_probe.py` binds 127.0.0.1 and exercises the real
`PBFTMessage` serialization + `verify_authentication` over a socket. Results:
{
  "valid_accepted": true,
  "tampered_rejected": true,
  "wrong_cluster_rejected": true
}
Raw: `evidence/prompt6_socket_transport.json`.

## Full multi-process 4-replica socket cluster: BLOCKED
Reason: each replica is the **full gateway app** (`uvicorn main:app`, `Dockerfile.cluster-node`),
which on startup connects to the live clusters and requires the complete app config. Running four
such processes locally would either (a) connect to the live `cain-mr-01/02` clusters (not isolated)
or (b) require a bespoke app entrypoint not present in the repo. No such isolated multi-replica
entrypoint exists, so the full socket cluster is **BLOCKED**, not simulated.

The in-process real-engine campaign (Prompt 5) remains the strongest consensus evidence and is
**not** relabelled as socket transport.
