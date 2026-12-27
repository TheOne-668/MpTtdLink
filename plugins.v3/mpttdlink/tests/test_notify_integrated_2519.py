#!/usr/bin/env python3
"""整合通知现行口径回归（standalone，不连 NAS/MP/TTD）。

原 2.5.19 草稿单测针对未上线的 _download_notify_payload 等函数名，
整合通知实际以 2.5.20-2.5.22 的 _integrated_* 实现上线，下载/转存
不设独立 notify 分类（由 integrated_notify 总开关 + ingest 分类管）。
2.5.27 审计修复时按现行口径重写本文件，细粒度行为由
test_integrated_notify_2520 / _2522 覆盖。
"""
import importlib.util
import os
import sys
import types

stub = types.ModuleType("requests")
stub.request = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no net"))
stub.exceptions = types.SimpleNamespace(RequestException=Exception)
sys.modules.setdefault("requests", stub)

path = os.path.join(os.path.dirname(__file__), "..", "__init__.py")
spec = importlib.util.spec_from_file_location("mpttdlink2519", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from _harness import package_version
assert mod.MpTtdLink.plugin_version == package_version(), mod.MpTtdLink.plugin_version
# 现行分类：9 类（含 Phase 2C 独立 alert 告警开关），无 download/transfer 独立分类
assert mod.MpTtdLink.NOTIFY_CATEGORIES == (
    "linked", "link_failed", "unlinked", "ingest",
    "auto_gapfill", "gapfill", "wash", "movie_oneshot", "alert")
# 整合通知默认开（2.5.68 发包默认，哥哥定）
assert mod.MpTtdLink._integrated_notify is True

plugin = mod.MpTtdLink()
plugin._data = {}
plugin._enabled = True
plugin._notify_enabled = True
plugin._notify_switches = {}
plugin._record_action_notice = lambda *a, **k: None
sent = []
plugin.post_message = lambda **kw: sent.append(kw)

form, model = plugin.get_form()
assert model["integrated_notify"] is True
assert model["notify_ingest"] is True
assert "notify_download" not in model and "notify_transfer" not in model

# 测试样例五条：下载/转存/新入库/洗版入库/整理失败，标题只出现一次
res = plugin.api_test_integrated_notify({})
assert res["success"] is True and res["data"] == {"sent": 5, "total": 5}, res
titles = [m["title"] for m in sent]
for needle, title in zip(
        ("开始下载", "新转存", "新入库", "洗版入库", "整理失败"), titles):
    assert needle in title and "【测试】" in title, title
for m in sent:
    assert m["title"] not in m["text"], m

print("ALL PASS", mod.MpTtdLink.plugin_version, "sent", len(sent))
