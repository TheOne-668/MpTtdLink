# -*- coding: utf-8 -*-
"""批次2（哥哥 2026-12-22 批准提前修复第1/3/4项）回归：
1 一键补全方案E同池混搭+健康门控+替补链+超时回滚（家在澳门）；
3 新增订阅自动判断（雪中同名异版）；4 原站选站高置信阈值。"""
import types
import unittest

from _harness import load_plugin, new_plugin

M = load_plugin()
P = M.MpTtdLink
GB = 1024 ** 3


def mp_res(ep, seeders=100, site="馒头", title=None, size=4 * GB, **kw):
    r = {"channel": "mp", "covers": [ep] if isinstance(ep, int) else list(ep),
         "enclosure": kw.pop("enclosure", f"enc-{ep}-{site}-{seeders}"),
         "site_name": site, "seeders": seeders, "pri": 100,
         "src_tier": 4, "dyn_tier": 3, "rank": 2160, "high_bitrate": True,
         "size_bytes": size, "download_factor": 0.5, "promotion": "50%",
         "hit_and_run": False,
         "title": title or f"Show S01E{ep} 2160p WEB-DL HDR HFR-MWeb",
         "pack_begin": min([ep] if isinstance(ep, int) else ep),
         "pack_end": max([ep] if isinstance(ep, int) else ep)}
    r.update(kw)
    return r


def ttd_res(ep, points=0, **kw):
    r = {"channel": "ttd", "covers": [ep], "slug": f"slug-{ep}-{points}",
         "source": "guanying", "pri": 100, "src_tier": 4, "dyn_tier": 3,
         "rank": 2160, "high_bitrate": True, "size_bytes": 4 * GB,
         "points": points, "points_known": True}
    r.update(kw)
    return r


class GapfillMixedHealthTest(unittest.TestCase):
    def test_jiazaiaomen_low_seed_pack_loses_to_singles(self):
        # 家在澳门：1 做种 E1-E4 整包（无促销兜底口径：download_factor=1）
        # 不压 130-160 做种单集，同画质档。
        pack = mp_res([1, 2, 3, 4], seeders=1, size=int(7.36 * GB),
                      download_factor=1.0, promotion="",
                      title="Here We Belong S01E1-E4 2160p WEB-DL-COLAWEB",
                      enclosure="enc-pack")
        singles = [mp_res(e, seeders=s, size=int(4.67 * GB))
                   for e, s in ((1, 143), (2, 160), (3, 142), (4, 130))]
        plan = P._gapfill_optimize([pack] + singles, [1, 2, 3, 4], "mp")
        self.assertEqual(plan["covered_count"], 4)
        self.assertEqual(plan["resource_count"], 4)
        self.assertNotIn("enc-pack",
                         [r["enclosure"] for r in plan["resources"]])
        self.assertFalse(plan["low_health"])
        # 替补链：整包留作替补
        self.assertTrue(plan["substitutes"])

    def test_low_seed_only_still_selected_but_flagged(self):
        pack = mp_res([1, 2], seeders=1, download_factor=1.0, promotion="")
        plan = P._gapfill_optimize([pack], [1, 2], "mp")
        self.assertEqual(plan["covered_count"], 2)
        self.assertTrue(plan["low_health"])

    def test_mixed_pool_recommended_when_covers_more(self):
        plugin = new_plugin(M)
        mp = [mp_res(1), mp_res(2)]
        ttd = [ttd_res(3), ttd_res(4)]
        plan = plugin._gapfill_build_plan(
            {"key": "1", "sid": 1, "kind": "tv", "title": "Show",
             "season": 1}, [1, 2, 3, 4], mp, ttd)
        self.assertEqual(plan["mixed_plan"]["covered_count"], 4)
        self.assertTrue(plan["mixed_plan"]["is_mixed"])
        self.assertEqual(plan["recommended"], "mixed")

    def test_health_does_not_override_quality(self):
        # 高画质低做种 vs 低画质多做种：画质维在前，不被健康压。
        hi = mp_res(1, seeders=1, download_factor=1.0, promotion="",
                    enclosure="hi")
        lo = mp_res(1, seeders=200, pri=90, rank=1080, enclosure="lo",
                    title="Show S01E1 1080p WEB-DL-MWeb")
        plan = P._gapfill_optimize([hi, lo], [1], "mp")
        self.assertEqual(plan["resources"][0]["enclosure"], "hi")


class SubstituteChainTest(unittest.TestCase):
    def test_failed_switches_to_substitute_and_paid_guard(self):
        plugin = new_plugin(M)
        plan = {"title": "Show", "season": 1, "kind": "tv", "sid": 1,
                "mp_plan": {"resources": [], "substitutes": {
                    "1": [mp_res(1, enclosure="alt1")],
                    "2": [ttd_res(2, points=3)]}}}
        calls = []

        def fake_exec(plan_, channel, resources, ctx):
            calls.append([r.get("enclosure") or r.get("slug")
                          for r in resources])
            return {"ok_eps": [1], "ok_resources": 1, "points": 0,
                    "errors": [], "failed": [], "ok_items": [],
                    "mp_ok_eps": 1, "ttd_ok_eps": 0}
        plugin._gapfill_execute_resources = fake_exec
        result = {"ok_eps": [], "ok_resources": 0, "points": 0,
                  "errors": [], "failed": [mp_res(1, enclosure="orig1"),
                                           mp_res(2, enclosure="orig2")],
                  "ok_items": [], "mp_ok_eps": 0, "ttd_ok_eps": 0}
        out = plugin._gapfill_execute_substitutes(plan, "mp", result, {})
        self.assertEqual(calls, [["alt1"]])  # E2 替补涨分未自动执行
        self.assertIn(1, out["ok_eps"])
        self.assertTrue(any("等确认" in e for e in out["errors"]))


class RollbackTest(unittest.TestCase):
    def test_rollback_note_pri_protects_verified(self):
        note, pri, released = P._rollback_note_pri(
            [1, 2, 3, 4, 5, 6], {str(i): 100 for i in range(1, 7)},
            [1, 2, 3, 4], verified_eps={5, 6})
        self.assertEqual(note, [5, 6])
        self.assertEqual(pri, {"5": 100, "6": 100})
        self.assertEqual(released, [1, 2, 3, 4])
        # 已验真集不回滚
        note2, _, rel2 = P._rollback_note_pri([5], {"5": 100}, [5], {5})
        self.assertEqual((note2, rel2), ([5], []))

    def test_parse_eps_label(self):
        self.assertEqual(P._parse_eps_label("S01E01-E04"), {1, 2, 3, 4})
        self.assertEqual(P._parse_eps_label("S01E05、E07"), {5, 7})

    def test_inflight_excludes_released(self):
        plugin = new_plugin(M)
        sub = types.SimpleNamespace(id=856, note=[1, 2, 3, 4, 5, 6, 7],
                                    season=1, media_id="1", type="电视剧")
        plugin._tmdb_id_of = lambda s: 1
        plugin._season_of = lambda s: 1
        plugin._load_data = lambda k, d=None: (
            {"856": {str(e): 9999999999 for e in (1, 2, 3, 4)}}
            if k == "gapfill_released_eps" else d)
        plugin._timed_out_unverified_eps = lambda s: set()
        plugin._stalled_eps_for_sub = lambda s: set()
        plugin._ledger_in_emby_eps = lambda t, s: {5, 6, 7}
        plugin._transfer_pending_eps = lambda sid: set()
        # 下载历史查询在测试环境失败降级，只看 note 口径
        eps = plugin._gapfill_inflight_eps(sub)
        self.assertEqual(eps, {5, 6, 7})


class SubRiskTest(unittest.TestCase):
    def test_xuezhong_high_risk(self):
        # 雪中：2026 动画订阅 vs 2021 真人版同名不同 ID，年份差 5
        a = P._sub_risk_assess(297921, 2026, 30, 26, [
            {"id": 297921, "name": "雪中悍刀行", "year": 2026},
            {"id": 111, "name": "雪中悍刀行", "year": 2021,
             "original_name": "Sword Snow Stride"}])
        self.assertEqual(a["risk"], "high")
        self.assertEqual(a["high_rivals"][0]["original_name"],
                         "Sword Snow Stride")

    def test_no_false_positive(self):
        # 年份 ±1 / 同名同年 / 查不到：不标高风险
        self.assertNotEqual(P._sub_risk_assess(1, 2026, 30, 0, [
            {"id": 2, "name": "X", "year": 2025}])["risk"], "high")
        self.assertNotEqual(P._sub_risk_assess(1, 2026, 30, 0, [
            {"id": 2, "name": "X", "year": 2026}])["risk"], "high")
        self.assertEqual(P._sub_risk_assess(1, 2026, 30, 29, [])["risk"],
                         "none")
        # 无年份异版 + 未播占比高才升级
        self.assertEqual(P._sub_risk_assess(1, 2026, 30, 26, [
            {"id": 2, "name": "X", "year": 0}])["risk"], "high")
        self.assertNotEqual(P._sub_risk_assess(1, 2026, 30, 5, [
            {"id": 2, "name": "X", "year": 0}])["risk"], "high")

    def test_append_exclude_only(self):
        new, added = P._append_exclude_keywords(
            "手填词", ["Sword Snow Stride", "手填词"])
        self.assertEqual(new, "手填词|Sword Snow Stride")
        self.assertEqual(added, ["Sword Snow Stride"])

    def test_pack_over_total_and_year_block(self):
        self.assertTrue(P._pack_over_total(
            {"pack_begin": 1, "pack_end": 38}, 30))
        self.assertFalse(P._pack_over_total(
            {"pack_begin": 1, "pack_end": 30}, 30))
        self.assertFalse(P._pack_over_total(
            {"pack_begin": 1, "pack_end": 38}, 0))
        self.assertTrue(P._candidate_year_blocked(
            "Sword Snow Stride S01 1080p", "雪中悍刀行 2021 全集", 2026))
        self.assertFalse(P._candidate_year_blocked(
            "Show S01 1080p", "无年份副标题", 2026))
        self.assertFalse(P._candidate_year_blocked(
            "Show 2025 S01", "", 2026))


class OriginSiteTest(unittest.TestCase):
    def _pair(self, origin_seed, mantou_seed, group="ADWeb",
              origin_site="观众"):
        a = mp_res(1, seeders=origin_seed, site=origin_site,
                   title=f"Show S01E1 2160p WEB-DL-{group}",
                   enclosure="origin")
        b = mp_res(1, seeders=mantou_seed, site="馒头",
                   title=f"Show S01E1 2160p WEB-DL-{group}",
                   enclosure="mantou")
        c = mp_res(1, seeders=999, site="其他站",
                   title=f"Show S01E1 2160p WEB-DL-{group}",
                   enclosure="other")
        plan = P._gapfill_optimize([c, b, a], [1], "mp")
        return plan["resources"][0]["enclosure"]

    def test_origin_first(self):
        self.assertEqual(self._pair(30, 40), "origin")

    def test_origin_20_mantou_35_stays_origin(self):
        self.assertEqual(self._pair(20, 35), "origin")

    def test_mantou_thresholds(self):
        self.assertEqual(self._pair(10, 15), "mantou")   # 1.5 倍
        self.assertEqual(self._pair(10, 14), "origin")   # 未达任一阈值
        self.assertEqual(self._pair(19, 24), "mantou")   # 多 5
        self.assertEqual(self._pair(2, 7), "mantou")     # 多 5

    def test_unknown_group_not_guessed(self):
        # QHstudIo 未知：不猜原站，按健康/做种同档裁决（馒头做种多胜）
        a = mp_res(1, seeders=30, site="春天",
                   title="Show S01E1 2160p WEB-DL-QHstudIo", enclosure="spring")
        b = mp_res(1, seeders=40, site="馒头",
                   title="Show S01E1 2160p WEB-DL-QHstudIo", enclosure="mantou")
        plan = P._gapfill_optimize([a, b], [1], "mp")
        # 未知不猜原站：春天不因小组获原站分，同档按做种裁决
        self.assertEqual(plan["resources"][0]["enclosure"], "mantou")
        self.assertEqual(plan["resources"][0].get("_origin_score"), 0)

    def test_mantou_official_group(self):
        # MWeb 官组原站就是馒头
        a = mp_res(1, seeders=30, site="馒头",
                   title="Show S01E1 2160p WEB-DL-MWeb", enclosure="mantou")
        b = mp_res(1, seeders=100, site="观众",
                   title="Show S01E1 2160p WEB-DL-MWeb", enclosure="other")
        plan = P._gapfill_optimize([b, a], [1], "mp")
        self.assertEqual(plan["resources"][0]["enclosure"], "mantou")

    def test_origin_does_not_override_hr_or_quality(self):
        # 原站 H&R vs 馒头非 H&R 同版：健康/H&R 在原站之前
        a = mp_res(1, seeders=30, site="观众", hit_and_run=True,
                   title="Show S01E1 2160p WEB-DL-ADWeb", enclosure="origin")
        b = mp_res(1, seeders=30, site="馒头",
                   title="Show S01E1 2160p WEB-DL-ADWeb", enclosure="mantou")
        plan = P._gapfill_optimize([a, b], [1], "mp")
        self.assertEqual(plan["resources"][0]["enclosure"], "mantou")


if __name__ == "__main__":
    unittest.main()
