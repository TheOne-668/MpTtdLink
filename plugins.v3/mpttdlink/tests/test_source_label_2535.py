#!/usr/bin/env python3
"""2.5.35 来源标注：监控落点优先于候选/联动；标题空行。"""
import importlib.util, os, sys, types
stub = types.ModuleType("requests")
stub.request = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no net"))
stub.exceptions = types.SimpleNamespace(RequestException=Exception)
sys.modules.setdefault("requests", stub)
path = os.path.join(os.path.dirname(__file__), "..", "__init__.py")
spec = importlib.util.spec_from_file_location("mpttdlink2535", path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
L = mod.MpTtdLink._integrated_source_label
info = {"path_kind": "ttd115"}
# 光阴之外实证：候选 hdhive + 有联动 sid，但落点监控目录
assert L(info, {"cand_source": "hdhive"}, {"source_path": "02-监控转存-频道- TTD/光阴之外 (2025) {tmdbid=281233}/Season 01"}, {}, 439) == "TTD·115网盘整理（频道监控 · Re0）"
# 快照回溯 org_source_path 同样判监控
assert L(info, {"cand_source": "hdhive", "org_source_path": "02-监控转存-频道- TTD/x"}, {}, {}, 439) == "TTD·115网盘整理（频道监控 · Re0）"
# 斗破实证：主动订阅落链接转存仍标主动订阅
assert L(info, {"cand_source": "hdhive"}, {"source_path": "01-链接转存-机器人🤖-TTD/x"}, {}, 440) == "TTD·115网盘整理（TTD搜索 · Re0）"
# 无候选手动链接
assert L(info, {}, {"source_path": "01-链接转存-机器人🤖-TTD/x"}, {}, None) == "TTD·115网盘整理（手动链接）"
# 频道名优先
assert L(info, {"channel_title": "QukanMovie", "cand_source": "hdhive"}, {"source_path": "02-监控转存-频道- TTD/x"}, {}, 1) == "TTD·115网盘整理（频道监控 · Re0）"
print("ALL PASS", mod.MpTtdLink.plugin_version)
