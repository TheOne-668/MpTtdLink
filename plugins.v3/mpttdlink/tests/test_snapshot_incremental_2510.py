# -*- coding: utf-8 -*-
"""2.5.10 增量快照单测：原始页水位增量 + 加工缓存 + 指纹复用。"""
import time
import unittest
from urllib.parse import parse_qs, urlparse

from _harness import load_plugin, new_plugin


def _rec(i, day="2026-12-15"):
    return {"id": i, "file_name": f"剧.S01E{i:02d}.mkv",
            "event_time": f"{day}T02:00:00Z", "created_at": f"{day}T02:00:00Z",
            "status": "success", "source": "115网盘", "tmdb_id": 1001,
            "season_num": 1, "episode_num": i, "title": "剧"}


class TestRawPagesIncremental(unittest.TestCase):
    def setUp(self):
        self.mod = load_plugin()
        self.p = new_plugin(self.mod)
        self.p._snap_incr_cache = {}
        self.p._snap_cache_stats = {"cloud_pages": [], "cloud_new_records": []}
        self.pages = {}
        self.calls = []

        def fake(method, path, timeout=15, retries=3):
            self.calls.append(path)
            page = int(parse_qs(urlparse(path).query)["page"][0])
            return True, 200, {"data": self.pages.get(page, [])}
        self.p._ttd_request = fake

    def test_incremental_stops_at_overlap(self):
        # 全量：3 页（100+100+5）
        self.pages = {1: [_rec(i) for i in range(200, 100, -1)],
                      2: [_rec(i) for i in range(100, 0, -1)],
                      3: [_rec(i) for i in range(0, -5, -1)]}
        out = self.p._snap_fetch_raw_pages("/api/organize-history?source=x", 60, full=True)
        self.assertEqual(len(out), 205)
        self.assertEqual(len(self.calls), 3)
        # 增量：新来 2 条顶到第一页，只翻 2 页（第二页全重叠即停）
        self.calls.clear()
        # 绕过 20 秒同轮复用窗
        for e in self.p._snap_incr_cache["cloud_raw"].values():
            e["fetched_at"] = time.time() - 30
        self.pages = {1: [_rec(202), _rec(201)] + [_rec(i) for i in range(200, 102, -1)],
                      2: [_rec(i) for i in range(102, 2, -1)],
                      3: [_rec(i) for i in range(2, -3, -1)]}
        out = self.p._snap_fetch_raw_pages("/api/organize-history?source=x", 60, full=False)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(out), 207)
        self.assertEqual(out[0]["id"], 202)

    def test_failure_falls_back_to_cache(self):
        self.pages = {1: [_rec(1)]}
        self.p._snap_fetch_raw_pages("/api/x", 60, full=True)
        for e in self.p._snap_incr_cache["cloud_raw"].values():
            e["fetched_at"] = time.time() - 30
        self.p._ttd_request = lambda *a, **k: (False, 500, None)
        out = self.p._snap_fetch_raw_pages("/api/x", 60, full=False)
        self.assertEqual(len(out), 1)

    def test_org_today_from_raw_cache(self):
        self.pages = {1: [_rec(1), _rec(2)]}
        out = self.p._fetch_org_today("2026-12-15", full=True)
        self.assertEqual(out.get(("1001", 1)), {1, 2})


if __name__ == "__main__":
    unittest.main()
