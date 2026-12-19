#!/usr/bin/env python3
"""MpTtdLink 2.5.13 三项修复单测（standalone，不连 NAS/MP）。

1. 同路径双记录去重：logo.png 双 FID 同大小同 SHA1 -> 保留首条、跳过副本、
   不中止整轮；视频同路径冲突同样只跳过。
2. 下载事实记录：电影 note=[1]+current_priority 只升不降；剧集 note 合并+
   episode_priority 只升不降；电影在途判定（qB 有 hash 才算）。
3. 前端 PlanCard 悬浮窗含音频编码行（源码文本断言，部署时另查 dist）。
"""
import importlib.util
import os
from types import SimpleNamespace

here = os.path.dirname(__file__)
spec = importlib.util.spec_from_file_location(
    "mpttdlink2513", os.path.join(here, "..", "__init__.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from _harness import package_version
assert mod.MpTtdLink.plugin_version == package_version(), mod.MpTtdLink.plugin_version
M = mod.MpTtdLink

# ---- 1. 同路径去重（凡人修仙传 logo.png 实例） ----
logo = "07-国漫/凡人修仙传 (2020) {tmdb=106449}/logo.png"
recs = [
    {"local_path": logo, "size": 179767, "sha1": "FC7E193A"},
    {"local_path": logo, "size": 179767, "sha1": "FC7E193A"},
    {"local_path": "07-国漫/凡人修仙传 (2020) {tmdb=106449}/S01E01.mkv",
     "size": 100, "sha1": "AAA"},
    {"local_path": "07-国漫/凡人修仙传 (2020) {tmdb=106449}/s01e01.MKV",
     "size": 200, "sha1": "BBB"},
    {"local_path": "07-国漫/凡人修仙传 (2020) {tmdb=106449}/S01E02.mkv",
     "size": 100, "sha1": "CCC"},
]
kept, skipped = M._dedupe_same_path_records(recs)
assert len(kept) == 3, kept
assert len(skipped) == 2, skipped
assert skipped[0]["non_video"] is True and "重复副本" in skipped[0]["reason"]
assert skipped[1]["non_video"] is False and "冲突副本" in skipped[1]["reason"]
# 路径比较键：大小写/首尾点空格归一
assert M._norm_local_path_key(" A /B.PNG ") == "a/b.png"
assert M._norm_local_path_key("./a//b.mkv") == "a/b.mkv"

# 冲突告警挑选：冲突类+非视频，按路径去重
alerts = M._share_conflict_alerts([
    {"file_name": "logo.png", "error_msg": "本地路径冲突"},
    {"file_name": "logo.png", "error_msg": "本地路径冲突"},
    {"file_name": "S01E01.mkv", "error_msg": "网络超时"},
    {"file_name": "S01E02.mkv", "error_msg": "路径冲突：目标已存在"},
])
assert [a["path"] for a in alerts] == ["logo.png", "S01E02.mkv"], alerts

# ---- 2. 下载事实 ----
plugin = object.__new__(M)
sub = SimpleNamespace(note=[], current_priority=0, episode_priority={})
updates = []
class FakeOper:
    def get(self, sid):
        return sub
    def update(self, sid, payload):
        updates.append((sid, payload))
        for k, v in payload.items():
            setattr(sub, k, v)
        return sub
mod.SubscribeOper = FakeOper
plugin._get_subscribe = lambda sid: sub

assert plugin._record_mp_download_facts(811, True, [0], 90, "巫山云雨")
assert sub.note == [1] and sub.current_priority == 90, vars(sub)
# 只升不降：低优先级不覆盖
assert plugin._record_mp_download_facts(811, True, [0], 80, "巫山云雨")
assert sub.current_priority == 90
# 剧集：note 合并 + episode_priority 只升不降
sub.note = [1, 2]
sub.episode_priority = {"1": 95, "2": 90}
assert plugin._record_mp_download_facts(408, False, [2, 3], 92, "凡人修仙传")
assert sub.note == [1, 2, 3], sub.note
assert sub.episode_priority == {"1": 95, "2": 92, "3": 92}, sub.episode_priority
# sid 非法不写
assert plugin._record_mp_download_facts(None, True, [0], 90, "x") is False
assert plugin._record_mp_download_facts("bad", True, [0], 90, "x") is False

# 电影在途：无 tmdb / qB 查不到不误拦
assert plugin._movie_download_inflight(None) is False
assert plugin._movie_download_inflight(0) is False
assert plugin._movie_download_inflight("bad") is False

# ---- 3. 前端悬浮音频编码 ----
vue_path = os.path.join(here, "PlanCard.vue")
if os.path.exists(vue_path):
    vue = open(vue_path, encoding="utf-8").read()
    assert vue.count("push('音频编码', res.audio_encode)") == 2
    assert "function mpTipNodes" in vue and "function ttdTipNodes" in vue

print("test_fixes_2513 OK")
