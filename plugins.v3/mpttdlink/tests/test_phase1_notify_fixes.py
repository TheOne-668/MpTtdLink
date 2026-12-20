# -*- coding: utf-8 -*-
"""Phase 1 专项回归：批次通知 _kind_tmdb NameError 修复、DV 不叠 HDR Vivid、电影不误标 1集。"""
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


class Phase1NotifyFixesTest(unittest.TestCase):
    def test_dv_never_appends_hdr_vivid_or_hdr10plus(self):
        # _fmt_quality
        self.assertEqual(
            P._fmt_quality({"resolution": "2160p", "dolby_vision": True, "dyn_tier": 4}),
            "2160p DV")
        self.assertEqual(
            P._fmt_quality({"resolution": "2160p", "dolby_vision": True, "dyn_tier": 5}),
            "2160p DV")
        self.assertIn(
            "HDR Vivid",
            P._fmt_quality({"resolution": "2160p", "dolby_vision": False, "dyn_tier": 4}))

        # _integrated_title_quality
        q_dv = P._integrated_title_quality("Movie.2025.2160p.WEB-DL.DV.HDR Vivid.H265.mkv")
        self.assertIn("DV", q_dv)
        self.assertNotIn("HDR Vivid", q_dv)
        q_vivid = P._integrated_title_quality("Movie.2025.2160p.WEB-DL.HDR Vivid.H265.mkv")
        self.assertIn("HDR Vivid", q_vivid)

        # _integrated_quality_text（从文件名兜底分支）
        q_text = P._integrated_quality_text(
            {"path": "/media/Movie.2025.2160p.WEB-DL.DV.HDR.Vivid.H265.strm"},
            {},
            {"file_name": "Movie.2025.2160p.WEB-DL.DV.HDR.Vivid.H265.mkv"},
        )
        self.assertNotIn("HDR Vivid", q_text)

    def test_auto_gapfill_movie_vs_tv_leftover_wording(self):
        obj = new_plugin(MOD)
        obj._tmdb_id_of = lambda sub: 999
        obj._tmdb_raw_info = lambda tid, kind: {"vote_average": 8.0}
        obj._mp_category_name = lambda d, k: "04-华语电影"
        sub = SimpleNamespace(year=2025)
        _, movie_body = obj._auto_gapfill_notify_text(
            sub, "偷偷藏不住", "movie", [], set(), 0, [0], {"season": 1, "year": 2025})
        self.assertIn("⚠️ 未补上：已进候选表", movie_body)
        self.assertNotIn("1集", movie_body)

        _, tv_body = obj._auto_gapfill_notify_text(
            sub, "测试剧", "tv", [], set(), 0, [1, 2], {"season": 1, "year": 2025})
        self.assertIn("⚠️ 未补上：2集已进候选表", tv_body)

    def test_integrated_notify_batch_no_name_error_and_updates_year(self):
        obj = new_plugin(MOD)
        obj._integrated_notify = True
        obj._notify_enabled = True
        obj._notify_switches = {}
        sent = []
        obj.post_message = lambda **kw: sent.append(kw)
        obj._load_links = lambda: {}
        obj._tmdb_raw_info = lambda tid, kind: {
            "release_date": "2024-05-01" if kind == "movie" else "",
            "first_air_date": "2023-09-01" if kind == "tv" else "",
            "vote_average": 7.9,
            "overview": "简介",
        }
        obj._mp_category_name = lambda d, k: "04-华语电影"
        obj._notify_history_record = lambda *a, **k: None
        obj._integrated_org_index = lambda: {}
        obj._integrated_cand_for = lambda *a, **k: {}
        obj._get_subscribe = lambda sid: None

        batch = [{
            "key": "movie:777:0",
            "kind": "movie", "tmdb_id": 777, "title": "测试电影", "year": "",
            "season": 0, "episodes": [], "path": "/media/test.mkv",
            "path_kind": "mp", "size": 1024 * 1024 * 1024, "is_wash": False,
            "at": "2026-12-20 12:00:00",
        }]
        ctx = {
            "title": "测试电影",
            "tmdb_id": 777,
            "tmdb_dict": {
                "release_date": "2024-05-01",
                "vote_average": 7.9,
                "overview": "简介",
            },
            "sub": None,
            "link": {},
            "poster": "",
            "org_idx": {},
            "wash_idx": {},
            "cand_idx": {},
        }
        # 之前这里会触发 NameError: name '_kind_tmdb' is not defined
        obj._integrated_notify_batch(batch, ctx, is_wash=False)
        self.assertEqual(len(sent), 1)
        self.assertIn("2024", sent[0]["title"])


if __name__ == "__main__":
    unittest.main()
