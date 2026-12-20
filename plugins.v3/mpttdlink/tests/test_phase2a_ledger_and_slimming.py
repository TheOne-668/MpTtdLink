# -*- coding: utf-8 -*-
"""Phase 2A 专项回归：PG/SQLite 同构认领账本并发 CAS、积分原子预算、5段介质演进、
手动删种 7 天指纹冷却、149.96MB 候选存储瘦身与新模块 AST 静态扫描。"""
import ast
import json
import pathlib
import tempfile
import threading
import time
import unittest

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink
ROOT = pathlib.Path(__file__).resolve().parent.parent


class Phase2ALedgerAndSlimmingTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(pathlib.Path(self.tmpdir.name) / "mpttd_v2_test.sqlite3")
        db_mod = P._import_v2_module("db.session")
        claims_mod = P._import_v2_module("ledger.claims")
        budget_mod = P._import_v2_module("ledger.budget")
        wash_mod = P._import_v2_module("wash.store")
        locks_mod = P._import_v2_module("core.locks")
        self.db = db_mod.DatabaseAdapter(sqlite_path=self.db_path)
        self.claims = claims_mod.ClaimLedger(self.db)
        self.budget = budget_mod.PointsBudgetLedger(self.db)
        self.wash_store = wash_mod.WashCandidateStore(self.db)
        self.wash_mod = wash_mod
        self.locks = locks_mod.DomainLockRegistry()

    def tearDown(self):
        self.db.close()
        self.tmpdir.cleanup()

    def test_concurrent_cas_claim_only_one_wins(self):
        results = []
        barrier = threading.Barrier(8)

        def worker(idx):
            barrier.wait()
            ok, info = self.claims.try_claim(
                media_type="tv", tmdb_id=9527, season=1, episode=5, sid=100,
                purpose="gapfill", engine="ttd_115", channel="re0",
                owner=f"worker_{idx}", resource_fingerprint=f"slug_{idx}",
                version_snapshot={"source": "115 · Re0", "quality": "2160p 杜比视界"},
                decision_reason="第1层免费最优秒转",
            )
            results.append((ok, info))

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        winners = [r for r in results if r[0]]
        losers = [r for r in results if not r[0]]
        self.assertEqual(len(winners), 1)
        self.assertEqual(len(losers), 7)
        for _, info in losers:
            self.assertEqual(info["reason"], "already_claimed")

    def test_five_stage_storage_evolution_preserves_origin_and_timeline(self):
        t0 = 1_800_000_000.0
        ok, info = self.claims.try_claim(
            media_type="movie", tmdb_id=51533, sid=827, purpose="wash",
            engine="mp_qb", channel="mp", owner="mp_rss",
            resource_fingerprint="fp_bullets_dv",
            version_snapshot={"origin": "MP · 彩虹岛", "quality": "2160p 杜比视界", "size_gb": 18.4},
            decision_reason="MP 规则组提升（HDR→杜比视界）", now=t0,
        )
        self.assertTrue(ok)
        cid = info["claim_id"]

        self.assertTrue(self.claims.confirm_submitted(cid, message="提交 qB 下载", now=t0 + 10))
        self.assertTrue(self.claims.mark_organized(cid, storage_stage="LOCAL", message="MP 整理至 /media", now=t0 + 960))
        self.assertTrue(self.claims.mark_verified(
            cid, verified_media={"path": "/media/八佰.mkv", "size_bytes": 18_400_000_000},
            storage_stage="LOCAL", enter_washing=True, now=t0 + 1080))

        # 23:00 午夜上 115 → 03:30 分享 STRM：静默演进，绝不改变最初来源
        self.assertTrue(self.claims.advance_storage_stage(cid, "CD2_115", path="/media-115-CD2/八佰.mkv", now=t0 + 42000))
        self.assertTrue(self.claims.advance_storage_stage(cid, "SHARE_STRM", path="/media-115-strm/八佰.strm", now=t0 + 58000))

        rec = self.claims.get_claim(cid)
        self.assertEqual(rec["engine"], "mp_qb")
        self.assertEqual(rec["version_snapshot"]["origin"], "MP · 彩虹岛")
        self.assertEqual(rec["storage_stage"], "SHARE_STRM")
        self.assertEqual(rec["state"], "WASHING")
        self.assertIsNone(rec["active_lock_key"])

        timeline = self.claims.get_claim_timeline(cid)
        stages = [e["stage"] for e in timeline]
        self.assertEqual(stages, ["claim", "submit", "organize", "verify", "storage_stage", "storage_stage"])

    def test_verify_warn_stays_locked_and_survives_timeout_sweep(self):
        t0 = 1_800_000_000.0
        ok, info = self.claims.try_claim(
            media_type="tv", tmdb_id=2001, season=1, episode=3, sid=20,
            ttl_seconds=600, now=t0)
        self.assertTrue(ok)
        cid = info["claim_id"]
        self.claims.confirm_submitted(cid, now=t0 + 5)
        self.claims.mark_organized(cid, storage_stage="CD2_115", now=t0 + 120)
        self.claims.mark_verify_warn(cid, now=t0 + 4000)

        # 超时清扫绝不释放 VERIFY_WARN（防重下重扣）
        released = self.claims.sweep_timeouts(now=t0 + 99999)
        self.assertEqual(released, [])

        # 同一集再次认领仍被拦截
        ok2, info2 = self.claims.try_claim(media_type="tv", tmdb_id=2001, season=1, episode=3, sid=20, now=t0 + 100000)
        self.assertFalse(ok2)
        self.assertEqual(info2["existing_state"], "VERIFY_WARN")

    def test_manual_delete_cooldown_blocks_same_bad_fingerprint_but_allows_other(self):
        t0 = 1_800_000_000.0
        ok, info = self.claims.try_claim(
            media_type="movie", tmdb_id=3001, sid=30,
            resource_fingerprint="bad_torrent_sha", now=t0)
        self.assertTrue(ok)
        self.claims.release_claim(
            info["claim_id"], final_state="ACTIVE_DELETED",
            reason="用户手动删种", cooldown_days=7, now=t0 + 60)

        # 7 天内同一坏种指纹被拦
        ok_same, info_same = self.claims.try_claim(
            media_type="movie", tmdb_id=3001, sid=30,
            resource_fingerprint="bad_torrent_sha", now=t0 + 3600)
        self.assertFalse(ok_same)
        self.assertEqual(info_same["reason"], "fingerprint_cooldown")

        # 其他健康种子可以立刻认领
        ok_other, _ = self.claims.try_claim(
            media_type="movie", tmdb_id=3001, sid=30,
            resource_fingerprint="good_torrent_sha", now=t0 + 3600)
        self.assertTrue(ok_other)

    def test_points_budget_hard_rules_and_503_reserve(self):
        day = "2026-12-20"
        # 规则 #3：洗版严禁消耗积分
        ok, info = self.budget.reserve(claim_id="c_wash", points=2, purpose="wash", biz_date=day)
        self.assertFalse(ok)
        self.assertEqual(info["reason"], "wash_no_paid")

        # 规则 #2：单条超 10 分拦截
        ok, info = self.budget.reserve(claim_id="c_big", points=11, purpose="gapfill", biz_date=day)
        self.assertFalse(ok)
        self.assertEqual(info["reason"], "over_single_cap")

        # 连续预留 95 分（10*9 + 5）
        for i in range(9):
            ok, _ = self.budget.reserve(claim_id=f"c_{i}", points=10, purpose="gapfill", biz_date=day)
            self.assertTrue(ok)
            self.budget.commit(f"c_{i}", points_actual=10)
        ok, _ = self.budget.reserve(claim_id="c_503", points=5, purpose="gapfill", biz_date=day)
        self.assertTrue(ok)
        self.budget.mark_unknown_503("c_503")

        # 再申请 6 分超 100 拦截（503 占位必须计入！）
        ok, info = self.budget.reserve(claim_id="c_over", points=6, purpose="gapfill", biz_date=day)
        self.assertFalse(ok)
        self.assertEqual(info["reason"], "over_daily_cap")
        self.assertEqual(info["used"], 95)

        # 申请 5 分通过，明确失败退款后剩余回到 5 分
        ok, _ = self.budget.reserve(claim_id="c_fail", points=5, purpose="gapfill", biz_date=day)
        self.assertTrue(ok)
        self.assertTrue(self.budget.refund("c_fail"))
        self.assertEqual(self.budget.daily_summary(day)["remaining"], 5)

    def test_slimming_strips_raw_pools_and_preserves_1702_checkpoint(self):
        huge_raw = [{"title": f"raw_{i}", "source_msg": "X" * 5000, "resource_specs": ["a"] * 50} for i in range(40)]
        legacy_plan = {
            "key": "tv:1001:1", "sid": 1, "kind": "tv", "title": "测试剧", "season": 1, "tmdb_id": 1001,
            "library": "国产剧", "recommended": "mp",
            "mp_resources": huge_raw,
            "ttd_resources": huge_raw,
            "existing_detail": {"1": {"file_name": "a.mkv", "size_bytes": 1024, "extra_bloat": "Y" * 2000}},
            "mp_plan": {"resources": [{"enclosure": "e1", "covers": [1], "source_msg": "M" * 1000, "resource_specs": [1]}]},
            "ttd_plan": {"resources": [{"slug": "s1", "covers": [1], "points": 0}]},
        }
        legacy_auto = {
            "status": "waiting", "total": 1702,
            "queue": [f"k{i}" for i in range(1702)],
            "scanned": [f"k{i}" for i in range(1702)],
            "known_keys": [f"k{i}" for i in range(3490)],
            "new_queue": [{"key": "n1", "at": 100.0}],
            "failed_queue": [],
            "candidates": {"tv:1001:1": legacy_plan},
        }
        raw_size = len(json.dumps(legacy_plan)) + len(json.dumps(legacy_auto))
        cnt, new_auto = self.wash_store.migrate_from_legacy([legacy_plan], legacy_auto)
        self.assertEqual(cnt, 1)
        self.assertEqual(len(new_auto["scanned"]), 1702)
        self.assertEqual(len(new_auto["queue"]), 1702)
        self.assertEqual(len(new_auto["known_keys"]), 3490)
        self.assertEqual(new_auto["candidates"], {})
        stored = self.wash_store.list_plans("wash")
        self.assertEqual(len(stored), 1)
        self.assertNotIn("mp_resources", stored[0])
        self.assertNotIn("ttd_resources", stored[0])
        self.assertEqual(stored[0]["mp_plan"]["resources"][0]["enclosure"], "e1")
        self.assertLessEqual(len(stored[0]["mp_plan"]["resources"][0]["source_msg"]), 365)
        self.assertLess(len(json.dumps(stored)) + len(json.dumps(new_auto)), raw_size * 0.2)

        # 同时验证插件 _save_data_safe 落库拦截
        p = new_plugin(MOD)
        saved = {}
        p.save_data = lambda k, v: saved.__setitem__(k, v)
        self.assertTrue(p._save_data_safe("wash_plans", [legacy_plan]))
        self.assertNotIn("mp_resources", saved["wash_plans"][0])
        self.assertNotIn("ttd_resources", saved["wash_plans"][0])

    def test_domain_locks_isolated_and_new_modules_ast_clean(self):
        self.assertIsNot(self.locks.get("wash"), self.locks.get("kv"))
        self.assertIs(self.locks.for_sid(10), self.locks.for_sid(10))
        self.assertIsNot(self.locks.for_sid(10), self.locks.for_sid(11))

        # 新模块语法与 AST 解析全通过
        for rel in ("core/locks.py", "db/session.py", "db/schema.py",
                    "ledger/claims.py", "ledger/budget.py", "wash/store.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            ast.parse(src, filename=rel)


if __name__ == "__main__":
    unittest.main()
