# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.44 电影真入库来源未知复发修复单测（饥饿游戏实证）。"""
import unittest
from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink

def movie_item(episode=None):
    return {
        "status": "transferred", "transferred_at": "2026-12-19T21:23:58",
        "item_key": "hg1", "trigger_type": "scheduled",
        "candidate": {
            "source": "hdhive", "unlock_points": 0, "is_unlocked": True,
            "points_known": True, "resolution_rank": 99,
            "quality": "Remux", "resolution": "2160p", "size": "82G",
            "episode": episode,
            "_subscription": {"decision": {
                "action": "transferred",
                "transfer": {"success": True},
                "scope": {"season": 1}}},
        },
    }

class MovieCtx2544(unittest.TestCase):
    def test_movie_cand_episode_none(self):
        plugin = new_plugin(MOD)
        # 旧逐集展开对集号为空的电影候选为空（复发根因）
        self.assertEqual(plugin._transferred_episodes([movie_item()], 1), {})
        cand = plugin._integrated_movie_cand([movie_item()])
        self.assertEqual(cand["cand_source"], "hdhive")
        self.assertEqual(cand["points"], 0)
        self.assertTrue(cand["is_unlocked"])
        label = P._integrated_source_label(
            {"path_kind": "ttd115"}, cand, {}, {}, 900)
        self.assertEqual(label, "TTD·115网盘整理（TTD搜索 · Re0）")

    def test_movie_cand_ignores_untransferred(self):
        plugin = new_plugin(MOD)
        item = movie_item()
        item["status"] = "pending"
        self.assertEqual(plugin._integrated_movie_cand([item]), {})

    def test_transfer_snapshot_roundtrip(self):
        plugin = new_plugin(MOD)
        store = {}
        plugin._load_data = lambda k, d=None: store.get(k, d if d is not None else {})
        plugin._save_data_safe = lambda k, v: store.__setitem__(k, v)
        cand = plugin._integrated_movie_cand([movie_item()])
        plugin._integrated_ctx_snapshot(70160, 1, {0: cand, 1: cand}, 900)
        out = plugin._integrated_ctx_fallback(70160, 0, [0, 1])
        self.assertEqual(out[0]["cand_source"], "hdhive")
        self.assertEqual(out[0]["points"], 0)
        label = P._integrated_source_label(
            {"path_kind": "ttd115"}, out[0], {}, {}, out[0].get("sid"))
        self.assertEqual(label, "TTD·115网盘整理（TTD搜索 · Re0）")

if __name__ == "__main__":
    unittest.main()
