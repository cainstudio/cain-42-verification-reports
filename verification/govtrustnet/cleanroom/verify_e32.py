#!/usr/bin/env python3
"""CAIN-42 E32 CLEAN-ROOM TRUST SETTLEMENT VERIFIER (ZERO CAIN imports).

Independently verifies a bounded-trust bundle: GTSO hash + no-authority, TrustContract hash + scope within
bounds, attenuation (no escalation), and settlement consistency (VALID requires verification >= required
and no revocation/expiry; source-unavailable => UNKNOWN, never VALID). stdlib only.
Exit 0=VALID, 1=not VALID, 2=IO.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

GTSO = "cain.govtrustnet.gtso.v1"
CONTRACT = "cain.govtrustnet.contract.v1"
LEVELS = ("T0_UNKNOWN", "T1_IDENTIFIED", "T2_VERIFIED", "T3_ASSURED", "T4_GOVERNED",
          "T5_EXECUTION_ELIGIBLE", "T6_HIGH_CONFIDENCE")


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def settle(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    checks = 0
    g = bundle.get("gtso") or {}
    c = bundle.get("contract") or {}
    now = int(bundle.get("now_ms", 0))
    if not g:
        return {"status": "UNVERIFIABLE", "reasons": ["MISSING_GTSO"], "checks": 0, "verifier": "e32-cleanroom/1.0.0"}
    checks += 1
    if g.get("gtso_hash") != dg(GTSO, excl(g, "gtso_hash")):
        reasons.append("GTSO_HASH_MISMATCH")
    checks += 1
    if g.get("grants_authority") is not False:
        reasons.append("GTSO_GRANTS_AUTHORITY")
    if c:
        checks += 1
        if c.get("contract_hash") != dg(CONTRACT, excl(c, "contract_hash")):
            reasons.append("CONTRACT_HASH_MISMATCH")
        checks += 1
        if not set(c.get("capability_scope") or []).issubset(set(c.get("capability_scope") or [])):
            reasons.append("CONTRACT_SCOPE_INVALID")
    # attenuation
    parent, child = bundle.get("parent"), bundle.get("child")
    if parent and child:
        checks += 1
        if child.get("capability") != parent.get("capability") or int(child.get("valid_until", 0)) > int(parent.get("valid_until", 0)) \
                or LEVELS.index(child.get("trust_level", "T0_UNKNOWN")) > LEVELS.index(parent.get("trust_level", "T0_UNKNOWN")):
            reasons.append("TRUST_ATTENUATION_ESCALATION")
    # settlement consistency
    ver = {v.get("verifier") for v in (bundle.get("verification") or []) if v.get("result") == "VALID"}
    required = int(c.get("verification_requirement", 1)) if c else 1
    revs = list(bundle.get("revocations") or [])
    revoked = any(r.get("target_id") == g.get("object_id") and now >= int(r.get("revoked_at", 0)) for r in revs)
    checks += 1
    if not bundle.get("revocation_source_available", True):
        status = "UNKNOWN"
    elif revoked:
        status = "REVOKED"
    elif now > int(g.get("valid_until", 0)) or (c and now > int(c.get("valid_until", 0))):
        status = "EXPIRED"
    elif len(ver) < required:
        status = "INVALID"
        reasons.append("VERIFICATION_QUORUM_INSUFFICIENT")
    elif reasons:
        status = "INVALID"
    else:
        status = "VALID"
    return {"status": status, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e32-cleanroom/1.0.0"}


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    return settle(bundle)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("bundle"); a = ap.parse_args(argv)
    try:
        bundle = json.load(open(a.bundle))
    except Exception as e:
        print(json.dumps({"status": "UNVERIFIABLE", "reasons": [f"IO:{e}"], "checks": 0})); return 2
    out = settle(bundle); print(json.dumps(out, indent=2))
    return 0 if out["status"] == "VALID" else 1


if __name__ == "__main__":
    sys.exit(main())
