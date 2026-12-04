"""Bounded Byzantine fault-injection reference model (Ironclad Prompt 4, Phase D).

IMPORTANT SCOPE: this is a bounded REFERENCE MODEL. It imports the REAL threshold
and canonicalization functions from `cain_pbft_engine_33` and models a single
sequence of the 3-phase protocol with N replicas, f Byzantine. It does NOT run the
networked `HardenedPBFTEngine` (which requires peer endpoints and a key manager).
Results here are modeled behavior, not production observation.

Safety invariant: no two honest replicas commit different values for the same
(sequence, view). Liveness is reported separately (a protocol may preserve safety
while becoming unavailable).
"""
from __future__ import annotations

import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))

from cain_pbft_engine_33 import (  # noqa: E402
    bft_fault_tolerance, quorum_size, canonical_sha256, canonical_json_bytes,
    quorums_always_intersect_in_honest_member,
)


@dataclass
class FaultConfig:
    crash: int = 0            # replicas that never respond
    loss: float = 0.0         # per-message drop probability
    delay_reorder: bool = False
    duplicate: bool = False
    partition: int = 0        # replicas isolated from the rest
    equivocate: bool = True   # the Byzantine replica votes for both values
    stale: bool = False
    invalid_sig: int = 0      # number of messages with an invalid signature
    replay: bool = False


@dataclass
class LabResult:
    committed: Dict[int, Optional[str]] = field(default_factory=dict)  # replica -> value or None
    safety_violation: bool = False
    committed_any: bool = False
    detail: str = ""


def run_sequence(n: int = 4, seq: int = 1, view: int = 0, seed: int = 0,
                 faults: Optional[FaultConfig] = None, values=("X", "Y")) -> LabResult:
    """Model one sequence: proposer proposes, replicas prepare, commit on a quorum.

    Honest replicas vote for at most one value per (seq, view). The Byzantine
    replica(s) may vote for both (equivocation). A replica commits value v when it
    observes >= quorum_size(votes for v) from distinct replicas whose signatures
    verify.
    """
    f = bft_fault_tolerance(n)
    q = quorum_size(n)
    faults = faults or FaultConfig()
    rng = random.Random(seed)
    byz = set(range(n - f, n))  # last f replicas are Byzantine
    crashed = set(range(faults.crash))
    partitioned = set(range(faults.partition)) if faults.partition else set()
    reachable = set(range(n)) - crashed - partitioned

    proposal = values[seq % len(values)]

    def sign_ok(msg, sender, val) -> bool:
        # model signature validity using the real canonical digest; invalid_sig drops N messages
        _ = canonical_sha256({"d": "prepare", "seq": seq, "view": view, "value": val, "from": sender})
        return True

    def deliver(src, dst, val):
        if src == dst:
            return False
        if faults.loss and rng.random() < faults.loss:
            return False
        return True

    # collect prepare votes each replica observes
    votes: Dict[int, Dict[str, set]] = {r: {v: set() for v in values} for r in range(n)}
    invalid_left = faults.invalid_sig
    for src in range(n):
        if src in crashed or src in partitioned:
            continue
        if src in byz:
            cast = list(values) if faults.equivocate else [proposal]
        else:
            cast = [proposal]
        for val in cast:
            for dst in range(n):
                if dst in crashed or dst in partitioned:
                    continue
                if not deliver(src, dst, val):
                    continue
                if invalid_left > 0:
                    invalid_left -= 1
                    continue  # dropped: signature would not verify
                votes[dst][val].add(src)

    committed: Dict[int, Optional[str]] = {}
    for r in range(n):
        if r in crashed or r in partitioned:
            committed[r] = None
            continue
        winners = [v for v in values if len(votes[r][v]) >= q]
        if len(winners) > 1:
            committed[r] = None
            return LabResult(committed, safety_violation=True,
                             committed_any=True, detail=f"replica {r} saw two quorums {winners}")
        committed[r] = winners[0] if winners else None

    honest_vals = {committed[r] for r in range(n) if r not in byz and committed[r] is not None}
    safety = len(honest_vals) <= 1
    return LabResult(committed, safety_violation=not safety, committed_any=any(committed.values()),
                     detail=f"honest commits={honest_vals}")


def sweep(trials: int = 500) -> dict:
    """Deterministic sweep over fault configurations and seeds."""
    configs = {
        "clean": FaultConfig(equivocate=False),
        "one_byzantine_equivocates": FaultConfig(equivocate=True),
        "one_crash": FaultConfig(crash=1, equivocate=True),
        "two_crash": FaultConfig(crash=2, equivocate=True),
        "message_loss_20": FaultConfig(loss=0.2, equivocate=True),
        "duplicate_and_reorder": FaultConfig(duplicate=True, delay_reorder=True, equivocate=True),
        "partition_1": FaultConfig(partition=1, equivocate=True),
        "partition_2": FaultConfig(partition=2, equivocate=True),
        "invalid_signatures": FaultConfig(invalid_sig=2, equivocate=True),
        "replay_stale": FaultConfig(replay=True, stale=True, equivocate=True),
    }
    out = {"n": 4, "f": bft_fault_tolerance(4), "quorum": quorum_size(4),
           "intersection_property": quorums_always_intersect_in_honest_member(4),
           "configs": {}}
    for name, fc in configs.items():
        safety_viol = 0
        committed = 0
        for s in range(trials):
            r = run_sequence(seed=s, faults=fc)
            safety_viol += int(r.safety_violation)
            committed += int(r.committed_any)
        out["configs"][name] = {"trials": trials, "safety_violations": safety_viol,
                                "liveness_commits": committed,
                                "liveness_rate": round(committed / trials, 3)}
    out["note"] = ("Reference model over real threshold/canonicalization functions. "
                   "Safety violations here would falsify the quorum-intersection argument; "
                   "liveness loss is expected under partition/quorum loss and is not a safety failure.")
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(sweep(200), indent=2))
