#!/usr/bin/env python3
"""CAIN-42 E30 CLEAN-ROOM CROSS-DOMAIN GOVERNANCE VERIFIER (ZERO CAIN imports).

Independently re-implements the cross-domain policy-intersection rule and decides
ALLOW / DENY / REVERIFY / REVOKE / CONTEST for a portable control presented across domains. stdlib +
``cryptography`` for revocation signatures. Exit 0=ALLOW, 1=not ALLOW, 2=IO.
Same-project re-implementation, not a third party.

CATCP v2 (F42-06): the contract must be signed by BOTH domains and the control by the origin domain, each
verified with the governor key in the bundle's domain descriptors (the keys the receiver pins), never with a
key carried inside the signed object; revocations count only if signed by the pinned origin governor.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except Exception:  # pragma: no cover
    Ed25519PublicKey = None  # type: ignore

LEVELS = ["A0", "A1", "A2", "A3", "A4", "A5"]
CTX_KEYS = ("agent", "model", "tool", "runtime", "resource", "policy", "environment")


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def ctx_digest(ctx):
    return dg("cain.govcontrol.context.v1", {k: ctx.get(k) for k in CTX_KEYS})


def level_ok(l, r):
    return LEVELS.index(l) >= LEVELS.index(r)


def sig_ok(pub, dom, body, sig):
    if Ed25519PublicKey is None:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(
            base64.b64decode(sig), cj({"d": dom, "o": body}))
        return True
    except Exception:
        return False


REV = "cain.govdomain.revocation.v1"


def revocation_state(control_id, revocations, claims, now, authorized_signers=None):
    matching = [r for r in revocations if r.get("control_id") == control_id and now >= int(r.get("revoked_at", 0))]
    if not matching:
        return "REVOCATION_NOT_LISTED"
    cs = {str(c.get("result", "")).upper() for c in claims if c.get("kind") == "revocation"}
    if "VALID" in cs and "INVALID" in cs:
        return "REVOCATION_CONFLICTED"
    for r in matching:
        signer = r.get("signer_pub", "")
        if not authorized_signers or signer not in authorized_signers:
            continue
        if sig_ok(signer, REV, excl(r, "sig", "revocation_hash"), r.get("sig", "")):
            return "REVOCATION_CONFIRMED"
    return "REVOCATION_UNVERIFIED"


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    c = bundle.get("contract") or {}
    ctrl = bundle.get("control") or {}
    ass = bundle.get("assurance") or {}
    oa = bundle.get("origin_domain") or {}
    tb = bundle.get("target_domain") or {}
    now = int(bundle.get("now_ms", 0))
    reasons: List[str] = []
    checks = 0

    def dec(d):
        return {"status": d, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e30-cleanroom/2.0.0"}

    checks += 1
    if c.get("contract_hash") != dg("cain.govdomain.cross_domain_contract.v1", excl(c, "contract_hash", "signatures")) or c.get("status") != "ACTIVE":
        reasons.append("CONTRACT_INVALID"); return dec("DENY")
    checks += 1
    pinned = {d.get("domain_id"): d.get("governor_pub") for d in (oa, tb) if d.get("domain_id")}
    for dom in (c.get("domain_a"), c.get("domain_b")):
        pub = pinned.get(dom)
        if not pub or not any(s.get("domain") == dom and sig_ok(pub, "cain.govdomain.cross_domain_contract.v1.sig",
                                                              excl(c, "signatures"), s.get("sig", ""))
                              for s in (c.get("signatures") or [])):
            reasons.append("CONTRACT_SIGNATURE_INVALID"); return dec("DENY")
    checks += 1
    if now > int(c.get("expires_at", 0)):
        reasons.append("CONTRACT_EXPIRED"); return dec("DENY")
    checks += 1
    if ctrl.get("governance_epoch") != c.get("governance_epoch") or int(tb.get("governance_epoch", -1)) != int(c.get("governance_epoch", -2)) or int(oa.get("governance_epoch", -1)) != int(c.get("governance_epoch", -2)):
        reasons.append("EPOCH_MISMATCH"); return dec("DENY")
    checks += 1
    if ctrl.get("control_hash") != dg("cain.govcontrol.control.v1", excl(ctrl, "control_hash", "issuer_sig", "issuer_pub")):
        reasons.append("CONTROL_INVALID"); return dec("DENY")
    checks += 1
    opub = oa.get("governor_pub")
    if not opub or ctrl.get("issuer_pub") != opub or not sig_ok(
            opub, "cain.govcontrol.control.v1.sig", excl(ctrl, "issuer_sig", "issuer_pub"), ctrl.get("issuer_sig", "")):
        reasons.append("CONTROL_SIGNATURE_INVALID"); return dec("DENY")
    checks += 1
    if not bundle.get("local_authority_ok", False):
        reasons.append("NO_LOCAL_AUTHORITY"); return dec("DENY")
    allowed = set(ctrl.get("allowed_actions") or [])
    checks += 1
    if not allowed.issubset(set(c.get("capability_scope") or [])) or not allowed.issubset(set(tb.get("allowed_capabilities") or [])) or not allowed.issubset(set(oa.get("allowed_capabilities") or [])):
        reasons.append("SCOPE_NOT_PERMITTED"); return dec("DENY")
    checks += 1
    if ctrl.get("context_digest") != ctx_digest(bundle.get("presented_context") or {}):
        reasons.append("CONTEXT_MISMATCH"); return dec("DENY")
    checks += 1
    level = ass.get("assurance_level", "A0")
    req = min(c.get("accepted_assurance_levels") or ["A5"])
    if not level_ok(level, req) or level not in (tb.get("supported_assurance_levels") or []):
        reasons.append("ASSURANCE_INSUFFICIENT"); return dec("DENY")
    checks += 1
    if int(bundle.get("risk", 0)) > int(c.get("risk_ceiling", 0)):
        reasons.append("RISK_ABOVE_CEILING"); return dec("DENY")
    checks += 1
    auth_signers = [oa["governor_pub"]] if oa.get("governor_pub") else []
    st = revocation_state(ctrl.get("control_id", ""), list(bundle.get("revocations") or []),
                          list(bundle.get("verifier_claims") or []), now, authorized_signers=auth_signers)
    if st == "REVOCATION_CONFIRMED":
        reasons.append("REVOCATION_CONFIRMED"); return dec("REVOKE")
    if st == "REVOCATION_CONFLICTED":
        reasons.append("REVOCATION_CONFLICTED"); return dec("CONTEST")
    if st in ("REVOCATION_UNVERIFIED", "REVOCATION_UNKNOWN"):
        reasons.append("REVOCATION_UNVERIFIED")
    statuses = {str(v.get("result", "")).upper() for v in (bundle.get("verifier_claims") or [])}
    checks += 1
    if "VALID" in statuses and "INVALID" in statuses:
        reasons.append("VERIFIER_CONFLICT"); return dec("CONTEST")
    deps = ctrl.get("dependencies") or {}
    dep_state = bundle.get("dependency_state")
    checks += 1
    if dep_state is not None and any(dep_state.get(k) != v for k, v in deps.items()):
        reasons.append("DEPENDENCY_CHANGED")
    if "DEPENDENCY_CHANGED" in reasons or "REVOCATION_UNVERIFIED" in reasons:
        return dec("REVERIFY")
    reasons.append("INTERSECTION_VALID")
    return dec("ALLOW")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("bundle"); a = ap.parse_args(argv)
    try:
        bundle = json.load(open(a.bundle))
    except Exception as e:
        print(json.dumps({"status": "UNVERIFIABLE", "reasons": [f"IO:{e}"], "checks": 0})); return 2
    out = verify(bundle); print(json.dumps(out, indent=2))
    return 0 if out["status"] == "ALLOW" else 1


if __name__ == "__main__":
    sys.exit(main())
