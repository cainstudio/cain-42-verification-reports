"""Phase 3: adversarial tests against the verification kit itself.

Each test builds a defective release tree and asserts the kit's own validator
fails closed (never a false PASS).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPRODUCE = ROOT / "verification" / "reproduce.py"


def _tree(tmp: Path, manifest_files: dict, extra: dict | None = None):
    for rel, data in manifest_files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    for rel, data in (extra or {}).items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    man = {"files": {rel: {"sha256": hashlib.sha256(d).hexdigest(), "bytes": len(d)}
                     for rel, d in manifest_files.items()}}
    (tmp / "MANIFEST.json").write_text(json.dumps(man))
    return tmp


def _run(tmp: Path):
    return subprocess.run([sys.executable, str(REPRODUCE), "--root", str(tmp)],
                          capture_output=True, text=True)


def test_path_traversal_rejected(tmp_path):
    _tree(tmp_path, {"../../evil.txt": b"x"})
    r = _run(tmp_path)
    assert r.returncode == 1 and "no_unsafe_paths" in r.stdout


def test_duplicate_path_rejected(tmp_path):
    man = {"files": {"a.txt": {"sha256": hashlib.sha256(b"a").hexdigest(), "bytes": 1},
                     "A.TXT": {"sha256": hashlib.sha256(b"a").hexdigest(), "bytes": 1}}}
    (tmp_path / "a.txt").write_bytes(b"a")
    (tmp_path / "A.TXT").write_bytes(b"a")
    (tmp_path / "MANIFEST.json").write_text(json.dumps(man))
    r = _run(tmp_path)
    assert r.returncode == 1 and "no_duplicate_paths" in r.stdout


def test_tamper_detected(tmp_path):
    _tree(tmp_path, {"a.txt": b"original"})
    (tmp_path / "a.txt").write_bytes(b"tampered")
    r = _run(tmp_path)
    assert r.returncode == 1 and "digests_match" in r.stdout


def test_unexpected_file_detected(tmp_path):
    _tree(tmp_path, {"a.txt": b"a"}, extra={"sneaky.bin": b"z"})
    r = _run(tmp_path)
    assert r.returncode == 1 and "no_unexpected_files" in r.stdout


def test_missing_file_detected(tmp_path):
    man = {"files": {"missing.txt": {"sha256": "0" * 64, "bytes": 1}}}
    (tmp_path / "MANIFEST.json").write_text(json.dumps(man))
    r = _run(tmp_path)
    assert r.returncode == 1 and "files_present" in r.stdout


def test_clean_tree_passes(tmp_path):
    _tree(tmp_path, {"a.txt": b"a", "b/c.txt": b"c"})
    # test_totals is required; supply one that reconciles
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "test_totals.json").write_text(json.dumps({"figures": [
        {"name": "x", "collected": 3, "passed": 3, "failed": 0, "errors": 0, "skipped": 0, "xfail": 0}]}))
    # regenerate manifest to include test_totals
    man = json.loads((tmp_path / "MANIFEST.json").read_text())
    tt = (tmp_path / "registry" / "test_totals.json").read_bytes()
    man["files"]["registry/test_totals.json"] = {"sha256": hashlib.sha256(tt).hexdigest(), "bytes": len(tt)}
    (tmp_path / "MANIFEST.json").write_text(json.dumps(man))
    r = _run(tmp_path)
    assert r.returncode == 0, r.stdout
