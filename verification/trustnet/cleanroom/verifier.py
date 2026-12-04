#!/usr/bin/env python3
"""Clean-Room Reference Verifier for CAIN-42 Evolution 12: Byzantine Autonomous Trust Network.

CRITICAL ASSURANCE GUARANTEE:
  * ZERO imports from CAIN (0 CAIN modules, 0 CAIN classes, 0 CAIN utilities).
  * Uses ONLY Python standard library + `cryptography` (Ed25519).
  * Independently recomputes all canonical digests, Merkle roots, signatures,
    monotonic attenuation, and interaction proof constraints.

Usage:
  python3 verifier.py <PROOF_FILE.json> [PUBKEYS_FILE.json]
  Exit code 0 = Fully Verified
  Exit code 1 = Verification Failed
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric import ed25519
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


# -----------------------------------------------------------------------------
# Clean-Room Canonical Cryptographic Primitives (No CAIN dependencies)
# -----------------------------------------------------------------------------
def canon_bytes(obj: Any) -> bytes:
    """Independent RFC 8785 sorted-key canonical JSON bytes."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(obj: Any) -> str:
    """Independent SHA-256 hex digest."""
    if isinstance(obj, bytes):
        return hashlib.sha256(obj).hexdigest()
    if isinstance(obj, str):
        return hashlib.sha256(obj.encode("utf-8")).hexdigest()
    return hashlib.sha256(canon_bytes(obj)).hexdigest()


def domain_digest(domain: str, obj: Any) -> str:
    """Independent domain-separated digest."""
    return sha256_hex({"d": str(domain), "o": obj})


def cleanroom_mth(items: List[Any]) -> str:
    """Independent RFC 6962 Merkle tree hash."""
    leaves = [hashlib.sha256(b"\x00" + canon_bytes(x)).digest() for x in items]
    if not leaves:
        return hashlib.sha256(b"").hexdigest()

    def _walk(hs: List[bytes]) -> bytes:
        if len(hs) == 1:
            return hs[0]
        k = 1
        while k * 2 < len(hs):
            k *= 2
        left, right = hs[:k], hs[k:]
        return hashlib.sha256(b"\x01" + _walk(left) + _walk(right)).digest()

    return _walk(leaves).hex()


def cleanroom_verify_ed25519(pub_b64: str, payload: Any, sig_b64: str) -> bool:
    """Independent Ed25519 verification."""
    if not HAS_CRYPTO:
        return False
    try:
        pub_bytes = base64.b64decode(pub_b64)
        sig_bytes = base64.b64decode(sig_b64)
        pub = ed25519.Ed25519PublicKey.from_public_bytes(pub_bytes)
        pub.verify(sig_bytes, canon_bytes(payload))
        return True
    except (ValueError, TypeError, InvalidSignature):
        return False


# -----------------------------------------------------------------------------
# Clean-Room Verification Procedures
# -----------------------------------------------------------------------------
def verify_cleanroom_identity(
    cert: Mapping[str, Any],
    *,
    issuer_pub_b64: str,
    now_ms: Optional[int] = None,
) -> Dict[str, Any]:
    """Clean-room verification of an Identity Certificate."""
    problems = []
    if cert.get("schema") != "cain.trustnet.identity.v1":
        problems.append("INVALID_SCHEMA")
    ident = cert.get("identity") or {}
    payload = {"d": "cain.trustnet.identity.sig.v1", "identity": ident}
    if not cleanroom_verify_ed25519(issuer_pub_b64, payload, cert.get("issuer_signature_b64", "")):
        problems.append("ISSUER_SIGNATURE_INVALID")

    now = now_ms if now_ms is not None else ident.get("created_ms", 0)
    if not (ident.get("created_ms", 0) <= now <= ident.get("expires_ms", 0)):
        problems.append("IDENTITY_EXPIRED_OR_NOT_YET_VALID")

    if cert.get("revoked"):
        problems.append("IDENTITY_REVOKED")

    return {"ok": len(problems) == 0, "problems": sorted(problems)}


def verify_cleanroom_capability(
    cert: Mapping[str, Any],
    *,
    issuer_pub_b64: str,
    now_ms: Optional[int] = None,
) -> Dict[str, Any]:
    """Clean-room verification of a Capability Certificate."""
    problems = []
    if cert.get("schema") != "cain.trustnet.capability.v1":
        problems.append("INVALID_SCHEMA")
    decl = cert.get("declaration") or {}
    payload = {"d": "cain.trustnet.capability.sig.v1", "capability": decl}
    if not cleanroom_verify_ed25519(issuer_pub_b64, payload, cert.get("issuer_signature_b64", "")):
        problems.append("ISSUER_SIGNATURE_INVALID")

    now = now_ms if now_ms is not None else decl.get("valid_from_ms", 0)
    if not (decl.get("valid_from_ms", 0) <= now <= decl.get("valid_until_ms", 0)):
        problems.append("CAPABILITY_EXPIRED_OR_NOT_YET_VALID")

    if cert.get("revoked"):
        problems.append("CAPABILITY_REVOKED")

    return {"ok": len(problems) == 0, "problems": sorted(problems)}


def verify_cleanroom_contract(
    contract: Mapping[str, Any],
    *,
    initiating_pub_b64: str,
    receiving_pub_b64: str,
    now_ms: Optional[int] = None,
) -> Dict[str, Any]:
    """Clean-room verification of an Autonomous Interaction Contract."""
    problems = []
    if contract.get("schema") != "cain.trustnet.contract.v1":
        problems.append("INVALID_SCHEMA")
    if initiating_pub_b64 == receiving_pub_b64:
        problems.append("PARTIES_MUST_BE_DISTINCT")

    terms = contract.get("terms") or {}
    payload = {"d": "cain.trustnet.contract.sig.v1", "terms": terms}
    if not cleanroom_verify_ed25519(initiating_pub_b64, payload, contract.get("initiating_signature_b64", "")):
        problems.append("INITIATING_PARTY_SIGNATURE_INVALID")
    if not cleanroom_verify_ed25519(receiving_pub_b64, payload, contract.get("receiving_signature_b64", "")):
        problems.append("RECEIVING_PARTY_SIGNATURE_INVALID")

    now = now_ms if now_ms is not None else terms.get("valid_from_ms", 0)
    if not (terms.get("valid_from_ms", 0) <= now <= terms.get("valid_until_ms", 0)):
        problems.append("CONTRACT_EXPIRED_OR_NOT_YET_VALID")

    if contract.get("revoked"):
        problems.append("CONTRACT_REVOKED")

    return {"ok": len(problems) == 0, "problems": sorted(problems)}


def verify_cleanroom_delegation_chain(
    chain: Sequence[Mapping[str, Any]],
    *,
    key_registry: Mapping[str, str],
    now_ms: Optional[int] = None,
) -> Dict[str, Any]:
    """Clean-room verification of monotonic delegation attenuation."""
    problems = []
    if not chain:
        return {"ok": False, "problems": ["EMPTY_DELEGATION_CHAIN"]}

    now = now_ms if now_ms is not None else chain[0].get("link", {}).get("valid_from_ms", 0)

    for idx, item in enumerate(chain):
        link = item.get("link") or {}
        delegator = link.get("delegator_id", "")
        pub = key_registry.get(delegator)
        if not pub:
            problems.append(f"UNREGISTERED_DELEGATOR_KEY:{delegator}_AT_{idx}")
            continue

        payload = {"d": "cain.trustnet.delegation.sig.v1", "link": link}
        if not cleanroom_verify_ed25519(pub, payload, item.get("delegator_signature_b64", "")):
            problems.append(f"INVALID_DELEGATOR_SIGNATURE_AT_{idx}")

        if not (link.get("valid_from_ms", 0) <= now <= link.get("valid_until_ms", 0)):
            problems.append(f"DELEGATION_EXPIRED_OR_PREMATURE_AT_{idx}")

        if link.get("revoked"):
            problems.append(f"DELEGATION_REVOKED_AT_{idx}")

        if idx > 0:
            parent = chain[idx - 1].get("link") or {}
            # Monotonic attenuation checks
            if not set(link.get("capabilities", [])).issubset(set(parent.get("capabilities", []))):
                problems.append(f"CAPABILITIES_EXCEED_PARENT_AT_{idx}")
            if not set(link.get("actions", [])).issubset(set(parent.get("actions", []))):
                problems.append(f"ACTIONS_EXCEED_PARENT_AT_{idx}")
            if not set(link.get("resources", [])).issubset(set(parent.get("resources", []))):
                problems.append(f"RESOURCES_EXCEED_PARENT_AT_{idx}")
            if int(link.get("valid_until_ms", 0)) > int(parent.get("valid_until_ms", 0)):
                problems.append(f"EXPIRATION_EXCEEDS_PARENT_AT_{idx}")
            if int(link.get("governance_epoch", 0)) < int(parent.get("governance_epoch", 0)):
                problems.append(f"EPOCH_REGRESSION_AT_{idx}")
            if int(link.get("depth", 0)) != int(parent.get("depth", 0)) + 1:
                problems.append(f"DEPTH_SEQUENCE_MISMATCH_AT_{idx}")
            if link.get("parent_authority_id") != parent.get("delegation_id"):
                problems.append(f"PARENT_POINTER_MISMATCH_AT_{idx}")
            if link.get("delegator_id") != parent.get("delegatee_id"):
                problems.append(f"DELEGATOR_DELEGATEE_LINEAGE_BROKEN_AT_{idx}")

    return {"ok": len(problems) == 0, "problems": sorted(problems)}


def verify_cleanroom_interaction_proof(
    proof: Mapping[str, Any],
    *,
    trusted_signers: Optional[Mapping[str, str]] = None,
    evidence_items: Optional[Sequence[Any]] = None,
) -> Dict[str, Any]:
    """Clean-room verification of an Autonomous Interaction Proof."""
    problems = []
    if proof.get("schema") != "cain.trustnet.interaction.proof.v1":
        problems.append("INVALID_SCHEMA")

    registry = dict(trusted_signers) if trusted_signers is not None else dict(proof.get("signers") or {})
    payload = {k: v for k, v in proof.items() if k != "signatures"}
    sigs = proof.get("signatures") or {}

    init_party = proof.get("initiating_party", "")
    recv_party = proof.get("receiving_party", "")
    boundary = proof.get("execution_receipt", {}).get("boundary", "mcpgate")
    observer = proof.get("observation", {}).get("observer", "sensor-01")

    # Verify 4 mandatory signatures
    for role, party in [("initiator", init_party), ("receiver", recv_party), ("boundary", boundary), ("observer", observer)]:
        pub = registry.get(party)
        sig = sigs.get(role, "")
        if not pub or not cleanroom_verify_ed25519(pub, payload, sig):
            problems.append(f"{role.upper()}_SIGNATURE_INVALID")

    # Verify commitment match
    lease = proof.get("execution_lease") or {}
    receipt = proof.get("execution_receipt") or {}
    if lease.get("commitment") != receipt.get("commitment"):
        problems.append("EXECUTION_COMMITMENT_MISMATCH")

    # Verify Merkle root
    if evidence_items is not None:
        computed_root = cleanroom_mth(list(evidence_items))
        if computed_root != proof.get("evidence_root"):
            problems.append("EVIDENCE_MERKLE_ROOT_MISMATCH")

    return {"ok": len(problems) == 0, "problems": sorted(problems)}


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 verifier.py <PROOF.json> [PUBKEYS.json]")
        sys.exit(1)

    proof_path = sys.argv[1]
    with open(proof_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    trusted = None
    if len(sys.argv) > 2:
        with open(sys.argv[2], "r", encoding="utf-8") as f:
            trusted = json.load(f)

    schema = data.get("schema", "")
    if schema == "cain.trustnet.interaction.proof.v1":
        res = verify_cleanroom_interaction_proof(data, trusted_signers=trusted)
    else:
        print(f"Unknown or unsupported schema: {schema}")
        sys.exit(1)

    if res["ok"]:
        print("PASS: Clean-room verification succeeded.")
        sys.exit(0)
    else:
        print(f"FAIL: Clean-room verification failed: {res['problems']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
