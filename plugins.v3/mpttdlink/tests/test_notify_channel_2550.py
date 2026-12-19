import importlib.util, sys, types, os, enum
stub=types.ModuleType("requests"); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError("no net")); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault("requests",stub)
# stub app.schemas.types
class NC(enum.Enum):
    Telegram="Telegram"; AppPush="AppPush"; WebPush="WebPush"; Web="Web"
class SCK(enum.Enum):
    Notifications="Notifications"
for name in ["app","app.schemas","app.schemas.types"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["app.schemas.types"].NotificationChannel=NC
sys.modules["app.schemas.types"].SystemConfigKey=SCK
spec=importlib.util.spec_from_file_location("m",os.path.join(os.path.dirname(__file__),"..","__init__.py")); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
obj=m.MpTtdLink.__new__(m.MpTtdLink); obj._notify_enabled=True; obj._notify_switches={}
sent=[]; obj.post_message=lambda **kw: sent.append(kw)
obj.systemconfig=types.SimpleNamespace(get=lambda k: [
 {"type":"telegram","enabled":True},{"type":"apppush","enabled":True},
 {"type":"webpush","enabled":True},{"type":"web","enabled":False}])
plot=m.MpTtdLink._integrated_plot_line("剧情<测试>&内容")
assert obj._notify("🎬《测试》(2026)\n新入库电影","📡 来源：TTD\n"+plot)
assert len(sent)==3, sent
tg=[x for x in sent if x.get("channel")==NC.Telegram][0]
assert tg.get("parse_mode")=="HTML" and "<blockquote expandable>" in tg["text"], tg
for ch in (NC.AppPush, NC.WebPush):
    x=[y for y in sent if y.get("channel")==ch][0]
    assert "parse_mode" not in x and "<blockquote" not in x["text"] and "**>" not in x["text"] and "📝 剧情：剧情<测试>&内容" in x["text"], x
# directed non-TG plain, TG html
sent.clear(); assert obj._notify("t","正文\n"+plot,channel=NC.AppPush,userid="1")
assert len(sent)==1 and "<blockquote" not in sent[0]["text"]
sent.clear(); assert obj._notify("t","正文\n"+plot,channel=NC.Telegram,userid="1")
assert sent[0].get("parse_mode")=="HTML"
# no plot single broadcast unchanged
sent.clear(); assert obj._notify("t","普通正文")
assert len(sent)==1 and "channel" not in sent[0] and "parse_mode" not in sent[0]
print("ALL PASS", m.MpTtdLink.plugin_version)
