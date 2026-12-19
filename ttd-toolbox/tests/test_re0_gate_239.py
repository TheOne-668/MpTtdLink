# -*- coding: utf-8 -*-
"""v2.3.9 Re0 gate 门控回归：积压保护 + 查缺去重口径。

覆盖哥哥批准的门控方案在 gate 层的可测部分：
- 积压轮次付费封顶、正常轮次不封顶（只受日上限管）
- 同集 A/B：transferred_eps 记账后同集不再判缺（纯逻辑复刻判断链）
- 已有集（note/账本 have/未知）不判缺，免费不走查缺
"""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
toolbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolbox)


class BacklogCapTest(unittest.TestCase):
    def test_normal_round_no_cap(self):
        self.assertIsNone(toolbox._re0_backlog_paid_cap(0))
        self.assertIsNone(toolbox._re0_backlog_paid_cap(5))
        self.assertIsNone(toolbox._re0_backlog_paid_cap(toolbox.RE0_BACKLOG_POSTS))

    def test_backlog_round_capped(self):
        cap = toolbox._re0_backlog_paid_cap(toolbox.RE0_BACKLOG_POSTS + 1)
        self.assertEqual(cap, toolbox.RE0_BACKLOG_PAID_CAP)
        self.assertEqual(toolbox._re0_backlog_paid_cap(200),
                         toolbox.RE0_BACKLOG_PAID_CAP)

    def test_bad_input_no_cap(self):
        self.assertIsNone(toolbox._re0_backlog_paid_cap(None))
        self.assertIsNone(toolbox._re0_backlog_paid_cap("x"))

    def test_version_bumped(self):
        self.assertEqual(toolbox.PLUGIN_MANIFEST["version"],
                         json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"])


def missing_eps(tmdb_id, season, eps, transferred_eps, have, org_eps, states):
    """复刻 _re0_gate 付费查缺判断链（与 plugin.py 同口径）。"""
    missing = []
    for ep in eps:
        key = "%d:%d:%d" % (tmdb_id, season, ep)
        if key in transferred_eps:
            continue
        if ep in have:
            continue
        if ep in org_eps:
            continue
        if states.get(key) == "have":
            continue
        if states.get(key) == "unknown":
            continue
        missing.append(ep)
    return missing


class MissingDedupTest(unittest.TestCase):
    def test_same_episode_ab_only_missing_once(self):
        # A 分享转存后记账，B 同集不同链接再来：不再判缺、不扣分
        transferred = {"106449:1:205": {"at": "x", "slug": "a" * 32, "points": 10}}
        self.assertEqual(
            missing_eps(106449, 1, [205], transferred, set(), set(), {}), [])

    def test_already_have_skips_paid(self):
        # MP note 已有 / 账本 have / 今日已整理：都不判缺
        self.assertEqual(missing_eps(1, 1, [3], {}, {3}, set(), {}), [])
        self.assertEqual(
            missing_eps(1, 1, [3], {}, set(), set(), {"1:1:3": "have"}), [])
        self.assertEqual(missing_eps(1, 1, [3], {}, set(), {3}, {}), [])

    def test_unknown_never_missing(self):
        # 查不到不编造：未知不得判缺，付费保守跳过
        self.assertEqual(
            missing_eps(1, 1, [3], {}, set(), set(), {"1:1:3": "unknown"}), [])

    def test_different_episodes_can_be_missing(self):
        # 不同集都缺：正常判缺，分别解锁扣分
        self.assertEqual(
            missing_eps(1, 1, [3, 4], {}, {3}, set(), {}), [4])


if __name__ == "__main__":
    unittest.main()
