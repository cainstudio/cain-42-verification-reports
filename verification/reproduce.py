#!/usr/bin/env python3
"""CAIN-42 Ironclad independent reproduction harness.

Runs from an extracted release ZIP with no CAIN imports, no network, no operator
keys. Validates archive integrity (manifest digests), detects tampering, rejects
unsafe/duplicate paths, reconciles test totals, and writes machine- and human-
readable results. Exits nonzero if any required check fails. A skipped or blocked
check is never reported as passed.

    python3 reproduce.py [--root <extracted root>]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def unsafe(rel: str) -> bool:
    p = Path(rel)
    return p.is_absolute() or ".." in p.parts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE))
    a = ap.parse_args()
    root = Path(a.root)
    manifest_path = root / "MANIFEST.json"
    results = {"schema": "cain42.prompt3.repro_results.v1", "checks": [], "network_requests": "NONE"}
    failed = False

    def check(name, ok, detail=""):
        nonlocal failed
        results["checks"].append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
        if not ok:
            failed = True
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))

    if not manifest_path.exists():
        check("manifest.present", False, "MANIFEST.json not found")
        (root / "prompt3_repro_results.json").write_text(json.dumps(results, indent=2) + "\n")
        return 1
    man = json.loads(manifest_path.read_text())
    files = man.get("files", {})
    check("manifest.present", True, f"{len(files)} files")

    # unsafe / duplicate path detection
    unsafe_paths = [r for r in files if unsafe(r)]
    check("manifest.no_unsafe_paths", not unsafe_paths, str(unsafe_paths[:3]))
    lower = [r.lower() for r in files]
    check("manifest.no_duplicate_paths", len(lower) == len(set(lower)))

    # integrity + unexpected files
    missing, mismatched = [], []
    on_disk = set()
    dynamic_outputs = {"prompt3_repro_results.json", "prompt3_repro_results.md"}
    for rel, meta in files.items():
        if rel in dynamic_outputs:
            continue
        p = root / rel
        on_disk.add(rel)
        if not p.exists():
            missing.append(rel)
            continue
        if sha256(p) != meta["sha256"]:
            mismatched.append(rel)
    check("manifest.files_present", not missing, f"missing={missing[:3]}")
    check("manifest.digests_match", not mismatched, f"mismatched={mismatched[:3]}")
    # archive-index verification (when running in repo workspace with releases/)
    archive_index_path = root / "releases" / "ARCHIVE_INDEX.json"
    is_workspace = archive_index_path.exists()
    if is_workspace:
        try:
            aindex = json.loads(archive_index_path.read_text())
            arch_bad = []
            for item in aindex.get("archives", []):
                ap = root / item["path"]
                if not ap.exists():
                    arch_bad.append(f"missing:{item['path']}")
                elif sha256(ap) != item["sha256"]:
                    arch_bad.append(f"mismatch:{item['path']}")
                elif item.get("companion_sha256_match") is False:
                    arch_bad.append(f"companion_mismatch:{item['path']}")
            check("releases.archives_intact", not arch_bad, f"verified {len(aindex.get('archives', []))} archives" if not arch_bad else str(arch_bad[:3]))
        except Exception as e:
            check("releases.archives_intact", False, repr(e))

    def is_workspace_managed(p: Path) -> bool:
        if not is_workspace:
            return False
        rel_parts = p.relative_to(root).parts
        if rel_parts[0] in ("releases", "ironclad"):
            return True
        if p.name == "cain42-verification-baseline-2026.10.09.zip":
            return True
        return False

    unexpected = [str(p.relative_to(root)) for p in root.rglob("*")
                  if p.is_file() and str(p.relative_to(root)) not in files
                  and p.name not in ("MANIFEST.json", "prompt3_repro_results.json", "prompt3_repro_results.md")
                  and not is_workspace_managed(p)
                  and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and p.suffix != ".pyc"]
    check("manifest.no_unexpected_files", not unexpected, f"unexpected={unexpected[:3]}")

    # test-total reconciliation
    tt = root / "registry" / "test_totals.json"
    if tt.exists():
        try:
            figs = json.loads(tt.read_text())["figures"]
            bad = []
            for f in figs:
                if f["passed"] + f["skipped"] + f["xfail"] != f["collected"]:
                    bad.append(f["name"])
            check("tests.reconcile", not bad, str(bad))
        except Exception as e:  # noqa: BLE001
            check("tests.reconcile", False, repr(e))
    else:
        check("tests.reconcile", False, "registry/test_totals.json missing (BLOCKED, not passed)")

    results["result"] = "PASS" if not failed else "FAIL"
    (root / "prompt3_repro_results.json").write_text(json.dumps(results, indent=2) + "\n")
    md = ["# Reproduction results", "", f"Result: **{results['result']}**", "",
          "| Check | Result | Detail |", "|---|---|---|"]
    for c in results["checks"]:
        md.append(f"| {c['check']} | {c['result']} | {c['detail']} |")
    (root / "prompt3_repro_results.md").write_text("\n".join(md) + "\n")
    print(f"\n{results['result']}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
