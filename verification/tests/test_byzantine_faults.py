"""Phase D Byzantine fault-injection tests over the bounded reference model.

Safety and liveness are asserted separately. Passing is model evidence only.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness"))

from byzantine_lab import sweep, run_sequence, FaultConfig  # noqa: E402


def test_reference_model_parameters():
    s = sweep(1)
    assert s["n"] == 4 and s["f"] == 1 and s["quorum"] == 3
    assert s["intersection_property"] is True


def test_safety_holds_across_fault_matrix():
    s = sweep(300)
    for name, r in s["configs"].items():
        assert r["safety_violations"] == 0, f"safety violated under {name}: {r}"


def test_liveness_is_separate_from_safety():
    """Under a partition that removes a quorum, commits should drop (liveness), safety intact."""
    s = sweep(200)
    assert s["configs"]["partition_2"]["safety_violations"] == 0
    assert s["configs"]["partition_2"]["liveness_rate"] < 1.0


def test_equivocation_alone_does_not_break_safety():
    r = run_sequence(seed=7, faults=FaultConfig(equivocate=True))
    assert r.safety_violation is False


def test_clean_run_commits():
    r = run_sequence(seed=0, faults=FaultConfig(equivocate=False))
    assert r.committed_any and not r.safety_violation
