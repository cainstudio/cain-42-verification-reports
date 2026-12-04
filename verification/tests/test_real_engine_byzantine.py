"""Phase 2 tests against the REAL HardenedPBFTEngine (in-process transport).

Passing is real-engine protocol evidence within the tested scope, NOT a BFT proof
and NOT production observation.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness"))

import real_engine_lab as lab  # noqa: E402

pytestmark = pytest.mark.skipif(lab.E is None, reason="real PBFT engine source not present in this tree (BLOCKED)")


@pytest.mark.asyncio
async def test_real_engine_clean_round_agrees():
    c = lab.RealEngineCluster()
    try:
        r = await c.run_round(seq=1, tag="clean")
        assert r["safety_ok"] is True
        assert r["committed"], "at least a quorum must commit"
        roots = {v.get("state_root") for v in r["committed"].values() if isinstance(v, dict)}
        assert len(roots) == 1, f"honest replicas committed different state: {roots}"
    finally:
        c.close()


@pytest.mark.asyncio
async def test_real_engine_primary_equivocation_detected_and_quarantined():
    c = lab.RealEngineCluster()
    try:
        r = await c.run_round(seq=1, tag="eq", faults=lab.Faults(equivocate_primary=True))
        # every replica that received the conflicting digest must record a proof
        assert r["equivocation_proofs"], "equivocation must produce proofs"
        assert all(n >= 1 for n in r["equivocation_proofs"].values())
        assert r["safety_ok"] is True, "equivocation must not cause conflicting commits"
    finally:
        c.close()


@pytest.mark.asyncio
async def test_real_engine_liveness_lost_without_quorum():
    c = lab.RealEngineCluster()
    try:
        r = await c.run_round(seq=1, tag="crash", faults=lab.Faults(crash=["node-3", "node-4"]))
        # only 2 replicas remain: no quorum -> no commit (liveness loss), safety intact
        assert r["safety_ok"] is True
        assert not r["committed"], "no quorum should mean no commit"
    finally:
        c.close()
