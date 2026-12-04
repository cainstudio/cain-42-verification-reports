#!/usr/bin/env python3
"""CAIN-42 E26 MVP CLEAN-ROOM TRUST VERIFIER (ZERO CAIN imports).

Given only a public trust bundle (contract, assurance, revocation state, verifier claims, time, required
scope), independently determines VALID / INVALID / EXPIRED / REVOKED / CONTESTED. stdlib only.
Exit 0=VALID, 1=not VALID, 2=IO error. Same-project re-implementation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

LEVELS = ["A0", "A1", "A2", "A3", "A4", "A5"]
S_CONTRACT = "cain.govtrust.contract.v1"


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def level_meets(l, r):
    return LEVELS.index(l) >= LEVELS.index(r)


def scope_covers(a, req):
    for k, v in req.items():
        if k not in a:
            return False
        av = a[k]
        if isinstance(v, list):
            if not set(v).issubset(set(av if isinstance(av, list) else [av])):
                return False
        elif isinstance(v, dict):
            if not scope_covers(av if isinstance(av, dict) else {}, v):
                return False
        elif av != v:
            return False
    return True


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    checks = 0
    c = bundle.get("contract") or {}
    a = bundle.get("assurance") or {}
    now = int(bundle.get("now_ms", 0))
    revs = list(bundle.get("revocations") or [])
    req_scope = bundle.get("required_scope") or {}
    if not c:
        return {"status": "UNVERIFIABLE", "reasons": ["MISSING_CONTRACT"], "checks": 0, "verifier": "e26-cleanroom/1.0.0"}
    checks += 1
    if c.get("contract_hash") != dg(S_CONTRACT, excl(c, "contract_hash")):
        reasons.append("CONTRACT_HASH_MISMATCH")
    checks += 1
    if revs and any(r.get("target_id") == c.get("assurance_id") and now >= int(r.get("revoked_at", 0)) for r in revs):
        reasons.append("ASSURANCE_REVOKED")
    checks += 1
    if now > int(c.get("valid_until", 0)) or now < int(c.get("valid_from", 0)):
        reasons.append("CONTRACT_EXPIRED")
    checks += 1
    if int(c.get("freshness_limit", 0)) and now - int(c.get("valid_from", 0)) > int(c["freshness_limit"]):
        reasons.append("EVIDENCE_STALE")
    if a:
        checks += 1
        if not level_meets(a.get("assurance_level", "A0"), c.get("required_assurance_level", "A5")):
            reasons.append("LEVEL_INSUFFICIENT")
        checks += 1
        if req_scope and not scope_covers(a.get("assurance_scope") or {}, req_scope):
            reasons.append("SCOPE_MISMATCH")
    # verifier disagreement
    claims = {str(x.get("assurance_status", "")).upper() for x in (bundle.get("verifier_claims") or [])}
    if "VALID" in claims and "REVOKED" in claims:
        reasons.append("TRUST_CONTESTED")
    if "ASSURANCE_REVOKED" in reasons:
        status = "REVOKED"
    elif "TRUST_CONTESTED" in reasons:
        status = "CONTESTED"
    elif any(r in reasons for r in ("CONTRACT_EXPIRED", "EVIDENCE_STALE")):
        status = "EXPIRED"
    elif reasons:
        status = "INVALID"
    else:
        status = "VALID"
    return {"status": status, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e26-cleanroom/1.0.0"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("bundle"); a = ap.parse_args(argv)
    try:
        bundle = json.load(open(a.bundle))
    except Exception as e:
        print(json.dumps({"status": "UNVERIFIABLE", "reasons": [f"IO:{e}"], "checks": 0})); return 2
    out = verify(bundle); print(json.dumps(out, indent=2))
    return 0 if out["status"] == "VALID" else 1


if __name__ == "__main__":
    sys.exit(main())
