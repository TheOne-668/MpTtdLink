# -*- coding: utf-8 -*-
"""2.6.71 待确认证据补齐回归。

哥哥截图：《第一序列》S02E03、《一帘幽梦》早就入库却一直
显示已整理·待确认。claim 早已 VERIFIED_IN_EMBY，展示层
enrich 只看 Emby 最近 3000 条 + 并集兜底前 20 组，证据
时有时无。修复：claim verified_media.path 直用、兜底分组
LOCAL 优先 + 上限 80、存量排查扫 90 天缓存。
"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin
M = load_plugin()
P = M.MpTtdLink


def _plugin():
    p = P.__new__(P)
    p._enabled = True
    return p


class ClaimEvidence2671Test(unittest.TestCase):
    def test_verified_claim_path_fills_evidence(self):
        p = _plugin()
        class FakeLedger:
            def get_claim(self, cid):
                return {"state": "VERIFIED_IN_EMBY",
                        "verified_media": {"path": "/media/07-国漫/x/S02E03.mkv"}}
        p._v2_claim_ledger = lambda: FakeLedger()
        p._emby_paths_union = lambda entry: {}
        recs = [{"status": "已入库", "storage_stage": "LOCAL",
                 "title": "第一序列", "eps": "S02E03", "tmdb_id": 230246,
                 "claim_id": "cid-1", "organize_at": "2026-12-24 11:16:11"}]
        n = p._enrich_pending_union_fallback(recs)
        self.assertEqual(n, 1)
        self.assertEqual(recs[0]["emby_path"], "/media/07-国漫/x/S02E03.mkv")
        # 有证据后不再翻待确认
        self.assertEqual(P._apply_local_pending_status(recs, []), 0)
        self.assertEqual(recs[0]["status"], "已入库")

    def test_unverified_claim_not_used(self):
        p = _plugin()
        class FakeLedger:
            def get_claim(self, cid):
                return {"state": "ORGANIZED",
                        "verified_media": {"path": "/media/x.mkv"}}
        p._v2_claim_ledger = lambda: FakeLedger()
        p._emby_paths_union = lambda entry: {}
        recs = [{"status": "已入库", "storage_stage": "LOCAL",
                 "title": "x", "eps": "电影", "tmdb_id": 1,
                 "claim_id": "cid-2"}]
        self.assertEqual(p._enrich_pending_union_fallback(recs), 0)
        self.assertNotIn("emby_path", recs[0])

    def test_local_groups_not_starved_by_cap(self):
        p = _plugin()
        p._v2_claim_ledger = lambda: (_ for _ in ()).throw(RuntimeError("no"))
        seen = []
        def fake_union(entry):
            seen.append(entry["tmdb_id"])
            return {0: ["/media/x.mkv"]} if entry["kind"] == "movie" else {1: ["/media/x.mkv"]}
        p._emby_paths_union = fake_union
        recs = []
        # 30 个非 LOCAL 组在前（旧口径占满 20 名额）
        for i in range(30):
            recs.append({"status": "已入库", "storage_stage": "CD2_115",
                         "title": f"cloud{i}", "eps": "电影",
                         "tmdb_id": 1000 + i,
                         "organize_at": "2026-12-24 10:00:00"})
        # LOCAL 待确认组在最后
        recs.append({"status": "已入库", "storage_stage": "LOCAL",
                     "title": "一帘幽梦", "eps": "电影", "tmdb_id": 1074540,
                     "organize_at": "2026-12-24 18:11:43"})
        p._enrich_pending_union_fallback(recs)
        self.assertIn(1074540, seen)
        self.assertEqual(recs[-1].get("emby_path"), "/media/x.mkv")


class Sweep90d2671Test(unittest.TestCase):
    def test_sweep_scans_90d_cache(self):
        p = _plugin()
        p._pending_stock_last = 0
        p._load_data = lambda key, default=None: (
            {} if key == "display_snapshot" else default)
        saved = {}
        p._save_data_safe = lambda key, value: saved.__setitem__(key, value) or True
        old_rec = {"id": 1, "title": "天道", "eps": "S01E01-E24",
                   "status": "已整理·待确认", "tmdb_id": 62032,
                   "organize_at": "2026-11-17 14:03:35",
                   "at_raw": "2026-11-17 14:03:35"}
        p._records_90d_cache = (0, [], [old_rec])
        class FakeLedger:
            def list_active_claims(self):
                return []
        p._v2_claim_ledger = lambda: FakeLedger()
        scheduled = []
        p._schedule_local_emby_verify = lambda **kw: scheduled.append(kw) or True
        result = p._pending_stock_sweep_once(force=True)
        self.assertEqual(result["checked"], 1)
        self.assertEqual(result["enqueued"], 1)
        self.assertEqual(scheduled[0]["tmdb_id"], 62032)
        self.assertEqual(scheduled[0]["eps"], list(range(1, 25)))


if __name__ == "__main__":
    unittest.main()


class WholeSeason2671Test(unittest.TestCase):
    def test_whole_season_pack_any_episode_evidence(self):
        p = _plugin()
        p._v2_claim_ledger = lambda: (_ for _ in ()).throw(RuntimeError("no"))
        p._emby_paths_union = lambda entry: {1: ["/media/x/S01E01.mkv"],
                                             2: ["/media/x/S01E02.mkv"]}
        recs = [{"status": "已入库", "storage_stage": "LOCAL",
                 "title": "一年级", "eps": "S01", "tmdb_id": 216338,
                 "organize_at": "2026-10-02 14:24:23"}]
        self.assertEqual(p._enrich_pending_union_fallback(recs), 1)
        self.assertEqual(recs[0]["emby_path"], "/media/x/S01E01.mkv")
