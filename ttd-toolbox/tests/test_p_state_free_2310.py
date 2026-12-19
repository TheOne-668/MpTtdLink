# -*- coding: utf-8 -*-
"""v2.3.10 P 状态免费漏检修复回归（哥哥定口径）。

免费 0 分不受订阅 R/P 状态、不受查缺/已有版本限制，拉到就转存；
付费才查缺去重。S（已暂停）仍不处理。
"""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
toolbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolbox)


def sub(state, tmdb=106449):
    return {"tmdbid": tmdb, "state": state, "type": "电视剧",
            "name": "凡人修仙传", "season": 1, "total_episode": 205,
            "start_episode": 1, "note": {"205": {}}}


class PStateIndexTest(unittest.TestCase):
    def test_p_state_included(self):
        by_season, by_tmdb, _ = toolbox._re0_mp_index([sub("P")])
        self.assertIn((106449, 1), by_season)
        self.assertEqual(by_season[(106449, 1)]["state"], "P")
        self.assertEqual(by_tmdb[106449], [1])

    def test_r_s_states_included_as_metadata(self):
        # 免费判断在订阅状态之前：索引收 R/P/S 作元数据，
        # 付费分支再排除 S，免费不受状态限制
        by_season, _, _ = toolbox._re0_mp_index(
            [sub("R", 1), sub("S", 2)])
        self.assertIn((1, 1), by_season)
        self.assertEqual(by_season[(2, 1)]["state"], "S")


class FreeTransferTest(unittest.TestCase):
    def test_p_state_free_transfers_even_if_have(self):
        # P 状态 + 已有该集：免费仍转存
        self.assertTrue(toolbox._re0_should_transfer(True, []))

    def test_p_state_paid_still_checks_missing(self):
        # P 状态付费：无缺集不转存，有缺集才转存
        self.assertFalse(toolbox._re0_should_transfer(False, []))
        self.assertTrue(toolbox._re0_should_transfer(False, [205]))


if __name__ == "__main__":
    unittest.main()
