# -*- coding: utf-8 -*-
"""2.6.88 栖影融合专项：同档优先栖影/免费优先/超限落回/洗版不花/
未知积分拦截/0.5 权重/预算分账/来源识别/通知积分行。"""
import unittest

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


def cand(source, points, pri=90, known=True, unlocked=False, **kw):
    d = {"source": source, "points": points, "unlock_points": points,
         "points_known": known, "is_unlocked": unlocked,
         "mp_pri": pri, "priority": pri, "rank": "2160p",
         "resolution": "2160p", "quality": "WEB-DL",
         "title": "Movie.2026.2160p.WEB-DL.mkv",
         "size_bytes": 10_000_000_000, "first_seen_at": "2026-12-27T00:00:00",
         "item_key": f"{source}-{points}-{pri}", "provider": "115",
         "slug": f"slug-{source}-{points}", "covers": [1]}
    d.update(kw)
    return d


class HavenFusionTest(unittest.TestCase):
    def setUp(self):
        self.dmod = P._import_v2_module("funnel.decider")
        self.emod = P._import_v2_module("scoring.evaluator")

    def _decide(self, cands, budget=None):
        return self.dmod.decide_missing_target(
            ttd_candidates=cands, mp_candidates=[], missing_eps_count=1,
            budget_remaining=budget if budget is not None
            else {"re0": 100, "hdhaven": 100},
            max_single_points=10)

    def test_same_tier_paid_prefers_haven_even_if_pricier(self):
        v = self._decide([cand("re0", 2), cand("plugin:ttd-hdhaven:hdhaven", 9)])
        self.assertEqual(v["action"], "submit")
        self.assertEqual(MOD._paid_source_of(v["resource"]), "hdhaven")

    def test_free_beats_paid_haven(self):
        v = self._decide([cand("plugin:ttd-hdhaven:hdhaven", 5),
                          cand("guanying", 0)])
        self.assertEqual(v["action"], "submit")
        self.assertEqual(int(v["resource"].get("points") or 0), 0)

    def test_haven_over_single_cap_falls_back_re0(self):
        v = self._decide([cand("plugin:ttd-hdhaven:hdhaven", 11),
                          cand("re0", 5)])
        self.assertEqual(MOD._paid_source_of(v["resource"]), "re0")

    def test_haven_daily_budget_exhausted_falls_back_re0(self):
        v = self._decide([cand("plugin:ttd-hdhaven:hdhaven", 5),
                          cand("re0", 5)],
                         budget={"re0": 100, "hdhaven": 3})
        self.assertEqual(MOD._paid_source_of(v["resource"]), "re0")

    def test_re0_budget_exhausted_haven_still_works(self):
        v = self._decide([cand("re0", 5),
                          cand("plugin:ttd-hdhaven:hdhaven", 5)],
                         budget={"re0": 0, "hdhaven": 100})
        self.assertEqual(MOD._paid_source_of(v["resource"]), "hdhaven")

    def test_higher_tier_re0_beats_lower_tier_haven(self):
        v = self._decide([
            cand("plugin:ttd-hdhaven:hdhaven", 5, pri=50, rank="1080p",
                 resolution="1080p",
                 title="Movie.2026.1080p.WEB-DL.mkv"),
            cand("re0", 5, pri=90,
                 title="Movie.2026.2160p.WEB-DL.DV.mkv")])
        self.assertEqual(MOD._paid_source_of(v["resource"]), "re0")

    def test_haven_unknown_points_blocked(self):
        v = self._decide([cand("plugin:ttd-hdhaven:hdhaven", 0, known=False),
                          cand("re0", 5)])
        self.assertEqual(MOD._paid_source_of(v["resource"]), "re0")
        dec, reason = P._evaluate_candidate(
            {"state": "missing"},
            cand("plugin:ttd-hdhaven:hdhaven", 0, known=False))
        self.assertEqual(dec, "skip")
        self.assertIn("栖影积分未知", reason)

    def test_wash_never_pays_haven_or_re0(self):
        for src in ("re0", "plugin:ttd-hdhaven:hdhaven"):
            dec, reason = P._evaluate_candidate(
                {"state": "present", "mp_pri": 50}, cand(src, 5))
            self.assertEqual(dec, "skip", src)
            self.assertIn("wash_no_paid", reason)
        cur = {"title": "Movie.2020.2160p.WEB-DL.HDR.mkv",
               "size_bytes": 10_000_000_000, "pri_order": 5}
        better = {"title": "Movie.2020.2160p.WEB-DL.DV.HQ.mkv",
                  "size_bytes": 18_000_000_000, "pri_order": 8,
                  "points": 3, "source": "plugin:ttd-hdhaven:hdhaven"}
        ok, _ = self.emod.compare_upgrade(cur, better)
        self.assertFalse(ok)

    def test_select_best_same_tier_prefers_haven(self):
        scored = [(cand("re0", 1), "worth_paid", ""),
                  (cand("plugin:ttd-hdhaven:hdhaven", 10), "worth_paid", "")]
        best = P._select_best(scored)
        self.assertEqual(MOD._paid_source_of(best[0]), "hdhaven")
        scored2 = [(cand("plugin:ttd-hdhaven:hdhaven", 5), "worth_paid", ""),
                   (cand("guanying", 0), "worth_free", "")]
        best2 = P._select_best(scored2)
        self.assertEqual(int(best2[0].get("points") or 0), 0)

    def test_gapfill_weight_half(self):
        self.assertEqual(MOD._weighted_points(
            cand("plugin:ttd-hdhaven:hdhaven", 10), 10), 5.0)
        self.assertEqual(MOD._weighted_points(cand("re0", 10), 10), 10.0)
        plan = P._gapfill_optimize(
            [dict(cand("re0", 6), channel="ttd"),
             dict(cand("plugin:ttd-hdhaven:hdhaven", 10), channel="ttd")],
            [1], "ttd")
        # 栖影 10 分加权 5 < Re0 6 分，优选栖影；真实总分仍记 10
        self.assertEqual(MOD._paid_source_of(plan["resources"][0]), "hdhaven")
        self.assertEqual(plan["total_points"], 10)
        self.assertEqual(plan["total_points_by_source"]["hdhaven"], 10)

    def test_source_labels(self):
        self.assertEqual(MOD._channel_label(
            "plugin:ttd-hdhaven:hdhaven", "115", ""), "栖影")
        self.assertEqual(MOD._paid_source_of_text("TTD搜索 · 栖影"), "hdhaven")
        self.assertEqual(MOD._paid_source_of_text("频道监控 · 栖影"), "hdhaven")
        self.assertEqual(MOD._paid_source_of_text("TTD搜索 · Re0"), "re0")

    def test_spent_ledger_split(self):
        plugin = new_plugin(MOD)
        spent = plugin._selection_daily_spent()
        ok, _ = plugin._selection_reserve_spent(
            spent, 95, "栖影片", source="hdhaven")
        self.assertTrue(ok)
        ok, msg = plugin._selection_reserve_spent(
            spent, 10, "栖影片2", source="hdhaven")
        self.assertFalse(ok)
        self.assertIn("栖影", msg)
        # Re0 预算不受栖影占用影响
        ok, _ = plugin._selection_reserve_spent(
            spent, 100, "Re0片", source="re0")
        self.assertTrue(ok)
        plugin._selection_settle_spent(
            spent, 95, 90, "栖影片", 1, 1, source="hdhaven")
        latest = plugin._selection_daily_spent()
        self.assertEqual(latest["by_source"]["hdhaven"], 90)
        self.assertEqual(latest["by_source"]["re0"], 100)
        self.assertEqual(latest["transfers"][-1]["source"], "hdhaven")


if __name__ == "__main__":
    unittest.main()
