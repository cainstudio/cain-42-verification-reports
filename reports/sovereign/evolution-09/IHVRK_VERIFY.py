#!/usr/bin/env python3
"""IHVRK verifier for Sovereign Evolution 9. Standard library only (no CAIN imports, no third-party packages).

    verify_evolution_09.py --dir DIR                      integrity: manifest, hashes, sizes, no unlisted files,
                                                          tarball digest, sample receipts (pure-Python Ed25519)
    verify_evolution_09.py --dir DIR --negative-controls  also prove the checks detect an altered, missing and
                                                          extra file, a wrong manifest hash and a forged receipt
    verify_evolution_09.py --dir DIR --reproduce --source CHECKOUT
                                                          re-run the Evolution 9 suite and formal model in CHECKOUT
                                                          and compare per-test outcomes with the recorded ones

What a PASS means, and does not:
* matching hashes prove the files are the ones the manifest lists, not that their contents are true;
* a valid receipt signature proves the holder of that receipt key signed those fields, not that the decision
  was right; the sample receipts come from a disposable gate whose key was deleted;
* recorded test results are assertions until --reproduce re-runs them; a local re-run is not an independent one;
* nothing here shows that production runs this code (release gate G12).

Exit codes: 0 PASS; 10 manifest missing/invalid; 11 listed file missing; 12 hash/size mismatch; 13 unlisted file;
14 tarball mismatch; 15 receipt check failed; 16 negative control not detected; 17 reproduction mismatch.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

MANIFEST = "EVOLUTION_9_IHVRK_MANIFEST.json"
SKIP = {MANIFEST}


# --------------------------------------------------------------------------- Ed25519 verify (RFC 8032, reference)
_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P)
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P:
        x = x * _I % _P
    if x % 2:
        x = _P - x
    return x


_BY = 4 * pow(5, _P - 2, _P) % _P
_B = (_xrecover(_BY), _BY, 1, _xrecover(_BY) * _BY % _P)


def _add(p, q):
    a = (p[1] - p[0]) * (q[1] - q[0]) % _P
    b = (p[1] + p[0]) * (q[1] + q[0]) % _P
    c = 2 * p[3] * q[3] * _D % _P
    d = 2 * p[2] * q[2] % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _mul(s, p):
    q = (0, 1, 1, 0)
    while s:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _decode_point(b):
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("point")
    x = _xrecover(y)
    if (x & 1) != (b[31] >> 7):
        x = _P - x
    pt = (x, y, 1, x * y % _P)
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _P:
        raise ValueError("point not on curve")
    return pt


def _eq(p, q):
    return (p[0] * q[2] - q[0] * p[2]) % _P == 0 and (p[1] * q[2] - q[1] * p[2]) % _P == 0


def ed25519_verify(pub: bytes, msg: bytes, sig: bytes) -> bool:
    try:
        if len(pub) != 32 or len(sig) != 64:
            return False
        a, r = _decode_point(pub), _decode_point(sig[:32])
        s = int.from_bytes(sig[32:], "little")
        if s >= _L:
            return False
        h = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
        return _eq(_mul(s, _B), _add(r, _mul(h, a)))
    except (ValueError, IndexError):
        return False


# --------------------------------------------------------------------------- receipts
D_RECEIPT = b"CAIN42/TALOS-DECISION-RECEIPT/v1\n"
TOP = ("schema", "receipt_id", "issued_at", "receipt_kid", "gate_audience", "decision", "subject", "action",
       "target", "intent", "capability", "enforcement", "evidence")


def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def receipt_ok(rc, kid, pub) -> bool:
    if not isinstance(rc, dict) or set(rc) != set(TOP) | {"signature"} or rc["receipt_kid"] != kid:
        return False
    if rc["enforcement"]["verdict"] != "ALLOW" and rc["enforcement"]["execution_state"] not in (
            "NOT_EXECUTED", "ABORTED", "UNCERTAIN"):
        return False
    return ed25519_verify(pub, D_RECEIPT + canon({k: rc[k] for k in TOP}), base64.b64decode(rc["signature"]))


# --------------------------------------------------------------------------- integrity
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def integrity(d):
    """(exit code, findings). 0 means every check passed."""
    findings = []
    try:
        man = json.load(open(os.path.join(d, MANIFEST)))
        files = man["files"]
        assert man["schema"] == "cain42.sovereign.evo09.ihvrk_manifest.v1" and man["file_count"] == len(files)
    except (OSError, ValueError, KeyError, AssertionError):
        return 10, ["manifest missing or invalid"]
    code = 0
    for rel, meta in sorted(files.items()):
        p = os.path.join(d, rel)
        if not os.path.isfile(p):
            findings.append(f"missing: {rel}")
            code = code or 11
        elif sha(p) != meta["sha256"] or os.path.getsize(p) != meta["bytes"]:
            findings.append(f"altered: {rel}")
            code = code or 12
    for root, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if os.path.join(root, x) != os.path.join(d, "bundle")]
        for n in names:
            rel = os.path.relpath(os.path.join(root, n), d)
            if rel not in files and rel not in SKIP:
                findings.append(f"unlisted: {rel}")
                code = code or 13
    tar = os.path.join(d, "bundle", "ihvrk-sovereign-evolution-09.tar.gz")
    if os.path.exists(tar):
        want = open(tar + ".sha256").read().split()[0]
        if sha(tar) != want:
            findings.append("tarball digest mismatch")
            code = code or 14
    samples = os.path.join(d, "receipt_samples.json")
    if "receipt_samples.json" in files and os.path.isfile(samples):
        s = json.load(open(samples))
        pub = base64.b64decode(s["receipt_public_key_b64"])
        for rc in s["receipts"]:
            if not receipt_ok(rc, s["receipt_kid"], pub):
                findings.append(f"receipt failed: {rc.get('receipt_id')}")
                code = code or 15
    return code, findings


def negative_controls(d):
    """Each control alters a COPY and must be detected with the expected exit code."""
    results = {}
    cases = {
        "altered_file": (12, lambda c: open(os.path.join(c, "EVOLUTION_9_RELEASE_GATES.json"), "a").write(" ")),
        "missing_file": (11, lambda c: os.remove(os.path.join(c, "EVOLUTION_9_BENCHMARKS.json"))),
        "extra_file": (13, lambda c: open(os.path.join(c, "INJECTED_CLAIM.md"), "w").write("VERIFIED")),
        "manifest_hash_edited": (12, lambda c: _edit_manifest(c)),
        "forged_receipt": (15, lambda c: _forge_receipt(c)),
    }
    for name, (want, mutate) in cases.items():
        tmp = tempfile.mkdtemp(prefix="e9neg-")
        try:
            c = os.path.join(tmp, "e9")
            shutil.copytree(d, c, ignore=shutil.ignore_patterns("bundle"))
            mutate(c)
            got, _ = integrity(c)
            results[name] = {"expected_exit": want, "observed_exit": got, "detected": got == want}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return results


def _edit_manifest(c):
    p = os.path.join(c, MANIFEST)
    m = json.load(open(p))
    k = sorted(m["files"])[0]
    m["files"][k]["sha256"] = "0" * 64
    json.dump(m, open(p, "w"))


def _forge_receipt(c):
    p = os.path.join(c, "receipt_samples.json")
    s = json.load(open(p))
    s["receipts"][1]["enforcement"]["execution_state"] = "COMPLETED"      # a refusal now claims a run
    raw = json.dumps(s, indent=1, sort_keys=True)
    open(p, "w").write(raw)
    m = json.load(open(os.path.join(c, MANIFEST)))                         # re-hash so only the receipt check fails
    m["files"]["receipt_samples.json"] = {"sha256": sha(p), "bytes": os.path.getsize(p)}
    json.dump(m, open(os.path.join(c, MANIFEST), "w"))


def reproduce(d, src):
    rec = json.load(open(os.path.join(d, "EVOLUTION_9_TEST_RESULTS.json")))["suites"]["evolution_09"]["tests"]
    want = {t["nodeid"]: t["outcome"] for t in rec}
    xml = os.path.join(tempfile.mkdtemp(prefix="e9rep-"), "j.xml")
    p = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", f"--junitxml={xml}",
                        "tests/sovereign/evolution_09"], cwd=src, capture_output=True, text=True, timeout=1800)
    got = {}
    for tc in ET.parse(xml).getroot().iter("testcase"):
        o = "passed"
        for tag in ("failure", "error", "skipped"):
            if tc.find(tag) is not None:
                o = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
        got[f'{tc.get("classname")}::{tc.get("name")}'] = o
    f = subprocess.run([sys.executable, "verification/sovereign/e9_governance_receipts_z3.py"], cwd=src,
                       capture_output=True, text=True, timeout=600)
    diff = sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))
    return {"tests_recorded": len(want), "tests_rerun": len(got), "passed_rerun": sum(v == "passed" for v in got.values()),
            "mismatches": diff, "pytest_exit": p.returncode, "formal_exit": f.returncode,
            "formal_tail": f.stdout.strip().splitlines()[-1:] if f.stdout else [],
            "ok": not diff and p.returncode == 0 and f.returncode == 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--negative-controls", action="store_true")
    ap.add_argument("--reproduce", action="store_true")
    ap.add_argument("--source")
    ap.add_argument("--json")
    a = ap.parse_args()
    code, findings = integrity(a.dir)
    out = {"verifier": "verify_evolution_09.py", "mode": "integrity", "integrity_exit": code, "findings": findings,
           "meaning": "hashes, sizes, file set, tarball and sample receipts checked; recorded test results are "
                      "assertions unless --reproduce ran"}
    if a.negative_controls:
        nc = negative_controls(a.dir)
        out["negative_controls"] = nc
        out["negative_controls_ok"] = all(v["detected"] for v in nc.values())
        if not out["negative_controls_ok"] and code == 0:
            code = 16
    if a.reproduce:
        out["mode"] = "integrity+reproduce"
        out["reproduction"] = reproduce(a.dir, a.source or os.getcwd())
        if not out["reproduction"]["ok"] and code == 0:
            code = 17
    out["exit_code"] = code
    out["verdict"] = "PASS" if code == 0 else "FAIL"
    print(json.dumps(out, indent=1, sort_keys=True))
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1, sort_keys=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
