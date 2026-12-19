# -*- coding: utf-8 -*-
"""v2.3.16 今日已花积分口径：解锁日志对账含内置监控等其他解锁。"""
import importlib.util
import json
import pathlib
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("toolbox_plugin", ROOT / "plugin.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

TODAY = time.strftime("%Y-%m-%d")


def log_line(hm, msg):
    return "%s %s:00.000 - hdhive_unlock - INFO - %s" % (TODAY, hm, msg)


class ParseUnlockLogTest(unittest.TestCase):
    def test_paid_free_already_failed(self):
        lines = [
            log_line("13:31", "🧾 分享详情: 积分=10, 解锁状态=未解锁"),
            log_line("13:31", "✅ 解锁成功！链接: https://example.invalid/a"),
            log_line("13:32", "🧾 分享详情: 积分=0, 解锁状态=未解锁"),
            log_line("13:32", "🎉 获取成功（免费资源）: https://example.invalid/b"),
            log_line("13:33", "🧾 分享详情: 积分=10, 解锁状态=已解锁"),
            log_line("13:33", "✅ 解锁成功！链接: https://example.invalid/c"),
            log_line("13:34", "🧾 分享详情: 积分=10, 解锁状态=未解锁"),
            log_line("13:34", "❌ 解锁失败: boom"),
            log_line("13:35", "🧾 分享详情: 积分=10, 解锁状态=未解锁"),
            log_line("13:35", "✅ 解锁成功！链接: https://example.invalid/d"),
        ]
        total, recs = plugin._parse_re0_unlock_log(lines, TODAY)
        self.assertEqual(total, 20)
        self.assertEqual([r["points"] for r in recs], [10, 10])

    def test_other_day_ignored(self):
        lines = [
            "2020-01-01 13:31:00.000 - hdhive_unlock - INFO - "
            "🧾 分享详情: 积分=10, 解锁状态=未解锁",
            "2020-01-01 13:31:01.000 - hdhive_unlock - INFO - ✅ 解锁成功",
        ]
        total, _ = plugin._parse_re0_unlock_log(lines, TODAY)
        self.assertEqual(total, 0)


class LedgerMergeTest(unittest.TestCase):
    def _ledger(self, sub, gate_pts, log_total):
        tmp = tempfile.mkdtemp()
        root = pathlib.Path(tmp)
        (root / "hdhive-daily-ledger.json").write_text(json.dumps({
            "date": TODAY, "transfers": [], "total": sub,
            "sub_total": sub, "gate_points": gate_pts, "gate_records": [],
            "enforced": False, "notified": False}), encoding="utf-8")
        data_dir = root / "plugins" / "mp-ttd-link-toolbox" / "data"
        data_dir.mkdir(parents=True)
        orig = plugin._read_re0_unlock_log_today
        orig_gate = plugin._read_re0_gate_spent_today
        plugin._read_re0_unlock_log_today = lambda today=None: (
            log_total,
            [{"time": "13:31", "points": 10}] * (log_total // 10))
        plugin._read_re0_gate_spent_today = lambda d: (gate_pts, [])
        try:
            return plugin._read_hdhive_ledger(str(data_dir))
        finally:
            plugin._read_re0_unlock_log_today = orig
            plugin._read_re0_gate_spent_today = orig_gate

    def test_builtin_50_shows_50(self):
        led = self._ledger(sub=0, gate_pts=0, log_total=50)
        self.assertEqual(led["total"], 50)
        self.assertEqual(led["other_total"], 50)
        self.assertEqual(led["paid_total"], 50)

    def test_no_double_count_gate_and_sub(self):
        led = self._ledger(sub=10, gate_pts=20, log_total=50)
        self.assertEqual(led["total"], 50)
        self.assertEqual(led["other_total"], 20)

    def test_ledger_ahead_of_log_keeps_ledger(self):
        led = self._ledger(sub=30, gate_pts=20, log_total=40)
        self.assertEqual(led["total"], 50)
        self.assertEqual(led["other_total"], 0)


if __name__ == "__main__":
    unittest.main()
