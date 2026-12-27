# -*- coding: utf-8 -*-
"""2.6.84 哥哥定：质量之前只有 WEB-DL 写 WEB-DL → WEB-DL HQ；
洗版行去掉高码/动态范围/分辨率/片源等提升前缀。"""
import unittest
from _harness import load_plugin
M = load_plugin()
S = M._simplify_quality_text
class QualityWebdl2684Test(unittest.TestCase):
    def test_webdl_only_before(self):
        # 哥哥原例（你是我的眼洗版入库测试样例）
        self.assertEqual(S("WEB-DL 2160p → WEB-DL HQ 2160p"),
                         "WEB-DL → WEB-DL HQ")
        self.assertEqual(S("WEB-DL → WEB-DL HQ"), "WEB-DL → WEB-DL HQ")
        self.assertEqual(S("WEB-DL 2160p → WEB-DL DV 2160p"),
                         "WEB-DL → WEB-DL DV")
        # 反向同理
        self.assertEqual(S("WEB-DL HQ 2160p → WEB-DL 2160p"),
                         "WEB-DL HQ → WEB-DL")
        # 幂等
        self.assertEqual(S("WEB-DL → WEB-DL HQ"), "WEB-DL → WEB-DL HQ")
    def test_other_cases_unchanged(self):
        # 之前不止 WEB-DL：仍只显变化
        self.assertEqual(S("WEB-DL HDR 2160p → WEB-DL HQ HDR 2160p"),
                         "新增 HQ")
        self.assertEqual(S("WEB-DL 2160p HDR → WEB-DL 2160p DV"),
                         "HDR → DV")
        self.assertEqual(S("WEB-DL HDR 2160p AAC"), "HDR 2160p AAC")
        self.assertEqual(S("WEB-DL"), "WEB-DL")
    def test_wash_prefix_stripped_central(self):
        lines = ["", "📺 季集：S01 E01-E32（共32集）",
                 "🌟 质量：WEB-DL 2160p → WEB-DL HQ 2160p",
                 "🔄 洗版：高码提升：非高码 → 高码（HQ）",
                 "📚 类型：电视剧", "📁 分类：01-国产剧",
                 "🕐 时间：t", "🎬 TMDB：281233",
                 "📡 来源：频道监控 · Re0", "👥 小组：HDSWEB",
                 "🪙 积分：0分", "**>📝 剧情：x||"]
        out = M._reorder_notify_lines(lines)
        self.assertIn("🌟 质量：WEB-DL → WEB-DL HQ", out)
        self.assertIn("🔄 洗版：非高码 → 高码（HQ）", out)
        self.assertEqual(M._reorder_notify_lines(out), out)
        for p in ("动态范围提升：HDR → 杜比视界",
                  "分辨率提升：1080p → 2160p",
                  "片源提升：WEB-DL → BluRay",
                  "大小提升：1GB → 2GB"):
            o = M._reorder_notify_lines(
                ["🌟 质量：2160p", "🔄 洗版：" + p])
            self.assertIn("🔄 洗版：" + p.split("：", 1)[1], o)
    def test_renderer_same(self):
        nr = M.MpTtdLink._import_v2_module(
            "notify.renderer").NotificationRenderer()
        msg = nr.render_download({"title": "你是我的眼", "year": "2015",
            "media_type": "tv", "episode_label": "S01 E01-E32",
            "origin": "频道监控 · Re0", "group": "HDSWEB",
            "category": "01-国产剧",
            "old_quality": "WEB-DL 2160p",
            "quality": "WEB-DL HQ 2160p",
            "wash_reason": "高码提升：非高码 → 高码（HQ）"})
        self.assertIn("🌟 质量：WEB-DL → WEB-DL HQ", msg["text"])
        self.assertIn("🔄 洗版：非高码 → 高码（HQ）", msg["text"])
if __name__ == "__main__":
    unittest.main()
