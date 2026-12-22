"""2.6.55 电影排序回归。

规则：电影未入库在前、已入库在后；两组内按 last_update
（最近下载入库时间）降序，无/无效时间沉底，时间相同按片名；
电影不再按 R/P/S 状态分组（暂停未入库也排前面）；
只改电影相对顺序（原槽位回填），剧集位置与相对顺序不动。
"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin
M = load_plugin()
P = M.MpTtdLink


def movie(title, obtained, last_update="", state="R"):
    return {"kind": "movie", "title": title, "state": state,
            "movie_obtained": obtained, "last_update": last_update}


def tv(title, state="R"):
    return {"kind": "tv", "title": title, "state": state}


def titles(shows):
    return [b["title"] for b in shows]


class MovieSort2655Test(unittest.TestCase):
    def test_unobtained_first_regardless_of_state(self):
        shows = [
            movie("已入库新", True, "2026-12-22 10:00:00"),
            movie("暂停未入库", False, "", state="S"),
            movie("待定未入库", False, "2026-12-21 10:00:00", state="P"),
            movie("进行未入库", False, "2026-12-22 09:00:00", state="R"),
        ]
        P._sort_movies_in_slots(shows)
        self.assertEqual(titles(shows),
                         ["进行未入库", "待定未入库", "暂停未入库", "已入库新"])

    def test_obtained_group_desc_no_time_sink_tie_title(self):
        shows = [
            movie("无时间乙", True, ""),
            movie("旧", True, "2026-12-20 10:00:00"),
            movie("同刻乙", True, "2026-12-22 10:00:00"),
            movie("无效时间", True, "not-a-time"),
            movie("同刻甲", True, "2026-12-22 10:00:00"),
            movie("无时间甲", True, None),
        ]
        P._sort_movies_in_slots(shows)
        self.assertEqual(
            titles(shows),
            ["同刻乙", "同刻甲", "旧", "无效时间", "无时间乙", "无时间甲"])

    def test_tv_slots_and_relative_order_unchanged(self):
        shows = [
            tv("剧A"),
            movie("已入库", True, "2026-12-22 10:00:00"),
            tv("剧B", state="S"),
            movie("未入库", False, ""),
            tv("剧C", state="P"),
        ]
        P._sort_movies_in_slots(shows)
        # 电影槽位仍是下标 1、3；剧集原位不动。
        self.assertEqual(titles(shows),
                         ["剧A", "未入库", "剧B", "已入库", "剧C"])

    def test_iso_time_with_tz_compared_correctly(self):
        shows = [
            movie("北京10点", False, "2026-12-22 10:00:00"),
            movie("UTC03点即北京11点", False, "2026-12-22T03:00:00+00:00"),
        ]
        P._sort_movies_in_slots(shows)
        self.assertEqual(titles(shows), ["UTC03点即北京11点", "北京10点"])

    def test_noop_cases(self):
        self.assertEqual(P._sort_movies_in_slots([]), [])
        one = [tv("剧A"), movie("独苗", True, "2026-12-22 10:00:00")]
        P._sort_movies_in_slots(one)
        self.assertEqual(titles(one), ["剧A", "独苗"])


if __name__ == "__main__":
    unittest.main()
