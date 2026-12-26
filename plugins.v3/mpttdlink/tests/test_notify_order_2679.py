# -*- coding: utf-8 -*-
"""2.6.79 哥哥定：小组/分类放类型下方、删站点行、下载/入库/网盘
同顺序季集→质量→大小→洗版→评分→类型→小组→分类→时间→TMDB→
来源→折叠。"""
import pathlib, unittest
from _harness import load_plugin, new_plugin
M = load_plugin()
S = (pathlib.Path(__file__).resolve().parents[1] / "__init__.py").read_text(encoding="utf-8")

def labels(rows):
    return [r.split("：")[0] for r in rows if r.strip()]

class Order2679Test(unittest.TestCase):
    def test_download_shape_site_dropped(self):
        lines = ["🕐 下载：2026-12-26 12:39:47", "📡 来源：MP-RSS · 憨憨 · RSS推送",
                 "📺 季集：S03 E6", "🌐 站点：憨憨", "👥 小组：HHWEB",
                 "📁 分类：09-综艺", "🌟 质量：WEB-DL 2160p → WEB-DL 2160p HQ",
                 "💾 大小（单集）：5.2GB → 20.1GB",
                 "🔄 洗版：高码提升：非高码 → 高码（HQ）",
                 "🗓️ 发布：2026-12-26 12:04:45", "🎁 促销：未知",
                 "♻️ Hit&Run：否", "⭐ 评分：6.1",
                 "📚 类型：电视剧 · 真人秀、喜剧", "🎬 TMDB：257161",
                 "**>📝 名称：Amazing Night S03||"]
        out = M._reorder_notify_lines(lines)
        self.assertNotIn("🌐 站点", " ".join(out))
        self.assertEqual(labels(out), [
            "📺 季集", "🌟 质量", "💾 大小（单集）", "🔄 洗版",
            "🗓️ 发布", "🎁 促销", "♻️ Hit&Run", "⭐ 评分",
            "📚 类型", "👥 小组", "📁 分类", "🕐 下载",
            "🎬 TMDB", "📡 来源", "**>📝 名称"])
        self.assertEqual(M._reorder_notify_lines(out), out)  # 幂等

    def test_ingest_shape(self):
        lines = ["", "🕐 时间：t", "📺 季集：S03 E6", "👥 小组：HHWEB",
                 "📁 分类：09-综艺", "🌟 质量：WEB-DL 2160p",
                 "💾 大小：5.2GB", "⭐ 评分：6.1",
                 "📚 类型：电视剧 · 真人秀、喜剧",
                 "📡 来源：MP-RSS · 憨憨 · RSS推送", "🎬 TMDB：257161",
                 "**>📝 剧情：简介||"]
        out = M._swap_source_time_lines(lines)
        self.assertEqual(out[0], "")
        self.assertEqual(labels(out), [
            "📺 季集", "🌟 质量", "💾 大小", "⭐ 评分", "📚 类型",
            "👥 小组", "📁 分类", "🕐 时间", "🎬 TMDB", "📡 来源",
            "**>📝 剧情"])

    def test_pan_transfer_shape(self):
        lines = ["🕐 时间：t", "📺 季集：S01 E54", "📝 名称：x.mkv",
                 "👥 小组：ADWeb", "📁 分类：国产动漫",
                 "🌟 质量：WEB-DL 2160p", "💾 大小（单集）：2.7GB",
                 "⭐ 评分：9.4", "📚 类型：电视剧 · 动画",
                 "📡 来源：115网盘 · 分享整理", "🎬 TMDB：281233",
                 "**>📝 剧情：简介||"]
        out = M._ensure_source_before_time_lines(lines)
        self.assertEqual(labels(out)[-5:], [
            "🕐 时间", "🎬 TMDB", "📡 来源", "📝 名称", "**>📝 剧情"])
        self.assertLess(labels(out).index("📚 类型"),
                        labels(out).index("👥 小组"))
        self.assertLess(labels(out).index("👥 小组"),
                        labels(out).index("📁 分类"))

    def test_multi_resource_not_scrambled(self):
        lines = ["🕐 时间：t", "📺 季集：S01 E01-E02",
                 "📦 资源1：E01", "📡 来源：MP搜索 · 馒头",
                 "🌐 站点：馒头", "👥 小组：A", "📁 分类：01-国产剧",
                 "🌟 质量：WEB-DL 1080p", "💾 大小：1GB",
                 "📦 资源2：E02", "📡 来源：TTD搜索 · 观影",
                 "👥 小组：B", "🌟 质量：WEB-DL 2160p",
                 "📚 类型：电视剧", "🎬 TMDB：1"]
        out = M._reorder_notify_lines(lines)
        self.assertNotIn("🌐 站点", " ".join(out))
        # 资源分组内部顺序保留，来源统一到 TMDB 下方
        self.assertLess(out.index("📦 资源1：E01"), out.index("👥 小组：A"))
        self.assertLess(out.index("👥 小组：A"), out.index("📦 资源2：E02"))
        self.assertEqual(out[-3:], ["🎬 TMDB：1", "📡 来源：MP搜索 · 馒头",
                                    "📡 来源：TTD搜索 · 观影"])

    def test_central_notify(self):
        p = new_plugin(M); p._notify_enabled = True; p._notify_switches = {}
        p.sent = []; p.post_message = lambda **kw: p.sent.append(kw)
        body = ("📡 来源：MP-RSS · 憨憨 · RSS推送\n📺 季集：S03 E6\n"
                "🌐 站点：憨憨\n👥 小组：HHWEB\n📁 分类：09-综艺\n"
                "🌟 质量：WEB-DL 2160p\n💾 大小：5.2GB\n⭐ 评分：6.1\n"
                "📚 类型：电视剧\n🕐 时间：t\n🎬 TMDB：257161\n"
                "**>📝 剧情：简介||")
        self.assertTrue(p._notify("🎬 《喜人奇妙夜》(2024)\n新入库剧集", body))
        rows = [r for r in p.sent[0]["text"].split("\n") if r.strip()]
        self.assertEqual(labels(rows), [
            "📺 季集", "🌟 质量", "💾 大小", "⭐ 评分", "📚 类型",
            "👥 小组", "📁 分类", "🕐 时间", "🎬 TMDB", "📡 来源",
            "<blockquote expandable>📝 剧情"])

    def test_templates_no_site_line(self):
        self.assertNotIn('"🌐 站点：%s"', S)
        self.assertNotIn('"🌐 站点：观众"', S)

if __name__ == "__main__":
    unittest.main()
