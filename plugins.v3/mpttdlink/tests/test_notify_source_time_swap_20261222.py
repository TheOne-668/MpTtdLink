# -*- coding: utf-8 -*-
"""2026-12-22 哥哥定：整合通知「来源」行与「时间」行对调，
其余不变；下载/转存/入库/洗版/实体化/新增订阅/整理失败共用。"""
import unittest

from _harness import load_plugin, new_plugin

M = load_plugin()


class SwapSourceTimeTest(unittest.TestCase):
    def test_swap_positions_others_unchanged(self):
        lines = ["", "🕐 时间：2026-12-22 12:00:00", "📺 季集：S01 E01",
                 "🌟 质量：WEB-DL 2160p", "📚 类型：电视剧",
                 "📡 来源：MP-RSS · 观众", "🎬 TMDB：123"]
        out = M._swap_source_time_lines(lines)
        self.assertEqual(out[1], "📡 来源：MP-RSS · 观众")
        self.assertEqual(out[5], "🕐 时间：2026-12-22 12:00:00")
        self.assertEqual(out[2:5], lines[2:5])
        self.assertEqual(out[0], "")
        self.assertEqual(out[6], "🎬 TMDB：123")

    def test_missing_line_unchanged(self):
        self.assertEqual(M._swap_source_time_lines(["🕐 时间：x"]),
                         ["🕐 时间：x"])
        self.assertEqual(M._swap_source_time_lines(["📡 来源：y"]),
                         ["📡 来源：y"])
        self.assertEqual(M._swap_source_time_lines([]), [])

    def test_multi_source_only_first_swaps(self):
        lines = ["🕐 时间：t", "📦 资源1：E01", "📡 来源：MP搜索 · 馒头",
                 "📦 资源2：E02", "📡 来源：TTD搜索 · 观影"]
        out = M._swap_source_time_lines(lines)
        self.assertEqual(out[0], "📡 来源：MP搜索 · 馒头")
        self.assertEqual(out[2], "🕐 时间：t")
        self.assertEqual(out[4], "📡 来源：TTD搜索 · 观影")

    def test_integrated_batch_source_first_time_at_source_pos(self):
        plugin = new_plugin(M)
        plugin._integrated_notify = True
        plugin._notify_enabled = True
        plugin._notify_switches = {}
        plugin.sent = []
        plugin.post_message = lambda **kw: plugin.sent.append(kw)
        plugin._notify_poster = lambda *a, **kw: ""
        plugin._integrated_ledger_load = lambda: {"items": {},
                                                   "wash_evidence": {}}
        plugin._integrated_ledger_save = lambda ledger: None
        item = {"kind": "tv", "title": "测试剧", "year": 2026,
                "season": 1, "episode": 1, "tmdb_id": 999,
                "path": "/media/02-电视剧/测试剧 (2026)/Season 01/x.mkv",
                "at": "2026-12-22T12:00:00+08:00", "key": "tv:999:1:1",
                "_source": "MP-RSS · 观众", "_quality": "WEB-DL 2160p",
                "_size": "4.00GB", "rating": 8.0, "genres": [],
                "overview": ""}
        plugin._integrated_notify_batch(
            [item], {"title": "测试剧", "tmdb_dict": None}, False)
        self.assertEqual(len(plugin.sent), 1)
        text = plugin.sent[0].get("text") or ""
        rows = [r for r in text.split("\n") if r.strip()]
        self.assertTrue(rows[0].startswith("📡 来源：MP-RSS · 观众"), rows)
        src_i = next(i for i, r in enumerate(rows)
                     if r.startswith("📡 来源："))
        time_i = next(i for i, r in enumerate(rows)
                      if r.startswith("🕐 时间："))
        self.assertLess(src_i, time_i)
        # 时间落在原来源位置（类型行之后、TMDB 行之前/末尾区）
        type_i = next(i for i, r in enumerate(rows)
                      if r.startswith("📚 类型："))
        self.assertLess(type_i, time_i)


if __name__ == "__main__":
    unittest.main()


class YangmingSourceChannelTest(unittest.TestCase):
    """扬名立万 2026-12-22 08:50 春天洗版下载：日志证 MP 订阅
    定时洗版搜索（08:44 定时检查搜站、08:49:55 继续洗版、
    08:50:28 wash_serial 提交），非 RSS；旧 claim 锁 unknown
    致实体化通知兜底 MP-PT·春天。有证据须显 MP搜索·春天。"""

    def _claim(self, oc):
        return {"engine": "mp_qb", "channel": "mp",
                "version_snapshot": {"origin_channel": oc,
                                     "trigger_type": oc,
                                     "origin_detail": "春天",
                                     "origin": "mp_qb/mp"}}

    def test_locked_mp_search_shows_specific(self):
        f = M.MpTtdLink._claim_source_fields(self._claim("mp_search"))
        self.assertEqual(f["source"], "MP搜索 · 春天")
        self.assertEqual(f["source_cat"], "MP搜索")

    def test_locked_mp_rss_shows_specific(self):
        f = M.MpTtdLink._claim_source_fields(self._claim("mp_rss"))
        self.assertEqual(f["source"], "MP-RSS · 春天")

    def test_unknown_still_fallback_no_guess(self):
        f = M.MpTtdLink._claim_source_fields(self._claim("unknown"))
        self.assertEqual(f["source"], "MP-PT · 春天")

    def test_unknown_claim_with_dl_activity_evidence(self):
        label = M.MpTtdLink._integrated_source_label(
            {"path_kind": "mp_local"}, {}, {},
            {"subscription_activity": "search", "site": "春天",
             "downloader": "qb"}, 857, claim=self._claim("unknown"))
        self.assertIn("MP搜索 · 春天", label)
        label2 = M.MpTtdLink._integrated_source_label(
            {"path_kind": "mp_local"}, {}, {},
            {"subscription_activity": "refresh", "site": "春天",
             "downloader": "qb"}, 857, claim=self._claim("unknown"))
        self.assertIn("MP-RSS · 春天", label2)
