# -*- coding: utf-8 -*-
"""2.6.80 中间无空行；2.6.82 起来源下小组第一、积分第二。"""
import unittest
from _harness import load_plugin, new_plugin
M = load_plugin()

def labels(rows):
    return [r.split("：")[0] for r in rows if r.strip()]

class Points2680Test(unittest.TestCase):
    def test_wash_ingest_real_shape(self):
        # 哥哥 2026-12-26 光阴之外洗版入库真实形状
        lines = ["", "📺 季集：S01 E48、E54（共2集）",
                 "🌟 质量：WEB-DL 2160p → WEB-DL 2160p HDR10",
                 "💾 大小（单集平均）：3.1GB → 2.8GB（新版合计 2 集 5.7GB）",
                 "🔄 洗版：动态范围提升：SDR → HDR10", "",
                 "🪙 积分：0分", "⭐ 评分：9.4",
                 "📚 类型：电视剧 · 动画、动作冒险、剧情",
                 "👥 小组：ADWeb", "📁 分类：国产动漫",
                 "🕐 时间：2026-12-26 13:08:43", "🎬 TMDB：281233",
                 "📡 来源：频道监控 · Re0 · 频道新帖",
                 "**>📝 剧情：许青战胜司马陵……||"]
        out = M._reorder_notify_lines(lines)
        self.assertEqual(out[0], "")  # 标题下首空行保留
        self.assertNotIn("", out[1:])  # 中间无空行
        self.assertEqual(labels(out)[-5:], ["🎬 TMDB", "📡 来源",
                                            "👥 小组", "🪙 积分",
                                            "**>📝 剧情"])
        self.assertEqual(M._reorder_notify_lines(out), out)

    def test_download_points_below_source_before_name(self):
        lines = ["📺 季集：S01 E54", "🌟 质量：WEB-DL 2160p",
                 "🪙 积分：3分", "⭐ 评分：9.4", "📚 类型：电视剧",
                 "👥 小组：ADWeb", "📁 分类：07-国漫",
                 "🕐 下载：t", "🎬 TMDB：281233",
                 "📡 来源：频道监控 · Re0 · 频道新帖",
                 "**>📝 名称：x.mkv||"]
        out = M._reorder_notify_lines(lines)
        self.assertEqual(labels(out)[-5:], ["🎬 TMDB", "📡 来源",
                                            "👥 小组", "🪙 积分",
                                            "**>📝 名称"])
        self.assertNotIn("", out)

    def test_multi_resource_points_and_no_blank(self):
        lines = ["🕐 时间：t", "📺 季集：S01 E01-E02", "",
                 "📦 资源1：E01", "📡 来源：频道监控 · Re0",
                 "👥 小组：A", "🌟 质量：WEB-DL 1080p", "🪙 积分：0分",
                 "📚 类型：电视剧", "🎬 TMDB：1"]
        out = M._reorder_notify_lines(lines)
        self.assertNotIn("", out)
        self.assertEqual(out[-4:], ["🎬 TMDB：1", "📡 来源：频道监控 · Re0",
                                    "👥 小组：A", "🪙 积分：0分"])

    def test_central_notify_no_blank_points_below_source(self):
        p = new_plugin(M); p._notify_enabled = True; p._notify_switches = {}
        p.sent = []; p.post_message = lambda **kw: p.sent.append(kw)
        body = ("📺 季集：S01 E54\n🌟 质量：WEB-DL 2160p\n\n"
                "🪙 积分：0分\n⭐ 评分：9.4\n📚 类型：电视剧\n"
                "👥 小组：ADWeb\n📁 分类：国产动漫\n🕐 时间：t\n"
                "🎬 TMDB：281233\n📡 来源：频道监控 · Re0 · 频道新帖\n"
                "**>📝 剧情：简介||")
        self.assertTrue(p._notify("🔄 《光阴之外》(2026)\n洗版入库", body))
        text = p.sent[0]["text"]
        rows = text.split("\n")
        # 首行空行（标题下）保留，其后无空行
        self.assertEqual(rows[0], "")
        self.assertNotIn("", rows[1:])
        self.assertEqual(labels(rows)[-5:], ["🎬 TMDB", "📡 来源",
                                             "👥 小组", "🪙 积分",
                                             "<blockquote expandable>📝 剧情"])

if __name__ == "__main__":
    unittest.main()
