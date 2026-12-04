# MCP scanner false alarms, 2026-11-03

Rules added earlier the same day raised false alarms sharply. Scripts in this folder call only `initialize` and `tools/list`
on public registry servers that need no credentials; no tool is ever called.

| Set | Servers | "high" before fixes | "high" after fixes |
|---|---|---|---|
| Old 10-30 set | 208 | 27 | 13 |
| New sample, used to tune | 214 | 25 | 7 |
| Third sample, unseen when first scored | 204 | 17 | 14 (after one more fix, so no longer unseen) |

Hand reading of the third sample's 17 servers on first scoring: 11 are one company (a2awire), a real finding: its description
offers `curl ... | sh`, labelled optional. Of the other 6: 3 plainly false, 3 borderline (real delete tools rated too harshly).

Not measured: how many real attacks it misses on real servers. Raw output still needs a person to read it before anyone sees it.
