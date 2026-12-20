# -*- coding: utf-8 -*-
"""ttd-toolbox v2.4.4：P0-1 _parse_iso_ts + Re0 电影索引。"""
import importlib.util, pathlib, time, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox244", ROOT / "plugin.py")
tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)

class Audit244Test(unittest.TestCase):
    def test_parse_iso_ts(self):
        self.assertIsNotNone(tb._parse_iso_ts("2026-12-21 05:00:00"))
        self.assertIsNone(tb._parse_iso_ts("not-a-date"))
        self.assertIsNone(tb._parse_iso_ts(None))

    def test_prune_pending_paid_without_at_ts(self):
        now = time.time()
        out = tb._prune_pending_paid({"a": {"at": "2020-01-01 00:00:00"},
                                      "b": {"at": "bad"}}, now=now)
        self.assertNotIn("a", out)
        self.assertIn("b", out)

    def test_movie_indexed_season0(self):
        by_season, seasons, by_title = tb._re0_mp_index([
            {"id": 9, "tmdbid": 123, "type": "电影", "state": "R",
             "name": "某电影", "note": []},
            {"id": 10, "tmdbid": 456, "type": "电视剧", "state": "R",
             "name": "某剧", "season": 1, "total_episode": 10, "note": [1]},
        ])
        self.assertEqual(by_season[(123, 0)]["media_type"], "movie")
        self.assertEqual(by_season[(123, 0)]["id"], 9)
        self.assertEqual(by_season[(456, 1)]["media_type"], "tv")

if __name__ == "__main__":
    unittest.main()
