#!/usr/bin/env python3
"""Isolated four-process socket cluster driver (Ironclad Prompt 7, Phase 1).

Launches four real replica processes (replica_server.py), exchanges real PBFT
messages over TCP sockets, injects faults, and records safety/liveness separately.
Four processes on ONE host are NOT four independent failure domains.
"""
from __future__ import annotations

import importlib.util
import json
import logging
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

logger = logging.getLogger("cain.verification.driver")

ROOT = Path(__file__).resolve().parents[3]
GATEWAY = ROOT / "platform-gateway"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(GATEWAY))
_spec = importlib.util.spec_from_file_location("pbft_engine_driver", str(GATEWAY / "cain_pbft_engine_33.py"))
E = None
NodeKeyManager = None
if _spec is not None:
    try:
        E = importlib.util.module_from_spec(_spec)
        sys.modules["pbft_engine_driver"] = E
        _spec.loader.exec_module(E)
        from cain_cluster import NodeKeyManager  # noqa: E402
    except Exception:  # noqa: BLE001
        E = None

IDS = ["node-1", "node-2", "node-3", "node-4"]


def _post(port, kind, payload, timeout=20):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/pbft/{kind}",
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _get(port, path, timeout=10):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout) as r:
        return json.loads(r.read())


class Cluster:
    def __init__(self, base_port=19901):
        self.tmp = Path(tempfile.mkdtemp(prefix="ironclad-cluster-"))
        self.base_port = base_port
        self.ports = {nid: base_port + i for i, nid in enumerate(IDS)}
        self.kms = {}
        for nid in IDS:
            self.kms[nid] = NodeKeyManager(self.tmp / nid / "identity")
        self.members = {nid: self.kms[nid].public_key_b64 for nid in IDS}
        self.endpoints = {nid: f"http://127.0.0.1:{self.ports[nid]}" for nid in IDS}
        (self.tmp / "membership.json").write_text(json.dumps({"members": self.members, "endpoints": self.endpoints}))
        self.procs = {}

    def start(self, nids=None):
        for nid in (nids or IDS):
            if nid in self.procs:
                continue
            p = subprocess.Popen([sys.executable, str(HERE / "replica_server.py"),
                                  "--node-id", nid, "--port", str(self.ports[nid]),
                                  "--identity-dir", str(self.tmp / nid / "identity"),
                                  "--membership", str(self.tmp / "membership.json")],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.procs[nid] = p
            # wait for READY
            t0 = time.time()
            while time.time() - t0 < 30:
                try:
                    if _get(self.ports[nid], "/health")["ok"]:
                        break
                except Exception:  # noqa: BLE001
                    time.sleep(0.2)

    def crash(self, nid):
        p = self.procs.pop(nid, None)
        if p:
            p.send_signal(signal.SIGKILL)
            p.wait(timeout=10)

    def close(self):
        for p in list(self.procs.values()):
            try:
                p.send_signal(signal.SIGKILL)
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed sending SIGKILL during close: %s", exc)
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _preprepare(self, view, seq, tag, sender="node-1"):
        payload = {"operation": {"action": "write", "resource": f"/data/{tag}"}}
        m = E.PBFTMessage(msg_type=E.PBFTMessageType.PRE_PREPARE, sender_id=sender, cluster_id="isolated-lab",
                          view=view, sequence=seq, request_digest=E.proposal_request_digest(payload), payload=payload)
        m.sign(self.kms[sender])
        return m

    def trigger_view_change(self, reason="test"):
        for nid in list(self.procs.keys()):
            try:
                _post(self.ports[nid], "trigger_view_change", {"reason": reason})
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed trigger_view_change on %s: %s", nid, exc)

    def views(self):
        out = {}
        for nid in list(self.procs.keys()):
            try:
                out[nid] = _get(self.ports[nid], "/state").get("view")
            except Exception:  # noqa: BLE001
                out[nid] = None
        return out

    def submit_and_observe(self, tag, client="c1", req="r1", wait=8.0):
        import time as _t
        op = {"action": "write", "resource": f"/data/{tag}"}
        try:
            r = _post(self.ports["node-1"], "submit", {"client_id": client, "request_id": req, "operation": op})
        except Exception as e:  # noqa: BLE001
            r = {"error": f"{type(e).__name__}: {e}"}
        t0 = _t.time()
        states = {}
        while _t.time() - t0 < wait:
            states = {}
            for nid in list(self.procs.keys()):
                try:
                    states[nid] = _get(self.ports[nid], "/state")
                except Exception:  # noqa: BLE001
                    states[nid] = None
            if sum(1 for s in states.values() if s and s.get("commit_index", 0) > 0) >= 3:
                break
            _t.sleep(0.3)
        hashes = {s["application_state_hash"] for s in states.values() if s and s.get("commit_index", 0) > 0}
        commits = {nid: (s or {}).get("commit_index", 0) for nid, s in states.items()}
        return {"submit": r, "states": states, "commits": commits,
                "safety_ok": len(hashes) <= 1, "distinct_hashes": sorted(str(h) for h in hashes)}

    def run_round(self, seq, tag, view=0, live=None, drop_to=(), tamper_preprepare=False, no_proposal=False):
        live = live or IDS
        result = {"seq": seq, "view": view, "committed": {}, "prepares": 0, "commits": 0,
                  "safety_ok": None, "distinct_state_roots": [], "errors": []}
        if no_proposal:
            result["notes"] = ["no proposal sent (primary absent); view change not driven"]
            result["safety_ok"] = True
            return result
        pre = self._preprepare(view, seq, tag)
        d = pre.to_dict()
        if tamper_preprepare:
            d["signature_b64"] = ("A" if d["signature_b64"][0] != "A" else "B") + d["signature_b64"][1:]
        prepares = {}
        for nid in live:
            if nid in drop_to:
                continue
            try:
                r = _post(self.ports[nid], "pre_prepare", {"message": d})
                if r.get("reply"):
                    prepares[nid] = r["reply"]
            except Exception as e:  # noqa: BLE001
                result["errors"].append(f"{nid} pre_prepare: {type(e).__name__}")
        result["prepares"] = len(prepares)
        commits = {}
        for nid in live:
            if nid not in prepares or nid in drop_to:
                continue
            for src, pm in prepares.items():
                if src == nid:
                    continue
                try:
                    r = _post(self.ports[nid], "prepare", {"message": pm})
                    if r.get("reply"):
                        commits[nid] = r["reply"]
                except Exception as e:  # noqa: BLE001
                    result["errors"].append(f"{nid} prepare: {type(e).__name__}")
        for nid in live:
            if nid not in commits or nid in drop_to:
                continue
            for src, cm in commits.items():
                if src == nid:
                    continue
                try:
                    r = _post(self.ports[nid], "commit", {"message": cm})
                    if r.get("committed"):
                        result["committed"][nid] = r["committed"]
                        result["commits"] += 1
                except Exception as e:  # noqa: BLE001
                    result["errors"].append(f"{nid} commit: {type(e).__name__}")
        roots = {c.get("state_root") for c in result["committed"].values() if isinstance(c, dict)}
        result["distinct_state_roots"] = sorted(str(x) for x in roots)
        result["safety_ok"] = len(roots) <= 1
        return result


def campaign(trials=1) -> dict:
    out = {"transport": "TCP loopback sockets, 4 separate processes", "n": 4, "f": E.bft_fault_tolerance(4),
           "quorum": E.quorum_size(4), "scenarios": {},
           "caveat": "Four processes on ONE host are not four independent failure domains."}

    def run(name, fn):
        res = []
        for t in range(trials):
            c = Cluster(base_port=19901 + t * 20)
            try:
                res.append(fn(c, t))
            except Exception as e:  # noqa: BLE001
                res.append({"error": f"{type(e).__name__}: {e}", "safety_ok": None})
            finally:
                c.close()
        r = res[0] if res else {}
        out["scenarios"][name] = {"trials": trials, "safety_ok": r.get("safety_ok"),
                                  "commits": r.get("commits"), "distinct_state_roots": r.get("distinct_hashes") or r.get("distinct_state_roots"),
                                  "views": r.get("after_views") or r.get("states"), "errors": r.get("errors", [])}

    def s_clean(c, t):
        c.start()
        return c.submit_and_observe("clean")

    def s_one_follower_crashed(c, t):
        c.start(["node-1", "node-2", "node-3"])
        return c.submit_and_observe("one_crash")

    def s_two_followers_crashed(c, t):
        c.start(["node-1", "node-2"])
        return c.submit_and_observe("two_crash")

    def s_primary_crashed(c, t):
        c.start()
        c.crash("node-1")
        return c.submit_and_observe("primary_crash")

    def s_view_change(c, t):
        c.start()
        before = c.views()
        c.trigger_view_change("primary_unreachable")
        import time as _t
        _t.sleep(3)
        after = c.views()
        r = c.submit_and_observe("after_view_change")
        r["before_views"] = before
        r["after_views"] = after
        return r

    def s_duplicate_submit(c, t):
        c.start()
        r1 = c.submit_and_observe("dup", client="c1", req="r-dup")
        r2 = c.submit_and_observe("dup", client="c1", req="r-dup")
        r1["second_submit"] = r2["submit"]
        r1["second_commits"] = r2["commits"]
        return r1

    def s_badsig(c, t):
        c.start()
        return c.run_round(1, "badsig", tamper_preprepare=True)

    def s_stale(c, t):
        c.start()
        return c.run_round(1, "stale", view=5)

    for name, fn in [("clean", s_clean), ("one_follower_crashed", s_one_follower_crashed),
                     ("two_followers_crashed", s_two_followers_crashed), ("primary_crashed", s_primary_crashed),
                     ("view_change", s_view_change), ("duplicate_submit", s_duplicate_submit),
                     ("invalid_signature", s_badsig), ("stale_view", s_stale)]:
        run(name, fn)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    res = campaign(n)
    print(json.dumps(res, indent=2))
    out = ROOT / "verification/evidence/ironclad_socket_fault_campaign"
    out.mkdir(parents=True, exist_ok=True)
    (out / "campaign.json").write_text(json.dumps(res, indent=2) + "\n")
