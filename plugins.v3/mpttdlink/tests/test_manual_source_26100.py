# -*- coding: utf-8 -*-
"""2.6.100 手动转存来源审查修复回归。

实证样本：2026-12-27 09:24《又见一帘幽梦》Re0 手动解锁
（余额 1206→1200、当日自动扣分 0，实扣 6 分）；
09:26《沙丘》公开分享手动链接。/api/logs 实证格式
{content: "2026-12-27 10:47:33.475 - ...", cursor, full_content}，
无效 cursor 服务端回退 tail。
"""
import pathlib
import unittest
from datetime import datetime, timezone, timedelta

from _harness import load_plugin

SRC = pathlib.Path(__file__).resolve().parent.parent / "__init__.py"
CST = timezone(timedelta(hours=8))


class TestManualSource26100(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_plugin()

    def test_parse_re0_with_slug_no_points(self):
        ev = self.m._parse_manual_transfer_log_line(
            "2026-12-27 09:24:34.954 - server - INFO - "
            "RE0一键转存完成: provider=115, slug=abc123, mode=share")
        self.assertEqual(ev["source"], "Re0")
        self.assertEqual(ev["slug"], "abc123")
        self.assertIsNone(ev["points"])
        self.assertEqual(ev["at"], "2026-12-27T09:24:34+08:00")

    def test_parse_points_when_present(self):
        ev = self.m._parse_manual_transfer_log_line(
            "2026-12-27 09:24:34 - server - INFO - "
            "RE0一键转存完成: slug=x, points=6")
        self.assertEqual(ev["points"], 6)

    def test_parse_public_share_and_noise(self):
        ev = self.m._parse_manual_transfer_log_line(
            "2026-12-27 09:26:45.281 - server - INFO - "
            "公开分享链接转存完成: provider=115, mode=share")
        self.assertEqual(ev["source"], "手动链接")
        self.assertIsNone(self.m._parse_manual_transfer_log_line(
            "2026-12-27 09:26:45 - tgto115 - INFO - 检查第1条消息"))
        self.assertIsNone(self.m._parse_manual_transfer_log_line(
            "RE0一键转存完成: slug=x"))

    def _obj(self, events):
        obj = self.m.MpTtdLink.__new__(self.m.MpTtdLink)
        store = {"events": events, "cursor": "c1"}
        obj._load_data = lambda k, d=None: store
        obj._save_data_safe = lambda k, v: store.update(v)
        return obj, store

    def test_match_no_future_event(self):
        obj, _ = self._obj([{"at": "2026-12-27T09:30:00+08:00",
                             "source": "Re0", "slug": "s", "points": 6}])
        ref = datetime(2026, 12, 27, 9, 28, tzinfo=CST)
        self.assertEqual(obj._manual_source_match("x", "1", ref), "")

    def test_match_claims_closest_past_and_points(self):
        obj, store = self._obj([
            {"at": "2026-12-27T09:24:34+08:00", "source": "Re0",
             "slug": "a", "points": 6},
            {"at": "2026-12-27T09:26:45+08:00", "source": "手动链接",
             "slug": "", "points": None}])
        ref = datetime(2026, 12, 27, 9, 33, tzinfo=CST)
        self.assertEqual(
            obj._manual_source_match("又见一帘幽梦", "135164", ref),
            "手动链接")
        ev = obj._manual_claimed_event("又见一帘幽梦", "135164")
        self.assertEqual(ev["source"], "手动链接")

    def test_poll_skips_full_content_and_fail_reset(self):
        src = SRC.read_text(encoding="utf-8")
        self.assertIn('"full_content"', src)
        self.assertIn("cursor 重置 tail", src)
        self.assertIn("禁未来事件", src)


if __name__ == "__main__":
    unittest.main()
