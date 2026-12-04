#!/usr/bin/env python3
"""CAIN-42 E35 CLEAN-ROOM CONTINUOUS INTEGRITY VERIFIER (ZERO CAIN imports).

Independently re-implements the CAIO signature/hash checks, the integrity root, drift classification,
the temporal validity decision, the state machine, and fork detection from the standard library plus
``cryptography`` alone. Same-project re-implementation, NOT a third party. Unexplained divergence from
the CAIN implementation is a FAIL (asserted in tests).
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except Exception:  # pragma: no cover
    Ed25519PublicKey = None  # type: ignore

CAIO = "cain.govintegrity.caio.v1"
PROOF = "cain.govintegrity.proof.v1"
STATES = ("VERIFIED", "DEGRADED", "REVALIDATION_REQUIRED", "CONTESTED", "QUARANTINED", "REVOKED", "UNKNOWN")
TRANSITIONS = {
    "VERIFIED": ("DEGRADED", "REVALIDATION_REQUIRED", "CONTESTED", "QUARANTINED", "REVOKED", "UNKNOWN"),
    "DEGRADED": ("REVALIDATION_REQUIRED", "VERIFIED", "CONTESTED", "QUARANTINED", "REVOKED", "UNKNOWN"),
    "REVALIDATION_REQUIRED": ("VERIFIED", "DEGRADED", "CONTESTED", "QUARANTINED", "REVOKED", "UNKNOWN"),
    "CONTESTED": ("REVALIDATION_REQUIRED", "QUARANTINED", "REVOKED", "UNKNOWN"),
    "QUARANTINED": ("REVALIDATION_REQUIRED", "REVOKED", "UNKNOWN"),
    "REVOKED": ("REVALIDATION_REQUIRED",),
    "UNKNOWN": ("REVALIDATION_REQUIRED", "CONTESTED", "QUARANTINED", "REVOKED"),
}
MATERIAL = ("model_root", "tool_root", "runtime_root", "dependency_root", "policy_root", "authority_root",
            "trust_root", "assurance_root", "capability_root")
COSMETIC = ("environment_root",)


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d: Mapping[str, Any], *keys: str) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if k not in keys}


def integrity_root(roots: Mapping[str, str]) -> str:
    return dg(CAIO, {k: str(roots[k]) for k in sorted(roots)})


def verify_caio(caio: Any, issuer_pub: str) -> Optional[str]:
    if not isinstance(caio, Mapping) or caio.get("schema") != CAIO:
        return "NOT_A_CAIO"
    if caio.get("grants_authority") is not False:
        return "CAIO_GRANTS_AUTHORITY"
    body = excl(caio, "sig", "state_hash")
    if Ed25519PublicKey is not None:
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(issuer_pub)).verify(
                base64.b64decode(caio.get("sig", "")), cj({"d": CAIO, "o": body}))
        except Exception:
            return "BAD_CAIO_SIGNATURE"
    if caio.get("state_hash") != dg(CAIO, excl(caio, "state_hash")):
        return "STATE_HASH_MISMATCH"
    if caio.get("integrity_root") != integrity_root(caio.get("roots") or {}):
        return "INTEGRITY_ROOT_MISMATCH"
    return None


def classify_drift(prev: Mapping[str, str], cur: Mapping[str, str]) -> str:
    changed = [k for k in sorted(set(prev) | set(cur)) if str(prev.get(k)) != str(cur.get(k))]
    material = [k for k in changed if k in MATERIAL]
    if material:
        return "CRITICAL_DRIFT" if any(k in ("authority_root", "policy_root", "assurance_root")
                                        for k in material) else "MATERIAL_DRIFT"
    if [k for k in changed if k in COSMETIC]:
        return "COSMETIC_DRIFT"
    return "MINOR_DRIFT" if changed else "NO_DRIFT"


def authorization_allowed(caio: Mapping[str, Any], now_ms: int, epoch: int) -> Dict[str, Any]:
    state = caio.get("integrity_state")
    if state != "VERIFIED":
        return {"allowed": False, "reason": "INTEGRITY_" + str(state)}
    if now_ms > int(caio.get("valid_until", 0)):
        return {"allowed": False, "reason": "INTEGRITY_STALE"}
    if caio.get("freshness") and now_ms - int(caio.get("valid_from", 0)) > int(caio["freshness"]):
        return {"allowed": False, "reason": "INTEGRITY_STALE_FRESHNESS"}
    if int(caio.get("governance_epoch", -1)) != int(epoch):
        return {"allowed": False, "reason": "INTEGRITY_EPOCH_MISMATCH"}
    if caio.get("required_revalidation"):
        return {"allowed": False, "reason": "REVALIDATION_REQUIRED"}
    if caio.get("revocation_state") not in (None, "ACTIVE"):
        return {"allowed": False, "reason": "INTEGRITY_REVOKED"}
    return {"allowed": True, "reason": "INTEGRITY_VERIFIED"}


def transition_ok(frm: str, to: str, evidence_root: str) -> bool:
    if to not in STATES or to not in TRANSITIONS.get(frm, ()):
        return False
    if to == "VERIFIED" and not evidence_root:
        return False
    return True


def detect_fork(histories: Sequence[Sequence[Mapping[str, Any]]]) -> List[Dict[str, Any]]:
    forks: List[Dict[str, Any]] = []
    if len(histories) < 2:
        return forks
    a, b = histories[0], histories[1]
    for i in range(min(len(a), len(b))):
        if a[i].get("state_hash") != b[i].get("state_hash"):
            forks.append({"sequence": i, "a": a[i].get("state_hash"), "b": b[i].get("state_hash")})
            break
    return forks


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(json.dumps({"usage": "verify_e35.py <caio.json> <issuer_pub_b64> [now_ms] [epoch]"}))
        return 2
    caio = json.loads(open(argv[0]).read())
    pub = argv[1]
    now = int(argv[2]) if len(argv) > 2 else int(caio.get("valid_from", 0))
    epoch = int(argv[3]) if len(argv) > 3 else int(caio.get("governance_epoch", 0))
    err = verify_caio(caio, pub)
    decision = "INVALID" if err else ("VALID" if authorization_allowed(caio, now, epoch)["allowed"]
                                      else "NOT_AUTHORIZING")
    print(json.dumps({"verify": err or "OK", "authorization": authorization_allowed(caio, now, epoch),
                      "decision": decision}, indent=2))
    return 0 if err is None else 1


if __name__ == "__main__":
    sys.exit(main())
