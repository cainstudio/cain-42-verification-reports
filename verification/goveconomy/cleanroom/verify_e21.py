#!/usr/bin/env python3
"""CAIN-42 E21 CLEAN-ROOM ECONOMIC VERIFIER (ZERO CAIN imports).

Independently verifies a portable economic-governance package: offer/contract/observation signatures and
digests, performance quorum (with independence grouping), settlement consistency, and non-amplification.
Only standard library + ``cryptography``.

Exit 0 = VALID, 1 = invalid/refused, 2 = IO error.
Same-project re-implementation, not a third party.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except Exception:  # pragma: no cover
    Ed25519PublicKey = None  # type: ignore

S = {"offer": "cain.goveconomy.economic_offer.v1", "contract": "cain.goveconomy.economic_contract.v1",
     "observation": "cain.goveconomy.performance_observation.v1",
     "performance_proof": "cain.goveconomy.performance_proof.v1",
     "settlement_decision": "cain.goveconomy.settlement_decision.v1",
     "economic_proof": "cain.goveconomy.economic_governance_proof.v1"}
DIMS = ("implementation", "runtime", "operator", "infrastructure", "model_dependency", "data_dependency",
        "identity_root", "input")
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: a == b,
       ">": lambda a, b: a > b, "<": lambda a, b: a < b}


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


def _groups(obs):
    ids = [o["observation_id"] for o in obs]
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    owner = {}
    for o in obs:
        for d in DIMS:
            m = f"{d}={o['independence'][d]}"
            if m in owner:
                parent[find(o["observation_id"])] = find(owner[m])
            else:
                owner[m] = o["observation_id"]
    g = {}
    for i in ids:
        g.setdefault(find(i), []).append(i)
    return sorted(sorted(v) for v in g.values())


def verify(bundle: Mapping[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    checks = 0
    pub = bundle.get("public") or {}
    offers = list(bundle.get("offers") or [])
    contract = bundle.get("contract") or {}
    observations = list(bundle.get("observations") or [])
    performance = bundle.get("performance") or {}
    settlement = bundle.get("settlement") or {}
    proof = bundle.get("proof") or {}

    for o in offers:
        checks += 1
        if o.get("offer_digest") != dg(S["offer"], excl(o, "offer_digest")):
            reasons.append("OFFER_DIGEST:" + str(o.get("offer_id")))
        checks += 1
        if not sig_ok(o.get("provider_pub", ""), S["offer"], excl(o, "sig", "offer_digest"), o.get("sig", "")):
            reasons.append("OFFER_SIGNATURE:" + str(o.get("offer_id")))
    if contract:
        checks += 1
        if contract.get("contract_digest") != dg(S["contract"], excl(contract, "contract_digest")):
            reasons.append("CONTRACT_DIGEST")
        checks += 1
        if not sig_ok(contract.get("buyer_pub", ""), S["contract"], excl(contract, "sig", "contract_digest"),
                      contract.get("sig", "")):
            reasons.append("CONTRACT_SIGNATURE")
        checks += 1
        if not all(any(o.get("offer_digest") == contract.get("offer_digest") for o in offers) for _ in [0]):
            reasons.append("CONTRACT_OFFER_NOT_PRESENT")
    sp = pub.get("source_pubs") or {}
    for o in observations:
        checks += 1
        if o.get("observation_digest") != dg(S["observation"], excl(o, "observation_digest")):
            reasons.append("OBS_DIGEST:" + str(o.get("observation_id")))
        checks += 1
        if not sig_ok(o.get("source_pub", ""), S["observation"], excl(o, "sig", "observation_digest"), o.get("sig", "")):
            reasons.append("OBS_SIGNATURE:" + str(o.get("observation_id")))
        checks += 1
        if o.get("contract_digest") != contract.get("contract_digest"):
            reasons.append("OBS_CONTRACT_MISMATCH:" + str(o.get("observation_id")))
    # independent performance recomputation
    if performance and contract:
        obligations = contract.get("obligations") or []
        recomputed = {}
        ok_all = bool(obligations)
        for ob in obligations:
            ms = [o for o in observations if o.get("metric") == ob["metric"]]
            if not ms:
                ok_all = False
                recomputed[ob["metric"]] = "NO_OBSERVATION"
                continue
            g = _groups(ms)
            votes = []
            for grp in g:
                votes.append(all(bool(OPS[ob.get("op", ">=")](int(o["value"]), int(ob["threshold"])))
                                 for o in ms if o["observation_id"] in grp))
            if len(g) < 2:
                recomputed[ob["metric"]] = "UNRESOLVED"
                ok_all = False
            elif not all(votes):
                recomputed[ob["metric"]] = "FAILED"
                ok_all = False
            else:
                recomputed[ob["metric"]] = "SATISFIED"
        checks += 1
        if performance.get("status") == "APPROVED" and not ok_all:
            reasons.append("PERFORMANCE_QUORUM_NOT_INDEPENDENTLY_SUPPORTED")
        checks += 1
        if performance.get("grants_authority") is not False:
            reasons.append("PERFORMANCE_GRANTS_AUTHORITY")
    # settlement consistency
    if settlement:
        checks += 1
        if settlement.get("decision") == "SETTLED":
            if performance.get("status") != "APPROVED":
                reasons.append("SETTLED_WITHOUT_PERFORMANCE")
            if not bundle.get("public", {}).get("authority_valid", False):
                reasons.append("SETTLED_WITHOUT_AUTHORITY")
        checks += 1
        if settlement.get("grants_authority") is not False:
            reasons.append("SETTLEMENT_GRANTS_AUTHORITY")
    # proof binds components
    if proof:
        checks += 1
        if proof.get("contract_digest") != contract.get("contract_digest") \
                or proof.get("settlement_digest") != settlement.get("settlement_digest") \
                or proof.get("performance_proof_digest") != performance.get("performance_proof_digest"):
            reasons.append("PROOF_BINDING_MISMATCH")
        checks += 1
        if proof.get("grants_authority") is not False:
            reasons.append("PROOF_GRANTS_AUTHORITY")
        checks += 1
        if proof.get("economic_proof_digest") != dg(S["economic_proof"], excl(proof, "economic_proof_digest")):
            reasons.append("ECONOMIC_PROOF_DIGEST")

    status = "VALID" if not reasons else "INVALID"
    return {"status": status, "reasons": sorted(set(reasons)), "checks": checks, "verifier": "e21-cleanroom/1.0.0"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle")
    a = ap.parse_args(argv)
    try:
        bundle = json.load(open(a.bundle))
    except Exception as e:
        print(json.dumps({"status": "UNVERIFIABLE", "reasons": [f"IO:{e}"], "checks": 0}))
        return 2
    out = verify(bundle)
    print(json.dumps(out, indent=2))
    return 0 if out["status"] == "VALID" else 1


if __name__ == "__main__":
    sys.exit(main())
