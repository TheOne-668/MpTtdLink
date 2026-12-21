# -*- coding: utf-8 -*-
"""2.6.18 同批修复回归：_write_pri 先赋值、backfill 目标范围、
来源/状态标签一致、主动订阅来源保留、Emby 未验真不标已入库、
回写后快照即时刷新、前端定时拉快照。"""
import os
import re
import time
import unittest
from datetime import datetime, timedelta, timezone

from _harness import ROOT, load_plugin


def _src():
    with open(os.path.join(ROOT, "__init__.py"), encoding="utf-8") as fh:
        return fh.read()


class BatchFix2618Test(unittest.TestCase):
    def test_write_pri_assigned_before_dedup_compare(self):
        s = _src()
        assign = s.index("_write_pri = priority if _best_version else 1")
        compare = s.index("current >= _write_pri")
        self.assertLess(assign, compare)

    def test_backfill_target_range_filter(self):
        s = _src()
        self.assertIn("_tgt_start <= ep <= _tgt_total", s)
        self.assertIn("历史集不送 backfill", s)

    def test_no_undefined_sub(self):
        s = _src()
        seg = s[s.index("def _auto_gapfill_new_sub_inner"):s.index("def _auto_gapfill_notify_text")]
        self.assertNotIn("getattr(sub,", seg)

    def test_storage_stage_source_before_channel(self):
        m = load_plugin()
        f = m.MpTtdLink._infer_record_storage_stage
        self.assertEqual(f({"status": "已入库", "source": "115 网盘整理"}, channel="pt"), "CD2_115")
        self.assertEqual(f({"status": "已入库", "source": "主动订阅（Re0）"}, channel="pt"), "CD2_115")
        self.assertEqual(f({"status": "已入库", "source": "MP-PT"}, channel="pt"), "LOCAL")
        self.assertEqual(f({"status": "已入库", "source": "115 分享整理"}, channel="cloud"), "SHARE_STRM")

    def test_free_subscription_event_kept(self):
        s = _src()
        self.assertIn("is_transfer_ev", s)
        self.assertIn("免费主动订阅转存事件同样保留", s)

    def test_fix_record_labels_active_source_and_emby_pending(self):
        m = load_plugin()
        p = m.MpTtdLink.__new__(m.MpTtdLink)
        p._integrated_ctx_fallback = lambda tmdb, season, eps: {
            0: {"cand_source": "hdhive", "trigger_type": "scheduled"}}
        now = datetime.now(timezone(timedelta(hours=8)))
        recent = (now - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")
        old = (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        transfers = [
            {"title": "阿甘正传", "sid": 853, "eps": "电影", "status": "已入库",
             "source": "115 网盘整理", "channel": "cloud",
             "organize_at": recent, "at_raw": recent},
            {"title": "旧片", "sid": 1, "eps": "电影", "status": "已入库",
             "source": "115 网盘整理", "channel": "cloud",
             "organize_at": old, "at_raw": old},
            {"title": "已验真", "sid": 2, "eps": "电影", "status": "已入库",
             "source": "115 网盘整理", "channel": "cloud",
             "organize_at": recent, "at_raw": recent, "emby_at": recent},
        ]
        shows = [{"sid": 853, "title": "阿甘正传", "tmdb_id": 13, "season": 1},
                 {"sid": 1, "title": "旧片", "tmdb_id": 999, "season": 1},
                 {"sid": 2, "title": "已验真", "tmdb_id": 998, "season": 1}]
        # 旧片/已验真无 ctx 快照：mock 只对 tmdb=13 返回
        p._integrated_ctx_fallback = lambda tmdb, season, eps: (
            {0: {"cand_source": "hdhive", "trigger_type": "scheduled"}}
            if str(tmdb) == "13" else {})
        p._fix_record_labels(transfers, [], shows)
        self.assertTrue(transfers[0]["source"].startswith("主动订阅"), transfers[0])
        self.assertEqual(transfers[0]["status"], "待Emby验真")
        self.assertEqual(transfers[1]["status"], "已入库")
        self.assertEqual(transfers[2]["status"], "已入库")

    def test_confirm_job_refreshes_snapshot_and_frontend_polls(self):
        s = _src()
        self.assertIn('_request_snapshot_refresh("确认回写完成")', s)
        with open(os.path.join(ROOT, "frontend/src/AppPage.vue"), encoding="utf-8") as fh:
            app = fh.read()
        self.assertIn("snapTimer = setInterval", app)
        with open(os.path.join(ROOT, "frontend/src/utils/helpers.js"), encoding="utf-8") as fh:
            helpers = fh.read()
        self.assertIn("待Emby验真", helpers)
        self.assertLess(helpers.index("TTD搜索\") || src.includes(\"频道监控\")"),
                        helpers.index('rec.channel === "pt"'))


if __name__ == "__main__":
    unittest.main()
