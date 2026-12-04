import collections, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[2]
sys.path.insert(0, str(R / "mcp-security-scanner"))
from engine import scan_tool_list
for label, f in (("old 10-30 set", R / "24-hours/mcp-registry-scan-2026-10-30/probe.json"), ("fresh unseen", H / "fresh_probe.json"), ("HOLDOUT", H / "holdout_probe.json")):
    rows = [r for r in json.load(open(f)) if r["status"] == "open" and r.get("tools")]
    c = collections.Counter(); alerts = []
    for r in rows:
        s = scan_tool_list(r["tools"]); c[s["max_risk_level"]] += 1
        if s["max_risk_level"] not in ("low", "none", None):
            for tn, t in s["per_tool"].items():
                for x in t["findings"]:
                    if x.get("severity") in ("high", "critical"):
                        alerts.append(dict(server=r["name"], tool=tn, level=s["max_risk_level"], sev=x.get("severity"), type=x.get("finding_type"),
                                           matched=str(x.get("evidence") or x.get("match") or x.get("snippet") or x.get("detail"))[:160],
                                           desc=(next((q.get("description", "") for q in r["tools"] if q.get("name") == tn), "") or "")[:320]))
    print(label, len(rows), "servers", dict(c), len(alerts), "alerts")
    if label == "HOLDOUT":
        json.dump(alerts, open(H / "holdout_alerts.json", "w"), indent=1)
        for a in alerts:
            print("--", a["server"], "|", a["tool"], "|", a["sev"], a["type"], "\n   M:", a["matched"].replace("\n", " "), "\n   D:", a["desc"].replace("\n", " "))
