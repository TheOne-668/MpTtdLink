# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.33 真入库来源/积分关联修复单测。"""
import unittest
from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink

class SourcePoints2533(unittest.TestCase):
    def test_re0_with_sid_detailed_source(self):
        label = P._integrated_source_label(
            {"path_kind": "ttd115"}, {"cand_source": "re0"}, {}, {}, 814)
        self.assertEqual(label, "TTD·115网盘整理（TTD搜索 · Re0）")

    def test_sid_alone_origin_unknown_2536(self):
        label = P._integrated_source_label(
            {"path_kind": "ttd115"}, {}, {}, {}, 814)
        self.assertEqual(label, "TTD·115网盘整理（未知）")

    def test_transferred_tpl_carries_points(self):
        plugin = new_plugin(MOD)
        cand_item = {
            "status": "transferred", "transferred_at": "2026-12-19T18:42:39",
            "item_key": "k1",
            "candidate": {
                "source": "re0", "unlock_points": 0, "is_unlocked": False,
                "points_known": True, "resolution_rank": 92,
                "episode": {"season_num": 1, "episode_num": 1},
                "_subscription": {"decision": {
                    "action": "transferred",
                    "transfer": {"success": True},
                    "scope": {"season": 1}}},
            },
        }
        by_ep = plugin._transferred_episodes([cand_item], 1)
        self.assertIn(1, by_ep)
        self.assertEqual(by_ep[1]["points"], 0)
        self.assertEqual(by_ep[1]["cand_source"], "re0")

    def test_ctx_snapshot_fallback_movie(self):
        plugin = new_plugin(MOD)
        store = {}
        plugin._load_data = lambda k, d=None: store.get(k, d if d is not None else {})
        plugin._save_data_safe = lambda k, v: store.__setitem__(k, v)
        plugin._integrated_ctx_snapshot(
            1599184, 1, {0: {"cand_source": "re0", "points": 0,
                             "is_unlocked": False, "points_known": True,
                             "item_key": "k1"}}, 814)
        out = plugin._integrated_ctx_fallback(1599184, 0, [0, 1])
        self.assertEqual(out[0]["cand_source"], "re0")
        self.assertEqual(out[0]["points"], 0)
        self.assertEqual(out[0]["sid"], 814)

if __name__ == "__main__":
    unittest.main()
