"""Real-engine PBFT fault-injection lab (Ironclad Prompt 5, Phase 2).

Runs the ACTUAL `HardenedPBFTEngine` in-process with real Ed25519 keys and real
message handlers (handle_pre_prepare / handle_prepare / handle_commit). This is the
networked engine's protocol code, not a reference model; transport is delivered
in-process rather than over sockets, which is stated as a limitation.

Safety and liveness are reported separately. A finite campaign is NOT a proof.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
GATEWAY = ROOT / "platform-gateway"
sys.path.insert(0, str(GATEWAY))

_spec = importlib.util.spec_from_file_location("pbft_engine_under_test", str(GATEWAY / "cain_pbft_engine_33.py"))
E = None
NodeKeyManager = None
HardenedPBFTEngine = None
PBFTMessage = None
PBFTMessageType = None
if _spec is not None:
    try:
        E = importlib.util.module_from_spec(_spec)
        sys.modules["pbft_engine_under_test"] = E
        _spec.loader.exec_module(E)
        from cain_cluster import NodeKeyManager  # noqa: E402
        HardenedPBFTEngine = E.HardenedPBFTEngine
        PBFTMessage = E.PBFTMessage
        PBFTMessageType = E.PBFTMessageType
    except Exception:  # noqa: BLE001
        E = None


@dataclass
class Faults:
    crash: List[str] = field(default_factory=list)       # node ids that do not respond
    drop_prepare_from: List[str] = field(default_factory=list)
    corrupt_signature_from: List[str] = field(default_factory=list)
    equivocate_primary: bool = False
    stale_epoch: bool = False


class RealEngineCluster:
    def __init__(self, n: int = 4, seed: int = 0):
        self.tmp = tempfile.mkdtemp(prefix="cain42-real-lab-")
        self.ids = [f"node-{i+1}" for i in range(n)]
        self.nodes_info = {nid: f"http://127.0.0.1:{19600 + i}" for i, nid in enumerate(self.ids)}
        self.kms = {nid: NodeKeyManager(Path(self.tmp) / nid / "identity") for nid in self.ids}
        self.engines: Dict[str, object] = {}
        for nid in self.ids:
            e = HardenedPBFTEngine(node_id=nid, cluster_id="real-lab", cluster_nodes=self.nodes_info,
                                   key_manager=self.kms[nid], data_dir=os.path.join(self.tmp, nid, "data"),
                                   shared_secret=b"real-lab-shared-secret", view_timeout_seconds=2.0)
            for peer in self.ids:
                e.peer_public_keys[peer] = self.kms[peer].public_key_b64
            self.engines[nid] = e
        self.primary = self.engines[self.ids[0]].primary_node_id

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _preprepare(self, view, seq, tag, sender=None):
        sender = sender or self.primary
        payload = {"operation": {"action": "write", "resource": f"/data/{tag}"}}
        m = PBFTMessage(msg_type=PBFTMessageType.PRE_PREPARE, sender_id=sender, cluster_id="real-lab",
                        view=view, sequence=seq, request_digest=E.proposal_request_digest(payload), payload=payload)
        m.sign(self.kms[sender])
        return m

    async def run_round(self, seq: int, tag: str, faults: Optional[Faults] = None):
        faults = faults or Faults()
        view = 0
        result = {"seq": seq, "committed": {}, "prepares": 0, "commits": 0, "safety_ok": None,
                  "notes": [], "equivocation_proofs": {}}
        live = [nid for nid in self.ids if nid not in faults.crash]
        if self.primary not in live:
            # The primary is absent: no proposal is made. A view change would be required to make
            # progress; that path is NOT modeled here, so liveness is expected to fail.
            result["notes"].append("primary absent: no proposal (view change not modeled)")
            result["safety_ok"] = True
            result["distinct_committed_values"] = []
            return result

        # 1. PRE-PREPARE from the primary; every live replica (including the primary) processes it.
        pre = self._preprepare(view, seq, tag)
        prepares: Dict[str, object] = {}
        for nid in live:
            rep = await self.engines[nid].handle_pre_prepare(pre)
            if rep is not None:
                prepares[nid] = rep
        if faults.equivocate_primary:
            conflicting = self._preprepare(view, seq, tag + "-CONFLICT")
            for nid in live:
                await self.engines[nid].handle_pre_prepare(conflicting)
                result["equivocation_proofs"][nid] = len(self.engines[nid].equivocation_proofs)

        # 2. PREPARE: every live replica processes every replica's prepare (including its own peers)
        commits: Dict[str, object] = {}
        for nid in live:
            if nid not in prepares:
                continue
            if nid in faults.drop_prepare_from:
                continue
            eng = self.engines[nid]
            for src, pmsg in prepares.items():
                if src == nid:
                    continue
                try:
                    rep = await eng.handle_prepare(pmsg)
                except Exception as e:  # noqa: BLE001
                    result["notes"].append(f"{nid} prepare from {src}: {type(e).__name__}")
                    continue
                if rep is not None:
                    commits[nid] = rep
        result["prepares"] = len(prepares)

        # 3. COMMIT: every live replica processes every commit message
        for nid in live:
            if nid not in commits:
                continue
            eng = self.engines[nid]
            for src, cmsg in commits.items():
                if src == nid:
                    continue
                try:
                    _rep, committed = await eng.handle_commit(cmsg)
                except Exception as e:  # noqa: BLE001
                    result["notes"].append(f"{nid} commit from {src}: {type(e).__name__}")
                    continue
                if committed:
                    result["committed"][nid] = committed
                    result["commits"] += 1
        for nid in live:
            result.setdefault("commit_index", {})[nid] = self.engines[nid].commit_index

        honest_vals = set()
        for nid, c in result["committed"].items():
            v = c.get("state_root") if isinstance(c, dict) else str(c)
            honest_vals.add(v)
        result["safety_ok"] = len(honest_vals) <= 1
        result["distinct_committed_values"] = sorted(str(x) for x in honest_vals)
        return result


async def campaign(trials: int = 1) -> dict:
    import asyncio
    out = {"n": 4, "f": E.bft_fault_tolerance(4), "quorum": E.quorum_size(4), "scenarios": {}}
    scenarios = {
        "clean": Faults(),
        "primary_crash": Faults(crash=["node-1"]),
        "one_replica_crash": Faults(crash=["node-4"]),
        "two_replicas_crash": Faults(crash=["node-3", "node-4"]),
        "drop_one_prepare": Faults(drop_prepare_from=["node-2"]),
        "primary_equivocation": Faults(equivocate_primary=True),
    }
    for name, fc in scenarios.items():
        results = []
        for t in range(trials):
            c = RealEngineCluster(seed=t)
            try:
                results.append(await c.run_round(seq=1, tag=f"{name}-{t}", faults=fc))
            finally:
                c.close()
        safety_viol = sum(1 for r in results if r["safety_ok"] is False)
        committed = sum(1 for r in results if r["committed"])
        out["scenarios"][name] = {"trials": trials, "safety_violations": safety_viol,
                                  "rounds_with_commits": committed,
                                  "sample": results[0] if results else None}
    out["note"] = ("Real HardenedPBFTEngine protocol code, in-process transport. "
                   "Finite campaign; NOT a proof of Byzantine fault tolerance.")
    return out


if __name__ == "__main__":
    import asyncio, json
    print(json.dumps(asyncio.run(campaign(1)), indent=2, default=str)[:3000])
