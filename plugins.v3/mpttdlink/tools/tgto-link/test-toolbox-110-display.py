"""离线验证工具箱 v1.0.10 展示功能（变基自 NAS 1.0.8）：MP 海报接通（w342）、
剧集详情卡、最近转存明细、海报墙 8 张。
用仿真数据喂 _build_ui / _poster_card / _mp_poster_maps，并用本地 SQLite
夹具验证 _read_recent_transfers 的解析。不调任何线上接口。"""
import importlib.util
import json
import sqlite3
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "toolbox110", "/home/hatch/workspace/tgto-link/mp-ttd-toolbox.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# ---- 1. MP 海报映射：MP 订阅列表形态（tmdbid 常为 None，身份在 media_id）----
mp_subs = [
    {"id": 13, "name": "仙逆", "tmdbid": None, "media_source": "themoviedb",
     "media_id": 123456, "state": "R",
     "poster": "https://image.tmdb.org/t/p/w500/zlJ4dqSnoraUSB821BZEGUcveP9.jpg"},
    {"id": 429, "name": "吞噬星空", "tmdbid": None, "media_source": "themoviedb",
     "media_id": 789, "state": "R",
     "poster": "/dShQsQFLSivwCIRjC7crsnznPXY.jpg"},
    {"id": 999, "name": "无海报剧", "tmdbid": None, "media_source": "themoviedb",
     "media_id": 555, "state": "R", "poster": ""},
]
posters = mod._mp_poster_maps(mp_subs)
print("mp posters:", posters)
assert posters[123456] == "https://image.tmdb.org/t/p/w342/zlJ4dqSnoraUSB821BZEGUcveP9.jpg", "w500→w342"
assert posters[789] == "https://image.tmdb.org/t/p/w342/dShQsQFLSivwCIRjC7crsnznPXY.jpg", "相对路径补全"
assert 555 not in posters, "空 poster 不进映射"

# ---- 2. 海报卡：有图上图，无图首字占位（1.0.8 起不写“暂无海报”）+ 下次检查 ----
d = {"title": "仙逆", "tmdb_id": 123456, "season": 1,
     "missing": list(range(170, 201)), "ttd_subscription": "existing",
     "next_check": "12:31"}
card = mod._poster_card(d, posters.get(123456))
ctext = json.dumps(card, ensure_ascii=False)
assert '"image"' in ctext and "w342" in ctext, "有图上图"
assert "下次检查 12:31" in ctext, "海报卡有下次检查"
card2 = mod._poster_card(d, None)
ctext2 = json.dumps(card2, ensure_ascii=False)
assert "暂无海报" not in ctext2, "1.0.8 起无图不写暂无海报"
assert "下次检查 12:31" in ctext2, "无图占位仍有下次检查"
print("poster card OK")

# ---- 3. 最近转存：SQLite 夹具 ----
root = Path("/tmp/tb110")
(data_dir := root / "data").mkdir(parents=True, exist_ok=True)
(root / "hdhive-daily-ledger.json").write_text(
    json.dumps({"date": time.strftime("%Y-%m-%d"), "total": 0, "limit": 100,
                "transfers": []}), encoding="utf-8")
db = root / "media_discovery.db"
if db.exists():
    db.unlink()
con = sqlite3.connect(db)
con.execute("CREATE TABLE media_subscription_items (id INTEGER PRIMARY KEY, "
            "subscription_id INTEGER, item_key TEXT, run_id INTEGER, provider TEXT, "
            "slug TEXT, title TEXT, status TEXT, candidate_json TEXT, "
            "first_seen_at TEXT, last_seen_at TEXT, transferred_at TEXT)")
rows = [
    ("一念永恒 (2020)", "2026-12-05T09:31:08+00:00",
     {"episode": {"episode_num": 1, "end_episode_num": 169, "season_num": 1},
      "source": "hdhive", "is_unlocked": True, "unlock_points": 0, "points_known": True}),
    ("师兄啊师兄 (2023)", "2026-12-05T03:15:46+00:00",
     {"episode": json.dumps({"episode_num": 164, "end_episode_num": None, "season_num": 1}),
      "source": "hdhive", "is_unlocked": False, "unlock_points": 4, "points_known": True}),
    ("沧元图 (2023)", "2026-12-04T10:00:00+00:00",
     {"episode": {"episode_num": 1, "end_episode_num": 106, "season_num": 1},
      "source": "115", "is_unlocked": True, "unlock_points": 0, "points_known": True}),
]
for t, tat, cj in rows:
    con.execute("INSERT INTO media_subscription_items "
                "(title, status, provider, transferred_at, candidate_json) "
                "VALUES (?, 'transferred', '115', ?, ?)",
                (t, tat, json.dumps(cj, ensure_ascii=False)))
con.commit()
con.close()
recent = mod._read_recent_transfers(data_dir)
print("recent:", json.dumps(recent, ensure_ascii=False))
assert recent["available"] and len(recent["rows"]) == 3, "读到 3 条"
assert recent["rows"][0]["eps"] == "S01E01-E169", "包范围写法"
assert recent["rows"][0]["points"] == "0 分（已解锁）", "已解锁 0 分"
assert recent["rows"][0]["source"] == "订阅（Re0）", "来源 Re0"
assert recent["rows"][1]["eps"] == "S01E164", "单集写法（episode 是 JSON 字符串）"
assert recent["rows"][1]["points"] == "4 分", "付费积分"
assert recent["rows"][2]["source"] == "订阅（115）", "来源 115"
print("recent transfers OK")

# ---- 4. _build_ui：reconcile 结果（含 13 部缺集）----
details = []
names = ["吞噬星空", "仙逆", "现在就出发", "逆天邪神", "遮天", "沧元图",
         "一念永恒", "凡人修仙传", "逆天至尊", "择日飞升", "一斩苍穹",
         "武神主宰", "光阴之外"]
for i, name in enumerate(names):
    n = [48, 31, 17, 16, 16, 15, 13, 8, 8, 7, 6, 6, 1][i]
    details.append({"title": name, "tmdb_id": 1000 + i, "season": 1,
                    "missing": list(range(1, n + 1)),
                    "ttd_subscription": "existing", "next_check": "12:30",
                    "searches": []})
result = {
    "action": "reconcile", "dry_run": True, "max_points": 10,
    "mp_tv_active": 16, "mp_with_missing": 13, "missing_episodes_total": 192,
    "ttd_subscriptions_existing": 17, "ttd_subscriptions_created": 0,
    "ttd_subscriptions_planned": 0, "details": details,
    "not_monitored": [], "linked_disabled": [{"title": "完美世界"}],
    "failures": [], "unknown_503": [], "notes": [],
    "hdhive_today": {"available": True, "total": 0, "limit": 100,
                     "paid": [], "paid_total": 0, "enforced": False},
    "wash_today": {"available": True, "total": 0, "by_title": [], "latest": []},
    "recent_transfers": recent,
}
comps = mod._build_ui(result, data_dir, {"tmdb": posters, "sub": {}})
uitext = json.dumps(comps, ensure_ascii=False)
count, depth = mod._count_components(comps)
print("ui components:", count, "depth:", depth, "bytes:", len(uitext.encode()))
# 海报墙格子数：找 columns=4 的 grid
wall_n = None
for c in comps:
    if isinstance(c, dict) and c.get("type") == "grid" and c.get("columns") == 4:
        wall_n = len(c.get("children") or [])
checks = {
    "海报墙 8 张（_UI_MAX_POSTERS=8）": wall_n == 8,
    "剧集详情组存在": "剧集详情（缺得最多的 3 部）" in uitext,
    "详情卡有缺集数（1.0.8 版 _missing_text 从 1 起连缺只写总数）": "缺 48 集" in uitext,
    "详情卡有下次检查": "下次检查 12:30" in uitext,
    "最近转存区存在": "最近转存" in uitext,
    "最近转存表有来源列": "订阅（Re0）" in uitext,
    "最近转存口径说明": "115 频道监控的转存没有按集记录" in uitext,
    "组件 ≤200": count <= 200,
    "嵌套 ≤8": depth <= 8,
    "结果 ≤1MiB": len(json.dumps({"ui": comps}, ensure_ascii=False).encode()) <= 1024 * 1024,
}
for k, v in checks.items():
    print(("PASS " if v else "FAIL ") + k)
print("ALL PASS" if all(checks.values()) else "SOME FAILED")
