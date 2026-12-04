"""Phase 1 isolated four-process socket cluster test (real engine, real TCP).

Slow: launches four subprocesses. Safety and liveness asserted separately.
Four processes on one host are NOT four independent failure domains.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness" / "isolated_cluster"))

import driver  # noqa: E402


@pytest.mark.timeout(180)
@pytest.mark.skipif(driver.E is None, reason="PBFT engine source not present (BLOCKED)")
def test_isolated_cluster_clean_round_commits_and_holds_safety():
    c = driver.Cluster(base_port=19951)
    try:
        c.start()
        r = c.submit_and_observe("clean")
        assert r["safety_ok"] is True
        assert sum(1 for v in r["commits"].values() if v > 0) >= 3, f"quorum should commit: {r['commits']}"
        assert len(r["distinct_hashes"]) == 1
    finally:
        c.close()


@pytest.mark.timeout(180)
@pytest.mark.skipif(driver.E is None, reason="PBFT engine source not present (BLOCKED)")
def test_isolated_cluster_rejects_invalid_signature():
    c = driver.Cluster(base_port=19971)
    try:
        c.start()
        r = c.run_round(1, "badsig", tamper_preprepare=True)
        assert r["safety_ok"] is True
        assert r["commits"] == 0, "a tampered PRE_PREPARE must not lead to a commit"
    finally:
        c.close()


@pytest.mark.timeout(240)
@pytest.mark.skipif(driver.E is None, reason="PBFT engine source not present (BLOCKED)")
def test_isolated_cluster_view_change_advances_and_commits():
    import time
    c = driver.Cluster(base_port=19991)
    try:
        c.start()
        before = c.views()
        c.trigger_view_change("primary_unreachable")
        time.sleep(3)
        after = c.views()
        assert any((after.get(n) or 0) > (before.get(n) or 0) for n in after), f"view did not advance: {before} -> {after}"
        r = c.submit_and_observe("after_vc")
        assert r["safety_ok"] is True
        assert sum(1 for v in r["commits"].values() if v > 0) >= 3, f"no commit after view change: {r['commits']}"
    finally:
        c.close()
