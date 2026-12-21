"""Probe (read-only, runs ON the NAS): expected Emby episode counts per TV subscription.
Reads the Emby apikey from MP PG into memory only; never prints it.
Usage: ugreen-ssh.sh 'python3 -' < probe-emby.py
"""
import json
import subprocess
import urllib.parse
import urllib.request


def psql(sql):
    out = subprocess.run(
        ["docker", "exec", "moviepilot-postgresql-1", "psql", "-U", "moviepilot",
         "-d", "moviepilot", "-t", "-A", "-F", "\t", "-c", sql],
        capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return out.stdout.strip()


# 1. Emby host + apikey (memory only, never printed)
row = psql("SELECT value->0->'config'->>'host', value->0->'config'->>'apikey' "
           "FROM systemconfig WHERE key='MediaServers';").split("\t")
host, apikey = row[0], row[1]
assert host and apikey, "no emby host/apikey"
# host.docker.internal only resolves inside the MP container; from the NAS host use LAN IP.
host = host.replace("host.docker.internal", "192.168.31.107")
print(f"Emby host: {host} (apikey present, len={len(apikey)})")

# 2. TV subscriptions
subs = []
for line in psql("SELECT id, name, season, start_episode, total_episode, media_id, "
                 "COALESCE(year::text,'') FROM subscribe WHERE type='电视剧' ORDER BY id;").splitlines():
    parts = line.split("\t")
    subs.append({"sid": int(parts[0]), "name": parts[1], "season": int(parts[2] or 1),
                 "start": int(parts[3] or 1), "total": int(parts[4] or 0),
                 "tmdb": parts[5], "year": parts[6] or None})
print(f"TV subscriptions: {len(subs)}")


def emby_get(path, params):
    params = dict(params)
    params["api_key"] = apikey
    url = host.rstrip("/") + "/" + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


print(f"{'sid':>4} {'title':<12} {'S':>2} {'range':>9} {'emby_in_range':>13} {'emby_total':>10} {'msitem':>6}  series_id")
total_range = 0
total_in_range = 0
for s in subs:
    start = max(s["start"], 1)
    total = s["total"]
    total_range += max(total - start + 1, 0)
    # series lookup by exact name + year
    items = emby_get("emby/Items", {"IncludeItemTypes": "Series", "SearchTerm": s["name"],
                                     "Fields": "ProductionYear", "Recursive": "true", "Limit": 10})
    series_id = None
    for it in items.get("Items", []):
        if it.get("Name") == s["name"]:
            if s["year"] is None or str(it.get("ProductionYear")) == str(s["year"]):
                series_id = it.get("Id")
                break
    if series_id is None:
        print(f"{s['sid']:>4} {s['name']:<12} {s['season']:>2} {start}-{total:>4}  NOT-FOUND")
        continue
    eps = emby_get(f"emby/Shows/{series_id}/Episodes",
                   {"Season": s["season"], "IsMissing": "false"})
    distinct = set()
    for it in eps.get("Items", []):
        sn = it.get("ParentIndexNumber")
        ix = it.get("IndexNumber")
        ix_end = it.get("IndexNumberEnd") or ix
        if sn is None or ix is None:
            continue
        for n in range(int(ix), int(ix_end) + 1):
            distinct.add((int(sn), n))
    in_range = sorted(n for (sn, n) in distinct if sn == s["season"] and start <= n <= total)
    total_in_range += len(in_range)
    # mediaserveritem cross-check
    ms = psql(f"SELECT seasoninfo FROM mediaserveritem WHERE server='TheOne（New）' "
              f"AND media_source='themoviedb' AND media_id='{s['tmdb']}';")
    ms_eps = set()
    for line in ms.splitlines():
        if not line.strip():
            continue
        try:
            info = json.loads(line)
        except Exception:
            continue
        for _season, eps_list in (info or {}).items():
            if int(_season) == s["season"]:
                ms_eps.update(int(e) for e in eps_list)
    print(f"{s['sid']:>4} {s['name']:<12} {s['season']:>2} {start}-{total:>4} "
          f"{len(in_range):>13} {len(distinct):>10} {len(ms_eps):>6}  {series_id} "
          f"missing_in_range={[n for n in range(start, total + 1) if n not in set(in_range)][:8]}")
print(f"TOTAL target-range rows (start=0 as 1): {total_range}, in Emby: {total_in_range}")
