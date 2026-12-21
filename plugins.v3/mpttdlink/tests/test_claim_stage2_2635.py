# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.35 治本重构阶段2回归（下游只读 claims）。

方案第四节 10 条映射：
1 一斩苍穹 mp_qb claim 锁定 MP-PT/观众（本文件）；
2 家在澳门 mp_qb 回写不补 TTD 历史 + 通知无 TTD 尾标（本文件，
  既有 test_jiazaiaomen_2632 覆盖旧防线）；
3 体积过滤 max(covers,pack_eps)（test_jiazaiaomen_2632 已覆盖）；
4 直转电影 claim 全链 + 补历史 is_backfill=False
  （test_claim_stage1_2634 全链 + 本文件 claim 时间）；
5 时间单调（stage1 + test_movie2633 已覆盖）；
6 顶档 pri=100 不被 unknown 阻塞（test_movie2633 已覆盖）；
7 ignored 附属继承主片默认隐藏（test_movie2633 已覆盖）；
8 重搜冷却（stage1 已覆盖）；
9 无 claim 手动机器人只读分支不覆盖 claim（本文件）；
10 发版门禁 MD5 不一致失败（stage1 已覆盖脚本契约）。
另：WashStore 无损往返/迁移停写、快照近7天≤300、records_page
分页筛选、ctx 2000 上限。
"""
import time
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


def make_plugin():
    p = new_plugin(MOD)
    p._ttd_token = "test-token"
    return p


def seed_claim(p, *, kind="tv", tmdb=303287, season=1, ep=23,
               engine="mp_qb", channel="mp", origin="MP · 观众",
               title="一斩苍穹", state="TIMED_OUT", created=None):
    cl = p._v2_claim_ledger()
    ok, info = cl.try_claim(
        media_type=kind, tmdb_id=tmdb, season=season, episode=ep,
        sid=531, purpose="gapfill", engine=engine, channel=channel,
        owner="test", version_snapshot={"origin": origin, "title": title},
        now=created)
    assert ok, info
    if state == "TIMED_OUT":
        cl.sweep_timeouts(now=(created or time.time()) + 100000)
    return info["claim_id"]


class ClaimLockTest(unittest.TestCase):
    def test_yizhancangqiong_mp_qb_locked_not_re0(self):
        """1: RD[3994] 同剧老集 Re0，新集 claim mp_qb 锁定 MP-PT/观众。"""
        p = make_plugin()
        now = time.time()
        seed_claim(p, created=now - 3600)
        rec = {"id": 3994, "title": "一斩苍穹", "sid": 531,
               "tmdb_id": "303287", "eps": "S01E23", "kind": "tv",
               "at_raw": datetime.fromtimestamp(
                   now, timezone(timedelta(hours=8))).strftime(
                   "%Y-%m-%d %H:%M:%S"),
               "source": "主动订阅 · Re0", "source_cat": "主动订阅",
               "source_sub": "Re0", "origin_source": "主动订阅 · Re0",
               "downloader": "qb", "channel": "pt", "status": "已入库",
               "storage_stage": "LOCAL", "points": 10}
        locked = p._apply_claim_source_lock([], [rec])
        self.assertEqual(locked, 1)
        self.assertEqual(rec["source_cat"], "MP-PT")
        self.assertEqual(rec["source_sub"], "观众")
        self.assertNotIn("Re0", rec["source"])
        self.assertIsNone(rec["points"])
        self.assertTrue(rec["claim_locked"])

    def test_no_claim_manual_robot_untouched(self):
        """9: 无 claim 手动机器人行保留只读标注，不被 claim 覆盖。"""
        p = make_plugin()
        seed_claim(p, created=time.time() - 3600)
        rec = {"title": "别的剧", "tmdb_id": 111, "eps": "S01E01",
               "kind": "tv", "at_raw": "2026-12-21 10:00:00",
               "source": "手动链接 · 机器人", "source_cat": "手动链接",
               "source_sub": "机器人", "status": "已入库"}
        self.assertEqual(p._apply_claim_source_lock([rec], []), 0)
        self.assertEqual(rec["source_cat"], "手动链接")

    def test_failed_claim_not_locked(self):
        p = make_plugin()
        cl = p._v2_claim_ledger()
        ok, info = cl.try_claim(
            media_type="tv", tmdb_id=303287, season=1, episode=23,
            engine="mp_qb", channel="mp", owner="test",
            version_snapshot={"origin": "MP · 观众", "title": "一斩苍穹"})
        self.assertTrue(ok)
        cl.release_claim(info["claim_id"], final_state="FAILED")
        rec = {"title": "一斩苍穹", "tmdb_id": 303287, "eps": "S01E23",
               "kind": "tv", "source_cat": "主动订阅",
               "source_sub": "Re0", "status": "已入库"}
        self.assertEqual(p._apply_claim_source_lock([], [rec]), 0)


class WritebackNotifyGuardTest(unittest.TestCase):
    def test_movie_mp_qb_claim_no_ttd_history(self):
        """2: 家在澳门类 mp_qb 电影 claim 回写严禁补 TTD 历史。"""
        p = make_plugin()
        seed_claim(p, kind="movie", tmdb=279592, season=0, ep=0,
                   origin="MP · 馒头", title="家在澳门",
                   created=time.time() - 3600)
        sub = SimpleNamespace(name="家在澳门", year=2026, poster="")
        self.assertFalse(p._record_ttd_movie_history(
            856, sub, "家在澳门", 279592, {}, 96, None, "test"))

    def test_notify_guard_strips_ttd_tail_for_qb(self):
        """2: mp_qb/qb 通知来源严禁 MpTtdLink-TTD/Re0/TTD。"""
        label = P._guard_notify_source(
            "MP·站点下载（MpTtdLink-TTD · TTD）",
            engine="mp_qb", site="馒头")
        self.assertNotIn("TTD", label)
        self.assertIn("馒头", label)
        label2 = P._integrated_source_label(
            {"path_kind": "mp_local"}, {}, {},
            {"note_source": "MpTtdLink-TTD", "site": "TTD",
             "downloader": "qb"}, 856,
            claim={"engine": "mp_qb", "channel": "mp",
                   "version_snapshot": {"origin": "MP · 馒头"}})
        self.assertNotIn("TTD", label2)
        self.assertNotIn("Re0", label2)
        self.assertIn("馒头", label2)

    def test_notify_ttd_claim_channel(self):
        label = P._integrated_source_label(
            {"path_kind": "ttd115"}, {}, {}, {}, 531,
            claim={"engine": "ttd_115", "channel": "re0",
                   "version_snapshot": {"origin": "ttd_115/re0"}})
        self.assertIn("Re0", label)


class WashStoreCutoverTest(unittest.TestCase):
    def test_roundtrip_lossless_and_migration_stops_legacy(self):
        p = make_plugin()
        plan = {"key": "1:1:tv", "sid": 1, "kind": "tv", "title": "剧",
                "season": 1, "tmdb_id": 1, "year": 2026,
                "library": "电视剧", "poster": "x", "missing_eps": [2],
                "organized_not_in_emby_eps": [3],
                "future_field": {"a": 1},
                "existing_detail": {}, "mp_plan": {"resources": []},
                "ttd_plan": None, "recommended": "skip", "notes": []}
        p._save_data_safe("wash_plans", [plan])
        plans = p._load_candidate_plans("wash")
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0]["future_field"], {"a": 1})
        self.assertEqual(plans[0]["organized_not_in_emby_eps"], [3])
        # 迁移校验后 legacy 停写清零
        self.assertEqual(p._load_data("wash_plans", None), [])
        marker = p._load_data("wash_store_migrated_2635", {})
        self.assertTrue(marker["wash"]["done"])
        # 写走 PG，legacy 不复活
        p._save_candidate_plans("wash", [dict(plan, title="剧2")])
        self.assertEqual(p._load_candidate_plans("wash")[0]["title"], "剧2")
        self.assertEqual(p._load_data("wash_plans", None), [])


class SnapshotAndPageTest(unittest.TestCase):
    def test_trim_7d_cap300(self):
        now = datetime.now(timezone.utc)
        transfers, downloads = [], []
        for i in range(400):
            at = (now - timedelta(hours=i % 100)).strftime(
                "%Y-%m-%d %H:%M:%S")
            transfers.append({"id": i, "at_raw": at, "title": "t"})
        downloads.append({"id": "old", "title": "old",
                          "at_raw": (now - timedelta(days=30)).strftime(
                              "%Y-%m-%d %H:%M:%S")})
        new_t, new_d = P._trim_snapshot_records(transfers, downloads)
        self.assertLessEqual(len(new_t) + len(new_d), 300)
        self.assertEqual(new_d, [])

    def test_records_page_claims_pagination_filter(self):
        p = make_plugin()
        seed_claim(p, created=time.time() - 3600)
        resp = p.api_records_page({"page": 1, "page_size": 10,
                                   "source_cat": "MP-PT"})
        self.assertTrue(resp["success"], resp)
        rows = resp["data"]["rows"]
        self.assertTrue(any(r.get("claim_locked") for r in rows))
        self.assertTrue(all(r["source_cat"] == "MP-PT" for r in rows))
        resp2 = p.api_records_page({"page": 1, "page_size": 10,
                                    "source_cat": "主动订阅"})
        self.assertEqual(resp2["data"]["total"], 0)

    def test_ctx_cap_2000(self):
        p = make_plugin()
        ctx = {str(i): {"at": "2026-12-21T00:00:%02d" % (i % 60),
                        "n": i} for i in range(2100)}
        # at 相同秒会并列，改用递增分钟保证排序稳定
        base = datetime.now() - timedelta(days=1)
        ctx = {str(i): {"at": (base + timedelta(minutes=i)).isoformat(),
                        "n": i} for i in range(2100)}
        p._integrated_ledger_save(
            {"items": {}, "wash_evidence": {}, "ctx": ctx})
        saved = p._load_data("integrated_notify_ledger", {})
        self.assertLessEqual(len(saved["ctx"]), 2000)


if __name__ == "__main__":
    unittest.main()
