#!/usr/bin/env python3
"""Read-only status check for DiceSandbox bet_lab / bet_shadow_runs (no params)."""
import json, subprocess

def psql(sql):
    out = subprocess.run(
        ["docker", "exec", "moviepilot-postgresql-1", "psql", "-U", "moviepilot",
         "-d", "moviepilot", "-t", "-A", "-c", sql],
        capture_output=True, text=True)
    return out.stdout.strip()

for key in ("bet_lab", "bet_shadow_runs"):
    raw = psql("SELECT value FROM plugindata WHERE plugin_id='DiceSandbox' AND key='%s'" % key)
    if not raw:
        print(key, "EMPTY")
        continue
    try:
        d = json.loads(raw)
    except Exception as e:
        print(key, "UNPARSEABLE", e)
        continue
    print("=== %s (%s, %d bytes) ===" % (key, type(d).__name__, len(raw)))
    if isinstance(d, dict):
        print("top keys:", list(d.keys())[:15])
        # print any timestamp-ish leaf values (last run / updated)
        def walk(o, path=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, path + "/" + str(k))
            elif isinstance(o, list):
                for i, v in enumerate(o[-2:]):
                    walk(v, path + "[%d]" % (len(o) - 2 + i))
            elif isinstance(o, str) and ("2026-12" in o or "T10:" in o or "T09:" in o):
                print("  ts", path, "=", o)
        walk(d)
    elif isinstance(d, list):
        print("len:", len(d))
        print("last item:", json.dumps(d[-1], ensure_ascii=False)[:300])
