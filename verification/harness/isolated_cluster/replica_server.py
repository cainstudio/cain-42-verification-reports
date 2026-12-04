#!/usr/bin/env python3
"""Isolated cluster replica server (Ironclad Prompt 7, Phase 1).

Runs the REAL HardenedPBFTEngine in its own process, exposing the real handlers
over a local TCP socket. Synthetic membership only; no live-cluster bootstrap.

  python3 replica_server.py --node-id node-1 --port 19901 --identity-dir DIR --membership FILE
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GATEWAY = ROOT / "platform-gateway"
sys.path.insert(0, str(GATEWAY))

_spec = importlib.util.spec_from_file_location("pbft_engine_replica", str(GATEWAY / "cain_pbft_engine_33.py"))
E = importlib.util.module_from_spec(_spec)
sys.modules["pbft_engine_replica"] = E
_spec.loader.exec_module(E)
from cain_cluster import NodeKeyManager  # noqa: E402

STATE = {"engine": None, "loop": None, "node_id": None}


def _build(node_id, identity_dir, membership, endpoints):
    km = NodeKeyManager(Path(identity_dir))
    eng = E.HardenedPBFTEngine(node_id=node_id, cluster_id="isolated-lab",
                               cluster_nodes=endpoints, key_manager=km,
                               data_dir=str(Path(identity_dir).parent / "data"),
                               shared_secret=b"isolated-lab-shared-secret", view_timeout_seconds=2.0)
    for peer, pub in membership.items():
        eng.peer_public_keys[peer] = pub
    return eng


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/state":
            e = STATE["engine"]
            try:
                proof = e.get_state_proof()
            except Exception:  # noqa: BLE001
                proof = {}
            return self._json({"node_id": STATE["node_id"], "commit_index": e.commit_index,
                               "view": e.view, "application_state_hash": proof.get("application_state_hash")})
        if self.path == "/health":
            return self._json({"ok": True})
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        try:
            body = json.loads(raw)
        except ValueError:
            return self._json({"error": "bad json"}, 400)
        eng, loop = STATE["engine"], STATE["loop"]

        async def dispatch(kind, msg_dict):
            m = E.PBFTMessage.from_dict(msg_dict)
            if kind == "pre_prepare":
                rep = await eng.handle_pre_prepare(m)
                return {"reply": rep.to_dict() if rep is not None else None}
            if kind == "prepare":
                rep = await eng.handle_prepare(m)
                return {"reply": rep.to_dict() if rep is not None else None}
            if kind == "commit":
                rep, committed = await eng.handle_commit(m)
                return {"reply": rep.to_dict() if rep is not None else None, "committed": committed}
            if kind == "view_change":
                rep = await eng.handle_view_change(m)
                return {"reply": rep.to_dict() if rep is not None else None}
            if kind == "new_view":
                ok = await eng.handle_new_view(m)
                return {"reply": None, "accepted": bool(ok)}
            return {"error": f"unknown {kind}"}

        async def go():
            # The engine's own HTTP transport path (self-driving view change).
            if self.path == "/api/v1/cluster/pbft/message":
                mt = body.get("msg_type")
                mapping = {"PRE_PREPARE": "pre_prepare", "PREPARE": "prepare", "COMMIT": "commit",
                           "VIEW_CHANGE": "view_change", "NEW_VIEW": "new_view"}
                r = await dispatch(mapping.get(mt, "unknown"), body)
                return {"response_message": r.get("reply")}
            if self.path == "/pbft/trigger_view_change":
                await eng.trigger_view_change(body.get("reason", "test"))
                return {"triggered": True}
            if self.path == "/pbft/submit":
                return await eng.submit_request(body.get("client_id", "c"), body.get("request_id", "r"),
                                                body.get("operation", {"action": "write", "resource": "/data/x"}))
            kind = self.path.rsplit("/", 1)[-1]
            r = await dispatch(kind, body["message"])
            return r

        try:
            fut = asyncio.run_coroutine_threadsafe(go(), loop)
            self._json(fut.result(timeout=30))
        except Exception as e:  # noqa: BLE001
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node-id", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--identity-dir", required=True)
    ap.add_argument("--membership", required=True)
    a = ap.parse_args()
    membership = json.loads(Path(a.membership).read_text())["members"]
    endpoints = json.loads(Path(a.membership).read_text())["endpoints"]
    STATE["node_id"] = a.node_id
    STATE["engine"] = _build(a.node_id, a.identity_dir, membership, endpoints)
    loop = asyncio.new_event_loop()
    STATE["loop"] = loop
    threading.Thread(target=loop.run_forever, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"READY {a.node_id} {a.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
