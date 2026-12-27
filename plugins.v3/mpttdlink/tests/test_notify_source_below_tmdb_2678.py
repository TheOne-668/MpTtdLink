# -*- coding: utf-8 -*-
"""2.6.78 哥哥定：来源行全部放到 TMDB 下方顺位第一，下载/入库同口径。"""
import unittest
from _harness import load_plugin, new_plugin
M = load_plugin()

def plugin():
    p = new_plugin(M); p._notify_enabled = True; p._notify_switches = {}
    p.sent = []; p.post_message = lambda **kw: p.sent.append(kw); return p

class SourceBelowTmdbTest(unittest.TestCase):
    def test_download_shape(self):
        lines = ["🕐 下载：t", "📺 季集：S01 E54", "👥 小组：ADWeb",
                 "📁 分类：07-国漫", "📚 类型：电视剧",
                 "📡 来源：MP-RSS · 观众 · RSS推送", "🎬 TMDB：281233",
                 "**>📝 名称：x||"]
        out = M._move_source_below_tmdb_lines(lines)
        self.assertEqual(out[-4:], ["🎬 TMDB：281233",
                                    "📡 来源：MP-RSS · 观众 · RSS推送",
                                    "👥 小组：ADWeb",
                                    "**>📝 名称：x||"])
        self.assertEqual(M._move_source_below_tmdb_lines(out), out)  # 幂等

    def test_ingest_shape_source_before_plot(self):
        lines = ["📡 来源：MP-RSS · 憨憨 · RSS推送", "📺 季集：S03 E6",
                 "👥 小组：HHWEB", "📁 分类：09-综艺", "🕐 时间：t",
                 "🎬 TMDB：257161", "**>📝 剧情：x||"]
        out = M._ensure_source_before_time_lines(lines)
        self.assertEqual(out[-4:], ["🎬 TMDB：257161",
                                    "📡 来源：MP-RSS · 憨憨 · RSS推送",
                                    "👥 小组：HHWEB",
                                    "**>📝 剧情：x||"])
        self.assertNotIn("📡 来源", out[0])

    def test_all_sources_below_tmdb_order_kept(self):
        lines = ["🕐 时间：t", "📦 资源1：E01", "📡 来源：MP搜索 · 馒头",
                 "📦 资源2：E02", "📡 来源：TTD搜索 · 观影", "🎬 TMDB：1"]
        out = M._swap_source_time_lines(lines)
        self.assertEqual(out[-3:], ["🎬 TMDB：1", "📡 来源：MP搜索 · 馒头",
                                    "📡 来源：TTD搜索 · 观影"])

    def test_no_tmdb_source_before_fold(self):
        lines = ["🕐 时间：t", "📡 来源：TTD搜索 · 观影", "📚 类型：电视剧",
                 "**>📝 剧情：x||"]
        out = M._move_source_below_tmdb_lines(lines)
        self.assertEqual(out[-2:], ["📡 来源：TTD搜索 · 观影", "**>📝 剧情：x||"])

    def test_central_notify(self):
        p = plugin()
        body = ("📡 来源：MP-RSS · 憨憨 · RSS推送\n📺 季集：S03 E6\n"
                "🕐 时间：t\n🎬 TMDB：257161\n**>📝 剧情：简介||")
        self.assertTrue(p._notify("🎬 《喜人奇妙夜》(2024)\n新入库剧集", body))
        rows = [r for r in p.sent[0]["text"].split("\n") if r.strip()]
        ti = next(i for i, r in enumerate(rows) if r.startswith("🎬 TMDB："))
        self.assertTrue(rows[ti + 1].startswith("📡 来源："), rows)

if __name__ == "__main__":
    unittest.main()
