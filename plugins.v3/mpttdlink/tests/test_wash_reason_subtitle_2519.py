# -*- coding: utf-8 -*-
"""2.5.19：洗版原因推导须读副标题高码标记（《你是我的眼》实例）。

新版标题无高码字样、副标题带「[高码率版本]」，旧版 CMCTV 非高码，
同为 WEB-DL 2160p、体积仅大 14.3%（未到 30% 大小门槛）：
原因应为「高码提升」，不是「大小提升」。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin, new_plugin  # noqa: E402

GB = 1024 ** 3


def _reason(tdesc, old_desc=""):
    plugin = new_plugin(load_plugin())
    prior = {("123", "S01", "E01-E32"): [{
        "date": "2026-12-16 02:43:00",
        "torrent_name": "You Are My Eyes 2015 WEB-DL 4k H265 AAC-CMCTV",
        "torrent_description": old_desc,
        "size": int(63.69 * GB),
        "episodes": "E01-E32",
        "hash": "old",
    }]}
    return plugin._mp_wash_reason(
        "You Are My Eyes 2015 WEB-DL 4k H265 AAC-HDSWEB",
        "2026-12-18 23:29:00", int(72.80 * GB),
        "E01-E32", "123", "你是我的眼", "S01", prior, tdesc)


def test_subtitle_high_bitrate_is_wash_reason():
    assert _reason("[高码率版本] 国产剧").startswith("高码提升")


def test_without_subtitle_not_size_reason():
    # 无高码证据且体积增幅 <30%：不编造大小提升
    assert "大小提升" not in _reason("")


def test_old_subtitle_high_bitrate_blocks_new():
    # 旧版副标题已是高码、新版无标记：不能标高码提升
    assert not _reason("", old_desc="[高码率版本]").startswith("高码提升")


if __name__ == "__main__":
    test_subtitle_high_bitrate_is_wash_reason()
    test_without_subtitle_not_size_reason()
    test_old_subtitle_high_bitrate_blocks_new()
    print("ok")
