# -*- coding: utf-8 -*-
"""Phase 2B 专项回归：统一画质纯函数、三尺合一评分、三层漏斗、动态耐心超时与单一提交网关。"""
import ast
import pathlib
import tempfile
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink
ROOT = pathlib.Path(__file__).resolve().parent.parent


class Phase2BScoringFunnelGatewayTest(unittest.TestCase):
    def setUp(self):
        self.qmod = P._import_v2_module("scoring.quality")
        self.emod = P._import_v2_module("scoring.evaluator")
        self.dmod = P._import_v2_module("funnel.decider")
        self.pmod = P._import_v2_module("funnel.patience")
        self.gmod = P._import_v2_module("gateway.submission")
        self.dbmod = P._import_v2_module("db.session")
        self.cmod = P._import_v2_module("ledger.claims")
        self.bmod = P._import_v2_module("ledger.budget")
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db = self.dbmod.DatabaseAdapter(sqlite_path=str(pathlib.Path(self.tmpdir.name) / "p2b.sqlite3"))
        self.claims = self.cmod.ClaimLedger(self.db)
        self.budget = self.bmod.PointsBudgetLedger(self.db)

    def tearDown(self):
        self.db.close()
        self.tmpdir.cleanup()

    def test_quality_pure_functions_no_dv_hdr_stack_and_movie_scope(self):
        # 杜比视界绝不叠加 HDR10+ / HDR Vivid
        t1 = self.qmod.format_quality_text({"title": "The.Social.2026.2160p.WEB-DL.HDR10+.DoVi.HQ.mkv"}, compact=True)
        self.assertEqual(t1, "2160p · 杜比视界 · HQ")
        self.assertNotIn("HDR10+", t1)
        self.assertNotIn("WEB-DL", t1)

        t_full = self.qmod.format_quality_text({"title": "Movie.2025.2160p.WEB-DL.DV.HDR.Vivid.mkv"}, compact=False)
        self.assertIn("WEB-DL", t_full)
        self.assertIn("杜比视界", t_full)
        self.assertNotIn("HDR Vivid", t_full)

        # 电影绝不出现集号
        self.assertEqual(self.qmod.format_media_scope("movie", 1, [7]), "电影")
        self.assertEqual(self.qmod.format_media_scope("tv", 1, [1, 2, 3]), "S01E01-E03 · 共 3 集")
        self.assertEqual(self.qmod.format_origin_label("mp_qb", "彩虹岛"), "MP · 彩虹岛")
        self.assertEqual(self.qmod.format_origin_label("ttd", "hdhive"), "115 · Re0")

    def test_three_in_one_evaluator_guards_and_human_reason(self):
        cur = {"title": "Movie.2020.2160p.WEB-DL.HDR.mkv", "size_bytes": 10_000_000_000, "pri_order": 5}
        better = {"title": "Movie.2020.2160p.WEB-DL.DV.HQ.mkv", "size_bytes": 18_000_000_000, "pri_order": 8, "points": 0}
        ok, reason = self.emod.compare_upgrade(cur, better)
        self.assertTrue(ok)
        self.assertIn("杜比视界", reason)

        # 同文件守卫（体积差 <= 0.2%）
        same = {"title": "Movie.2020.2160p.WEB-DL.HDR.mkv", "size_bytes": 10_010_000_000, "pri_order": 8, "points": 0}
        ok_same, r_same = self.emod.compare_upgrade(cur, same)
        self.assertFalse(ok_same)
        self.assertIn("同文件", r_same)

        # 洗版严禁花积分
        paid = dict(better, points=3, source="re0")
        ok_paid, r_paid = self.emod.compare_upgrade(cur, paid)
        self.assertFalse(ok_paid)
        self.assertIn("积分", r_paid)

        # 防降档守卫（1080p 不洗 4K）
        downgrade = {"title": "Movie.2020.1080p.WEB-DL.DV.mkv", "size_bytes": 5_000_000_000, "pri_order": 9, "points": 0}
        ok_dn, r_dn = self.emod.compare_upgrade(cur, downgrade)
        self.assertFalse(ok_dn)
        self.assertIn("降档", r_dn)

    def test_three_tier_funnel_free_old_movie_grace_and_preferences(self):
        # 1) 保护 720p 老片无硬 1080p 门槛：无更高 MP 热种时照常秒转 720p 免费
        r_old = self.dmod.decide_missing_target(
            ttd_candidates=[{"title": "Old.1995.720p.WEB-DL.mkv", "points": 0, "source": "guanying"}],
            mp_candidates=[],
        )
        self.assertEqual(r_old["tier"], 1)
        self.assertEqual(r_old["channel"], "ttd")

        # 2) MP 有高 2 档健康热种（2160p seeders=12 vs 720p TTD 免费）→ 跳过渣版走第 2 层
        r_skip = self.dmod.decide_missing_target(
            ttd_candidates=[{"title": "Film.2025.720p.WEB-DL.mkv", "points": 0, "source": "guanying"}],
            mp_candidates=[{"title": "Film.2025.2160p.WEB-DL.DV.mkv", "site_name": "馒头", "seeders": 12}],
        )
        self.assertEqual(r_skip["tier"], 2)
        self.assertEqual(r_skip["channel"], "mp")

        # 3) 第 3 层新播集观望窗（刚播 15 分钟 < 35 分钟）→ wait_grace 不白花分
        r_grace = self.dmod.decide_missing_target(
            ttd_candidates=[{"title": "Show.S01E05.2160p.WEB-DL.mkv", "points": 5, "points_known": True, "source": "re0"}],
            mp_candidates=[],
            aired_age_minutes=15,
            new_ep_grace_minutes=35,
        )
        self.assertEqual(r_grace["action"], "wait_grace")

        # 4) 第 3 层三档偏好对比（2分 1080p vs 6分 4K DV vs 10分 4K DV HQ）
        pool = [
            {"slug": "a_1080", "title": "M.2025.1080p.WEB-DL.mkv", "points": 2, "points_known": True, "source": "re0"},
            {"slug": "b_4kdv", "title": "M.2025.2160p.WEB-DL.DV.mkv", "points": 6, "points_known": True, "source": "re0"},
            {"slug": "c_4kdv_hq", "title": "M.2025.2160p.WEB-DL.DV.HQ.mkv", "points": 10, "points_known": True, "source": "re0"},
        ]
        # 均衡(λ=3)选 B，画质优先(λ=1)选 C
        r_bal = self.dmod.decide_missing_target(ttd_candidates=pool, mp_candidates=[], preference="balanced")
        self.assertEqual(r_bal["resource"]["slug"], "b_4kdv")
        self.assertNotIn("λ", r_bal["decision_reason"])  # 界面文案绝不出现 λ 黑话

        r_qual = self.dmod.decide_missing_target(ttd_candidates=pool, mp_candidates=[], preference="quality")
        self.assertEqual(r_qual["resource"]["slug"], "c_4kdv_hq")

        # 省分(λ=5)：4K HDR 3分 vs 4K DV 8分 → 选 3 分
        pool2 = [
            {"slug": "hdr_3", "title": "M.2025.2160p.WEB-DL.HDR.mkv", "points": 3, "points_known": True, "source": "re0"},
            {"slug": "dv_8", "title": "M.2025.2160p.WEB-DL.DV.mkv", "points": 8, "points_known": True, "source": "re0"},
        ]
        r_save = self.dmod.decide_missing_target(ttd_candidates=pool2, mp_candidates=[], preference="save")
        self.assertEqual(r_save["resource"]["slug"], "hdr_3")

        # 整季 10 集包 8 分碾压单集 2 分
        pool_pack = [
            {"slug": "ep1", "title": "S.S01E01.1080p.WEB-DL.mkv", "points": 2, "points_known": True, "source": "re0", "covers": [1]},
            {"slug": "pack10", "title": "S.S01.2160p.WEB-DL.DV.mkv", "points": 8, "points_known": True, "source": "re0", "covers": list(range(1, 11))},
        ]
        r_pack = self.dmod.decide_missing_target(ttd_candidates=pool_pack, mp_candidates=[], preference="balanced")
        self.assertEqual(r_pack["resource"]["slug"], "pack10")

    def test_mp_download_patience_dynamic_rules(self):
        # 死种 3.5h <5% <50KB/s -> 切备选或兜底
        r1 = self.pmod.evaluate_mp_download_patience(
            elapsed_hours=3.5, progress_pct=2.0, speed_bps=1024, has_mp_backup=True)
        self.assertEqual(r1["action"], "switch_mp_backup")
        r2 = self.pmod.evaluate_mp_download_patience(
            elapsed_hours=3.5, progress_pct=2.0, speed_bps=1024, has_mp_backup=False)
        self.assertEqual(r2["action"], "fallback_tier3")

        # 龟速活种 20h 进度 45% -> 宽限等待至 48h
        r3 = self.pmod.evaluate_mp_download_patience(
            elapsed_hours=20.0, progress_pct=45.0, speed_bps=80 * 1024, is_newly_aired=True)
        self.assertEqual(r3["action"], "keep_waiting")

        # 新播 9h 卡在 10% 无进展 -> 超新播 8h 兜底
        r4 = self.pmod.evaluate_mp_download_patience(
            elapsed_hours=9.0, progress_pct=10.0, speed_bps=10 * 1024, progress_delta_2h_pct=0.0,
            is_newly_aired=True, has_mp_backup=False)
        self.assertEqual(r4["action"], "fallback_tier3")

    def test_submission_gateway_cross_channel_mutex_and_plugin_apis(self):
        p = new_plugin(MOD)
        p._enabled = True
        p._v2_db_adapter = self.db
        p._v2_claim_ledger_inst = self.claims
        p._v2_budget_ledger_inst = self.budget
        p._v2_gateway_mode = "active"
        p._v2_gateway_inst = None
        p._get_subscribe = lambda sid: SimpleNamespace(
            id=sid, name="测试剧", state="R", type="电视剧", season=1,
            media_source="themoviedb", media_id="888", note=[], current_priority=0)

        # 1) ttd-toolbox re0_gate 先认领 tv:888:1:5（4 分付费）
        r_claim = p.api_v2_claim({
            "sid": 50, "media_type": "tv", "tmdb_id": 888, "season": 1, "episodes": [5],
            "purpose": "gapfill", "owner": "re0_gate", "source": "re0", "slug": "slug_ep5",
            "title": "测试剧", "free": False, "points": 4, "points_known": True, "is_unlocked": False,
        })
        self.assertTrue(r_claim["ok"])
        cid = r_claim["claim_id"]

        # 2) MP ResourceDownload 并发尝试下载同一集 E05 -> 必须被统一网关拦截取消！
        ev_data = SimpleNamespace(
            cancel=False, origin="Subscribe|50", episodes=[5],
            context=SimpleNamespace(
                media_info=SimpleNamespace(title="测试剧", type="电视剧", tmdb_id=888),
                torrent_info=SimpleNamespace(site_name="馒头", enclosure="https://mt/1"),
                meta_info=SimpleNamespace(begin_season=1),
                subscription_download=None,
            ),
        )
        p._on_resource_download(SimpleNamespace(event_data=ev_data))
        self.assertTrue(ev_data.cancel)
        self.assertIn("其他通道认领", ev_data.reason)

        # 3) 确认实扣积分 -> 账本变 SUBMITTED，预算变 COMMITTED
        r_conf = p.api_v2_claim_confirm({"claim_id": cid, "points_actual": 4})
        self.assertTrue(r_conf["ok"])
        self.assertEqual(self.claims.get_claim(cid)["state"], "SUBMITTED")
        self.assertEqual(self.budget.daily_summary()["committed"], 4)

        # 4) 另起 E06 失败释放 -> 退回预算并释放锁
        r_c2 = p.api_v2_claim({
            "sid": 50, "media_type": "tv", "tmdb_id": 888, "season": 1, "episodes": [6],
            "purpose": "gapfill", "owner": "re0_gate", "source": "re0", "slug": "slug_ep6",
            "free": False, "points": 5, "points_known": True,
        })
        self.assertTrue(r_c2["ok"])
        r_rel = p.api_v2_claim_release({"claim_id": r_c2["claim_id"], "reason": "HTTP 400"})
        self.assertTrue(r_rel["ok"])
        self.assertEqual(self.budget.daily_summary()["used"], 4)

        # 5) 新建模块 AST 校验
        for rel in ("scoring/quality.py", "scoring/evaluator.py",
                    "funnel/decider.py", "funnel/patience.py", "gateway/submission.py"):
            ast.parse((ROOT / rel).read_text(encoding="utf-8"), filename=rel)


if __name__ == "__main__":
    unittest.main()
