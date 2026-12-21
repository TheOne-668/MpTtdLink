# -*- coding: utf-8 -*-
"""2.6.48 修复批回归（框架不变）：
1 电影整理/VERIFIED 事件刷新接入（静态断言监视含电影目标）；
2 同 claim 同文件去重（肖申克双行、洗版双版不隐藏）；
3 MP 下载证据优先于 115 整理阶段（纯 MP-PT 不误标 TTD搜索，
  多来源构成保持，防误补守卫不破坏）；
5 旧称「主动订阅」同步 TTD搜索（MP 侧不误伤）；
版本一致。
"""
import os
import unittest

from _harness import load_plugin, package_version, ROOT

M = load_plugin()
P = M.MpTtdLink


class MovieRefreshTest(unittest.TestCase):
    def test_organize_watch_includes_movie_targets(self):
        with open(os.path.join(ROOT, "__init__.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("movie_tmdb_ids", src)
        self.assertIn('_is_movie_rec = (_re <= 0', src)
        self.assertIn('kind="movie" if _is_movie_rec else "tv"', src)
        # 电影 VERIFIED 完成触发快照刷新
        self.assertIn('_verified_n and info.get("kind") == "movie"', src)


class ClaimDedupTest(unittest.TestCase):
    def test_shawshank_same_claim_same_file(self):
        cloud = {"id": "112356", "title": "肖申克的救赎", "eps": "电影",
                 "status": "已入库", "claim_id": "c1",
                 "quality": "BluRay 杜比视界 P8", "resolution": "2160p",
                 "organize_method": "115/网盘整理"}
        dl = {"id": 3998, "title": "肖申克的救赎", "eps": "电影",
              "status": "已入库", "claim_id": "c1",
              "organize_method": "115/网盘整理", "downloader": "TTD"}
        hidden = P._dedup_claim_records([cloud], [dl])
        self.assertEqual(hidden, 1)
        self.assertFalse(cloud.get("stage_hidden_default"))
        self.assertTrue(dl.get("stage_hidden_default"))

    def test_wash_two_versions_not_hidden(self):
        old = {"title": "吞噬星空", "eps": "S01E255", "status": "已入库",
               "claim_id": "c2", "quality": "WEB-DL", "resolution": "1080p"}
        new = {"title": "吞噬星空", "eps": "S01E255", "status": "已洗版",
               "claim_id": "c2", "quality": "WEB-DL", "resolution": "2160p"}
        self.assertEqual(P._dedup_claim_records([], [old, new]), 0)
        self.assertFalse(old.get("stage_hidden_default"))
        self.assertFalse(new.get("stage_hidden_default"))

    def test_pack_vs_episodes_not_hidden(self):
        pack = {"title": "仙逆", "eps": "S01 E165-E166、E168-E169",
                "status": "已入库", "claim_id": "c3",
                "quality": "WEB-DL", "resolution": "2160p"}
        eps = {"title": "仙逆", "eps": "S01E165,E166,E167,E168",
               "status": "已入库", "claim_id": "c3",
               "quality": "WEB-DL", "resolution": "2160p"}
        self.assertEqual(P._dedup_claim_records([pack], [eps]), 0)


class ChannelMislabelTest(unittest.TestCase):
    def test_mp_evidence_beats_ttd_history(self):
        recs = [
            {"title": "保持爱你", "source": "MP-PT · 春天",
             "source_cat": "MP-PT", "source_sub": "春天",
             "channel": "pt", "is_ttd_history": True,
             "organize_method": "115/网盘整理", "downloader": "TTD"},
            {"title": "一念永恒", "source": "MP-PT · 多站",
             "source_cat": "MP-PT", "source_sub": "多站",
             "channel": "pt", "is_ttd_history": True,
             "organize_method": "115/网盘整理"},
        ]
        P._apply_channel_classification([], recs)
        for r in recs:
            self.assertNotEqual(r["origin_channel"], "ttd_search", r)
            self.assertEqual(r["display_cat"], "MP-PT", r)

    def test_classifier_mp_beats_ttd_flag(self):
        r = M._classify_origin_channel(
            {"mp": True, "ttd": True, "site": "馒头"})
        self.assertEqual(r["origin_channel"], "unknown")
        self.assertEqual(r["display_cat"], "MP-PT")

    def test_multi_source_keeps_ttd_with_detail(self):
        rec = {"title": "让子弹飞", "source": "主动订阅 · 多来源",
               "source_cat": "主动订阅", "source_sub": "多来源",
               "origin_detail": "多来源构成（按集）：\n"
                                "· TTD搜索/Re0：电影\n· MP-PT/UBits：电影",
               "organize_method": "115/网盘整理"}
        P._apply_channel_classification([rec], [])
        self.assertEqual(rec["origin_channel"], "ttd_search")
        self.assertIn("MP-PT/UBits", rec["origin_detail"])
        self.assertIn("TTD搜索/Re0", rec["origin_detail"])


class OldNameSyncTest(unittest.TestCase):
    def test_ttd_rows_renamed_mp_rows_untouched(self):
        ttd = {"source": "主动订阅 · 观影", "source_cat": "主动订阅",
               "source_sub": "观影", "origin_source": "主动订阅 · 观影"}
        mp = {"source": "MP-PT · 春天", "source_cat": "MP-PT",
              "source_sub": "春天", "origin_source": "MP-PT · 春天",
              "is_ttd_history": True}
        locked = {"source": "主动订阅 · Re0", "source_cat": "主动订阅",
                  "source_sub": "Re0", "origin_source": "主动订阅 · Re0",
                  "claim_locked": True, "origin_channel": "ttd_search",
                  "display_cat": "TTD搜索"}
        P._apply_channel_classification([ttd, locked], [mp])
        for r in (ttd, locked):
            for k in ("source", "source_cat", "origin_source"):
                self.assertNotIn("主动订阅", r[k], r)
                self.assertIn("TTD搜索", r[k], r)
        self.assertEqual(mp["source_cat"], "MP-PT")

    def test_claim_source_fields_ttd_search(self):
        f = P._claim_source_fields(
            {"engine": "ttd_115", "channel": "guanying",
             "version_snapshot": {}})
        self.assertEqual(f["source_cat"], "TTD搜索")
        self.assertEqual(f["source"], "TTD搜索 · 观影")
        # MP 侧不带 TTD 字样（来源防线）
        g = P._claim_source_fields(
            {"engine": "mp_qb", "channel": "mp",
             "version_snapshot": {"origin": "MP · 馒头"}})
        self.assertNotIn("TTD", g["source"] + g["source_cat"])


class VersionTest(unittest.TestCase):
    def test_version(self):
        self.assertEqual(P.plugin_version, package_version())
        self.assertEqual(P.plugin_version, "2.6.49")


if __name__ == "__main__":
    unittest.main()
