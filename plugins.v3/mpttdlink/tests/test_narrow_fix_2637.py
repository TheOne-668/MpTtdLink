# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.37 收窄修复回归（框架不变、零新表）。

覆盖哥哥批准范围：
- 状态链跳跃不借时间戳：CLAIMED→verified / CLAIMED→organized /
  SUBMITTED→verified 一步推进，中间时间戳保持 None（红线3）；
- verified_at 只记真实验真时刻，与事件/heartbeat 单调时间拆开，
  verified_media 原建档时间（emby_date_created）保留不抹平；
- api_records_page 按（缓存时间戳+筛选参数）记忆化，逐页只算
  第一遍，缓存时间戳/筛选变化即重算；
- 前端 RecordsCard：partial 不锁死缓存、去掉 6 页上限、
  generated_at watch 自动重拉、groupPackRecords 合包不变。
"""
import pathlib
import time
import unittest
from datetime import datetime, timedelta, timezone

from _harness import load_plugin, new_plugin

MOD = load_plugin()
ROOT = pathlib.Path(__file__).resolve().parent.parent
CST = timezone(timedelta(hours=8))


def make_plugin():
    p = new_plugin(MOD)
    p._allowed_providers = "115"
    p._ttd_configured_providers = lambda force=False: {"115"}
    return p


def make_claim(p, tmdb_id, t0):
    cl = p._v2_claim_ledger()
    ok, info = cl.try_claim(media_type="movie", tmdb_id=tmdb_id,
                            sid=50, engine="ttd_115", channel="观影",
                            owner="movie_oneshot", now=t0)
    assert ok, info
    return cl, info["claim_id"]


class ClaimJumpNoBorrowTest(unittest.TestCase):
    def test_claimed_to_verified_no_borrow(self):
        p = make_plugin()
        t0 = time.time() - 10000
        cl, cid = make_claim(p, 263701, t0)
        n = p._claim_advance(kind="movie", tmdb_id=263701, season=0,
                             eps=[0], action="verified",
                             storage_stage="CD2_115", actor="emby_webhook",
                             event_ts=t0 + 900,
                             verified_media={"path": "/media/x.mkv"})
        self.assertEqual(n, 1)
        row = cl.get_claim(cid)
        self.assertEqual(row["state"], "VERIFIED_IN_EMBY")
        self.assertIsNone(row["submitted_at"])
        self.assertIsNone(row["organized_at"])
        self.assertEqual(row["verified_at"], t0 + 900)
        stages = [e["stage"] for e in cl.get_claim_timeline(cid)]
        self.assertEqual(stages, ["claim", "verify"])

    def test_claimed_to_organized_no_borrow(self):
        p = make_plugin()
        t0 = time.time() - 10000
        cl, cid = make_claim(p, 263702, t0)
        n = p._claim_advance(kind="movie", tmdb_id=263702, season=0,
                             eps=[0], action="organized",
                             storage_stage="CD2_115",
                             actor="ttd_organize_watch",
                             event_ts=t0 + 600)
        self.assertEqual(n, 1)
        row = cl.get_claim(cid)
        self.assertEqual(row["state"], "ORGANIZED")
        self.assertIsNone(row["submitted_at"])
        self.assertEqual(row["organized_at"], t0 + 600)
        stages = [e["stage"] for e in cl.get_claim_timeline(cid)]
        self.assertEqual(stages, ["claim", "organize"])

    def test_submitted_to_verified_no_borrow(self):
        p = make_plugin()
        t0 = time.time() - 10000
        cl, cid = make_claim(p, 263703, t0)
        self.assertTrue(cl.confirm_submitted(cid, now=t0 + 10))
        n = p._claim_advance(kind="movie", tmdb_id=263703, season=0,
                             eps=[0], action="verified",
                             storage_stage="LOCAL", actor="emby_webhook",
                             event_ts=t0 + 900,
                             verified_media={"path": "/media/y.mkv"})
        self.assertEqual(n, 1)
        row = cl.get_claim(cid)
        self.assertEqual(row["state"], "VERIFIED_IN_EMBY")
        self.assertEqual(row["submitted_at"], t0 + 10)
        self.assertIsNone(row["organized_at"])
        self.assertEqual(row["verified_at"], t0 + 900)
        stages = [e["stage"] for e in cl.get_claim_timeline(cid)]
        self.assertEqual(stages, ["claim", "submit", "verify"])

    def test_verified_at_split_and_original_created_kept(self):
        """洗版原建档：verified_at 真实值不钳制、事件单调、
        emby_date_created 原样保留（已刷新（原建档）依据）。"""
        p = make_plugin()
        t0 = 1_800_000_000.0
        cl, cid = make_claim(p, 263704, t0)
        self.assertTrue(cl.confirm_submitted(cid, now=t0 + 10))
        self.assertTrue(cl.mark_organized(cid, storage_stage="CD2_115",
                                          now=t0 + 600))
        self.assertTrue(cl.mark_verified(
            cid, storage_stage="CD2_115", enter_washing=False,
            now=t0 + 100,
            verified_media={"path": "/media/z.mkv",
                            "emby_date_created": "2026-01-01T00:00:00"}))
        row = cl.get_claim(cid)
        self.assertEqual(row["verified_at"], t0 + 100)
        self.assertEqual(row["organized_at"], t0 + 600)
        self.assertGreaterEqual(row["heartbeat_at"], t0 + 600)
        self.assertGreaterEqual(row["updated_at"], t0 + 600)
        self.assertEqual(row["verified_media"]["emby_date_created"],
                         "2026-01-01T00:00:00")
        verify = [e for e in cl.get_claim_timeline(cid)
                  if e["stage"] == "verify"][-1]
        self.assertGreaterEqual(verify["created_at"], t0 + 600)
        self.assertEqual(verify["detail"]["verified_at"], t0 + 100)
        self.assertEqual(
            verify["detail"]["media"]["emby_date_created"],
            "2026-01-01T00:00:00")


class RecordsPageMemoTest(unittest.TestCase):
    def _plugin_with_rows(self):
        p = make_plugin()
        now_text = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        rows = [{
            "title": f"记忆化测试片{i}", "tmdb_id": 263800 + i,
            "kind": "movie", "eps": "", "channel": "cloud",
            "source_cat": "主动订阅", "source_sub": "观影",
            "status": "已入库", "at_raw": now_text,
            "display_at": now_text, "real_at": now_text,
        } for i in range(5)]
        p._records_90d_cache = (time.time(), rows, [])
        calls = {"n": 0}

        class StubLedger:
            def list_recent_claims(self, since, limit=5000):
                calls["n"] += 1
                return [], 0

        p._v2_claim_ledger = lambda: StubLedger()
        return p, calls

    def test_pages_compute_once(self):
        p, calls = self._plugin_with_rows()
        seen = []
        for page in (1, 2, 3):
            resp = p.api_records_page(
                {"page": page, "page_size": 2, "days": 90})
            self.assertTrue(resp["success"], resp)
            data = resp["data"]
            self.assertEqual(data["total"], 5)
            self.assertFalse(data["partial"])
            seen.extend(r["title"] for r in data["rows"])
            self.assertEqual(data["has_more"], page < 3)
        self.assertEqual(len(set(seen)), 5)
        # 逐页拉取只第一遍查 claims/合并/排序。
        self.assertEqual(calls["n"], 1)
        # 筛选参数变化重算。
        resp = p.api_records_page(
            {"page": 1, "page_size": 2, "days": 90,
             "keyword": "测试片1"})
        self.assertEqual(resp["data"]["total"], 1)
        self.assertEqual(calls["n"], 2)
        # 缓存时间戳变化（新一轮快照）失效重算。
        _ts, transfers, downloads = p._records_90d_cache
        p._records_90d_cache = (_ts + 10, transfers, downloads)
        p.api_records_page({"page": 1, "page_size": 2, "days": 90})
        self.assertEqual(calls["n"], 3)

    def test_partial_flag_and_cache_ready_transition(self):
        p, calls = self._plugin_with_rows()
        p._records_90d_cache = None
        p._load_data = lambda key, default=None: {}
        resp = p.api_records_page({"page": 1, "page_size": 2, "days": 90})
        self.assertTrue(resp["data"]["partial"])
        # 缓存就绪后 cache_ts 变化，partial 结果不锁死。
        now_text = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")
        p._records_90d_cache = (time.time(), [{
            "title": "就绪后行", "tmdb_id": 263899, "kind": "movie",
            "eps": "", "channel": "cloud", "source_cat": "主动订阅",
            "status": "已入库", "at_raw": now_text,
            "display_at": now_text, "real_at": now_text}], [])
        resp = p.api_records_page({"page": 1, "page_size": 2, "days": 90})
        self.assertFalse(resp["data"]["partial"])
        self.assertEqual(resp["data"]["total"], 1)


class FrontendStaticTest(unittest.TestCase):
    def test_records_card_partial_and_paging(self):
        text = (ROOT / "frontend" / "src" / "components"
                / "RecordsCard.vue").read_text(encoding="utf-8")
        self.assertNotIn("page <= 6", text)
        self.assertIn("page <= 200", text)
        self.assertIn("data.partial", text)
        self.assertIn("!historyRows.value.partial", text)
        self.assertIn("watch(() => props.snapshot.generated_at", text)
        # 跨页合包口径保留。
        self.assertIn("groupPackRecords", text)

    def test_silent_except_debug_logging(self):
        init = (ROOT / "__init__.py").read_text(encoding="utf-8")
        for needle in ("TTD 整理记录基线补拉失败",
                       "广告清理 stat 失败",
                       "广告清理删空文件夹失败",
                       "入库文件大小 stat 失败"):
            self.assertIn(needle, init)
        session = (ROOT / "db" / "session.py").read_text(encoding="utf-8")
        self.assertIn("复用 MP Engine 探测失败", session)
        self.assertIn("SQLite 关闭失败", session)


class FakeDownloadHistory:
    """app.db.oper.downloadhistory / app.schemas.query 桩。"""

    def __init__(self, records):
        self.records = records
        self.added = []
        self.pages = []

    def install(self):
        import sys
        import types
        from types import SimpleNamespace

        outer = self

        class DownloadHistoryOper:
            def query(self, filt, page_req):
                outer.pages.append(page_req.page)
                start = (page_req.page - 1) * page_req.count
                return (outer.records[start:start + page_req.count],
                        len(outer.records))

            def add(self, **kw):
                outer.added.append(kw)
                return True

        for name in ("app", "app.db", "app.db.oper", "app.schemas"):
            sys.modules.setdefault(name, types.ModuleType(name))
        dh = types.ModuleType("app.db.oper.downloadhistory")
        dh.DownloadHistoryOper = DownloadHistoryOper
        sys.modules["app.db.oper.downloadhistory"] = dh
        q = types.ModuleType("app.schemas.query")
        q.DownloadHistoryFilter = lambda **kw: SimpleNamespace(**kw)
        q.QueryPageRequest = lambda page=1, count=200: SimpleNamespace(
            page=page, count=count)
        sys.modules["app.schemas.query"] = q
        return self


def _dh_row(episodes, downloader="qb", site="观众", note=None):
    from types import SimpleNamespace
    return SimpleNamespace(
        episodes=episodes, downloader=downloader, torrent_site=site,
        channel=None, note=note)


class MpEvidenceGuardTest(unittest.TestCase):
    """2.6.37 查漏：《牧神记》《武神主宰》MP 下载传 115 分享
    整理有整理记录，旧守卫豁免致误补 TTD 脏行。"""

    def test_tv_history_blocked_despite_organize_evidence(self):
        p = make_plugin()
        fake = FakeDownloadHistory([_dh_row("E107")]).install()
        sub = type("S", (), {"poster": "", "year": "2024"})()
        ready = {107: {"org_source": "115/分享整理",
                       "org_source_path": "strm/115网盘/分享strm待整理/x",
                       "organize_at": "2026-12-21 05:51:10",
                       "title": "牧神记.S01E107.mkv"}}
        ok = p._record_ttd_tv_history(236, sub, "牧神记", 236534, 1,
                                      [107], ready)
        self.assertFalse(ok)
        self.assertEqual(fake.added, [])

    def test_tv_history_mixed_eps_only_uncovered_added(self):
        p = make_plugin()
        fake = FakeDownloadHistory([_dh_row("E107")]).install()
        sub = type("S", (), {"poster": "", "year": "2024"})()
        ready = {e: {"org_source_path": "strm/x",
                     "organize_at": "2026-12-21 05:51:10",
                     "title": f"牧神记.S01E{e}.mkv"} for e in (107, 108)}
        ok = p._record_ttd_tv_history(236, sub, "牧神记", 236534, 1,
                                      [107, 108], ready)
        self.assertTrue(ok)
        self.assertEqual(len(fake.added), 1)
        self.assertEqual(fake.added[0]["note"]["episodes"], [108])

    def test_evidence_query_paginates_beyond_200(self):
        p = make_plugin()
        rows = [_dh_row(f"E{i}", downloader="TTD", site="TTD")
                for i in range(1, 201)]
        rows.append(_dh_row("E999"))
        fake = FakeDownloadHistory(rows).install()
        eps = p._mp_download_evidence_eps(236534, 1)
        self.assertIn(999, eps)
        self.assertEqual(fake.pages, [1, 2])


if __name__ == "__main__":
    unittest.main()
