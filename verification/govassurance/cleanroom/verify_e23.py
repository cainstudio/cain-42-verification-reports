#!/usr/bin/env python3
"""CAIN-42 E23 CLEAN-ROOM ASSURANCE VERIFIER (ZERO CAIN imports).

Independently verifies a portable assurance bundle: assurance digest + bounds, level ordering, scope
containment, freshness/expiry, revocation, independence requirement, negotiation consistency, passport
binding. stdlib only. Exit 0=VALID, 1=not VALID, 2=IO error. Same-project re-implementation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

LEVEL_ORDER = ["A0", "A1", "A2", "A3", "A4", "A5"]
REQ_INDEPENDENT = {"A0": 0, "A1": 0, "A2": 0, "A3": 2, "A4": 2, "A5": 2}
S_ASSURANCE = "cain.govassurance.object.v1"
S_CONTRACT = "cain.govassurance.contract.v1"
S_PASSPORT = "cain.govassurance.passport.v1"


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def level_meets(level, required):
    return LEVEL_ORDER.index(level) >= LEVEL_ORDER.index(required)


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
    a = bundle.get("assurance") or {}
    contract = bundle.get("contract") or {}
    passport = bundle.get("passport") or {}
    now = int(bundle.get("now_ms", 0))
    revs = list(bundle.get("revocations") or [])

    if not a:
        return {"status": "UNVERIFIABLE", "reasons": ["MISSING_ASSURANCE"], "checks": 0,
                "verifier": "e23-cleanroom/1.0.0"}
    level = a.get("assurance_level")
    checks += 1; reasons += [] if level in LEVEL_ORDER else ["UNKNOWN_LEVEL"]
    checks += 1
    if a.get("grants_authority") is not False:
        reasons.append("ASSURANCE_GRANTS_AUTHORITY")
    checks += 1
    if a.get("assurance_digest") != dg(S_ASSURANCE, excl(a, "assurance_digest")):
        reasons.append("ASSURANCE_DIGEST_MISMATCH")
    checks += 1
    if int(a.get("independent_groups", 0)) < REQ_INDEPENDENT.get(level, 99) and level != "A0":
        reasons.append("INSUFFICIENT_INDEPENDENCE")
    checks += 1
    if now > int(a.get("valid_until", 0)):
        reasons.append("ASSURANCE_EXPIRED")
    checks += 1
    if int(a.get("freshness_requirement", 0)) and now - int(a.get("valid_from", 0)) > int(a["freshness_requirement"]):
        reasons.append("ASSURANCE_STALE")
    checks += 1
    if any(r.get("target_id") == a.get("assurance_id") and now >= int(r.get("revoked_at", 0)) for r in revs):
        reasons.append("ASSURANCE_REVOKED")
    # scope vs required
    req_scope = bundle.get("required_scope") or {}
    req_level = bundle.get("required_level") or "A0"
    checks += 1
    if req_scope and not scope_covers(a.get("assurance_scope") or {}, req_scope):
        reasons.append("ASSURANCE_SCOPE_MISMATCH")
    checks += 1
    if not level_meets(level, req_level):
        reasons.append("ASSURANCE_LEVEL_INSUFFICIENT")
    # contract consistency
    if contract:
        checks += 1
        if contract.get("contract_digest") != dg(S_CONTRACT, excl(contract, "contract_digest")):
            reasons.append("CONTRACT_DIGEST_MISMATCH")
        checks += 1
        if contract.get("grants_authority") is not False:
            reasons.append("CONTRACT_GRANTS_AUTHORITY")
    # passport binding
    if passport:
        checks += 1
        if passport.get("passport_digest") != dg(S_PASSPORT, excl(passport, "passport_digest")):
            reasons.append("PASSPORT_DIGEST_MISMATCH")
        checks += 1
        if passport.get("assurance_id") != a.get("assurance_id") or passport.get("grants_authority") is not False \
                or passport.get("transferable") is not False:
            reasons.append("PASSPORT_BINDING_INVALID")
    # negotiation consistency
    neg = bundle.get("negotiation")
    if neg is not None:
        checks += 1
        if neg.get("decision") == "ACCEPT" and not level_meets(neg.get("accepted_level", "A0"), contract.get("required_level", "A5")):
            reasons.append("NEGOTIATION_ACCEPTED_BELOW_REQUIRED")
    # classification
    if "ASSURANCE_REVOKED" in reasons:
        status = "REVOKED"
    elif "ASSURANCE_EXPIRED" in reasons:
        status = "EXPIRED"
    elif "ASSURANCE_STALE" in reasons:
        status = "STALE"
    elif reasons:
        status = "INVALID"
    else:
        status = "VALID"
    return {"status": status, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e23-cleanroom/1.0.0"}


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
