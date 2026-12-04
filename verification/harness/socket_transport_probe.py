"""Socket-transport probe (Ironclad Prompt 6).

Exercises the REAL PBFT message serialization and authentication code over a real
TCP socket against a minimal local peer endpoint. This is transport-level evidence,
NOT a full multi-replica consensus cluster: the full 4-process socket cluster is
BLOCKED (see the report) because each replica runs the full gateway app which
connects to the live cluster.

No network egress; binds 127.0.0.1 only.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATEWAY = ROOT / "platform-gateway"
sys.path.insert(0, str(GATEWAY))

_spec = importlib.util.spec_from_file_location("pbft_engine_socket", str(GATEWAY / "cain_pbft_engine_33.py"))
E = None
NodeKeyManager = None
if _spec is not None:
    try:
        E = importlib.util.module_from_spec(_spec)
        sys.modules["pbft_engine_socket"] = E
        _spec.loader.exec_module(E)
        from cain_cluster import NodeKeyManager  # noqa: E402
    except Exception:  # noqa: BLE001
        E = None


class _Handler(BaseHTTPRequestHandler):
    cluster_id = "socket-probe"
    trusted = {}
    received = []

    def log_message(self, *a):  # silence
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        try:
            msg = E.PBFTMessage.from_dict(json.loads(raw))
            ok, reason = msg.verify_authentication(self.cluster_id, self.trusted)
        except Exception as e:  # noqa: BLE001
            ok, reason = False, f"{type(e).__name__}: {e}"
        self.received.append({"path": self.path, "verified": ok, "reason": reason})
        body = json.dumps({"verified": ok, "reason": reason}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run_probe() -> dict:
    if E is None:
        return {"status": "BLOCKED", "reason": "PBFT engine source not present in this tree"}
    km = NodeKeyManager(Path(os.environ.get("TMPDIR", "/tmp")) / "cain-socket-probe" / "identity")
    pub = km.public_key_b64
    _Handler.trusted = {"node-a": pub}
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    out = {"status": "OK", "endpoint": f"http://127.0.0.1:{port}", "cluster_id": "socket-probe", "results": []}
    try:
        import httpx
        # 1. valid signed message
        payload = {"operation": {"action": "write", "resource": "/data/x"}}
        msg = E.PBFTMessage(msg_type=E.PBFTMessageType.PRE_PREPARE, sender_id="node-a",
                            cluster_id="socket-probe", view=0, sequence=1,
                            request_digest=E.proposal_request_digest(payload), payload=payload)
        msg.sign(km)
        r = httpx.post(f"http://127.0.0.1:{port}/api/v1/cluster/pbft/message", json=msg.to_dict(), timeout=10)
        out["results"].append({"case": "valid_signed", "server": r.json()})
        # 2. tampered signature
        d = msg.to_dict()
        d["signature_b64"] = ("A" if d["signature_b64"][0] != "A" else "B") + d["signature_b64"][1:]
        r2 = httpx.post(f"http://127.0.0.1:{port}/api/v1/cluster/pbft/message", json=d, timeout=10)
        out["results"].append({"case": "tampered_signature", "server": r2.json()})
        # 3. wrong cluster
        d2 = msg.to_dict(); d2["cluster_id"] = "other"
        r3 = httpx.post(f"http://127.0.0.1:{port}/api/v1/cluster/pbft/message", json=d2, timeout=10)
        out["results"].append({"case": "wrong_cluster", "server": r3.json()})
    finally:
        server.shutdown()
    out["summary"] = {
        "valid_accepted": out["results"][0]["server"]["verified"] is True,
        "tampered_rejected": out["results"][1]["server"]["verified"] is False,
        "wrong_cluster_rejected": out["results"][2]["server"]["verified"] is False,
    }
    return out


if __name__ == "__main__":
    print(json.dumps(run_probe(), indent=2))
