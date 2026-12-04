#!/usr/bin/env python3
"""CAIN-E16-WORLD-STATE-VERIFIER (clean room).

ZERO CAIN imports: standard library + `cryptography` only. It checks an E16 bundle
(cain.govworld.bundle.v1) without running or trusting CAIN code:

  1. genesis root recomputes from (epoch, sources); every state version recomputes from its recorded
     body and links to its parent (rollback / fork / edited state is detected);
  2. every observation: Ed25519 signature of a registered source, key inside that source's scope,
     layer OBSERVED, and its digest is the one recorded for exactly one state version whose new
     value equals the observation's value;
  3. every model: model_hash recomputes; every prediction: layer PREDICTED, signed by the key of the
     model it names;
  4. every decision (ledger kind DECISION): decision_digest recomputes; state_root is a recorded
     version; every admitted prediction exists, is bound to that state root, that action digest and
     that epoch; ALLOW or LIMIT only with authorized = true; the worst-case hull recomputes from the
     admitted predictions and lies inside the envelope's permitted range for ALLOW/LIMIT;
  5. every reconciliation (kind RECONCILIATION): record_digest recomputes; it names a decision and
     an admitted prediction of that decision; observed_root is a later recorded version; every
     observed value equals the value in that version's state; status INSIDE/OUTSIDE recomputes;
  6. the ledger hash chain recomputes to ledger_head;
  7. with --anchors: every source key and every model hash in the bundle equals the one YOU pinned.

Without anchors this proves internal consistency only: someone who re-signs every record with keys of
their own produces a consistent bundle. Pin the source keys and model hashes you trust.

Usage: python3 verify_e16.py BUNDLE.json [--anchors ANCHORS.json]
       ANCHORS.json = {"sources": {"<source_id>": "<ed25519 pub b64>",
                                   "<e13 source_id>": {"pub_b64": ..., "replicas": {...}, "threshold": n}},
                       "models": ["<model_hash>", ...]}
Observations derived from E13 receipts are re-derived here from the executor-signed receipt (signature,
digest, kernel-observation Merkle root, value). Whether the whole E13 artifact set was INTACT is taken
from the record; re-check that with verify_e13.py on the E13 artifact set itself.
       exit 0 = INTACT, 1 = PROBLEMS, 2 = usage
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from typing import Any, Dict, List, Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def cjson(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def dg(domain: str, obj: Any) -> str:
    return hashlib.sha256(cjson({"d": domain, "o": obj})).hexdigest()


def sig_ok(pub_b64: str, domain: str, body: Any, sig_b64: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(
            base64.b64decode(sig_b64), cjson({"d": domain, "o": body}))
        return True
    except Exception:
        return False


def without(d: Dict[str, Any], k: str) -> Dict[str, Any]:
    return {x: v for x, v in d.items() if x != k}


def mroot(items: List[Any]) -> str:
    """RFC 6962 Merkle tree hash over canonical items (empty tree = SHA-256 of b"")."""
    leaves = [hashlib.sha256(b"\x00" + cjson(i)).digest() for i in items]
    if not leaves:
        return hashlib.sha256(b"").hexdigest()

    def mth(xs):
        if len(xs) == 1:
            return xs[0]
        k = 1
        while k * 2 < len(xs):
            k *= 2
        return hashlib.sha256(b"\x01" + mth(xs[:k]) + mth(xs[k:])).digest()
    return mth(leaves).hex()


E13_RCPT, E13_OBS = "cain.govbpf.receipt.v2", "cain.govbpf.observation.v2"


def e13_facts(rb: Dict[str, Any], kobs: List[Dict[str, Any]]) -> Dict[str, int]:
    a = str(rb.get("receipt_digest", ""))
    if len(a) != 64 or any(c not in "0123456789abcdef" for c in a):
        return {}
    ex = 1 if rb.get("decision") == "EXECUTED" and rb.get("spawned") is True else 0
    f = {f"e13.{a}.executed": ex, f"e13.{a}.kernel_denials": sum(1 for o in kobs if o.get("verdict") == "DENY"),
         f"e13.{a}.enforcement_lost": 1 if rb.get("killed_enforcement_lost") else 0}
    if ex and type(rb.get("returncode")) is int:
        f[f"e13.{a}.returncode"] = rb["returncode"]
    return f


def e13_problem(body: Dict[str, Any], sig: Any, src: Dict[str, Any]) -> str:
    """'' if a receipt-derived observation is genuine (re-derived here from the E13 receipt itself)."""
    r, kobs = body.get("receipt") or {}, body.get("kernel_observations")
    rb = r.get("body") or {}
    if src.get("kind") != "E13_EXECUTOR":
        return "source is not an E13 executor"
    if (body.get("e13_verification") or {}).get("result") != "INTACT":
        return "E13 artifact set was not INTACT"
    if r.get("schema") != E13_RCPT or sig != r.get("sig") or not sig_ok(src["pub_b64"], E13_RCPT + ".sig", rb, r.get("sig", "")):
        return "E13 receipt signature invalid"
    if rb.get("receipt_digest") != dg(E13_RCPT, without(rb, "receipt_digest")):
        return "E13 receipt digest mismatch"
    if not isinstance(kobs, list) or rb.get("observations") != len(kobs) or \
            rb.get("observation_root") != mroot([dg(E13_OBS, o) for o in kobs]):
        return "E13 kernel observation root mismatch"
    if any(o.get("grants_authority") is not False for o in kobs):
        return "E13 kernel observation claims authority"
    if e13_facts(rb, kobs).get(body.get("key"), object()) != body.get("value"):
        return "value is not derived from the E13 receipt"
    if body.get("nonce") != f"{rb.get('receipt_digest')}/{body.get('key')}":
        return "E13 nonce mismatch"
    return ""


def in_scope(key: Any, scope: List[str]) -> bool:
    return isinstance(key, str) and (key in scope or any(k.endswith("*") and key.startswith(k[:-1]) for k in scope))


def verify(b: Dict[str, Any], anchors: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    problems: List[str] = []
    checks = 0

    def check(ok: bool, msg: str) -> None:
        nonlocal checks
        checks += 1
        if not ok:
            problems.append(msg)

    epoch = b.get("epoch")
    sources = {s["source_id"]: s for s in b.get("sources", [])}
    hist = b.get("state_history", [])
    # 1. state chain
    genesis = dg("cain.govworld.state.v1", {"genesis": True, "epoch": epoch,
                                            "sources": [sources[k] for k in sorted(sources)]})
    check(bool(hist) and hist[0].get("root") == genesis and hist[0].get("version") == 0, "genesis root mismatch")
    roots = {h.get("root"): i for i, h in enumerate(hist)}
    for i in range(1, len(hist)):
        h, st = hist[i], hist[i].get("state") or {}
        check(h.get("parent") == hist[i - 1].get("root") == st.get("parent"), f"state v{i}: parent link broken")
        check(st.get("version") == i and st.get("epoch") == epoch, f"state v{i}: version/epoch wrong")
        check(dg("cain.govworld.state.v1", st) == h.get("root"), f"state v{i}: root does not recompute")
    # 2. observations
    by_obs = {}
    for i in range(1, len(hist)):
        by_obs.setdefault(hist[i].get("observation"), []).append(i)
    for o in b.get("observations", []):
        body = o.get("body", {})
        src = sources.get(body.get("source_id"))
        od = dg("cain.govworld.observation.v1", {"body": body, "sig": o.get("sig")})
        if body.get("schema") == "cain.govworld.e13_observation.v1":
            why = "unregistered source" if src is None else e13_problem(body, o.get("sig"), src)
            check(not why, f"observation {od[:12]}: {why}")
        else:
            check(src is not None and src.get("kind") != "E13_EXECUTOR"
                  and sig_ok(src["pub_b64"], "cain.govworld.observation.v1", body, o.get("sig", "")),
                  f"observation {od[:12]}: bad or unregistered signature")
        check(body.get("layer") == "OBSERVED" and src is not None and in_scope(body.get("key"), src["keys"]),
              f"observation {od[:12]}: not an in-scope OBSERVED record")
        vs = by_obs.get(od, [])
        check(len(vs) == 1, f"observation {od[:12]}: recorded in {len(vs)} state versions (want 1)")
        if len(vs) == 1:
            val = ((hist[vs[0]].get("state") or {}).get("values") or {}).get(body.get("key")) or {}
            check(val.get("value") == body.get("value") and val.get("observation") == od,
                  f"observation {od[:12]}: state value differs from the observation")
    published = {dg("cain.govworld.observation.v1", {"body": o.get("body"), "sig": o.get("sig")})
                 for o in b.get("observations", [])}
    for i in range(1, len(hist)):
        check(hist[i].get("observation") in published, f"state v{i}: no published observation produced it")
    # 3. models and predictions
    models = {}
    for m in b.get("models", []):
        models[dg("cain.govworld.model.v1", m)] = m
    preds = {}
    for p in b.get("predictions", []):
        body = p.get("body", {})
        pd = dg("cain.govworld.prediction.v1", {"body": body, "sig": p.get("sig")})
        preds[pd] = body
        m = models.get(body.get("model_hash"))
        check(body.get("layer") == "PREDICTED", f"prediction {pd[:12]}: layer is not PREDICTED")
        check(m is not None and sig_ok(m["pub_b64"], "cain.govworld.prediction.v1", body, p.get("sig", "")),
              f"prediction {pd[:12]}: not signed by the model it names")
    if anchors is not None:
        pinned_src = anchors.get("sources") or {}
        for sid, s in sources.items():
            pin = pinned_src.get(sid)
            if s.get("kind") == "E13_EXECUTOR":   # pin = {"pub_b64", "replicas", "threshold"}
                ok = isinstance(pin, dict) and all(pin.get(k) == s.get(k) for k in ("pub_b64", "replicas", "threshold"))
            else:
                ok = pin == s.get("pub_b64")
            check(ok, f"source {sid}: key is not the pinned key")
        pinned_models = set(anchors.get("models") or [])
        for mh in models:
            check(mh in pinned_models, f"model {mh[:12]}: not a pinned model")
    actions = {dg("cain.govworld.action.v1", a) for a in b.get("actions", [])}
    envs = {dg("cain.govworld.envelope.v1", e): e for e in b.get("envelopes", [])}
    # 6. ledger chain (checked before reading records out of it)
    prev = dg("cain.govworld.ledger.v1", {"genesis": True})
    entries = b.get("ledger", [])
    for i, e in enumerate(entries):
        check(e.get("index") == i and e.get("prev") == prev, f"ledger {i}: chain broken")
        check(dg("cain.govworld.ledger.v1", without(e, "entry_digest")) == e.get("entry_digest"),
              f"ledger {i}: entry digest does not recompute")
        prev = e.get("entry_digest")
    check(prev == b.get("ledger_head"), "ledger head mismatch")
    # 4. decisions
    decisions = {}
    for e in entries:
        if e.get("kind") != "DECISION":
            continue
        d = e["record"]
        dd = d.get("decision_digest")
        decisions[dd] = d
        check(dg("cain.govworld.decision.v1", without(d, "decision_digest")) == dd, f"decision {dd[:12]}: digest")
        check(d.get("state_root") in roots and roots.get(d.get("state_root")) == d.get("state_version"),
              f"decision {dd[:12]}: state root/version not in the recorded history")
        check(d.get("action_digest") in actions, f"decision {dd[:12]}: unknown action")
        env = envs.get(d.get("envelope_digest"))
        check(env is not None, f"decision {dd[:12]}: unknown envelope")
        adm = [preds.get(x) for x in d.get("admitted_predictions", [])]
        check(all(x is not None for x in adm), f"decision {dd[:12]}: admitted prediction missing from bundle")
        adm = [x for x in adm if x is not None]
        for x in adm:
            check(x.get("state_root") == d.get("state_root") and x.get("action_digest") == d.get("action_digest")
                  and x.get("epoch") == d.get("epoch"), f"decision {dd[:12]}: admitted prediction bound elsewhere")
        if d.get("decision") in ("ALLOW", "LIMIT"):
            check(d.get("authorized") is True, f"decision {dd[:12]}: {d.get('decision')} without authority")
            check(len(adm) > 0, f"decision {dd[:12]}: {d.get('decision')} with no admitted prediction")
            if env is not None:
                for k, (plo, phi) in env["permitted"].items():
                    ivs = [x["predicted"].get(k) for x in adm]
                    ok = all(iv is not None for iv in ivs) and bool(ivs)
                    if ok:
                        hull = [min(iv[0] for iv in ivs), max(iv[1] for iv in ivs)]
                        ok = d.get("worst_case_hull", {}).get(k) == hull and plo <= hull[0] and hull[1] <= phi
                    check(ok, f"decision {dd[:12]}: worst case for {k} not inside the envelope")
    # 5. reconciliations
    for e in entries:
        if e.get("kind") != "RECONCILIATION":
            continue
        r = e["record"]
        rd = r.get("record_digest")
        check(dg("cain.govworld.reconciliation.v1", without(r, "record_digest")) == rd, f"reconciliation {rd[:12]}: digest")
        d = decisions.get(r.get("decision_digest"))
        check(d is not None and r.get("prediction_digest") in d.get("admitted_predictions", []),
              f"reconciliation {rd[:12]}: not tied to an admitted prediction of a recorded decision")
        v = roots.get(r.get("observed_root"))
        check(v is not None and v == r.get("observed_version") and d is not None and v > d.get("state_version", 10**18),
              f"reconciliation {rd[:12]}: observed state is not a later recorded version")
        if v is None:
            continue
        values = (hist[v].get("state") or {}).get("values") or {}
        for k, kr in (r.get("keys") or {}).items():
            obs = values.get(k)
            if kr.get("observed") is None:
                check(obs is None or d is None or obs.get("version", 0) <= d.get("state_version", -1),
                      f"reconciliation {rd[:12]}: {k} marked MISSING but was observed after the decision")
                continue
            check(obs is not None and obs.get("value") == kr["observed"] and obs.get("observation") == kr.get("observation"),
                  f"reconciliation {rd[:12]}: observed {k} differs from the recorded state")
            lo, hi = kr["predicted"]
            inside = lo <= kr["observed"] <= hi
            check((kr["status"] == "INSIDE") == inside,
                  f"reconciliation {rd[:12]}: status for {k} does not recompute")
    return {"result": "INTACT" if not problems else "PROBLEMS", "checks": checks,
            "passed": checks - len(problems), "problems": problems}


def main(argv: List[str]) -> int:
    anchors = None
    if len(argv) == 4 and argv[2] == "--anchors":
        with open(argv[3]) as f:
            anchors = json.load(f)
    elif len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1]) as f:
        res = verify(json.load(f), anchors)
    print(json.dumps(res, indent=1))
    return 0 if res["result"] == "INTACT" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
