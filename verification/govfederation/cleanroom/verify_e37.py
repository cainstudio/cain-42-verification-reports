#!/usr/bin/env python3
"""CAIN-42 E37 CLEAN-ROOM FEDERATION VERIFIER (ZERO CAIN imports; stdlib + `cryptography` only).

Re-implements from the E37 protocol spec (E37_PROTOCOL_SPEC.md):
  * domain-separated canonical digests and Ed25519 verification,
  * AFO verification (both parties' signatures against verifier-pinned keys, state root, no authority grant),
  * the receiving domain's gate: ordered checks -> (decision, reason), and on ALLOW the local
    authorization's state_root and auth_id,
  * N-way federation fork detection.

Same-project re-implementation by the same author as the primary code: it catches drift between code and
spec and wrong-but-self-consistent outputs; it is NOT third-party verification.

Usage: verify_e37.py <E37_TEST_VECTORS.json>   -> prints a JSON report, exit 0 iff every vector conforms.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping, Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

RISK = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
LEVELS = ["A0", "A1", "A2", "A3", "A4", "A5"]
BOUNDARY_DIMS = ["authority", "policy", "data", "execution", "identity", "trust", "assurance", "resource",
                 "jurisdiction"]


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def H(domain: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": domain, "o": obj})).hexdigest()


def ed_ok(pub_b64: Optional[str], domain: str, obj: Any, sig_b64: str) -> bool:
    if not pub_b64:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(base64.b64decode(sig_b64),
                                                                             cj({"d": domain, "o": obj}))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def drop(d: Mapping[str, Any], *keys: str) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if k not in keys}


# ---------------------------------------------------------------- AFO
def afo_hash(afo):
    return H("cain.govfederation.afo.v1", drop(afo, "signatures"))


def check_afo(afo, pins) -> Optional[str]:
    if afo.get("schema") != "cain.govfederation.afo.v1":
        return "NOT_AN_AFO"
    if afo.get("grants_authority") is not False:
        return "AFO_GRANTS_AUTHORITY"
    body = drop(afo, "signatures")
    if afo.get("federation_state_root") != H("cain.govfederation.state.v1", drop(body, "federation_state_root")):
        return "AFO_STATE_ROOT_MISMATCH"
    for party in (afo.get("domain_a"), afo.get("domain_b")):
        if party not in pins:
            return f"UNKNOWN_DOMAIN:{party}"
        sig = (afo.get("signatures") or {}).get(party)
        if sig is None:
            return f"MISSING_SIGNATURE:{party}"
        if not ed_ok(pins[party], "cain.govfederation.afo.v1", body, sig):
            return f"BAD_AFO_SIGNATURE:{party}"
    return None


# ---------------------------------------------------------------- gate
class Block(Exception):
    pass


def state_root(snap, fid) -> str:
    f = snap["federation"]
    return H("cain.govfederation.local_state.v1", {
        "federation_id": fid, "afo": afo_hash(f["afo"]), "contract": f["contract"]["contract_hash"],
        "assurance": f["assurance"]["assurance_id"], "status": f["status"], "version": f["version"],
        "disputes": sorted([d["dispute_id"], d["state"]] for d in f["disputes"].values()),
        "authority": H("a", snap["authority"]), "policy": H("p", snap["policy"]), "boundary": H("b", snap["boundary"]),
        "revoked": sorted(snap["revoked_ids"])})


def _assurance(a, snap, f, now):
    pub = snap["assurance_issuers"].get(a.get("issuer"))
    if a.get("schema") != "cain.govfederation.assurance.v1":
        raise Block("NOT_AN_ASSURANCE")
    if pub is None:
        raise Block("ASSURANCE_ISSUER_NOT_ACCEPTED")
    if a.get("grants_authority") is not False:
        raise Block("ASSURANCE_GRANTS_AUTHORITY")
    if not ed_ok(pub, "cain.govfederation.assurance.v1", drop(a, "sig"), a.get("sig", "")):
        raise Block("BAD_ASSURANCE_SIGNATURE")
    if a["subject"] != f["remote"]:
        raise Block("ASSURANCE_SUBJECT_MISMATCH")
    if a["assurance_id"] in snap["revoked_ids"]:
        raise Block("ASSURANCE_REVOKED")
    if not a["validity"]["from_ms"] <= now <= a["validity"]["until_ms"]:
        raise Block("ASSURANCE_EXPIRED")
    if now > a["fresh_until"]:
        raise Block("ASSURANCE_STALE")
    req = f["contract"]["assurance_requirement"]
    lvl = a["assurance_level"]
    if lvl not in f["afo"]["accepted_assurance_levels"] or lvl not in LEVELS or req not in LEVELS or \
            LEVELS.index(lvl) < LEVELS.index(req):
        raise Block("ASSURANCE_INSUFFICIENT")


def gate(snap, req, now) -> Dict[str, Any]:
    try:
        if req.get("schema") != "cain.govfederation.request.v1":
            raise Block("NOT_A_REQUEST")
        f = snap["federation"]
        if f is None:
            raise Block("UNKNOWN_FEDERATION")
        if req["target_domain"] != snap["domain_id"]:
            raise Block("WRONG_TARGET_DOMAIN")
        if req["requester_domain"] != f["remote"]:
            raise Block("REQUESTER_NOT_PARTY")
        if not ed_ok(snap["peers"].get(f["remote"]), "cain.govfederation.request.v1", drop(req, "sig"), req.get("sig", "")):
            raise Block("BAD_REQUEST_SIGNATURE")
        if f["status"] != "ACTIVE":
            raise Block("FEDERATION_" + f["status"])
        afo, c, a = f["afo"], f["contract"], f["assurance"]
        if req["requester_identity"] != afo["domain_identities"].get(f["remote"]):
            raise Block("IDENTITY_MISMATCH")
        if req["epoch"] != afo["governance_epoch"]:
            raise Block("EPOCH_MISMATCH")
        if not (c["validity"]["from_ms"] <= now <= c["validity"]["until_ms"] and
                afo["validity_window"]["from_ms"] <= now <= afo["validity_window"]["until_ms"]):
            raise Block("FEDERATION_EXPIRED")
        if req["issued_ms"] > now or now - req["issued_ms"] > afo["freshness_requirement"]:
            raise Block("STALE_REQUEST")
        if req["nonce"] in snap["seen_nonces"]:
            raise Block("NONCE_REPLAY")
        _assurance(a, snap, f, now)
        for key in sorted(a["scope"].get("attested", {})):
            if req["attestation"].get(key) != a["scope"]["attested"][key]:
                raise Block("INTEGRITY_DRIFT:" + key)
        if any(d["state"] not in ("RESOLVED", "CLOSED") for d in f["disputes"].values()):
            raise Block("DISPUTE_IS_NOT_APPROVAL")
        if req["delegation"]:
            raise Block("DELEGATION_NOT_IN_CONTRACT")
        cap = req["capability"]
        if req["collective"]:
            inter = None
            for m in req["collective"].values():
                s = set(m.get("capabilities", []))
                inter = s if inter is None else inter & s
            if cap not in (inter or set()) or cap not in c["capabilities"]:
                raise Block("COLLECTIVE_AUTHORITY_AMPLIFICATION")
        if cap not in c["capabilities"] or cap not in afo["accepted_capabilities"]:
            raise Block("CAPABILITY_NOT_IN_CONTRACT")
        local = snap["authority"]
        if cap not in local.get("capabilities", []):
            raise Block("CAPABILITY_NOT_IN_LOCAL_AUTHORITY")
        lc = set(local.get("capabilities", []))
        if (set(c["capabilities"]) | set(c["authority_scope"])) - lc or c["risk_ceiling"] not in RISK or \
                RISK.index(c["risk_ceiling"]) > RISK.index(local.get("risk_ceiling", "LOW")) or \
                c["resource_scope"] > local.get("resource_budget", 0):
            raise Block("CONTRACT_EXCEEDS_LOCAL_AUTHORITY")
        want = {"authority": cap, "data": req["data"], "execution": req["execution"]}
        crossing = any(want.get(dim) is not None and want[dim] not in snap["boundary"].get(dim + "_boundary", [])
                       for dim in BOUNDARY_DIMS)
        if crossing or req["data"] not in c["data_scope"] or req["execution"] not in c["execution_scope"]:
            raise Block("SOVEREIGNTY_BOUNDARY")
        pol = snap["policy"].get(cap, "UNKNOWN")
        if pol != "ALLOW":
            raise Block("LOCAL_POLICY_" + pol)
        limit = min(c["resource_scope"], afo["resource_limits"].get("resource", 0))
        if req["amount"] <= 0 or f["usage"] + req["amount"] > limit:
            raise Block("FEDERATION_BUDGET_EXCEEDED")
    except Block as e:
        return {"decision": "BLOCK", "reason": str(e), "state_root": None, "auth_id": None}
    sr = state_root(snap, req["federation_id"])
    auth = {"schema": "cain.govfederation.local_authorization.v1", "issuer": snap["domain_id"],
            "federation_id": req["federation_id"], "request_hash": H("cain.govfederation.request.v1", req),
            "capability": cap, "state_root": sr, "epoch": afo["governance_epoch"], "issued_ms": now,
            "expires_ms": now + 50, "grants_authority_beyond_request": False}
    return {"decision": "ALLOW", "reason": "LOCAL_DOMAIN_AUTHORIZED", "state_root": sr,
            "auth_id": H("cain.govfederation.local_authorization.v1", auth)}


# ---------------------------------------------------------------- fork
def forks(histories) -> List[int]:
    seen: Dict[int, set] = {}
    for hist in histories.values():
        for e in hist:
            seen.setdefault(e["seq"], set()).add((e["contract_hash"], e["afo_hash"]))
    return sorted(s for s, v in seen.items() if len(v) > 1)


def verify(vectors: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for v in vectors:
        if v["kind"] == "gate":
            got = gate(v["snapshot"], v["request"], v["now_ms"])
        elif v["kind"] == "afo":
            got = {"error": check_afo(v["afo"], v["pins"]), "afo_hash": afo_hash(v["afo"])}
        elif v["kind"] == "fork":
            got = {"fork_seqs": forks(v["histories"])}
        else:
            got = {"error": "UNKNOWN_VECTOR_KIND"}
        exp = v["expected"]
        diff = sorted(k for k in set(exp) | set(got) if exp.get(k) != got.get(k))
        rows.append({"vector_id": v["vector_id"], "conforms": not diff, "diverging_fields": diff,
                     **({"expected": exp, "cleanroom": got} if diff else {})})
    return {"verifier": "verify_e37 clean-room (zero CAIN imports)", "vectors": len(rows),
            "conforming": sum(r["conforms"] for r in rows), "all_conform": all(r["conforms"] for r in rows),
            "rows": rows}


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    rep = verify(data["vectors"] if isinstance(data, dict) else data)
    print(json.dumps(rep, indent=2, sort_keys=True))
    sys.exit(0 if rep["all_conform"] else 1)
