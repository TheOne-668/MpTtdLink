#!/usr/bin/env python3
"""MpTtdLink 2.5.7 通知海报单测（standalone，不连 NAS/MP）。"""
import importlib.util
import os
import sys
import types

path = os.path.join(os.path.dirname(__file__), "..", "__init__.py")
spec = importlib.util.spec_from_file_location("mpttdlink257", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# _media_kind dict 兼容
assert mod._media_kind({"type": "电视剧"}) == "tv"
assert mod._media_kind({"type": "movie"}) == "movie"
assert mod._media_kind({"type": "unknown-x"}) == "unknown"
assert mod._media_kind(types.SimpleNamespace(type="电影")) == "movie"

plugin = object.__new__(mod.MpTtdLink)
plugin._notify_enabled = True
sent = []
plugin.post_message = lambda **kw: sent.append(kw)

# 订阅自带 poster（TMDB 路径形态）→ w342 完整 URL
sub = types.SimpleNamespace(poster="/abc.jpg", type="电视剧",
                            media_source="themoviedb", media_id=123)
assert plugin._notify_poster(sub) == "https://image.tmdb.org/t/p/w342/abc.jpg"
# 完整 URL w500 → w342
assert plugin._notify_poster(poster="https://image.tmdb.org/t/p/w500/x.jpg") \
    == "https://image.tmdb.org/t/p/w342/x.jpg"
# dict 快照 poster
assert plugin._notify_poster({"poster": "/d.jpg", "type": "movie"}) \
    == "https://image.tmdb.org/t/p/w342/d.jpg"
# kind 未知不猜 TMDB（防撞号贴错图）
assert plugin._notify_poster({"type": "?"}, tmdb_id=999) == ""
# 非 http 地址丢弃
assert plugin._notify_poster(poster="ftp://example.com/x.jpg") == "" \
    or plugin._notify_poster(poster="ftp://example.com/x.jpg").startswith("http") is False

# 汇总：单部带图、多部不带
one = [({"tmdb_id": 1, "title": "甲", "kind": "tv", "poster": "/a.jpg"}, "ttd")]
two = one + [({"tmdb_id": 2, "title": "乙", "kind": "tv", "poster": "/b.jpg"}, "mp")]
assert plugin._notify_plans_poster(one) == "https://image.tmdb.org/t/p/w342/a.jpg"
assert plugin._notify_plans_poster(two) == ""
assert plugin._notify_plans_poster([]) == ""

# _notify 带图：image + poster 同传；无图不传 image
plugin._notify("标题", "正文", image="/p.jpg")
assert sent[-1]["image"] == "https://image.tmdb.org/t/p/w342/p.jpg"
assert sent[-1]["poster"] == sent[-1]["image"]
assert sent[-1]["title"] == "标题" and sent[-1]["text"] == "\n正文"  # 标题与正文间空一行
plugin._notify("标题2", "正文2")
assert "image" not in sent[-1] and "poster" not in sent[-1]
# 开关关：不发送
plugin._notify_enabled = False
n = len(sent)
plugin._notify("x", "y", image="/p.jpg")
assert len(sent) == n

print("ALL PASS", mod.MpTtdLink.plugin_version)
