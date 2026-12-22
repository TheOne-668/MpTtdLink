# -*- coding: utf-8 -*-
"""2.6.52 哥哥定：全部整合通知来源在前、时间在后（中央兜底，
已对调不翻转）；名称行点号后零宽空格 U+200B 防中文硬断。"""
import unittest

from _harness import load_plugin, new_plugin

M = load_plugin()
ZWSP = "\u200b"


def _plugin():
    p = new_plugin(M)
    p._notify_enabled = True
    p._notify_switches = {}
    p.sent = []
    p.post_message = lambda **kw: p.sent.append(kw)
    return p


class EnsureSourceBeforeTimeTest(unittest.TestCase):
    def test_download_shape_time_first_source_last(self):
        # 家在澳门 E4 下载通知形态：时间首行、来源近末尾
        lines = ["🕐 时间：2026-12-22 11:52:40", "📺 季集：S01 E4",
                 "📝 名称：家在澳门.S01E04.2160p.WEB-DL.HDR.H265-MWeb",
                 "📁 分类：01-国产剧", "📚 类型：电视剧 · 剧情",
                 "📡 来源：MP搜索 · 馒头", "🎬 TMDB：279592"]
        out = M._ensure_source_before_time_lines(lines)
        self.assertEqual(out[0], "📡 来源：MP搜索 · 馒头")
        self.assertEqual(out[5], "🕐 时间：2026-12-22 11:52:40")
        self.assertEqual(out[1:5], lines[1:5])
        self.assertEqual(out[6], "🎬 TMDB：279592")

    def test_already_swapped_not_flipped_back(self):
        lines = ["📡 来源：MP搜索 · 馒头", "📺 季集：S01 E3",
                 "🕐 时间：2026-12-22 12:15:57", "🎬 TMDB：279592"]
        self.assertEqual(M._ensure_source_before_time_lines(lines), lines)
        # 与旧 _swap 串联（调用方已对调 + 中央兜底）仍来源在前
        raw = ["🕐 时间：t", "📺 季集：S01 E3", "📡 来源：MP搜索 · 馒头"]
        out = M._ensure_source_before_time_lines(
            M._swap_source_time_lines(raw))
        self.assertTrue(out[0].startswith("📡 来源："))
        self.assertTrue(out[2].startswith("🕐 时间："))

    def test_missed_types(self):
        # 分享扫描冲突 / 转存待入库超时 / 一键洗版完成（此前未走 _swap）
        cases = [
            ["🕐 时间：t", "📡 来源：115网盘 · 分享整理", "冲突说明"],
            ["🕐 时间：t", "📺 季集：S01 E1", "❗ 原因：超时",
             "📡 来源：TTD搜索"],
            ["🕐 时间：t", "📝 一键洗版执行完成", "📡 来源：手动链接 · 一键洗版"],
        ]
        for lines in cases:
            out = M._ensure_source_before_time_lines(lines)
            self.assertTrue(out[0].startswith("📡 来源："), out)
            ti = next(i for i, r in enumerate(out) if r.startswith("🕐 时间："))
            self.assertGreater(ti, 0, out)

    def test_missing_unchanged(self):
        self.assertEqual(M._ensure_source_before_time_lines(["🕐 时间：x"]),
                         ["🕐 时间：x"])
        self.assertEqual(M._ensure_source_before_time_lines([]), [])


class NameZwspTest(unittest.TestCase):
    def test_dots_get_zwsp_chinese_not_hard_broken(self):
        name = "家在澳门.S01E02.2160p.WEB-DL HDR.H265.AAC 2.0-MWeb"
        out = M._notify_name_zwsp("📝 名称：%s" % name)
        self.assertEqual(
            out, "📝 名称：家在澳门.%sS01E02.%s2160p.%sWEB-DL HDR.%sH265.%sAAC 2.%s0-MWeb"
            % ((ZWSP,) * 6))
        # 复制还原：去掉零宽空格即原名
        self.assertEqual(out.replace(ZWSP, ""), "📝 名称：%s" % name)

    def test_only_name_line_and_idempotent(self):
        text = ("📝 名称：a.b.mkv\n📝 剧情：第一句。第二句.test\n"
                "🧾 描述：x.y\n📡 来源：MP搜索 · 馒头")
        once = M._notify_name_zwsp(text)
        self.assertEqual(M._notify_name_zwsp(once), once)
        rows = once.split("\n")
        self.assertEqual(rows[0], "📝 名称：a.%sb.%smkv" % (ZWSP, ZWSP))
        self.assertEqual(rows[1], "📝 剧情：第一句。第二句.test")
        self.assertEqual(rows[2], "🧾 描述：x.y")


class CentralNotifyTest(unittest.TestCase):
    def test_notify_central_fallback_all_types(self):
        p = _plugin()
        body = ("🕐 时间：2026-12-22 11:52:40\n📺 季集：S01 E4\n"
                "📝 名称：家在澳门.S01E04.2160p.WEB-DL.HDR.H265-MWeb\n"
                "📚 类型：电视剧\n📡 来源：MP搜索 · 馒头\n🎬 TMDB：279592")
        self.assertTrue(p._notify("⏬ 《家在澳门》(2026)\n开始下载", body))
        text = p.sent[0]["text"]
        rows = [r for r in text.split("\n") if r.strip()]
        self.assertTrue(rows[0].startswith("📡 来源：MP搜索 · 馒头"), rows)
        self.assertTrue(rows[-2].startswith("🕐 时间："), rows)
        name_row = next(r for r in rows if r.startswith("📝 名称："))
        self.assertIn(".%sS01E04" % ZWSP, name_row)
        self.assertEqual(
            name_row.replace(ZWSP, ""),
            "📝 名称：家在澳门.S01E04.2160p.WEB-DL.HDR.H265-MWeb")

    def test_notify_already_swapped_ingest_unchanged_order(self):
        p = _plugin()
        body = ("📡 来源：MP搜索 · 馒头\n📺 季集：S01 E3\n"
                "📝 名称：家在澳门.S01E03.2160p.WEB-DL\n"
                "🕐 时间：2026-12-22 12:15:57\n🎬 TMDB：279592")
        self.assertTrue(p._notify("🎬 《家在澳门》(2026)\n新入库剧集", body))
        rows = [r for r in p.sent[0]["text"].split("\n") if r.strip()]
        self.assertTrue(rows[0].startswith("📡 来源："), rows)
        self.assertTrue(rows[3].startswith("🕐 时间："), rows)


if __name__ == "__main__":
    unittest.main()
