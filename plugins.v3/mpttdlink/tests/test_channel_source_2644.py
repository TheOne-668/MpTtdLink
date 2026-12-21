# -*- coding: utf-8 -*-
"""2.6.44 渠道与来源划分定稿回归：6 渠道判定序、RSS、手动/频道/
115、claim 锁定、防污染、TG 同口径、验真 20/60、版本一致。"""
import os
import unittest

from _harness import load_plugin, package_version, ROOT

M = load_plugin()
C = M._classify_origin_channel


class ClassifyTest(unittest.TestCase):
    def test_mp_search_plugin_manual_activity(self):
        self.assertEqual(C({"mp": True, "site": "馒头",
                            "plugin_direct": True})["display_cat"], "MP搜索")
        self.assertEqual(C({"mp": True, "site": "馒头",
                            "note_source": "Manual"})["origin_channel"],
                         "mp_search")
        r = C({"mp": True, "site": "天空", "activity": "search"})
        self.assertEqual((r["display_cat"], r["channel_full"]),
                         ("MP搜索", "MP-PT 主动搜索"))

    def test_mp_rss_refresh(self):
        r = C({"mp": True, "site": "观众", "activity": "refresh"})
        self.assertEqual((r["origin_channel"], r["display_cat"],
                          r["channel_full"], r["trigger_detail"]),
                         ("mp_rss", "MP-RSS", "MP-PT RSS 监控", "RSS 推送"))

    def test_mp_unknown_history_no_guess(self):
        r = C({"mp": True, "site": "馒头"})
        self.assertEqual((r["origin_channel"], r["display_cat"],
                          r["trigger_detail"]),
                         ("unknown", "MP-PT", "触发方式：未知"))

    def test_order_manual_channel_ttd_stock(self):
        self.assertEqual(C({"manual": True})["origin_channel"], "manual_link")
        self.assertEqual(C({"manual": True})["origin_detail"], "机器人")
        r = C({"channel_name": "", "message_url": "https://t.me/abc_channel/123"})
        self.assertEqual((r["origin_channel"], r["origin_detail"]),
                         ("channel_monitor", "abc_channel"))
        r = C({"channel_name": "", "message_url": "https://t.me/c/12345/9"})
        self.assertEqual(r["origin_detail"], "频道未知")
        self.assertEqual(C({"ttd": True, "platform": "观影"})["display_cat"],
                         "TTD搜索")
        r = C({"stock": True})
        self.assertEqual((r["display_cat"], r["origin_detail"]),
                         ("115网盘", "115存量"))

    def test_claim_lock_wins(self):
        claim = {"engine": "mp_qb", "channel": "mp",
                 "version_snapshot": {"origin_channel": "mp_rss",
                                      "trigger_type": "rss_refresh",
                                      "trigger_detail": "RSS 推送",
                                      "origin_detail": "观众"}}
        r = C({"claim": claim, "manual": True, "ttd": True})
        self.assertEqual(r["origin_channel"], "mp_rss")
        f = M.MpTtdLink._claim_source_fields(claim)
        self.assertEqual((f["display_cat"], f["source_sub"]), ("MP-RSS", "观众"))
        # 旧 claim 无结构化字段：mp_qb 不猜、ttd_115 认 TTD搜索
        f = M.MpTtdLink._claim_source_fields(
            {"engine": "mp_qb", "channel": "mp",
             "version_snapshot": {"origin": "MP · 馒头"}})
        self.assertEqual(f["display_cat"], "MP-PT")
        f = M.MpTtdLink._claim_source_fields(
            {"engine": "ttd_115", "channel": "re0", "version_snapshot": {}})
        self.assertEqual((f["display_cat"], f["source_sub"]), ("TTD搜索", "Re0"))


class RecordsClassifyTest(unittest.TestCase):
    def test_apply_classification(self):
        recs = [
            {"source_cat": "MP-PT", "source_sub": "馒头", "channel": "pt",
             "organize_method": "115/分享整理"},
            {"source_cat": "主动订阅", "source_sub": "多渠道",
             "origin_detail": "多渠道构成（按集）：\n· 主动订阅/Re0：S01E01（1集）"},
            {"source_cat": "115频道监控", "source_sub": "",
             "message_url": "https://t.me/movie_chan/1"},
            {"source_cat": "手动链接", "source_sub": "机器人"},
            {"source_cat": "115存量", "source_sub": "",
             "organize_method": "115/分享整理"},
            {"source_cat": "MP-PT", "source_sub": "观众", "channel": "pt",
             "plugin_direct": True},
        ]
        M.MpTtdLink._apply_channel_classification(recs, [])
        self.assertEqual([r["display_cat"] for r in recs],
                         ["MP-PT", "TTD搜索", "频道监控", "手动链接",
                          "115网盘", "MP搜索"])
        self.assertEqual(recs[1]["source_sub"], "多来源")
        self.assertIn("TTD搜索/Re0", recs[1]["origin_detail"])
        self.assertNotIn("主动订阅", recs[1]["origin_detail"])
        self.assertEqual(recs[2]["origin_detail"], "movie_chan")
        # 整理方式不覆盖渠道
        self.assertEqual(recs[0]["organize_method"], "115/分享整理")


class TgLabelTest(unittest.TestCase):
    def test_tg_same_caliber(self):
        L = M.MpTtdLink._integrated_source_label
        self.assertEqual(
            L({"path_kind": "mp_local"}, {}, {},
              {"note_source": "Manual", "site": "馒头", "downloader": "qb"}, 1),
            "MP·站点下载（MP-PT 主动搜索 · 馒头）")
        self.assertEqual(
            L({"path_kind": "mp_local"}, {}, {},
              {"note_source": "Subscribe", "site": "观众",
               "subscription_activity": "refresh", "downloader": "qb"}, 1),
            "MP·站点下载（MP-PT RSS 监控 · 观众）")
        self.assertEqual(
            L({"path_kind": "mp_local"}, {}, {},
              {"note_source": "Subscribe", "site": "馒头",
               "downloader": "qb"}, 1),
            "MP·站点下载（MP-PT · 馒头）")
        self.assertEqual(
            L({"path_kind": "ttd115"}, {"cand_source": "guanying"}, {}, {}, 1),
            "TTD·115网盘整理（TTD搜索 · 观影）")
        D = M.MpTtdLink._integrated_download_source
        self.assertEqual(D({"source": "Subscribe", "has_subscription": True,
                            "site": "观众"})[0],
                         "MP·站点下载（MP-PT · 观众）")
        self.assertEqual(D({"source": "Manual", "site": "馒头"})[0],
                         "MP·站点下载（MP-PT 主动搜索 · 馒头）")
        # 防污染：mp_qb 串标重建不带 TTD/主动订阅
        g = M.MpTtdLink._guard_notify_source(
            "TTD·115网盘整理（TTD搜索 · Re0）", engine="mp_qb", site="馒头")
        self.assertNotIn("TTD", g)
        self.assertNotIn("主动订阅", g)


class VerifyWindowTest(unittest.TestCase):
    def test_20_60_no_15(self):
        for rel in ("verifier/emby_verifier.py", "notify/renderer.py",
                    "docs/architecture.md", "docs/records-rules.md",
                    "README.md", "frontend/src/rulesFlows.js"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("超过 15 分钟", text, rel)
            self.assertNotIn("warn_grace_minutes: int = 15", text, rel)
        with open(os.path.join(ROOT, "verifier/emby_verifier.py"),
                  encoding="utf-8") as fh:
            self.assertIn("warn_grace_minutes: int = 60", fh.read())

    def test_version_consistent(self):
        self.assertEqual(M.MpTtdLink.plugin_version, package_version())
        self.assertEqual(package_version(), M.MpTtdLink.plugin_version)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            self.assertIn("v" + package_version(), fh.read())


if __name__ == "__main__":
    unittest.main()
