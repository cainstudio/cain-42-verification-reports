#!/usr/bin/env python3
"""CAIN-42 E40 INDEPENDENT RECURSIVE-GOVERNANCE-PROOF VERIFIER (zero CAIN imports; stdlib + `cryptography`).

Implements the E40 wire format from its written description (cain/gov40/tree.py docstring):
binary leaf, RFC 6962 inclusion, node roots that commit envelope + governance-key digest + version + status,
quorum signatures at every level, envelope non-amplification along the path, effective authority = meet of
all envelopes, and the trust anchor = the global quorum's public keys only.

Same-project implementation: a different code path, not a different organization.
"""
from __future__ import annotations

import base64
import hashlib
import json
import struct
import sys
from typing import Any, Dict, List, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

RISK = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
ACTIVE = 1


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def env_digest(e: Mapping[str, Any]) -> str:
    return hashlib.sha256(cj({"d": "cain.gov40.envelope.v1", "o": dict(e)})).hexdigest()


def leaf(agent, cell, version, status, env, dep) -> bytes:
    tag = bytes.fromhex(env_digest(env))[:16]
    return hashlib.sha256(b"\x00" + b"cain.gov40.leaf.v1" + struct.pack(">QIIB16sH", agent, cell, version, status, tag, dep)).digest()


def fold(h: bytes, path) -> bytes:
    for side, sib in path:
        s = bytes.fromhex(sib)
        h = hashlib.sha256(b"\x01" + (h + s if side == "R" else s + h)).digest()
    return h


def keys_digest(pubs: Mapping[str, str], th: int) -> str:
    return hashlib.sha256(cj({"pubs": dict(sorted(pubs.items())), "threshold": int(th)})).hexdigest()


def node_root(e: Mapping[str, Any], children_root: bytes) -> str:
    return hashlib.sha256(b"cain.gov40.node.v1" + cj({
        "level": e["level"], "node_id": e["node_id"], "version": int(e["version"]), "children_root": children_root.hex(),
        "envelope_digest": env_digest(e["envelope"]), "keys_digest": keys_digest(e["pubs"], e["threshold"]),
        "status": e["status"]})).hexdigest()


def sig_count(pubs, sigs, root, e) -> int:
    body = cj({"d": "cain.gov40.signed_root.v1",
               "o": {"node_root": root, "level": e["level"], "node_id": e["node_id"], "version": int(e["version"])}})
    good = set()
    for kid, sig in sigs:
        if kid in pubs and kid not in good:
            try:
                Ed25519PublicKey.from_public_bytes(base64.b64decode(pubs[kid])).verify(base64.b64decode(sig), body)
                good.add(kid)
            except (InvalidSignature, ValueError, TypeError):
                pass
    return len(good)


def le(a, b) -> bool:
    return set(a["caps"]) <= set(b["caps"]) and RISK.index(a["risk"]) <= RISK.index(b["risk"]) and a["budget"] <= b["budget"]


def verify(p: Mapping[str, Any], *, global_pubs: Mapping[str, str], global_threshold: int, capability: str, risk: str,
           min_epoch: int) -> Dict[str, Any]:
    errs: List[str] = []
    lf = p["leaf"]
    h = leaf(p["agent"], p["cell_index"], lf["version"], lf["status"], p["agent_envelope"], lf["dependency_class"])
    if lf["status"] != ACTIVE:
        errs.append("AGENT_NOT_ACTIVE")
    lv = p["levels"]
    for i, e in enumerate(lv):
        cr = fold(h, e["path"])
        if cr.hex() != e["children_root"]:
            errs.append(f"INCLUSION_{e['level']}"); break
        root = node_root(e, cr)
        if root != e["root"]:
            errs.append(f"ROOT_{e['level']}"); break
        top = i == len(lv) - 1
        if top and keys_digest(global_pubs, global_threshold) != keys_digest(e["pubs"], e["threshold"]):
            errs.append("UNTRUSTED_GLOBAL_KEYS")
        need = global_threshold if top else e["threshold"]
        if sig_count(global_pubs if top else e["pubs"], e["sigs"], root, e) < need:
            errs.append(f"SIGS_{e['level']}")
        if e["status"] != "ACTIVE":
            errs.append(f"STATUS_{e['level']}")
        if i > 0 and not le(lv[i - 1]["envelope"], e["envelope"]):
            errs.append(f"AMPLIFIED_{e['level']}")
        h = bytes.fromhex(root)
    if lv and int(lv[-1]["version"]) < min_epoch:
        errs.append("STALE")
    envs = [p["agent_envelope"]] + [e["envelope"] for e in lv]
    caps = set(envs[0]["caps"])
    for e in envs[1:]:
        caps &= set(e["caps"])
    if capability not in caps:
        errs.append("CAPABILITY")
    if RISK.index(risk) > min(RISK.index(e["risk"]) for e in envs):
        errs.append("RISK")
    return {"valid": not errs, "errors": errs}


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(json.dumps({"usage": "verify_e40.py <vectors.json>"})); return 2
    v = json.loads(open(argv[0]).read())
    out = []
    for case in v["cases"]:
        r = verify(case["proof"], global_pubs=v["global_pubs"], global_threshold=v["global_threshold"],
                   capability=case["capability"], risk=case["risk"], min_epoch=case["min_epoch"])
        out.append({"name": case["name"], "cleanroom_valid": r["valid"], "cain_valid": case["cain_valid"],
                    "agree": r["valid"] == case["cain_valid"], "errors": r["errors"]})
    agree = all(o["agree"] for o in out)
    print(json.dumps({"agree": agree, "cases": out}, indent=2))
    return 0 if agree else 1


if __name__ == "__main__":
    sys.exit(main())
