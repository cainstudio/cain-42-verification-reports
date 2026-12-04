"""Tests for the CAIN-42 verification infrastructure. These test the validators,
not the CAIN product; they must fail closed."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
ROOT = V.parent


def run(script: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(V / "scripts" / script)], capture_output=True, text=True)


def test_registry_validates():
    r = run("validate_registry.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["result"] == "VALID"


def test_manifest_intact():
    r = run("verify_manifest.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["result"] in ("INTACT", "PARTIAL")


def test_totals_reconcile():
    r = run("reconcile_test_results.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["result"] == "RECONCILED"


def test_validator_fails_closed_on_malformed_claim(tmp_path):
    """A claim missing required fields or with an invalid disposition must fail."""
    src = json.loads((V / "registry" / "claims.json").read_text())
    src["claims"].append({"id": "C-999", "text": "broken", "disposition": "PASS"})
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "claims.json").write_text(json.dumps(src))
    for n in ("products.json", "components.json", "deployments.json"):
        shutil.copyfile(V / "registry" / n, tmp_path / "registry" / n)
    (tmp_path / "scripts").mkdir()
    shutil.copyfile(V / "scripts" / "validate_registry.py", tmp_path / "scripts" / "validate_registry.py")
    r = subprocess.run([sys.executable, str(tmp_path / "scripts" / "validate_registry.py")],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert json.loads(r.stdout)["result"] == "INVALID"


def test_manifest_detects_tampering(tmp_path):
    """A modified evidence file must make verify_manifest fail."""
    (tmp_path / "registry").mkdir()
    (tmp_path / "evidence").mkdir()
    (tmp_path / "scripts").mkdir()
    target = tmp_path / "artifact.txt"
    target.write_text("original")
    man = {"evidence": [{"path_or_url": "artifact.txt",
                         "sha256": __import__("hashlib").sha256(b"original").hexdigest()}]}
    (tmp_path / "evidence" / "manifest.json").write_text(json.dumps(man))
    shutil.copyfile(V / "scripts" / "verify_manifest.py", tmp_path / "scripts" / "verify_manifest.py")
    target.write_text("tampered")
    r = subprocess.run([sys.executable, str(tmp_path / "scripts" / "verify_manifest.py")],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert json.loads(r.stdout)["result"] == "BROKEN"


def test_reconciliation_rejects_inconsistent_totals(tmp_path):
    (tmp_path / "registry").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "registry" / "test_totals.json").write_text(json.dumps({"figures": [
        {"name": "bad", "collected": 100, "passed": 90, "failed": 0, "errors": 0, "skipped": 0, "xfail": 0}]}))
    shutil.copyfile(V / "scripts" / "reconcile_test_results.py", tmp_path / "scripts" / "reconcile_test_results.py")
    r = subprocess.run([sys.executable, str(tmp_path / "scripts" / "reconcile_test_results.py")],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert json.loads(r.stdout)["result"] == "BROKEN"


def test_reconciliation_rejects_duplicate_records(tmp_path):
    (tmp_path / "registry").mkdir()
    (tmp_path / "scripts").mkdir()
    f = {"name": "dup", "collected": 10, "passed": 10, "failed": 0, "errors": 0, "skipped": 0, "xfail": 0}
    (tmp_path / "registry" / "test_totals.json").write_text(json.dumps({"figures": [f, dict(f)]}))
    shutil.copyfile(V / "scripts" / "reconcile_test_results.py", tmp_path / "scripts" / "reconcile_test_results.py")
    r = subprocess.run([sys.executable, str(tmp_path / "scripts" / "reconcile_test_results.py")],
                       capture_output=True, text=True)
    assert r.returncode == 1


def test_missing_evidence_is_not_a_pass(tmp_path):
    """verify_manifest must fail when a listed file is absent."""
    (tmp_path / "evidence").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "evidence" / "manifest.json").write_text(json.dumps({"evidence": [
        {"path_or_url": "does-not-exist.bin", "sha256": "0" * 64}]}))
    shutil.copyfile(V / "scripts" / "verify_manifest.py", tmp_path / "scripts" / "verify_manifest.py")
    r = subprocess.run([sys.executable, str(tmp_path / "scripts" / "verify_manifest.py")],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert json.loads(r.stdout)["result"] == "BROKEN"
