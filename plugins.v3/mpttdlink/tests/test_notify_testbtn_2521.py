#!/usr/bin/env python3
"""MpTtdLink 2.5.21 整合通知测试按钮单测（standalone）。"""
import importlib.util
import os
import sys
import types

stub = types.ModuleType("requests")
stub.request = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no net"))
stub.exceptions = types.SimpleNamespace(RequestException=Exception)
sys.modules.setdefault("requests", stub)

path = os.path.join(os.path.dirname(__file__), "..", "__init__.py")
spec = importlib.util.spec_from_file_location("mpttdlink2521", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from _harness import package_version
assert mod.MpTtdLink.plugin_version == package_version(), mod.MpTtdLink.plugin_version

plugin = mod.MpTtdLink()
plugin._enabled = True
plugin._notify_enabled = True
plugin._notify_switches = {}
plugin._record_action_notice = lambda *a, **k: None
sent = []
plugin.post_message = lambda **kw: sent.append(kw)

res = plugin.api_test_integrated_notify({})
assert res["success"] is True, res
assert res["data"] == {"sent": 5, "total": 5}, res  # 2.5.25 五条样例
assert len(sent) == 5
titles = [m["title"] for m in sent]
assert "开始下载" in titles[0] and "【测试】" in titles[0]
assert "新转存" in titles[1]
assert "新入库" in titles[2]
assert "洗版入库" in titles[3] and "高码提升" in sent[3]["text"]
assert "整理失败" in titles[4] and sent[4].get("buttons")
assert "test-notify" in str(sent[4]["buttons"])
# 2.5.22 标题只出现一次
for m in sent:
    assert m["title"] not in m["text"], m

# 总开关关：不发
plugin._notify_enabled = False
res = plugin.api_test_integrated_notify({})
assert res["success"] is False and len(sent) == 5
# 入库分类关：不发
plugin._notify_enabled = True
plugin._notify_switches = {"ingest": False}
res = plugin.api_test_integrated_notify({})
assert res["success"] is False and len(sent) == 5

# 路由已注册
paths = [r["path"] for r in plugin.get_api()]
assert "/test_integrated_notify" in paths
print("test_notify_testbtn_2521 OK")
