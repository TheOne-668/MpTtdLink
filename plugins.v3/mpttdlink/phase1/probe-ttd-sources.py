#!/usr/bin/env python3
"""Read-only probe: TTD candidates endpoint source distribution per linked subscription.
Reads MP plugindata config for TTD base URL + token in memory only; never prints the token."""
import json, subprocess, urllib.request
from collections import Counter

def psql(sql):
    out = subprocess.run(
        ["docker", "exec", "moviepilot-postgresql-1", "psql", "-U", "moviepilot",
         "-d", "moviepilot", "-t", "-A", "-c", sql],
        capture_output=True, text=True)
    return out.stdout.strip()

cfg = json.loads(psql("SELECT config_data FROM plugininstance WHERE source_plugin_id='MpTtdLink'"))
base = (cfg.get("ttd_base") or cfg.get("ttd_base_url") or cfg.get("base_url") or "").rstrip("/")
token = cfg.get("ttd_token") or cfg.get("token") or ""
print("TTD base:", base, "| token present:", bool(token), "len:", len(token))
if not base or not token:
    print("config keys:", sorted(cfg.keys()))
    raise SystemExit(1)

links = json.loads(psql("SELECT value FROM plugindata WHERE plugin_id='MpTtdLink' AND key='links'"))
print("linked subs:", len(links))

def get(path):
    req = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def as_list(body):
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for k in ("data", "items", "results", "candidates", "records", "list", "subscriptions"):
            v = body.get(k)
            if isinstance(v, list):
                return v
    return []

tot_src = Counter()
tot_url = Counter()
tot_items = 0
tot_eps = 0
for mp_sid, link in sorted(links.items()):
    ttd_id = link.get("ttd_id")
    if not ttd_id:
        continue
    try:
        items = [it for it in as_list(get("/api/media/subscriptions/candidates?subscription_id=%s&status=transferred&limit=100" % ttd_id))
                 if isinstance(it, dict) and it.get("status") == "transferred"]
    except Exception as e:
        print("  sid=%s ttd=%s ERROR %s" % (mp_sid, ttd_id, e))
        continue
    srcs = Counter()
    urls = Counter()
    eps = 0
    for it in items:
        cand = it.get("candidate")
        if not isinstance(cand, dict):
            cand = it.get("candidate_json") or {}
            if isinstance(cand, str):
                try:
                    cand = json.loads(cand)
                except Exception:
                    cand = {}
        srcs[str(cand.get("source"))] += 1
        u = str(cand.get("resource_url") or "")
        dom = u.split("/")[2] if "://" in u else "(none)"
        urls[dom] += 1
        ep = cand.get("episode") or {}
        if isinstance(ep, str):
            try:
                ep = json.loads(ep)
            except Exception:
                ep = {}
        try:
            s = int(ep.get("episode_num"))
            e = int(ep.get("end_episode_num") or s)
            eps += max(0, e - s + 1)
        except (TypeError, ValueError):
            pass
    tot_src.update(srcs)
    tot_url.update(urls)
    tot_items += len(items)
    tot_eps += eps
    print("  sid=%-4s ttd=%-4s items=%-3d eps=%-4d sources=%s urls=%s" % (
        mp_sid, ttd_id, len(items), eps, dict(srcs), dict(urls)))
print("TOTAL items:", tot_items, "expanded eps:", tot_eps)
print("TOTAL candidate.source:", dict(tot_src))
print("TOTAL resource_url domains:", dict(tot_url))
