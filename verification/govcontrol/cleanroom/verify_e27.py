#!/usr/bin/env python3
"""CAIN-42 E27 MVP CLEAN-ROOM CATCP VERIFIER (ZERO CAIN imports).

Verifies a portable control bundle: control hash, context binding, delegation attenuation, validity,
freshness, revocation, dependency state, verifier agreement. stdlib only.
Exit 0=VALID, 1=not VALID, 2=IO error. Same-project re-implementation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

S_CONTROL = "cain.govcontrol.control.v1"


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def context_digest(ctx):
    keys = ("agent", "model", "tool", "runtime", "resource", "policy", "environment")
    return dg("cain.govcontrol.context.v1", {k: ctx.get(k) for k in keys})


RISK_LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def _rank(v):
    if isinstance(v, str) and v.upper() in RISK_LEVELS:
        return ("level", RISK_LEVELS.index(v.upper()))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return ("number", v)
    return None


def risk_loosened(child, parent):
    """Every parent risk constraint survives, no looser: `min*` keys may only rise, others only fall."""
    for k, pv in (parent or {}).items():
        if k not in (child or {}):
            return True
        cv = child[k]
        if cv == pv:
            continue
        pr, cr = _rank(pv), _rank(cv)
        if pr is None or cr is None or pr[0] != cr[0]:
            return True
        if (cr[1] < pr[1]) if str(k).lower().startswith("min") else (cr[1] > pr[1]):
            return True
    return False


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    checks = 0
    c = bundle.get("control") or {}
    parent = bundle.get("parent")
    now = int(bundle.get("now_ms", 0))
    if not c:
        return {"status": "UNVERIFIABLE", "reasons": ["MISSING_CONTROL"], "checks": 0, "verifier": "e27-cleanroom/1.2.0"}
    checks += 1
    # CATCP v2 issuer signature fields are outside the control hash (F42-06)
    if c.get("control_hash") != dg(S_CONTROL, excl(c, "control_hash", "issuer_sig", "issuer_pub")):
        reasons.append("CONTROL_HASH_MISMATCH")
    checks += 1
    if c.get("grants_authority") is not False:
        reasons.append("CONTROL_GRANTS_AUTHORITY")
    checks += 1
    if c.get("context_digest") != context_digest(c.get("execution_context") or {}):
        reasons.append("CONTEXT_DIGEST_MISMATCH")
    checks += 1
    if "presented_context" in bundle and context_digest(bundle["presented_context"]) != c.get("context_digest"):
        reasons.append("CONTEXT_MISMATCH")
    checks += 1
    tool = (c.get("execution_context") or {}).get("tool")
    if tool in set(c.get("denied_actions") or []) or tool not in set(c.get("allowed_actions") or []):
        reasons.append("ACTION_DENIED")             # the control's own tool must be allowed and not denied
    # delegation attenuation
    if parent:
        checks += 1
        if set(c.get("execution_scope", {}).get("capabilities", [])) - set(parent.get("execution_scope", {}).get("capabilities", [])):
            reasons.append("DELEGATION_CAPABILITY_ESCALATION")
        checks += 1
        if set(c.get("allowed_actions", [])) - set(parent.get("allowed_actions", [])):
            reasons.append("DELEGATION_ACTION_ESCALATION")
        checks += 1
        if int(c.get("valid_until", 0)) > int(parent.get("valid_until", 0)):
            reasons.append("DELEGATION_EXPIRY_ESCALATION")
        checks += 1
        if c.get("parent_control_id") != parent.get("control_id"):
            reasons.append("LINEAGE_PARENT_MISMATCH")
        # 2026-10-07: the remaining attenuation rules of the reference evaluator (before, a delegated control
        # that widened resources, dropped a denial, started earlier, changed epoch or loosened risk was VALID here)
        checks += 1
        if set(c.get("execution_scope", {}).get("resources", [])) - set(parent.get("execution_scope", {}).get("resources", [])):
            reasons.append("DELEGATION_RESOURCE_ESCALATION")
        checks += 1
        if set(parent.get("denied_actions", [])) - set(c.get("denied_actions", [])):
            reasons.append("DELEGATION_DENIAL_DROPPED")
        checks += 1
        if int(c.get("valid_from", 0)) < int(parent.get("valid_from", 0)):
            reasons.append("DELEGATION_EARLY_START")
        checks += 1
        if c.get("governance_epoch") != parent.get("governance_epoch"):
            reasons.append("DELEGATION_EPOCH_MISMATCH")
        checks += 1
        if risk_loosened(c.get("risk_constraints"), parent.get("risk_constraints")):
            reasons.append("DELEGATION_RISK_ESCALATION")
    # time / freshness
    checks += 1
    if now > int(c.get("valid_until", 0)):
        reasons.append("CONTROL_EXPIRED")
    checks += 1
    if now < int(c.get("valid_from", 0)):
        reasons.append("CONTROL_NOT_YET_VALID")      # F42-07 residual: was VALID before its window opened
    checks += 1
    if int(c.get("freshness_limit", 0)) and now - int(c.get("valid_from", 0)) > int(c["freshness_limit"]):
        reasons.append("CONTROL_STALE")
    # revocation
    revs = list(bundle.get("revocations") or [])
    checks += 1
    if any(r.get("target_id") == c.get("control_id") and now >= int(r.get("revoked_at", 0)) for r in revs):
        reasons.append("CONTROL_REVOKED")
    # parent invalidation
    checks += 1
    if parent and any(r.get("target_id") == parent.get("control_id") and now >= int(r.get("revoked_at", 0)) for r in revs):
        reasons.append("LINEAGE_INVALID")
    # dependency state
    deps = c.get("dependencies") or {}
    cur = bundle.get("dependency_state")
    checks += 1
    if deps and cur is None:
        reasons.append("DEPENDENCY_UNKNOWN")         # F42-07 residual: unknown dependency state is not "unchanged"
    elif cur is not None and any(cur.get(k) != v for k, v in deps.items()):
        reasons.append("DEPENDENCY_CHANGED")
    # verifier conflict
    claims = {str(x.get("result", "")).upper() for x in (bundle.get("verifier_claims") or [])}
    if "VALID" in claims and "INVALID" in claims:
        reasons.append("VERIFIER_CONFLICT")

    if "CONTROL_REVOKED" in reasons or "LINEAGE_INVALID" in reasons:
        status = "REVOKED"
    elif "VERIFIER_CONFLICT" in reasons:
        status = "CONTESTED"
    elif "CONTROL_EXPIRED" in reasons:
        status = "EXPIRED"
    elif "CONTROL_STALE" in reasons or "DEPENDENCY_CHANGED" in reasons or "DEPENDENCY_UNKNOWN" in reasons:
        status = "REVERIFY"
    elif reasons:
        status = "INVALID"
    else:
        status = "VALID"
    return {"status": status, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e27-cleanroom/1.2.0"}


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
