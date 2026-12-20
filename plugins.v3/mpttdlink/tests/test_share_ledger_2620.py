# -*- coding: utf-8 -*-
"""2.6.20 快捷配置分享 STRM 失败台账：真失败过滤/标红/接口/前端切换。"""
import os
import unittest

from _harness import ROOT, load_plugin

M = load_plugin()


class ShareLedgerFilterTest(unittest.TestCase):
    def test_only_true_failures_and_red(self):
        rep = {"at": "2026-12-21 05:00:00", "items": [
            {"category": "违规", "library_has": 0, "title": "A"},
            {"category": "违规", "library_has": 1, "title": "B"},
            {"category": "未解释", "library_has": 0, "title": "C"},
            {"category": "未识别", "library_has": None, "title": "D"},
            {"category": "提取失败", "library_has": 1, "title": "E"},
            {"category": "整理失败", "library_has": 1,
             "message": "保留现有版本，删除新文件：HDR10>SDR", "title": "F"},
            {"category": "已入库", "title": "G"},
        ]}
        out = M.MpTtdLink._filter_share_ledger_failures(rep)
        self.assertEqual(out["total"], 5)
        self.assertEqual(out["red"], 1)
        self.assertTrue(out["items"][0]["red"])
        self.assertFalse(out["items"][1]["red"])
        self.assertNotIn("F", [i["title"] for i in out["items"]])

    def test_api_pending_and_stored(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._data = {}
        p._load_data = lambda k, d=None: p._data.get(k, d)
        r = p.api_share_ledger_failures()
        self.assertTrue(r["data"]["pending"])
        p._data["share_ledger_report"] = {"total": 1, "red": 1, "items": []}
        r2 = p.api_share_ledger_failures()
        self.assertEqual(r2["data"]["red"], 1)

    def test_frontend_toggle_and_route(self):
        with open(os.path.join(ROOT, "frontend/src/AppPage.vue"),
                  encoding="utf-8") as fh:
            app = fh.read()
        self.assertIn("分享STRM台账", app)
        self.assertIn("toggleShareLedger", app)
        self.assertIn("/share_ledger_failures", app)
        self.assertIn("库里没有STRM版", app)
        with open(os.path.join(ROOT, "__init__.py"), encoding="utf-8") as fh:
            s = fh.read()
        self.assertIn('"/share_ledger_failures"', s)
        self.assertIn("share_ledger_report", s)


if __name__ == "__main__":
    unittest.main()
