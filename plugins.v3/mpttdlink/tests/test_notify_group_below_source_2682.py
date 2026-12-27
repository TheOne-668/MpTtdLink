# -*- coding: utf-8 -*-
"""2.6.82 哥哥定：小组放来源下面第一顺位，积分（如有）第二顺位。"""
import unittest
from _harness import load_plugin, new_plugin
M = load_plugin()
def labels(rows):
    return [r.split("：")[0] for r in rows if r.strip()]
class GroupBelowSource2682Test(unittest.TestCase):
    def test_ghost_soldier_download_no_points(self):
        lines = ["🌟 质量：WEB-DL 2160p HDR → WEB-DL 2160p DV",
                 "💾 大小：9.6GB → 15.8GB",
                 "🔄 洗版：动态范围提升：HDR → 杜比视界",
                 "🗓️ 发布：2026-12-26 14:59:25", "🎁 促销：未知",
                 "♻️ Hit&Run：否", "⭐ 评分：8.2",
                 "📚 类型：电影 · 动作、惊悚", "👥 小组：SMURF",
                 "📁 分类：05-外语电影", "🕐 下载：2026-12-26 15:18:34",
                 "🎬 TMDB：1562642", "📡 来源：MP-RSS · 高清杜比",
                 "**>📝 名称：Ghost Soldier||"]
        out = M._reorder_notify_lines(lines)
        self.assertEqual(labels(out), [
            "🌟 质量", "💾 大小", "🔄 洗版", "🗓️ 发布", "🎁 促销",
            "♻️ Hit&Run", "⭐ 评分", "📚 类型", "📁 分类", "🕐 下载",
            "🎬 TMDB", "📡 来源", "👥 小组", "**>📝 名称"])
        self.assertEqual(M._reorder_notify_lines(out), out)
    def test_ingest_group_first_points_second(self):
        lines = ["", "📺 季集：S01 E54", "🌟 质量：WEB-DL 2160p",
                 "🪙 积分：0分", "⭐ 评分：9.4", "📚 类型：电视剧",
                 "👥 小组：ADWeb", "📁 分类：07-国漫", "🕐 时间：t",
                 "🎬 TMDB：281233", "📡 来源：频道监控 · Re0",
                 "**>📝 剧情：x||"]
        out = M._reorder_notify_lines(lines)
        self.assertEqual(labels(out)[-5:], ["🎬 TMDB", "📡 来源",
                                            "👥 小组", "🪙 积分",
                                            "**>📝 剧情"])
        self.assertNotIn("", out[1:])
    def test_multi_resource(self):
        lines = ["🕐 时间：t", "📦 资源1：E01", "👥 小组：A",
                 "📦 资源2：E02", "👥 小组：B", "🪙 积分：3分",
                 "📡 来源：频道监控 · Re0", "🎬 TMDB：1"]
        out = M._reorder_notify_lines(lines)
        self.assertEqual(out[-5:], ["🎬 TMDB：1", "📡 来源：频道监控 · Re0",
                                    "👥 小组：A", "👥 小组：B",
                                    "🪙 积分：3分"])
    def test_central_notify_and_renderer(self):
        p = new_plugin(M); p._notify_enabled = True; p._notify_switches = {}
        p.sent = []; p.post_message = lambda **kw: p.sent.append(kw)
        body = ("📚 类型：电影\n👥 小组：SMURF\n📁 分类：05-外语电影\n"
                "🕐 下载：t\n🎬 TMDB：1562642\n📡 来源：频道监控 · Re0\n"
                "🪙 积分：0分\n**>📝 名称：x||")
        self.assertTrue(p._notify("🔄 《鬼影战士》(2026)  洗版下载", body))
        rows = p.sent[0]["text"].split("\n")
        self.assertEqual(labels(rows)[-5:], ["🎬 TMDB", "📡 来源",
                                             "👥 小组", "🪙 积分",
                                             "<blockquote expandable>📝 名称"])
        nr = M.MpTtdLink._import_v2_module("notify.renderer").NotificationRenderer()
        msg = nr.render_download({"title": "鬼影战士", "year": "2026",
            "media_type": "movie", "origin": "MP-RSS · 高清杜比",
            "group": "SMURF", "category": "05-外语电影",
            "quality": "WEB-DL 2160p DV", "show_points": True, "points": 0})
        self.assertEqual(labels(msg["text"].split("\n"))[-3:],
                         ["📡 来源", "👥 小组", "🪙 积分"])
if __name__ == "__main__":
    unittest.main()
