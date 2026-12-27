# -*- coding: utf-8 -*-
"""2.6.100 手动转存链路回归：电影整理记录来源 + 快照刷新触发。

实证样本：2026-12-27 09:26 哥哥在 TTD 手动转存《沙丘》(2021)
TMDB 438631，整理记录 season_num=1/episode_num=None、
source_path=01-链接转存-机器人-TTD/...，整合通知来源却显未知，
页面快照等到 180 秒验真才刷。
"""
import pathlib
import unittest

from _harness import load_plugin

SRC = pathlib.Path(__file__).resolve().parent.parent / "__init__.py"

MOVIE_REC = {
    "id": 113951, "source": "115网盘", "status": "success",
    "event_time": "2026-12-27 09:28:27",
    "file_name": "沙丘 (2021) - 2160p.UHD BluRay.H.265.TrueHD 7.1.iso",
    "source_path": "01-链接转存-机器人🤖-TTD/沙丘 (2021) {tmdb-438631}",
    "original_source_path": "01-链接转存-机器人🤖-TTD/沙丘 (2021) {tmdb-438631}",
    "target_path": "电影 / 欧美电影 / 沙丘 (2021) {tmdb-438631}",
    "title": "沙丘", "media_type": "Movie",
    "season_num": 1, "episode_num": None, "tmdb_id": "438631",
}


def _obj_with_org_records(m, records):
    obj = m.MpTtdLink.__new__(m.MpTtdLink)
    obj._ttd_request = lambda method, path, **kw: (
        True, 200, {"records": records, "total_pages": 1}
        if "115%E7%BD%91%E7%9B%98&" in path or "source=115" in path
        else {"records": [], "total_pages": 1})
    # _as_list 认 source_data.records / records 两种形态时以真实实现为准；
    # 这里直接给 list 形态 body，_ttd_request 桩按 source 参数分流不可靠，
    # 改为两源都返回同一批记录，靠 rec.source 过滤去重语义验证。
    obj._ttd_request = lambda method, path, **kw: (
        True, 200, {"records": records, "total_pages": 1})
    return obj


class ManualTransfer2695Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_plugin()
        cls.src = SRC.read_text(encoding="utf-8")

    def test_version(self):
        self.assertTrue('plugin_version = "2.6.100"' in self.src)

    def test_movie_organize_record_accepted_only_in_movie_mode(self):
        obj = _obj_with_org_records(self.m, [dict(MOVIE_REC)])
        # 剧集口径不变：episode_num=None 仍丢弃
        self.assertEqual(
            obj._ttd_organized_records(438631, 1, "沙丘"), [])
        got = obj._ttd_organized_records(438631, 0, "沙丘", movie=True)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["source_path"], MOVIE_REC["source_path"])

    def test_movie_mode_rejects_tv_records(self):
        tv_rec = dict(MOVIE_REC, media_type="Episode",
                      season_num=1, episode_num=5,
                      file_name="沙丘 S01E05.mkv")
        tv_ep1 = dict(MOVIE_REC, media_type="Episode",
                      season_num=1, episode_num=1,
                      file_name="沙丘 S01E01.mkv")
        obj = _obj_with_org_records(self.m, [tv_rec, tv_ep1])
        self.assertEqual(
            obj._ttd_organized_records(438631, 0, "沙丘", movie=True), [])

    def test_manual_movie_source_label(self):
        obj = self.m.MpTtdLink.__new__(self.m.MpTtdLink)
        obj._load_data = lambda k, d=None: {"events": []}
        obj._save_data_safe = lambda k, v: None
        label = obj._integrated_source_label(
            {"path_kind": "ttd115"}, {}, dict(MOVIE_REC), {}, None)
        self.assertTrue(label.startswith("TTD搜索"), label)
        self.assertNotIn("未知", label)

    def test_enrich_manual_movie_org_and_source(self):
        obj = self.m.MpTtdLink.__new__(self.m.MpTtdLink)
        obj._integrated_link_for_tmdb = lambda tmdb_id: (None, {})
        seen = {}

        def fake_org(tmdb_id, season, title, movie=False):
            seen["movie"] = movie
            return [dict(MOVIE_REC)] if movie else []

        obj._ttd_organized_records = fake_org
        obj._downloadhistory_latest = lambda tmdb_id, season: {}
        obj._transferhistory_size_by_ep = lambda tmdb_id, season: {}
        obj._tmdb_raw_info = lambda tmdb_id, kind: None
        items = [{"kind": "movie", "tmdb_id": 438631, "season": None,
                  "episode": None, "title": "沙丘",
                  "path_kind": "ttd115"}]
        ctx = obj._integrated_enrich(items)
        self.assertTrue(seen.get("movie"))
        org = ctx["org_by_ep"].get(0) or {}
        self.assertEqual(org.get("source_path"), MOVIE_REC["source_path"])
        obj._load_data = lambda k, d=None: {"events": []}
        obj._save_data_safe = lambda k, v: None
        label = obj._integrated_source_label(
            items[0], {}, org, {}, ctx["sid"])
        self.assertTrue(label.startswith("TTD搜索"), label)

    def test_snapshot_refresh_triggers(self):
        # 整理监视：未联动/手动新整理记录也刷快照
        self.assertTrue('elif _new_org_success:' in self.src)
        self.assertTrue('TTD整理新入库（手动/未联动）' in self.src)
        # Emby 真入库事件刷快照（手动转存无 claim 也覆盖）
        self.assertTrue(
            'self._request_snapshot_refresh("Emby真入库")' in self.src)


if __name__ == "__main__":
    unittest.main()
