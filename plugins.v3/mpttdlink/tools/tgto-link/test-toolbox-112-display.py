"""离线验证工具箱 v1.0.12 展示修复（变基自 NAS 1.0.11）：
1. 帮助文字精简：action + 高级 5 字段 help 各 1-2 行，字段名/默认值/选项不动；
2. 剧集详情卡加图：顶部 image（posters["tmdb"]），无图首字占位、不写“暂无海报”；
3. 结果页去重：黄色提示条、对账说明、定时计划说明各只留一句关键句，旧长文案消失；
4. 红线：Re0 gate 等后端逻辑与 run() 分发一字未动，dry_run 默认仍 True。
用仿真数据喂 _build_ui / _poster_card，并与 /tmp/toolbox-nas-1011.py 基线逐项比对。
不调任何线上接口。"""
import importlib.util
import inspect
import json
import sqlite3
import time
from pathlib import Path

NEW = "/home/hatch/workspace/tgto-link/mp-ttd-toolbox.py"
OLD = "/tmp/toolbox-nas-1011.py"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


new = load(NEW, "toolbox112")
old = load(OLD, "toolbox1011")

fails = []


def check(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


# ---- 0. 版本 ----
check("manifest version 1.0.12",
      new.PLUGIN_MANIFEST["version"] == "1.0.12")
check("旧版基线是 1.0.11", old.PLUGIN_MANIFEST["version"] == "1.0.11")

# ---- 1. 帮助文字：新 help 短、旧 help 消失；字段名/默认值/选项不动 ----
new_inputs = {i["name"]: i for i in new.PLUGIN_MANIFEST["inputs"]}
old_inputs = {i["name"]: i for i in old.PLUGIN_MANIFEST["inputs"]}
check("输入字段集合不变",
      set(new_inputs) == set(old_inputs))
for name in new_inputs:
    for key in ("label", "type", "default", "options", "placeholder", "min", "max"):
        if key in old_inputs[name] or key in new_inputs[name]:
            check("字段 %s 的 %s 不变" % (name, key),
                  new_inputs[name].get(key) == old_inputs[name].get(key))
HELP_FIELDS = ["action", "target_provider", "max_points",
               "sources_override", "re0_max_points", "re0_gate_enabled"]
for name in HELP_FIELDS:
    h = new_inputs[name]["help"]
    old_h = old_inputs[name]["help"]
    check("help[%s] 变短：%d→%d 字" % (name, len(old_h), len(h)),
          len(h) < len(old_h))
    if name == "action":
        # action 要说清四个选项，用 4 个短分句；任务要求是 1-2 行（按字数算），
        # 不是 1-2 句：72 字约 1-2 行，旧 174 字是 3 行。
        check("help[action] 1-2 行（≤90 字）", len(h) <= 90)
    else:
        check("help[%s] 只有 1-2 句（句号≤2）" % name, h.count("。") <= 2)
    check("help[%s] 不含旧长文案" % name, h != old_h)
print("新 action help:", new_inputs["action"]["help"])
for name in HELP_FIELDS[1:]:
    print("新 %s help: %s" % (name, new_inputs[name]["help"]))
# action 四个选项含义都在新 help 里
ah = new_inputs["action"]["help"]
check("action help 说清四个选项",
      all(k in ah for k in ("只对账", "补搜缺集", "检查到期", "Re0 解锁")))
# 其他字段 help 一字未动
for name in new_inputs:
    if name not in HELP_FIELDS:
        check("help[%s] 未动（非本次范围）" % name,
              new_inputs[name].get("help") == old_inputs[name].get("help"))
check("dry_run 默认仍 True",
      new_inputs["dry_run"]["default"] is True)
check("ttd_token 字段名未改", "ttd_token" in new_inputs)

# ---- 2. 详情卡加图 ----
posters = {"tmdb": {123456: "https://image.tmdb.org/t/p/w342/abc.jpg"}, "sub": {}}
details = [
    {"title": "仙逆", "tmdb_id": 123456, "season": 1,
     "missing": list(range(170, 201)), "ttd_subscription": "existing",
     "next_check": "12:31", "searches": []},
    {"title": "无海报剧", "tmdb_id": 999999, "season": 2,
     "missing": [1, 2, 3], "ttd_subscription": "missing",
     "next_check": "13:00", "searches": []},
]
root = Path("/tmp/tb112")
(data_dir := root / "toolbox" / "plugins" / "mp-ttd-link-toolbox" / "data").mkdir(
    parents=True, exist_ok=True)
(root / "hdhive-daily-ledger.json").write_text(
    json.dumps({"date": time.strftime("%Y-%m-%d"), "total": 0, "limit": 100,
                "transfers": []}), encoding="utf-8")
# 定时计划夹具：_read_schedules 读 data_dir 上两级 .schedules.json
# （data_dir 为 …/toolbox/plugins/mp-ttd-link-toolbox/data 时，
#  即 …/toolbox/plugins/.schedules.json）；没有它时“定时计划说明”不渲染，
# 去重检查覆盖不到。
(root / "toolbox" / "plugins" / ".schedules.json").write_text(json.dumps(
    {"schedules": [{"plugin_id": "mp-ttd-link-toolbox", "name": "每天对账",
                    "cron": "0 9 * * *", "enabled": True,
                    "params": {"action": "reconcile", "dry_run": True},
                    "last_triggered_at": 1765000000,
                    "last_status": "success"}]}), encoding="utf-8")
db = root / "media_discovery.db"
if db.exists():
    db.unlink()
con = sqlite3.connect(db)
con.execute("CREATE TABLE media_subscription_items (id INTEGER PRIMARY KEY, "
            "subscription_id INTEGER, item_key TEXT, run_id INTEGER, provider TEXT, "
            "slug TEXT, title TEXT, status TEXT, candidate_json TEXT, "
            "first_seen_at TEXT, last_seen_at TEXT, transferred_at TEXT)")
con.execute("INSERT INTO media_subscription_items "
            "(title, status, provider, transferred_at, candidate_json) "
            "VALUES ('一念永恒 (2020)', 'transferred', '115', "
            "'2026-12-05T09:31:08+00:00', ?)",
            (json.dumps({"episode": {"episode_num": 1, "end_episode_num": 169,
                                     "season_num": 1},
                         "source": "hdhive", "is_unlocked": True,
                         "unlock_points": 0, "points_known": True}),))
con.commit()
con.close()
recent = new._read_recent_transfers(data_dir)

result = {
    "action": "reconcile", "dry_run": True, "max_points": 10,
    "mp_tv_active": 16, "mp_with_missing": 2, "missing_episodes_total": 34,
    "ttd_subscriptions_existing": 17, "ttd_subscriptions_created": 0,
    "ttd_subscriptions_planned": 0, "details": details,
    "not_monitored": [], "linked_disabled": [],
    "failures": [], "unknown_503": [], "notes": [],
    "hdhive_today": {"available": True, "total": 0, "limit": 100,
                     "paid": [], "paid_total": 0, "enforced": False},
    "wash_today": {"available": True, "total": 0, "by_title": [], "latest": []},
    "recent_transfers": recent,
}
comps = new._build_ui(result, data_dir, posters)
uitext = json.dumps(comps, ensure_ascii=False)


def find_group(label_sub):
    for c in comps:
        if isinstance(c, dict) and c.get("type") == "group" \
                and label_sub in str(c.get("label")):
            return c
    return None


grp = find_group("剧集详情")
check("剧集详情组存在", grp is not None)
cards = (grp or {}).get("children") or []
check("详情卡 2 张", len(cards) == 2)
if len(cards) == 2:
    first = (cards[0].get("children") or [])[0]
    check("有图详情卡顶部是 image",
          first.get("type") == "image"
          and first.get("src") == "https://image.tmdb.org/t/p/w342/abc.jpg")
    check("有图详情卡 image 带 alt=剧名", first.get("alt") == "仙逆")
    second = (cards[1].get("children") or [])[0]
    check("无图详情卡顶部是首字占位（不是 image）",
          second.get("type") == "text" and second.get("text") == "无")
    check("详情卡无图不写“暂无海报”", "暂无海报" not in uitext)
    check("详情卡仍有缺集数/下次检查",
          "缺 31 集" in uitext and "下次检查 12:31" in uitext)
    check("详情卡不再是纯文字（详情组内含 1 张 image）",
          json.dumps(grp, ensure_ascii=False).count('"image"') == 1)

# ---- 3. 结果页去重：旧长文案消失，新短句只出现一次 ----
OLD_LINES = [
    "这是试运行，只汇报、没真写。确认没问题后，关掉「试运行」再跑一次。",
    "对账只看不写：没建任何订阅、没调用任何搜索。切到「补搜缺集」才会建订阅并搜索。",
    "注意：定时计划用的不是表单上保存的设置，两个计划各用各的参数；改表单不会影响计划。",
]
for line in OLD_LINES:
    check("旧长文案已删：%s…" % line[:12], line not in uitext)
# backfill dry_run 下黄色提示条也只有一句（不与结论句重复说“试运行只汇报”两遍）。
# 注意：reconcile 本身只读，黄色提示条只在 backfill/run_due 试运行时出现，
# 所以新黄条文案要在 backfill 结果里查，不在 reconcile 结果里。
result_bf = dict(result, action="backfill")
comps_bf = new._build_ui(result_bf, data_dir, posters)
text_bf = json.dumps(comps_bf, ensure_ascii=False)
check("新试运行提示条一句",
      "试运行：只汇报、没真写；确认无误后关掉「试运行」再跑一次。" in text_bf)
check("新对账说明一句",
      "对账只看不写：没建订阅、没搜资源。" in uitext)
check("新定时计划说明一句",
      "定时计划各用各的参数，改表单不会影响计划；两个计划错开 15 分钟，免得撞车。" in uitext)
check("backfill 试运行结论句仍为“补搜试运行完成”",
      "补搜试运行完成" in text_bf)
check("backfill 黄条只出现一次",
      text_bf.count("试运行：只汇报、没真写") == 1)
check("“只看不写”在 reconcile 结果里只出现一次",
      uitext.count("只看不写") == 1)
check("“各用各的参数”只出现一次",
      uitext.count("各用各的参数") == 1)

# ---- 4. 旧功能回归：海报墙 / 最近转存 / 协议上限 ----
wall_n = None
for c in comps:
    if isinstance(c, dict) and c.get("type") == "grid" and c.get("columns") == 4:
        wall_n = len(c.get("children") or [])
check("海报墙 2 张（本次 2 部缺集剧）", wall_n == 2)
check("最近转存区存在", "最近转存" in uitext)
count, depth = new._count_components(comps)
size = len(json.dumps({"ui": comps}, ensure_ascii=False).encode())
print("ui components:", count, "depth:", depth, "bytes:", size)
check("组件 ≤200", count <= 200)
check("嵌套 ≤8", depth <= 8)
check("结果远小于 1 MiB", size <= 1024 * 1024)

# ---- 5. 红线：gate 逻辑与 run() 分发源码一字未动 ----
GATE_FUNCS = ["_re0_gate", "_re0_load_state", "_re0_save_state",
              "_re0_seed_cursor", "_re0_fetch_page", "_re0_parse_posts",
              "_re0_parse_episodes", "_re0_title_tmdb", "_re0_mp_index",
              "_re0_ledger_check", "_re0_proxy", "_re0_clean_text",
              "run", "_run_due", "_mp_missing", "_classify_not_monitored"]
for fn in GATE_FUNCS:
    check("后端 %s 源码未动" % fn,
          inspect.getsource(getattr(new, fn)) == inspect.getsource(getattr(old, fn)))
check("re0_max_points 默认仍 4",
      new_inputs["re0_max_points"]["default"] == 4)
check("re0_gate_enabled 默认仍 True",
      new_inputs["re0_gate_enabled"]["default"] is True)

print("ALL PASS" if not fails else "FAILED: %s" % fails)
raise SystemExit(1 if fails else 0)
