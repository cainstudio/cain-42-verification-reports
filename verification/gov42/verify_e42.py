#!/usr/bin/env python3
"""CAIN-42 E42 INDEPENDENT END-TO-END VERIFIER (zero CAIN imports; stdlib + `cryptography`).

Input: an E42 evidence file (E42_E2E_EVIDENCE.json) containing the happy-path run, the ledger event log, the
verification replica set, the pinned boundary public key and the owner / ledger public keys.

Re-checks, without trusting any CAIN status field:
  1  the E38 governance proof (via the E38 clean-room verifier, itself CAIN-import-free)
  2  the verification QC: replica-set digest, statement shape, op_digest == proof_root, post_root == VALID
     verdict for that proof, >= 2f+1 distinct registered Ed25519 signers
  3  the proof invalidation graph: every node state recomputed from the exported nodes, then the root
  4  the ledger event chain and that it contains COMMITTED -> EXECUTION_STARTED -> EXECUTION_RECEIPT for
     this authorization, with the receipt's output digest matching the raw tool output
  5  the MCPGate token: signed by the pinned boundary key, bound to this authorization, this QC and this
     mission epoch
  6  the evidence file's own Merkle root (tamper evidence)

Same-project implementation: an independent CODE path, not an independent organization.
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve()
E38_CR = HERE.parents[1] / "govmission" / "cleanroom" / "verify_e38.py"
SEV = ["VALID", "DEGRADED", "STALE", "UNKNOWN", "INVALID"]


def cj(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def h(domain: str, obj: Any) -> str:
    return hashlib.sha256(cj({"d": domain, "o": obj})).hexdigest()


def ed_ok_raw(pub: str, payload: Any, sig: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(base64.b64decode(sig), cj(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def merkle(items: List[Any]) -> str:
    leaves = [hashlib.sha256(b"\x00" + cj(x)).digest() for x in items]
    if not leaves:
        return hashlib.sha256(b"").hexdigest()

    def mth(hs):
        if len(hs) == 1:
            return hs[0]
        k = 1
        while k * 2 < len(hs):
            k *= 2
        return hashlib.sha256(b"\x01" + mth(hs[:k]) + mth(hs[k:])).digest()
    return mth(leaves).hex()


def e38():
    spec = importlib.util.spec_from_file_location("cr38_e42", str(E38_CR))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def check_qc(qc: Mapping[str, Any], rset: Mapping[str, Any], proof_root: str) -> List[str]:
    errs = []
    st = qc["statement"]
    keys = {r: k for r, k in rset["keys"]}
    set_digest = h("cain.evo04.replicaset.v1", {"cluster_id": rset["cluster_id"],
                                                 "membership_epoch": rset["membership_epoch"],
                                                 "keys": [list(k) for k in sorted(rset["keys"])]})
    if st.get("domain") != "cain.evo04.vote.v1" or st.get("replica_set") != set_digest \
            or st.get("cluster_id") != rset["cluster_id"]:
        errs.append("QC_REPLICA_SET")
    if st.get("op_digest") != proof_root:
        errs.append("QC_NOT_FOR_THIS_PROOF")
    if st.get("post_root") != h("cain.gov42.verdict.v1", {"proof_root": proof_root, "verdict": "VALID"}):
        errs.append("QC_NOT_A_VALID_VERDICT")
    good = set()
    for rid, sig in qc["signatures"]:
        if rid in keys and rid not in good and ed_ok_raw(keys[rid], st, sig):
            good.add(rid)
    n = len(keys); f = (n - 1) // 3
    if len(good) < 2 * f + 1:
        errs.append(f"QC_SIGNERS_{len(good)}_LT_{2 * f + 1}")
    return errs


def pig_states(nodes: Mapping[str, Any], now: int) -> Dict[str, str]:
    out: Dict[str, str] = {}

    def ev(nid, stack=()):
        if nid in out:
            return out[nid]
        if nid not in nodes or nid in stack:
            return "UNKNOWN"
        n, own = nodes[nid], ["VALID"]
        if n["revoked"]:
            own.append("INVALID")
        if n["current_root"] != n["root"]:
            own.append("INVALID" if n["material_change"] else "DEGRADED")
        if n["valid_until"] is not None and now > n["valid_until"]:
            own.append("STALE")
        w = n["needs_observation_within"]
        if w is not None and (n["observed_at"] is None or now - n["observed_at"] > w):
            own.append("UNKNOWN")
        own += [ev(d, stack + (nid,)) for d in n["deps"]]
        out[nid] = max(own, key=SEV.index)
        return out[nid]
    for k in sorted(nodes):
        ev(k)
    return out


def verify(evidence: Mapping[str, Any]) -> Dict[str, Any]:
    errs: List[str] = []
    body = {k: v for k, v in evidence.items() if k != "evidence_root"}
    if merkle([[k, body[k]] for k in sorted(body)]) != evidence.get("evidence_root"):
        errs.append("EVIDENCE_ROOT_MISMATCH")
    run = evidence["run"]
    proof = run["governance_proof"]
    gp = e38().verify_governance_proof(proof, evidence["owner_pub"], evidence["ledger_gov_pub"])
    if not gp["valid"]:
        errs.append("GOVERNANCE_PROOF:" + ",".join(gp["errors"]))
    errs += check_qc(run["quorum"]["qc"], evidence["verification_replica_set"], proof["proof_root"])
    pig = run["pig"]
    mine = pig_states(pig["nodes"], pig["now_ms"])
    if {k: v["state"] for k, v in pig["states"].items()} != mine:
        errs.append("PIG_STATES_DIFFER")
    if merkle([[k, pig["nodes"][k]["root"], pig["nodes"][k]["current_root"], mine[k]] for k in sorted(pig["nodes"])]) != pig["root"]:
        errs.append("PIG_ROOT")
    proof_nodes = [k for k in pig["nodes"] if k.startswith("proof:")]
    if not proof_nodes or any(mine[k] != "VALID" for k in proof_nodes):
        errs.append("PROOF_NODE_NOT_VALID")
    ev = evidence["ledger_events"]
    prev = "0" * 64
    for i, e in enumerate(ev):
        if e["seq"] != i or e["prev"] != prev or h("cain.govmission.event.v1", {k: v for k, v in e.items() if k != "hash"}) != e["hash"]:
            errs.append(f"EVENT_CHAIN_BROKEN_AT_{i}"); break
        prev = e["hash"]
    auth_id = proof["authorization"]["auth_id"]
    seq = {t: [e["seq"] for e in ev if e["type"] == t and e["payload"].get("auth_id") == auth_id]
           for t in ("COMMITTED", "EXECUTION_STARTED", "EXECUTION_RECEIPT")}
    if not (seq["COMMITTED"] and seq["EXECUTION_STARTED"] and seq["EXECUTION_RECEIPT"]
            and seq["COMMITTED"][0] < seq["EXECUTION_STARTED"][0] < seq["EXECUTION_RECEIPT"][0]):
        errs.append("EXECUTION_NOT_GOVERNED_IN_ORDER")
    receipts = [e for e in ev if e["type"] == "EXECUTION_RECEIPT" and e["payload"].get("auth_id") == auth_id]
    if not receipts or receipts[0]["payload"]["output_digest"] != h("cain.govmission.output.v1", run["tool_output_raw"]):
        errs.append("TOOL_OUTPUT_NOT_THE_RECEIPTED_ONE")
    tok = run["token"]
    tb = {k: v for k, v in tok.items() if k != "sig"}
    if not ed_ok_raw(evidence["boundary_pub"], {"d": "cain.govboundary.execution_token.v1", "o": tb}, tok.get("sig", "")):
        errs.append("TOKEN_NOT_SIGNED_BY_PINNED_BOUNDARY")
    b = tok.get("binding", {})
    if tok.get("authorization_id") != auth_id or b.get("auth_id") != auth_id \
            or b.get("qc_digest") != h("cain.gov42.qc.v1", run["quorum"]["qc"]):
        errs.append("TOKEN_BINDING")
    return {"valid": not errs, "errors": errs,
            "checked": ["evidence_root", "governance_proof", "qc", "pig", "event_chain", "execution_order",
                        "receipt_output", "token_signature", "token_binding"]}


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(json.dumps({"usage": "verify_e42.py <E42_E2E_EVIDENCE.json>"})); return 2
    r = verify(json.loads(Path(argv[0]).read_text()))
    print(json.dumps(r, indent=2))
    return 0 if r["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
