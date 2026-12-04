"""Scanner false-alarm test on unseen servers: public registry remotes that need no credentials and were not in the 10-30 set.
Calls only initialize and tools/list; never calls a tool. A fixed seed makes the sample repeatable."""
import concurrent.futures as cf, json, random, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
OLD = {r["url"] for r in json.load(open(HERE.parents[2] / "24-hours/mcp-registry-scan-2026-10-30/probe.json"))} | {r["url"] for r in json.load(open(HERE / "fresh_probe.json"))}
out, cur, pages = [], None, 0
while pages < 200:
    q = {"limit": 100, **({"cursor": cur} if cur else {})}
    d = json.load(urllib.request.urlopen("https://registry.modelcontextprotocol.io/v0/servers?" + urllib.parse.urlencode(q), timeout=30))
    for s in d["servers"]:
        m = s.get("_meta", {}).get("io.modelcontextprotocol.registry/official", {})
        if not m.get("isLatest") or m.get("status") != "active":
            continue
        sv = s["server"]
        for r in sv.get("remotes") or []:
            u = r.get("url", "")
            if u.startswith("https://") and not r.get("headers") and r.get("type") == "streamable-http" and "{" not in u and u not in OLD:
                out.append({"name": sv["name"], "url": u, "website": sv.get("websiteUrl", "")})
                break
    cur = d.get("metadata", {}).get("nextCursor"); pages += 1
    if not cur:
        break
    time.sleep(0.2)
random.seed(20261104)
S = random.sample(out, min(400, len(out)))
H = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "cain42-mcp-check/1.0"}
def rpc(url, body, sid=None):
    h = dict(H, **({"Mcp-Session-Id": sid} if sid else {}))
    with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers=h, method="POST"), timeout=10) as r:
        raw = r.read(2_000_000).decode("utf-8", "replace"); sid2 = r.headers.get("Mcp-Session-Id") or sid
    if raw.lstrip().startswith("{"):
        return json.loads(raw), sid2
    for line in raw.splitlines():
        if line.startswith("data:"):
            try:
                j = json.loads(line[5:])
                if "id" in j:
                    return j, sid2
            except ValueError:
                pass
    return None, sid2
def probe(r):
    try:
        j, sid = rpc(r["url"], {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "cain42-mcp-check", "version": "1.0"}}})
        if not j or "result" not in j:
            return dict(r, status="no-init")
        try:
            rpc(r["url"], {"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
        except Exception:
            pass
        t, _ = rpc(r["url"], {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, sid)
        tools = (t or {}).get("result", {}).get("tools")
        return dict(r, status="open", tools=tools) if tools else dict(r, status="no-tools")
    except urllib.error.HTTPError as e:
        return dict(r, status="http-%d" % e.code)
    except Exception:
        return dict(r, status="err")
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(probe, S))
json.dump(res, open(HERE / "holdout_probe.json", "w"))
from collections import Counter
print(len(out), "unseen candidates;", Counter(x["status"] for x in res).most_common(6))
