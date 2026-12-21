# v2.6.28 记录标注终极规格 16 处回归（后端关键项 + 前端源码契约）
import os
import subprocess
import unittest

from _harness import ROOT, load_plugin

M = load_plugin()


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


class BackendUltimateTest(unittest.TestCase):
    def test_01_enrich_skips_deleted_failed_filter(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._snap_incr_cache = {"emby_times": {
            "ts": 9999999999, "ep_map": {}, "movie_map": {"片": "2026-12-21 01:00:00"},
            "ep_paths": {}, "movie_paths": {"片": ["/media/片.strm"]}}}
        recs = [
            {"title": "片", "eps": "电影", "status": "已删除",
             "emby_at": "2026-12-21 01:00:00", "emby_path": "/x", "at_raw": "2026-12-20 01:00:00"},
            {"title": "片", "eps": "电影", "status": "主动删除", "at_raw": "2026-12-20 01:00:00"},
            {"title": "片", "eps": "电影", "status": "整理失败", "is_failed": True, "at_raw": "2026-12-20 01:00:00"},
            {"title": "片", "eps": "电影", "status": "过滤", "at_raw": "2026-12-20 01:00:00"},
        ]
        p._enrich_record_emby_times(recs)
        for r in recs:
            self.assertEqual(r.get("emby_at") or "", "")
            self.assertNotIn("emby_path", r)

    def test_05_display_at_single_main_time(self):
        ok = {"title": "x", "status": "已入库", "at_raw": "2026-12-20 07:31:00",
              "organize_at": "2026-12-21 01:10:00", "transfer_at": "2026-12-20 07:00:00"}
        pend = {"title": "y", "status": "转存待整理", "at_raw": "2026-12-20 07:31:00",
                "organize_at": "2026-12-21 01:10:00"}
        dele = {"title": "z", "status": "已删除", "at_raw": "2026-12-19 07:31:00",
                "organize_at": "2026-12-21 01:10:00"}
        M.MpTtdLink._apply_records_labeling_rules([ok, pend, dele], [])
        self.assertEqual(ok["display_at"], "2026-12-21 01:10:00")
        self.assertEqual(ok["real_at"], ok["display_at"])
        self.assertEqual(pend["display_at"], "2026-12-20 07:31:00")
        self.assertEqual(dele["display_at"], "2026-12-19 07:31:00")

    def test_11_mp_pt_reason_not_ttd(self):
        rec = {"title": "x", "status": "已入库", "source": "MP-PT", "source_cat": "MP-PT",
               "reason": "TTD转存入库", "decision_reason": "TTD转存入库",
               "at_raw": "2026-12-21 01:00:00", "organize_at": "2026-12-21 01:00:00"}
        M.MpTtdLink._apply_records_labeling_rules([rec], [])
        self.assertEqual(rec["reason"], "MP-PT下载入库")
        self.assertEqual(rec["decision_reason"], "MP-PT下载入库")

    def test_12_annotate_excludes_backfill_and_prev_real_origin(self):
        share = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已洗版",
                 "source": "主动订阅（观影）", "source_cat": "主动订阅", "source_sub": "观影",
                 "organize_method": "115/分享整理", "origin_source": "主动订阅 · 观影",
                 "at_raw": "2026-12-21 03:38:00", "channel": "cloud"}
        prev_org = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                    "source": "115 网盘整理", "organize_method": "115/网盘整理",
                    "at_raw": "2026-12-20 03:38:00", "channel": "cloud"}
        prev_real = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                     "source": "MP-PT", "source_sub": "观众",
                     "at_raw": "2026-12-19 03:38:00", "channel": "pt"}
        M.MpTtdLink._annotate_share_origin([share, prev_org], [prev_real])
        self.assertEqual(share.get("prev_origin_source"), "MP-PT/观众")

    def test_12_origin_time_not_organize_minute(self):
        share = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                 "source": "115 分享整理", "organize_method": "115/分享整理",
                 "at_raw": "2026-12-21 03:38:00", "channel": "cloud"}
        backfill = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                    "source": "主动订阅（Re0）", "is_backfill": True,
                    "at_raw": "2026-12-21 03:38:00", "channel": "cloud"}
        real = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已转存",
                "source": "主动订阅（观影）", "source_cat": "主动订阅", "source_sub": "观影",
                "transfer_at": "2026-12-21 01:00:00",
                "at_raw": "2026-12-21 01:00:00", "channel": "cloud"}
        M.MpTtdLink._annotate_share_origin([share, backfill, real], [])
        self.assertEqual(share.get("origin_source"), "主动订阅（观影）")
        self.assertEqual(share.get("origin_at_raw"), "2026-12-21 01:00:00")

    def test_12_share_rows_not_origin_candidates(self):
        # 分享行互认防回归：两条同剧分享行不能互作最初来源标 115存量
        a = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
             "source": "115存量", "source_cat": "115存量",
             "organize_method": "115/分享整理",
             "at_raw": "2026-12-21 03:38:00", "channel": "cloud"}
        b = dict(a, eps="S01E06", at_raw="2026-12-20 03:38:00")
        real = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已转存",
                "source": "主动订阅（观影）", "source_cat": "主动订阅",
                "source_sub": "观影", "transfer_at": "2026-12-21 01:00:00",
                "at_raw": "2026-12-21 01:00:00", "channel": "cloud"}
        M.MpTtdLink._annotate_share_origin([a, b, real], [])
        self.assertEqual(a.get("origin_source"), "主动订阅（观影）")
        self.assertEqual(a.get("source"), "主动订阅（观影）")
        self.assertEqual(a.get("source_cat"), "主动订阅")

    def test_13_downloader_ttd_and_stock(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._integrated_ctx_fallback = lambda *a: {}
        ttd = {"title": "活着", "eps": "电影", "status": "已入库",
               "source": "115 分享整理", "downloader": "TTD",
               "at_raw": "2026-12-20 01:00:00", "channel": "cloud"}
        stock = {"title": "老片", "eps": "电影", "status": "已入库",
                 "source": "115 分享整理",
                 "at_raw": "2026-12-20 01:00:00", "channel": "cloud"}
        p._fix_record_labels([ttd, stock], [], [])
        self.assertEqual(ttd["source_cat"], "主动订阅")
        self.assertEqual(ttd["source_sub"], "TTD")
        self.assertEqual(stock["source"], "115存量")

    def test_ghost_subscription_none_eliminated(self):
        ghost = {"title": "订阅 #None", "sid": None, "eps": "movie",
                 "status": "已转存", "source_cat": "主动订阅", "source_sub": "Re0",
                 "transfer_at": "2026-12-19 23:30:07",
                 "at_raw": "2026-12-19 23:30:07", "channel": "cloud"}
        real = {"title": "真片名", "sid": 9, "eps": "电影", "status": "已入库",
                "source_cat": "主动订阅", "source_sub": "Re0",
                "organize_at": "2026-12-20 00:10:00",
                "at_raw": "2026-12-20 00:10:00", "channel": "cloud"}
        orphan = dict(ghost, transfer_at="2026-12-01 00:00:00",
                      at_raw="2026-12-01 00:00:00")
        transfers = [ghost, real, orphan]
        M.MpTtdLink._apply_records_labeling_rules(transfers, [])
        self.assertEqual([r["title"] for r in transfers], ["真片名"])
        self.assertEqual(real["transfer_at"], "2026-12-19 23:30:07")

    def test_origin_rehome_manual_bot_tmdb(self):
        stock = {"title": "活着", "eps": "电影", "status": "已入库",
                 "source": "115存量", "source_cat": "115存量",
                 "torrent_name": "活着 (1994) - 1080p.BluRay.strm",
                 "at_raw": "2026-12-21 03:43:00", "channel": "cloud"}
        ev = {"title": "活着", "eps": "电影", "status": "已入库",
              "source": "主动订阅（TTD）", "source_cat": "主动订阅",
              "source_sub": "TTD", "downloader": "TTD",
              "torrent_name": "活着 (1994) 1080p.mkv",
              "at_raw": "2026-12-01 01:00:00", "channel": "pt"}
        bot_stock = {"title": "机器人片", "eps": "电影", "status": "已入库",
                     "source": "115存量", "source_cat": "115存量",
                     "at_raw": "2026-12-21 03:43:00", "channel": "cloud"}
        bot_ev = {"title": "机器人片", "eps": "电影", "status": "已转存",
                  "source": "手动链接（TelegramBot）", "source_cat": "手动链接",
                  "source_sub": "TelegramBot",
                  "at_raw": "2026-12-20 01:00:00", "channel": "cloud"}
        transfers = [stock, bot_stock, bot_ev]
        M.MpTtdLink._apply_records_labeling_rules(transfers, [ev])
        self.assertEqual(stock["source_cat"], "主动订阅")
        self.assertEqual(stock["source_sub"], "TTD")
        self.assertEqual(bot_stock["source_cat"], "手动链接")
        self.assertEqual(bot_stock["source_sub"], "机器人")

    def test_07_strict_dedup_channel_id(self):
        r1 = {"id": "x1", "channel": "cloud", "title": "双胞胎", "eps": "电影",
              "status": "已入库", "source": "主动订阅（观影）",
              "source_cat": "主动订阅", "at_raw": "2026-12-21 01:00:00"}
        transfers = [r1, dict(r1), dict(r1, channel="pt")]
        M.MpTtdLink._apply_records_labeling_rules(transfers, [])
        self.assertEqual(len(transfers), 2)

    def test_16_pipeline_order_fix_before_annotate(self):
        src = read("__init__.py")
        i_fix = src.index("self._fix_record_labels(snap[\"recent_transfers\"]")
        i_ann = src.index("self._annotate_share_origin(snap[\"recent_transfers\"]")
        self.assertLess(i_fix, i_ann)


class FrontendContractTest(unittest.TestCase):
    def test_helpers_contract(self):
        h = read("frontend/src/utils/helpers.js")
        self.assertIn("isAborted", h)                       # #2
        self.assertNotIn("origAt", h)                       # #3 最初来源不拼时间
        self.assertIn("已入库（时间未记录）", h)              # #4
        self.assertIn("已刷新（原建档", h)                   # #4
        self.assertIn("recDisplayAt", h)                    # #5
        qual = h[h.index("function computeQualPts"):h.index("function stripWebDl")]
        self.assertNotIn("r.downloader", qual)                # #14
        self.assertIn("compactStageSub", h)                 # #14
        self.assertIn('"115存量"', h)                       # #13

    def test_records_card_contract(self):
        c = read("frontend/src/components/RecordsCard.vue")
        self.assertIn("chipPredicate", c)                   # #9 同谓词
        self.assertIn("近7日失败", c)                        # #9 口径
        self.assertIn("overflow-wrap: anywhere", c)         # #6 防裁字
        self.assertIn("recModeText(r, sortMode)", c)        # #5 2.6.40 左侧口径时间
        self.assertIn("_reasonDisp", c)                     # #8
        self.assertIn("originLabel(r)", c)                  # 收口纯最初来源

    def test_show_detail_contract(self):
        d = read("frontend/src/components/ShowDetail.vue")
        self.assertIn("recDisplayText(r)", d)               # #15
        self.assertIn("overflow-wrap: anywhere", d)
        self.assertIn("_reasonDisp", d)

    def test_docs_and_rules_page(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "docs/records-rules.md")))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "docs/records-labeling-rules.md")))
        readme = read("README.md")
        self.assertIn("docs/records-rules.md", readme)
        self.assertIn("docs/architecture.md", readme)
        flows = read("frontend/src/rulesFlows.js")
        self.assertIn("labelingAreas", flows)
        self.assertIn("全状态机矩阵", flows)

    def test_helpers_mjs(self):
        node = subprocess.run(
            ["node", os.path.join(ROOT, "tests/test_records_ultimate_2628.mjs")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(node.returncode, 0, node.stdout + node.stderr)


if __name__ == "__main__":
    unittest.main()
