"""Phase 1 socket-transport test: real serialization/auth over TCP (127.0.0.1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification" / "harness"))

import socket_transport_probe as probe  # noqa: E402


@pytest.mark.skipif(probe.E is None, reason="PBFT engine source not present (BLOCKED)")
def test_socket_transport_accepts_valid_rejects_tampered():
    r = probe.run_probe()
    assert r["status"] == "OK"
    assert r["summary"]["valid_accepted"] is True
    assert r["summary"]["tampered_rejected"] is True
    assert r["summary"]["wrong_cluster_rejected"] is True
