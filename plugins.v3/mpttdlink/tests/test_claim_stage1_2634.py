# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.34 治本重构阶段1回归（框架不变、零新表）。

覆盖计划第四节与阶段1验收：
- TTD 直转电影/剧集 try_claim→confirm→organized→verified 全链；
- 同集另一引擎活跃认领拦截（防双下双扣）+ 整包回滚；
- 过期 CLAIMED sweep 回收（38 条 mp_qb 卡死场景）；
- verified_at 只记真实验真时刻（2.6.37 拆分，事件单调）、重复事件幂等；
- MP 重搜同 sid 45 分钟冷却（扬名立万刷屏场景）；
- 发版门禁脚本存在且校验三端 MD5/版本/remoteEntry。
"""
import pathlib
import time
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
ROOT = pathlib.Path(__file__).resolve().parent.parent


def make_plugin():
    p = new_plugin(MOD)
    p._ttd_token = "test-token"
    p._allowed_providers = "115"
    p._ttd_configured_providers = lambda force=False: {"115"}
    return p


class ClaimStage1Test(unittest.TestCase):
    def test_ttd_direct_movie_full_progression(self):
        """失控玩家/扬名立万场景：电影直转全链走完不卡 CLAIMED。"""
        p = make_plugin()
        ids, blocked = p._claim_try_direct(
            kind="movie", tmdb_id=999001, season=0, eps=[0], sid=77,
            purpose="gapfill", engine="ttd_115", channel="观影",
            owner="movie_oneshot", title="测试电影",
            res={"slug": "abc", "source": "guanying", "resolution": "2160p"})
        self.assertIsNone(blocked)
        self.assertEqual(len(ids), 1)
        cl = p._v2_claim_ledger()
        row = cl.get_claim(ids[0])
        self.assertEqual(row["state"], "CLAIMED")
        self.assertEqual(row["engine"], "ttd_115")
        self.assertEqual(row["channel"], "观影")

        p._claim_confirm_ids(ids, points_actual=0, actor="movie_oneshot")
        self.assertEqual(cl.get_claim(ids[0])["state"], "SUBMITTED")
        self.assertIsNotNone(cl.get_claim(ids[0])["submitted_at"])

        n = p._claim_advance(kind="movie", tmdb_id=999001, season=0,
                             eps=[0], action="organized",
                             storage_stage="CD2_115", sid=77,
                             actor="transfer_pending")
        self.assertEqual(n, 1)
        self.assertEqual(cl.get_claim(ids[0])["state"], "ORGANIZED")

        n = p._claim_advance(kind="movie", tmdb_id=999001, season=0,
                             eps=[0], action="verified",
                             storage_stage="CD2_115", sid=77,
                             actor="emby_webhook",
                             verified_media={"path": "/media-115-CD2/测试.mkv"})
        self.assertEqual(n, 1)
        row = cl.get_claim(ids[0])
        self.assertEqual(row["state"], "VERIFIED_IN_EMBY")
        self.assertIsNone(row["active_lock_key"])
        self.assertGreaterEqual(row["verified_at"], row["organized_at"])
        self.assertGreaterEqual(row["organized_at"], row["submitted_at"])
        stages = [e["stage"] for e in cl.get_claim_timeline(ids[0])]
        self.assertEqual(stages, ["claim", "submit", "organize", "verify"])

    def test_gapfill_execute_ttd_claims_and_confirms(self):
        """补全执行器 TTD 分支：提交前认领、成功确认、渠道锁定。"""
        p = make_plugin()
        p._get_subscribe = lambda sid: SimpleNamespace(
            id=sid, state="R", name="测试剧", note=[], season=1)
        p._ttd_request = lambda *a, **k: (True, 200, {"data": {"points": 0}})
        plan = {"title": "测试剧", "season": 1, "kind": "tv",
                "sid": 10, "tmdb_id": 888001}
        res = {"provider": "115", "source": "guanying", "covers": [3],
               "slug": "slug-3", "points_known": True, "points": 0,
               "is_unlocked": True, "resolution": "2160p"}
        ctx = {"transferred": set(), "spent": {"total": 0},
               "chain": None, "purpose": "gapfill"}
        out = p._gapfill_execute_resources(plan, "ttd", [res], ctx)
        self.assertEqual(out["ok_eps"], [3])
        cl = p._v2_claim_ledger()
        active = cl.list_active_claims(sid=10)
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["state"], "SUBMITTED")
        self.assertEqual(active[0]["engine"], "ttd_115")
        self.assertEqual(active[0]["channel"], "观影")
        self.assertEqual(active[0]["episode"], 3)

    def test_conflict_blocks_other_engine_and_rolls_back_pack(self):
        """MP 已认领在途时 TTD 直转整包拦截，不留半包锁。"""
        p = make_plugin()
        cl = p._v2_claim_ledger()
        ok, info = cl.try_claim(media_type="tv", tmdb_id=777001, season=1,
                                episode=5, sid=20, engine="mp_qb",
                                channel="mp", owner="mp_download")
        self.assertTrue(ok)
        ids, blocked = p._claim_try_direct(
            kind="tv", tmdb_id=777001, season=1, eps=[4, 5], sid=20,
            purpose="gapfill", engine="ttd_115", channel="观影",
            owner="gapfill_execute", title="冲突剧",
            res={"slug": "x", "source": "guanying"})
        self.assertEqual(ids, [])
        self.assertIsNotNone(blocked)
        # E4 的新认领已回滚释放，只剩 MP 的 E5 活跃。
        active = cl.list_active_claims(sid=20)
        self.assertEqual([r["episode"] for r in active], [5])
        self.assertEqual(active[0]["engine"], "mp_qb")

    def test_sweep_releases_expired_claimed(self):
        """38 条 mp_qb 卡 CLAIMED 场景：过期 sweep 释放。"""
        p = make_plugin()
        cl = p._v2_claim_ledger()
        t0 = time.time() - 10000
        ok, info = cl.try_claim(media_type="tv", tmdb_id=666001, season=1,
                                episode=1, sid=30, engine="mp_qb",
                                channel="mp", owner="mp_download",
                                ttl_seconds=60, now=t0)
        self.assertTrue(ok)
        released = p._claim_sweep_once(force=True)
        self.assertIn(info["claim_id"], released)
        row = cl.get_claim(info["claim_id"])
        self.assertEqual(row["state"], "TIMED_OUT")
        self.assertIsNone(row["active_lock_key"])

    def test_verified_monotonic_and_idempotent(self):
        """Emby 文件时间倒挂钳制 + 重复确认/整理/验真不覆盖首次时间。"""
        p = make_plugin()
        cl = p._v2_claim_ledger()
        t0 = 1_800_000_000.0
        ok, info = cl.try_claim(media_type="movie", tmdb_id=555001,
                                sid=40, engine="ttd_115", channel="观影",
                                owner="movie_oneshot", now=t0)
        cid = info["claim_id"]
        self.assertTrue(cl.confirm_submitted(cid, now=t0 + 10))
        self.assertTrue(cl.confirm_submitted(cid, now=t0 + 999))
        self.assertEqual(cl.get_claim(cid)["submitted_at"], t0 + 10)
        self.assertTrue(cl.mark_organized(cid, storage_stage="CD2_115",
                                          now=t0 + 600))
        # 重复整理（分享阶段）只推进介质，不覆盖 organized_at。
        self.assertTrue(cl.mark_organized(cid, storage_stage="SHARE_STRM",
                                          now=t0 + 5000))
        row = cl.get_claim(cid)
        self.assertEqual(row["organized_at"], t0 + 600)
        self.assertEqual(row["storage_stage"], "SHARE_STRM")
        # 2.6.37：verified_at 早于 organized_at（洗版原建档/
        # 真实验真时刻）不钳制借用，只记真实值；事件流与
        # heartbeat 用单调时间不倒挂。
        self.assertTrue(cl.mark_verified(cid, storage_stage="SHARE_STRM",
                                         enter_washing=False, now=t0 + 100))
        row = cl.get_claim(cid)
        self.assertEqual(row["state"], "VERIFIED_IN_EMBY")
        self.assertEqual(row["verified_at"], t0 + 100)
        self.assertGreaterEqual(row["heartbeat_at"], row["organized_at"])
        verify_events = [e for e in cl.get_claim_timeline(cid)
                         if e["stage"] == "verify"]
        self.assertGreaterEqual(verify_events[-1]["created_at"],
                                row["organized_at"])

    def test_mp_research_cooldown_per_sid(self):
        """扬名立万场景：同 sid 45 分钟内重复重搜被冷却拦截。"""
        p = make_plugin()
        calls = []
        chain = SimpleNamespace(
            search=lambda sid, manual=True: calls.append(sid))
        self.assertTrue(p._mp_chain_search(chain, 99, "完结判定"))
        self.assertFalse(p._mp_chain_search(chain, 99, "完结判定"))
        self.assertFalse(p._mp_chain_search(chain, 99, "回写后"))
        self.assertEqual(calls, [99])
        # 不同 sid 不受影响。
        self.assertTrue(p._mp_chain_search(chain, 100, "完结判定"))
        self.assertEqual(calls, [99, 100])
        # 冷却过期后放行。
        p._mp_research_last[99] = time.time() - 46 * 60
        self.assertTrue(p._mp_chain_search(chain, 99, "完结判定"))
        self.assertEqual(calls, [99, 100, 99])

    def test_release_gate_script_contract(self):
        """发版门禁脚本：单测+版本+三端 MD5+remoteEntry 校验齐全。"""
        gate = ROOT / "scripts" / "release_gate.py"
        self.assertTrue(gate.exists())
        text = gate.read_text(encoding="utf-8")
        for needle in ("unittest", "plugin_version", "md5",
                       "remoteEntry", "local-plugins",
                       "/app/app/plugins/mpttdlink"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
