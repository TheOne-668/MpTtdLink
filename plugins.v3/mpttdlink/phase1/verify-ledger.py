#!/usr/bin/env python3
"""Verify emby_ledger content in MP plugindata (read-only).
Pulls the subscribe table itself for tmdb/season/range; compares in-range
in_emby counts against the probe expectations (probe-emby.py output)."""
import json, subprocess, sys
from collections import Counter

def psql(sql):
    out = subprocess.run(
        ["docker", "exec", "moviepilot-postgresql-1", "psql", "-U", "moviepilot",
         "-d", "moviepilot", "-t", "-A", "-F", "\t", "-c", sql],
        capture_output=True, text=True)
    if out.returncode != 0:
        print("PSQL FAIL:", out.stderr[:300])
        sys.exit(1)
    return out.stdout.strip()

# subscribe table: id, name, tmdbid, season, start_episode, total_episode, type
subs = {}
for line in psql("SELECT id, name, media_id, season, start_episode, total_episode FROM subscribe WHERE type='电视剧'").splitlines():
    sid, name, tmdb, season, start, total = line.split("\t")
    subs[int(tmdb)] = (int(sid), name, int(season), max(int(start), 1), int(total))

raw = psql("SELECT value FROM plugindata WHERE plugin_id='MpTtdLink' AND key='emby_ledger'")
if not raw:
    print("NO LEDGER ROW")
    sys.exit(1)
led = json.loads(raw)
rows = led["rows"]
print("version=%s server=%s built_at=%s updated_at=%s" % (
    led.get("version"), led.get("server_name"), led.get("built_at"), led.get("updated_at")))
print("last_light=%s last_full=%s" % (led.get("last_light_reconcile_at"), led.get("last_full_reconcile_at")))
print("total rows:", len(rows))

# probe expectations: in-range in_emby counts (probe-emby.py 2026-12-06 run)
EXP_IN = {13: 18, 17: 11, 119: 40, 167: 21, 236: 19, 339: 21, 407: 19, 408: 20,
          429: 23, 439: 22, 518: 57, 531: 20, 532: 22, 733: 22, 735: 11, 750: 20,
          770: 16, 791: 66}
in_range_total = 0
in_emby_range = 0
out_range = 0
out_in_emby = 0
bad = []
for key, r in rows.items():
    tmdb = r["tmdb_id"]
    if tmdb not in subs:
        bad.append(("tmdb not in TV subs", key))
        continue
    sid, name, season, lo, hi = subs[tmdb]
    if r["season"] == season and lo <= r["episode"] <= hi:
        in_range_total += 1
        if r.get("in_emby"):
            in_emby_range += 1
    else:
        out_range += 1
        if r.get("in_emby"):
            out_in_emby += 1
    if r.get("transferred") and not r.get("source"):
        bad.append(("no source", key))

print("in-range rows: %d (expect 695), in_emby in-range: %d (expect 448)" % (in_range_total, in_emby_range))
print("out-of-range rows: %d, of which in_emby: %d" % (out_range, out_in_emby))
print("bad rows:", bad[:5], "count", len(bad))

print("\nper-show (in-range rows / in_emby / probe expected):")
mismatch = 0
for tmdb, (sid, name, season, lo, hi) in sorted(subs.items(), key=lambda kv: kv[1][0]):
    n = sum(1 for r in rows.values()
            if r["tmdb_id"] == tmdb and r["season"] == season and lo <= r["episode"] <= hi)
    ie = sum(1 for r in rows.values()
             if r["tmdb_id"] == tmdb and r["season"] == season and lo <= r["episode"] <= hi and r.get("in_emby"))
    flag = "" if ie == EXP_IN[sid] else "  <-- MISMATCH"
    if flag:
        mismatch += 1
    print("  sid=%-4d %-8s S%s %d-%d: rows=%d in_emby=%d expect=%d%s" % (sid, name, season, lo, hi, n, ie, EXP_IN[sid], flag))
print("mismatched shows:", mismatch)

print("\nsource distribution:", dict(Counter(r.get("source") for r in rows.values())))
print("transferred=true rows:", sum(1 for r in rows.values() if r.get("transferred")))
print("in_emby=true rows:", sum(1 for r in rows.values() if r.get("in_emby")))
print("stale rows:", sum(1 for r in rows.values() if r.get("stale")))
print("server_id distinct:", set(r.get("server_id") for r in rows.values()))
print("dolby_atmos non-null:", sum(1 for r in rows.values() if r.get("dolby_atmos") is not None))
print("size non-null:", sum(1 for r in rows.values() if r.get("size") is not None))
# spot check: first in-range row of 仙逆 (sid 13)
tmdb13 = [t for t, v in subs.items() if v[0] == 13][0]
k = "%s:1:152" % tmdb13
print("\nspot row %s: %s" % (k, json.dumps(rows.get(k), ensure_ascii=False)))
# spot check an out-of-range transferred row
oor = [r for r in rows.values() if r.get("transferred") and not (subs[r["tmdb_id"]][3] <= r["episode"] <= subs[r["tmdb_id"]][4])]
if oor:
    print("spot out-of-range row: %s" % json.dumps(oor[0], ensure_ascii=False))
