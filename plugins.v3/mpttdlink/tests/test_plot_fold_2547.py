import importlib.util, sys, types, os
stub=types.ModuleType("requests"); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError("no net")); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault("requests",stub)
spec=importlib.util.spec_from_file_location("m",os.path.join(os.path.dirname(__file__),"..","__init__.py")); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
obj=m.MpTtdLink.__new__(m.MpTtdLink)
obj._notify_enabled=True; obj._notify_switches={}
sent={}
obj.post_message=lambda **kw: sent.update(kw)
plot=m.MpTtdLink._integrated_plot_line("剧情<测试>&内容")
assert obj._notify("🎬《测试》(2026)\n新入库电影", "📡 来源：TTD·115网盘整理（TTD搜索）\n"+plot)
assert sent.get("parse_mode")=="HTML", sent
assert "<blockquote expandable>📝 剧情：剧情&lt;测试&gt;&amp;内容</blockquote>" in sent["text"], sent["text"]
assert "**>" not in sent["text"]
# 无剧情不切 HTML
sent.clear(); assert obj._notify("标题","普通正文 (2022)")
assert "parse_mode" not in sent, sent
print("ALL PASS", m.MpTtdLink.plugin_version)
