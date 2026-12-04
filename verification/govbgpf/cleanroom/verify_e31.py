#!/usr/bin/env python3
"""CAIN-42 E31 CLEAN-ROOM GOVERNANCE PROOF VERIFIER (ZERO CAIN imports).

Independently verifies a BGPF proof bundle: proof signature/hash, temporal+epoch validity, proof-chain
integrity and fork detection, authority-non-amplifying composition, and a BFT quorum proof whose quorum is
RECOMPUTED from member signatures (a `quorum=true` field is never trusted). stdlib + cryptography.
Exit 0=VALID, 1=not VALID, 2=IO.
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

PROOF = "cain.govbgpf.proof.v1"
QUORUM = "cain.govbgpf.quorum.v1"
CHAIN = "cain.govbgpf.chain.v1"


def cj(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def dg(dom, obj):
    return hashlib.sha256(cj({"d": dom, "o": obj})).hexdigest()


def excl(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def sig_ok(pub, dom, body, sig):
    if Ed25519PublicKey is None:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(base64.b64decode(sig), cj({"d": dom, "o": body}))
        return True
    except Exception:
        return False


def derive_fault_bound(n):
    f = 0
    while 3 * (f + 1) + 1 <= n:
        f += 1
    return f


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    problems: List[str] = []
    checks = 0
    pubs = bundle.get("issuer_pubs") or {}
    now = int(bundle.get("now_ms", 0))
    epoch = bundle.get("governance_epoch")

    proof = bundle.get("proof")
    if proof:
        checks += 1
        if proof.get("proof_hash") != dg(PROOF, excl(proof, "proof_hash")):
            problems.append("PROOF_HASH_MISMATCH")
        checks += 1
        if not sig_ok(pubs.get(proof.get("issuer"), ""), PROOF, excl(proof, "sig", "proof_hash"), proof.get("sig", "")):
            problems.append("BAD_PROOF_SIGNATURE")
        checks += 1
        if proof.get("grants_authority") is not False:
            problems.append("PROOF_GRANTS_AUTHORITY")
        checks += 1
        if now > int(proof.get("valid_until", 0)) or now < int(proof.get("valid_from", 0)):
            problems.append("PROOF_EXPIRED_OR_NOT_YET_VALID")
        checks += 1
        if epoch is not None and int(proof.get("governance_epoch", -1)) != int(epoch):
            problems.append("PROOF_EPOCH_MISMATCH")

    # composition non-amplification
    comp = bundle.get("composite")
    members = bundle.get("member_proofs") or []
    if comp:
        checks += 1
        if not set(comp.get("authority_scope") or []).issubset(set.intersection(*[set(m.get("authority_scope") or []) for m in members]) if members else set()):
            problems.append("COMPOSITION_AMPLIFIED_AUTHORITY")
        checks += 1
        if set(comp.get("dependencies") or []) != {m.get("proof_hash") for m in members}:
            problems.append("COMPOSITION_DEPENDENCY_MISMATCH")

    # proof chain
    chain = bundle.get("chain") or []
    if chain:
        prev = dg(CHAIN, {"genesis": True})
        seen = {}
        for i, e in enumerate(chain):
            checks += 1
            if e.get("sequence") != i or e.get("prev") != prev or e.get("entry_hash") != dg(CHAIN, excl(e, "entry_hash")):
                problems.append("CHAIN_BROKEN")
                break
            key = (e.get("governance_epoch"), e.get("sequence"))
            if key in seen and seen[key] != e.get("proof_hash"):
                problems.append("CHAIN_FORK")
            seen[key] = e.get("proof_hash")
            prev = e["entry_hash"]

    # quorum proof: RECOMPUTE
    qp = bundle.get("quorum_proof")
    if qp:
        checks += 1
        membership = qp.get("membership") or {}
        n = len(membership)
        f = derive_fault_bound(n) if bundle.get("f") is None else int(bundle["f"])
        if n < 3 * f + 1:
            problems.append("MEMBERSHIP_INSUFFICIENT_FOR_F")
        stmt = qp.get("statement") or {}
        observed = 0
        for rid, sig in (qp.get("signatures") or {}).items():
            if rid not in membership:
                problems.append("SIGNATURE_FROM_NON_MEMBER")
                continue
            if sig_ok(membership[rid], QUORUM, stmt, sig):
                observed += 1
        checks += 1
        if observed < n - f:
            problems.append("QUORUM_NOT_REACHED")

    # negative authorization
    neg = bundle.get("non_authorization")
    if neg:
        checks += 1
        if neg.get("statement", {}).get("authorized") is not False:
            problems.append("NOT_A_NEGATIVE_PROOF")

    status = "VALID" if not problems else "INVALID"
    if any(p.startswith("CHAIN_FORK") for p in problems):
        status = "CONTESTED"
    return {"status": status, "reasons": sorted(set(problems)), "checks": checks, "verifier": "e31-cleanroom/1.0.0"}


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
