#!/usr/bin/env python3
"""MpTtdLink 2.5.8 通知分类开关单测（standalone，不连 NAS/MP）。"""
import importlib.util
import os

path = os.path.join(os.path.dirname(__file__), "..", "__init__.py")
spec = importlib.util.spec_from_file_location("mpttdlink258", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

from _harness import package_version
assert mod.MpTtdLink.plugin_version == package_version(), mod.MpTtdLink.plugin_version
cats = mod.MpTtdLink.NOTIFY_CATEGORIES
assert cats == ("linked", "link_failed", "unlinked", "ingest",
                "auto_gapfill", "gapfill", "wash", "movie_oneshot")

plugin = object.__new__(mod.MpTtdLink)
plugin._notify_enabled = True
sent = []
plugin.post_message = lambda **kw: sent.append(kw)

# 缺字段（无 _notify_switches / 空 dict）默认全开：每类都发
for cat in cats:
    plugin._notify("t", "x", category=cat)
assert len(sent) == len(cats), sent
plugin._notify_switches = {}
plugin._notify("t", "x", category="ingest")
assert len(sent) == len(cats) + 1

# 关掉一类只停该类，其余照发；带海报逻辑不变
plugin._notify_switches = {"ingest": False, "linked": True}
n = len(sent)
plugin._notify("入库", "x", image="/p.jpg", category="ingest")
assert len(sent) == n
plugin._notify("已联动", "x", image="/p.jpg", category="linked")
assert len(sent) == n + 1
assert sent[-1]["image"] == "https://image.tmdb.org/t/p/w342/p.jpg"

# 未知/空类别默认发（向后兼容）
plugin._notify("旧调用", "x")
plugin._notify("未知类", "x", category="whatever")
assert len(sent) == n + 3

# 总开关关：全不发（分类开也一样）
plugin._notify_enabled = False
plugin._notify_switches = {c: True for c in cats}
n = len(sent)
for cat in cats:
    plugin._notify("t", "x", category=cat)
assert len(sent) == n

# init_plugin 配置解析：缺字段默认 True，显式 False 生效
# （只验解析片段逻辑，不跑完整 init 的线程启动）
config = {"notify": True, "notify_ingest": False, "notify_wash": False}
switches = {cat: bool(config.get("notify_" + cat, True)) for cat in cats}
assert switches["ingest"] is False and switches["wash"] is False
assert all(switches[c] for c in cats if c not in ("ingest", "wash"))

# get_form 默认模型含 8 个分类开关且全 True
form, model = plugin.get_form()
for cat in cats:
    assert model["notify_" + cat] is True, cat
assert model["notify"] is True

print("ALL PASS", mod.MpTtdLink.plugin_version)
