# -*- coding: utf-8 -*-
"""v2.3.11 gate 判断顺序定稿回归（哥哥定稿流程）。

认剧 → 查积分免费/付费 → 免费直接转存（不看订阅状态/其他来源，
同链接已转过跳过）→ 付费匹配订阅（只拦未订阅，R/P/S 放行；P 不解锁、R/S 查缺）→ 上限 → 记账。
"""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
toolbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolbox)


class FreeFirstTest(unittest.TestCase):
    def test_free_transfers_regardless_state_and_have(self):
        # 免费已订阅 P/R/S 都转：判定函数不看状态、已有集也不拦
        for _state in ("R", "P", "S"):
            self.assertTrue(toolbox._re0_should_transfer(True, []))
            self.assertTrue(toolbox._re0_should_transfer(True, [205]))

    def test_free_same_slug_transfers_again(self):
        # 哥哥定：免费同链接也转，去掉去重跳过，记账不拦截
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        self.assertNotIn('if free and post["slug"] in transferred_slugs', src)
        self.assertTrue(toolbox._re0_should_transfer(True, []))


class PaidStateTest(unittest.TestCase):
    def test_paid_p_blocked(self):
        ok, reason = toolbox._re0_paid_state_decision("P")
        self.assertFalse(ok)
        self.assertIn("下载中", reason)

    def test_paid_unsubscribed_and_paused_blocked(self):
        # v2.3.21（Phase 1 规则 #10）：未订阅与暂停（S）一律阻断付费解锁
        self.assertFalse(toolbox._re0_paid_state_decision(None)[0])
        self.assertFalse(toolbox._re0_paid_state_decision("S")[0])
        self.assertTrue(toolbox._re0_should_transfer(False, [205]))
        self.assertFalse(toolbox._re0_should_transfer(False, []))

    def test_paid_r_allowed_to_check_missing(self):
        ok, _ = toolbox._re0_paid_state_decision("R")
        self.assertTrue(ok)
        # R 缺集解锁、不缺跳过
        self.assertTrue(toolbox._re0_should_transfer(False, [205]))
        self.assertFalse(toolbox._re0_should_transfer(False, []))


class OrderSourceTest(unittest.TestCase):
    def test_free_check_before_paid_state_in_source(self):
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        gate = src[src.index("def _re0_gate"):]
        self.assertLess(gate.index("free = (unlock_points"),
                        gate.index("_re0_paid_state_decision(_state)"))

    def test_unsubscribed_not_recognized_before_cost(self):
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        gate = src[src.index("def _re0_gate"):]
        self.assertLess(gate.index("未订阅此剧/季不一致，不认"),
                        gate.index("free = (unlock_points"))

    def test_unrecognized_show_skipped_before_cost(self):
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        gate = src[src.index("def _re0_gate"):]
        self.assertLess(gate.index("认不出剧"), gate.index("free = (unlock_points"))

    def test_version_2311(self):
        self.assertEqual(toolbox.PLUGIN_MANIFEST["version"],
                         json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"])


class PaidOnlyCaseTest(unittest.TestCase):
    def test_all_four_conditions_required(self):
        e = toolbox._re0_paid_episode_eligible
        self.assertTrue(e(False, False, False, True))
        self.assertFalse(e(True, False, False, True))    # 已有资源
        self.assertFalse(e(False, True, False, True))    # 下载中
        self.assertFalse(e(False, False, True, True))    # 转存中
        self.assertFalse(e(False, False, False, False))  # 非最先到达


if __name__ == "__main__":
    unittest.main()
