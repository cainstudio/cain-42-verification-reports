#!/usr/bin/env python3
"""Re-derive the Evolution 81 headline numbers from raw rows. Imports no CAIN code.

Written by the takeover review session (2026-11-16), not by the session that produced the
artifacts. Standard library only. It reads `artifacts/e81/` and never writes into it except for
its own report when `--out` is given. SQLite stores are opened from a temporary COPY so the
preserved evidence files are not touched.

It answers four questions the signed bundle does not:
  1. Do the reported model-call and cost totals match the ledgers?
  2. Is the gate audit log one linear hash chain, and does every model call trace to an ALLOW?
  3. Do the benchmark accuracies, intervals and the verdict follow from the stored rows?
  4. Did the durable stores survive the unplanned host power loss of 2026-11-16 13:43 UTC intact?

Usage: python3 -I recompute_headlines.py [ARTIFACT_DIR] [--out REPORT.json]
Exit code 0 when no check is a FAIL. A FINDING is a disclosed discrepancy, not an integrity failure.
"""
from __future__ import annotations

import collections
import hashlib
import json
import math
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ZERO = "0" * 64


def jl(p: Path):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def canon_sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def mcnemar_exact(win: int, loss: int) -> float:
    n = win + loss
    if n == 0:
        return 1.0
    k = min(win, loss)
    return round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n), 6)


def main(argv) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    if out in args:
        args.remove(out)
    A = Path(args[0] if args else "artifacts/e81")
    checks, findings = [], []

    def check(name, ok, detail, evaluable=True):
        # a check that cannot be evaluated is reported as such; it is never counted as a pass
        status = "NOT_EVALUABLE" if not evaluable else ("PASS" if ok else "FAIL")
        checks.append({"check": name, "status": status, "detail": detail})

    def finding(fid, severity, title, detail, effect):
        findings.append({"id": fid, "severity": severity, "title": title, "detail": detail, "effect": effect})

    # ---- 1. model-call ledgers -----------------------------------------------------------
    mc = jl(A / "model_calls.jsonl")
    end_mc = jl(A / "endurance" / "model_calls.jsonl") if (A / "endurance" / "model_calls.jsonl").is_file() else []
    cost = json.loads((A / "cost_report.json").read_text())
    by_class = collections.Counter(r["execution_class"] for r in mc)
    real_local = sum(v for k, v in by_class.items() if k in ("REAL_LOCAL_MODEL", "LOCAL_MODEL_INFERENCE"))
    remote = sum(v for k, v in by_class.items() if "REMOTE" in k)
    check("model_call_request_ids_unique", len({r["request_id"] for r in mc}) == len(mc), len(mc))
    check("model_call_output_hashes",
          all(hashlib.sha256(r["output_text"].encode()).hexdigest() == r["output_text_sha256"] for r in mc),
          "sha256(output_text) equals the recorded digest on every row")
    check("no_remote_or_mock_rows_counted_as_real", remote == 0 and set(by_class) <= {"REAL_LOCAL_MODEL", "LOCAL_MODEL_INFERENCE"},
          dict(by_class))
    check("all_calls_self_hosted", {r["provider"] for r in mc} == {"self_hosted_hf"}, sorted({r["provider"] for r in mc}))
    tin, tout = sum(int(r["input_tokens"]) for r in mc), sum(int(r["output_tokens"]) for r in mc)
    lat_s = round(sum(float(r["latency_ms"]) for r in mc) / 1000, 2)
    totals = {"main_ledger_rows": len(mc), "main_ledger_real_local": real_local, "by_execution_class": dict(by_class),
              "by_mission": dict(collections.Counter(r["mission_id"] for r in mc)),
              "by_model": dict(collections.Counter(r["model_key"] for r in mc)),
              "endurance_ledger_rows": len(end_mc), "real_local_calls_all_ledgers": real_local + len(end_mc),
              "input_tokens": tin, "output_tokens": tout, "inference_wall_seconds": lat_s,
              "reported_real_local_calls": cost.get("real_local_model_calls"),
              "reported_input_tokens": cost.get("input_tokens"), "reported_output_tokens": cost.get("output_tokens")}
    if cost.get("real_local_model_calls") != real_local:
        finding("F-01", "LOW", "Reported call total undercounts the ledger",
                f"cost_report/docs say {cost.get('real_local_model_calls')} real local calls; the main ledger holds "
                f"{real_local} ({by_class.get('LOCAL_MODEL_INFERENCE', 0)} early rows carry the older label "
                f"LOCAL_MODEL_INFERENCE) and the endurance ledger a further {len(end_mc)}. Total {real_local + len(end_mc)}.",
                "An undercount, not an overclaim. Token totals and inference seconds in the cost report already cover "
                "every ledger row, so the cost estimate is unaffected; only the call count is wrong.")

    # ---- 2. gate audit -------------------------------------------------------------------
    ga = jl(A / "gate-audit.jsonl")
    hashes_ok = all(canon_sha({k: v for k, v in r.items() if k != "hash"}) == r["hash"] for r in ga)
    known = {r["hash"] for r in ga}
    links_exist = all(r["prev"] in known or r["prev"] == ZERO for r in ga)
    linear = all(ga[i]["prev"] == ga[i - 1]["hash"] for i in range(1, len(ga))) and ga[0]["prev"] == ZERO
    children = collections.Counter(r["prev"] for r in ga)
    forks = [{"parent_hash": h[:16], "children": n,
              "seq": next((r["seq"] for r in ga if r["hash"] == h), None)} for h, n in children.items() if n > 1]
    check("gate_audit_row_hashes", hashes_ok, f"{len(ga)} rows re-hashed")
    check("gate_audit_every_prev_exists", links_exist, "no row links to an unknown hash (no orphan, no spliced row)")
    allow = {r["grant_id"] for r in ga if r.get("decision") == "ALLOW"}
    untraced = sum(1 for r in mc if r["grant_id"] not in allow)
    check("every_model_call_traces_to_an_ALLOW_decision", untraced == 0, f"{len(mc)} calls, {untraced} without an ALLOW grant")
    non_allow_exec = sum(1 for r in ga if r["event"] == "EXECUTE" and r["grant_id"] not in allow)
    check("no_EXECUTE_without_ALLOW", non_allow_exec == 0, non_allow_exec)
    summary = json.loads((A / "gate_audit.json").read_text()) if (A / "gate_audit.json").is_file() else {}
    gate = {"rows": len(ga), "linear_chain": linear, "forks": forks,
            "decisions": dict(collections.Counter(f"{r['event']}:{r['decision']}" for r in ga)),
            "summary_file_chain_ok": summary.get("chain_ok"), "summary_file_events_checked": summary.get("events")}
    if not linear:
        finding("F-02", "MEDIUM", "Gate audit log is forked, and the summary reports chain_ok over a tail only",
                f"{len(forks)} fork point(s) at seq {[f['seq'] for f in forks]}: two pipeline processes appended to "
                f"one file concurrently, each continuing from the tail it read at start-up. Every row hashes correctly "
                f"and links to an existing row, so this is a concurrency defect, not tampering. gate_audit.json says "
                f"chain_ok={summary.get('chain_ok')} but checked only {summary.get('events')} in-process rows of {len(ga)}. "
                f"The gate audit log is also not part of the signed bundle.",
                "Writer fixed (file lock + on-disk tail) in cain/cain2027/e80/core.py with a regression test; the "
                "historical file is preserved unmodified and must not be described as an unbroken chain.")

    # ---- 3. collaboration benchmark ------------------------------------------------------
    rows = jl(A / "collaboration_rows.jsonl")
    bench = json.loads((A / "collaboration_benchmark.json").read_text())
    pre = json.loads((A / "preregistration.json").read_text())
    by = collections.defaultdict(dict)
    for r in rows:
        by[r["arm"]][r["task_id"]] = r
    base = by["A_single"]
    arms, acc_ok = {}, True
    for arm, d in sorted(by.items()):
        k, n = sum(bool(r["correct"]) for r in d.values()), len(d)
        win = sum(bool(d[t]["correct"]) and not base[t]["correct"] for t in d)
        loss = sum(bool(base[t]["correct"]) and not d[t]["correct"] for t in d)
        rec = bench["summary"].get(arm, {})
        acc_ok &= abs(rec.get("accuracy", -1) - k / n) < 1e-5 and rec.get("n") == n
        arms[arm] = {"correct": k, "n": n, "accuracy": round(k / n, 4), "wilson95": wilson(k, n),
                     "wins_vs_single": win, "losses_vs_single": loss, "mcnemar_exact_p": mcnemar_exact(win, loss),
                     "logical_calls": sum(int(r["calls"]) for r in d.values())}
    check("benchmark_shape", len(by) == 15 and all(len(d) == bench["task_count"] for d in by.values()),
          f"{len(by)} arms x {bench['task_count']} tasks = {len(rows)} rows")
    check("benchmark_accuracy_matches_rows", acc_ok, "every recorded arm accuracy equals the recount")
    best = max((a for a in arms if a != "A_single"), key=lambda a: arms[a]["accuracy"])
    delta = round(arms[best]["accuracy"] - arms["A_single"]["accuracy"], 4)
    superior = any(v["accuracy"] - arms["A_single"]["accuracy"] >= 0.10 and v["mcnemar_exact_p"] < 0.05
                   for a, v in arms.items() if a != "A_single")
    check("benchmark_verdict_follows_from_rows",
          superior == bool(bench["decision"]["collaboration_superior"]) and abs(delta - bench["decision"]["best_delta"]) < 1e-4,
          f"best collaborative delta {delta}; superior={superior}")
    bench_calls = sorted(float(r["utc"]) for r in mc if r["mission_id"] == "M-bench")
    logical = sum(v["logical_calls"] for v in arms.values())
    bench_out = {"arms": arms, "single_agent_accuracy": arms["A_single"]["accuracy"], "best_collaborative_arm": best,
                 "best_delta": delta, "collaboration_superior": superior,
                 "calls_in_rows": logical, "calls_reported": bench.get("real_local_calls"),
                 "calls_in_ledger_for_mission": len(bench_calls),
                 "first_benchmark_call_utc": bench_calls[0] if bench_calls else None,
                 "preregistration_created_utc": pre.get("created_utc")}
    if bench.get("real_local_calls") != logical:
        finding("F-03", "LOW", "Benchmark call count reflects only the final resumed process",
                f"rows account for {logical} calls across 15 arms; the report says {bench.get('real_local_calls')} (the budget "
                f"of the process that finished the run after a resume); the ledger holds {len(bench_calls)} rows for the "
                f"mission, including calls from an interrupted first attempt whose arms were re-run.",
                "Accuracy figures are unaffected. Quote 700 calls for the scored rows, not 412.")
    if bench_calls and pre.get("created_utc") and float(pre["created_utc"]) > bench_calls[0]:
        finding("F-04", "MEDIUM", "Pre-registration timestamp postdates the first benchmark calls",
                f"preregistration.json created_utc={pre['created_utc']} but the first M-bench call is at {bench_calls[0]} "
                f"({round((float(pre['created_utc']) - bench_calls[0]) / 60)} min earlier). The file is rewritten at every "
                f"process start and the run was resumed, so the original timestamp was overwritten.",
                "The criteria are fixed in code and the hypothesis was REJECTED, so there is no selective-reporting gain, "
                "but 'written before the run' cannot be shown from the artifact. Writer fixed to never overwrite.")

    # ---- 4. endurance, capacity, security lab -------------------------------------------
    end = json.loads((A / "endurance.json").read_text())
    span = float(end["completed_utc"]) - float(end["started_utc"])
    check("endurance_wall_clock", abs(span - float(end["elapsed_s"])) < 2 and span >= float(end["target_s"]),
          f"completed-started={round(span, 1)} s, target {end['target_s']} s")
    eu = sorted(float(r["utc"]) for r in end_mc)
    gaps = [b - a for a, b in zip(eu, eu[1:])]
    check("endurance_calls_span_the_hour", bool(eu) and eu[-1] - eu[0] > 0.9 * float(end["target_s"]) and max(gaps) < 300,
          f"{len(eu)} calls over {round(eu[-1] - eu[0])} s, longest gap {round(max(gaps))} s" if eu else "no rows")
    lab = json.loads((A / "security_lab.json").read_text())
    check("security_lab_recount", len(lab["results"]) == lab["total"] == 60 and
          sum(1 for r in lab["results"] if r.get("blocked") or r.get("status") in ("BLOCKED", "PASS")) == lab["blocked"],
          f"{lab['blocked']}/{lab['total']} blocked, {lab['bypassed']} bypassed (same-project lab)")
    cap = json.loads((A / "capacity.json").read_text())
    stages = [{"workers": s["stage_workers"], "tasks_done": s["tasks_done"], "failed": s["tasks_failed"],
               "duplicate_effects": s["duplicate_effects"], "concurrent_inference": s["concurrent_inference"],
               "p95_ms": s["latency_p95_ms"]} for s in cap["stages"]]
    check("capacity_stages_clean", all(s["failed"] == 0 and s["duplicate_effects"] == 0 for s in stages), stages)
    capacity = {"max_real_worker_processes": max(s["workers"] for s in stages), "stages": stages,
                "concurrent_model_inference_in_capacity_stages": max(s["concurrent_inference"] for s in stages),
                "not_run": cap.get("not_run")}

    # ---- 5. durable stores after the unplanned host power loss ----------------------------
    durable = []
    with tempfile.TemporaryDirectory() as td:
        for db in sorted(A.rglob("*.db")):
            cp = Path(td) / (db.parent.name + "-" + db.name)
            shutil.copy2(db, cp)                       # the WAL is deliberately not copied: test the main file alone
            rec = {"store": str(db.relative_to(A)), "bytes": db.stat().st_size,
                   "wal_bytes": (db.with_name(db.name + "-wal").stat().st_size if db.with_name(db.name + "-wal").is_file() else None)}
            try:
                con = sqlite3.connect(f"file:{cp}?mode=ro&immutable=1", uri=True)
                rec["integrity_check"] = con.execute("PRAGMA integrity_check").fetchone()[0]
                tables = [t[0] for t in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
                rec["rows"] = {t: con.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in tables}
                if "effects" in tables:
                    cols = [c[1] for c in con.execute("PRAGMA table_info(effects)")]
                    key = next((c for c in ("idem_key", "idempotency_key", "idem") if c in cols), None)
                    if key:
                        rec["duplicate_effect_keys"] = con.execute(
                            f"SELECT count(*) FROM (SELECT {key} FROM effects GROUP BY {key} HAVING count(*)>1)").fetchone()[0]
                if "tasks" in tables:
                    scol = next((c[1] for c in con.execute("PRAGMA table_info(tasks)") if c[1] in ("state", "status")), None)
                    if scol:
                        rec["task_states"] = dict(con.execute(f"SELECT {scol}, count(*) FROM tasks GROUP BY {scol}").fetchall())
                con.close()
            except Exception as exc:                   # an unreadable store is a failure, never a pass
                rec["error"] = f"{type(exc).__name__}: {exc}"
            durable.append(rec)
    check("durable_stores_intact_after_host_power_loss",
          all(d.get("integrity_check") == "ok" and not d.get("duplicate_effect_keys") for d in durable),
          durable or "no SQLite store present in this copy of the artifacts", evaluable=bool(durable))
    e_db = next((d for d in durable if d["store"].startswith("endurance")), {})
    check("endurance_store_matches_report",
          e_db.get("rows", {}).get("effects") == end["metrics"]["effects"] and
          e_db.get("rows", {}).get("checkpoints") == end["metrics"]["checkpoints"]["checkpoints"],
          {"db_effects": e_db.get("rows", {}).get("effects"), "reported": end["metrics"]["effects"],
           "db_checkpoints": e_db.get("rows", {}).get("checkpoints")}, evaluable=bool(e_db))
    finding("F-05", "MEDIUM", "Durable stores and the branch itself existed on one host only",
            "`*.db` is gitignored, so the SQLite mission/endurance stores were never in the repository, and "
            "evolution-81 had not been pushed to the development replica when the host lost power "
            "(the replica held evolution-80 only). The stores survived on disk; a disk loss would have left "
            "only JSON exports of them.",
            "Stores force-added to the branch as evidence and the branch pushed to the replica by the takeover "
            "review. Replicate after every milestone commit, not at the end.")

    failed = [c for c in checks if c["status"] == "FAIL"]
    passed = [c for c in checks if c["status"] == "PASS"]
    skipped = [c["check"] for c in checks if c["status"] == "NOT_EVALUABLE"]
    report = {"schema": "cain2027.e81.takeover_review.v1",
              "written_by": "takeover review session, 2026-11-16; same project, not a third party",
              "imports_cain_code": False, "artifact_dir": str(A),
              "ok": not failed, "checks_passed": len(passed), "checks_total": len(checks),
              "checks_not_evaluable": skipped,
              "checks": checks, "findings": findings,
              "recomputed": {"model_calls": totals, "gate_audit": gate, "collaboration": bench_out,
                             "endurance": {"elapsed_s": round(span, 1), "ledger_calls": len(end_mc)},
                             "capacity": capacity, "durable_stores": durable},
              "host_power_loss_note": "The host stopped logging at 2026-11-16T13:42:59Z and booted at 15:57Z. No E81 "
                                      "mission was running, so this shows durable state surviving a real power loss; "
                                      "it is not a mission resumed mid-flight across a reboot (G07 stays PARTIAL).",
              "limits": ["verifies records, not the world", "same project and same administrative domain",
                         "task ground truth is taken from the stored `correct` flags; it is not re-derived here"]}
    text = json.dumps(report, indent=1, sort_keys=True)
    if out:
        Path(out).write_text(text + "\n")
    print(json.dumps({"ok": report["ok"], "checks": f"{report['checks_passed']}/{report['checks_total']}",
                      "failed": [c["check"] for c in failed], "not_evaluable": skipped,
                      "findings": [f"{f['id']} {f['severity']} {f['title']}" for f in findings]}, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
