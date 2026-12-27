# -*- coding: utf-8 -*-
"""2.6.83 哥哥定：通知质量简洁，同规格默认不显示、只显变化。"""
import unittest
from _harness import load_plugin
M = load_plugin()
S = M._simplify_quality_text
class QualityConcise2683Test(unittest.TestCase):
    def test_arrow_only_change(self):
        # 哥哥原例：都是 WEB-DL 默认不显示
        self.assertEqual(S("WEB-DL 2160p → WEB-DL HQ 2160p"),
                         "WEB-DL → WEB-DL HQ")
        self.assertEqual(S("WEB-DL 2160p HDR → WEB-DL 2160p DV"), "HDR → DV")
        self.assertEqual(S("WEB-DL 1080p → WEB-DL 2160p"), "1080p → 2160p")
        self.assertEqual(S("WEB-DL 2160p HQ → WEB-DL 2160p"),
                         "WEB-DL HQ → WEB-DL")
        self.assertEqual(S("BluRay 1080p → WEB-DL 2160p"),
                         "BluRay 1080p → WEB-DL 2160p")
        self.assertEqual(S("WEB-DL 2160p → WEB-DL 2160p"), "2160p")
    def test_single_omits_default_webdl(self):
        self.assertEqual(S("WEB-DL HDR 2160p AAC"), "HDR 2160p AAC")
        self.assertEqual(S("WEB-DL 2160p DV"), "2160p DV")
        self.assertEqual(S("BluRay 2160p DV"), "BluRay 2160p DV")
        self.assertEqual(S("WEB-DL"), "WEB-DL")
    def test_reorder_central_and_idempotent(self):
        lines = ["", "📺 季集：S01 E01-E32（共32集）",
                 "🌟 质量：WEB-DL 2160p → WEB-DL HQ 2160p",
                 "📚 类型：电视剧", "📁 分类：01-国产剧",
                 "🕐 时间：t", "🎬 TMDB：281233",
                 "📡 来源：频道监控 · Re0", "👥 小组：HDSWEB",
                 "🪙 积分：0分", "**>📝 剧情：x||"]
        out = M._reorder_notify_lines(lines)
        self.assertIn("🌟 质量：WEB-DL → WEB-DL HQ", out)
        self.assertEqual(M._reorder_notify_lines(out), out)
    def test_renderer_same(self):
        nr = M.MpTtdLink._import_v2_module(
            "notify.renderer").NotificationRenderer()
        msg = nr.render_download({"title": "鬼影战士", "year": "2026",
            "media_type": "movie", "origin": "MP-RSS · 高清杜比",
            "group": "SMURF", "category": "05-外语电影",
            "old_quality": "WEB-DL 2160p HDR",
            "quality": "WEB-DL 2160p DV"})
        self.assertIn("🌟 质量：HDR → DV", msg["text"])
if __name__ == "__main__":
    unittest.main()
