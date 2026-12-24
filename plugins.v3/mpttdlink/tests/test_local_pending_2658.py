# -*- coding: utf-8 -*-
"""2.6.58 本地整理待确认 + 集级验真回归。

哥哥定：入库指整理进 Emby 媒体库。LOCAL 无 Emby 验真证据不得
显已入库（存量同效）；整理后集级验真、缺集才补精准刷新
（不与 EmbyRefreshPlus 首刷重复）、超时合并告警去重。"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin
M = load_plugin()
P = M.MpTtdLink


def _plugin():
    p = P.__new__(P)
    p._enabled = True
    return p


class LocalPendingDisplay2658Test(unittest.TestCase):
    def test_local_no_evidence_pending_stock(self):
        recs = [
            {"status": "已入库", "storage_stage": "LOCAL",
             "organize_at": "2026-12-22 12:07:07"},
            {"status": "最新入库", "storage_stage": "LOCAL"},
            {"status": "已入库", "storage_stage": "LOCAL",
             "final_status": "已入库", "final_storage_stage": "LOCAL"},
        ]
        n = P._apply_local_pending_status(recs, [])
        self.assertEqual(n, 3)
        for r in recs:
            self.assertEqual(r["status"], "已整理·待确认")
            self.assertTrue(r["emby_pending"])
        self.assertEqual(recs[2]["final_status"], "已整理·待确认")

    def test_evidence_keeps_in_library(self):
        recs = [
            {"status": "已入库", "storage_stage": "LOCAL",
             "emby_at": "2026-12-22 12:07:22"},
            {"status": "已入库", "storage_stage": "LOCAL",
             "emby_path": "/media/01-国产剧/x.mkv"},
            {"status": "已入库", "storage_stage": "LOCAL",
             "emby_preexisting": True},
        ]
        self.assertEqual(P._apply_local_pending_status(recs, []), 0)
        for r in recs:
            self.assertEqual(r["status"], "已入库")

    def test_wash_and_nonlocal_untouched(self):
        recs = [
            {"status": "已洗版", "storage_stage": "LOCAL"},
            {"status": "洗版入库", "storage_stage": "LOCAL"},
            {"status": "最新入库", "storage_stage": "SHARE_STRM"},
            {"status": "已入库", "storage_stage": "CD2_115"},
            {"status": "已入库", "storage_stage": "LOCAL", "is_failed": True},
        ]
        self.assertEqual(P._apply_local_pending_status(recs, []), 0)
        self.assertEqual(recs[0]["status"], "已洗版")
        self.assertEqual(recs[2]["status"], "最新入库")


class LocalVerify2658Test(unittest.TestCase):
    def test_map_local_target_path(self):
        locs = ["/media/01-国产剧", "/media-115-CD2/01-影视-115网盘/01-国产剧",
                "/media-115-strm/01-国产剧"]
        got = P._map_local_target_path(
            "/downloads/影视中心（已整理）/01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01",
            locs)
        self.assertEqual(
            got, "/media/01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01")
        self.assertEqual(P._map_local_target_path("/media/01-国产剧/x", locs),
                         "/media/01-国产剧/x")
        self.assertEqual(P._map_local_target_path("/downloads/未知分类/x", locs), "")
        self.assertEqual(P._map_local_target_path("", locs), "")

    def test_schedule_merges_eps(self):
        p = _plugin()
        p.__dict__["_local_verify_worker_running"] = True  # 不起线程
        self.assertTrue(p._schedule_local_emby_verify(
            kind="tv", tmdb_id=279592, season=1, eps=[1, 2],
            title="家在澳门", target_path="/downloads/a"))
        self.assertTrue(p._schedule_local_emby_verify(
            kind="tv", tmdb_id=279592, season=1, eps=[2, 3],
            title="家在澳门", target_path="/downloads/b"))
        pending = p.__dict__["_local_verify_pending"]
        self.assertEqual(len(pending), 1)
        entry = list(pending.values())[0]
        self.assertEqual(entry["eps"], {1, 2, 3})
        self.assertEqual(entry["attempt"], 0)

    def _entry(self, eps=(1, 2, 3)):
        return {"kind": "tv", "tmdb_id": 279592, "season": 1,
                "eps": set(eps), "title": "家在澳门",
                "paths": {"/downloads/影视中心（已整理）/01-国产剧/家在澳门/Season 01"},
                "attempt": 0, "due": 0, "first_at": 0}

    def test_verify_missing_episode_level(self):
        p = _plugin()
        p._ledger_emby_service = lambda: object()
        # 剧集条目存在但只查到 E1/E3：集级验真必须报缺 E2
        p._ledger_query_emby = lambda emby, tid, season, title, sid: {
            "status": "ok", "episodes": [1, 3],
            "paths": {1: "/media/01-国产剧/x/S01E01.mkv",
                      3: "/media/01-国产剧/x/S01E03.mkv"}}
        advanced = []
        p._claim_advance = lambda **kw: advanced.append(kw) or 1
        p._request_snapshot_refresh = lambda *a, **k: None
        missing = p._local_verify_missing(self._entry())
        self.assertEqual(missing, [2])
        self.assertEqual(sorted(kw["eps"][0] for kw in advanced), [1, 3])
        for kw in advanced:
            self.assertEqual(kw["action"], "verified")
            self.assertEqual(kw["storage_stage"], "LOCAL")

    def test_verify_query_failure_not_missing(self):
        p = _plugin()
        p._ledger_emby_service = lambda: object()
        p._ledger_query_emby = lambda *a: {"status": "failed"}
        self.assertIsNone(p._local_verify_missing(self._entry()))

    def test_round_refresh_only_when_missing_no_library_fallback(self):
        p = _plugin()
        calls = []
        p._local_verify_missing = lambda entry: [2]
        p._ledger_emby_service = lambda: object()
        p._emby_refresh_115_locations = lambda emby: ["/media/01-国产剧"]
        def fake_refresh(paths, library_fallback=True):
            calls.append((paths, library_fallback))
            return {"ok": True}
        p._emby_refresh_115_paths = fake_refresh
        p._local_verify_round(self._entry())
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], False)  # 不刷整库、不与 ERP 重复
        self.assertTrue(calls[0][0][0].startswith("/media/01-国产剧/"))
        # 下一档只带缺集重试
        pending = p.__dict__["_local_verify_pending"]
        entry = list(pending.values())[0]
        self.assertEqual(entry["eps"], {2})
        self.assertEqual(entry["attempt"], 1)

    def test_round_no_refresh_when_verified(self):
        p = _plugin()
        p._local_verify_missing = lambda entry: []
        p._emby_refresh_115_paths = lambda *a, **k: self.fail("不应刷新")
        p._local_verify_round(self._entry())

    def test_timeout_alert_dedup(self):
        p = _plugin()
        store = {}
        p._load_data = lambda key, default=None: store.get(key, default)
        p._save_data_safe = lambda key, value: store.__setitem__(key, value) or True
        sent = []
        p._notify = lambda title, text, **kw: sent.append((title, text, kw)) or True
        entry = self._entry(eps=(2,))
        self.assertTrue(p._alert_local_verify_timeout(entry, [2]))
        self.assertFalse(p._alert_local_verify_timeout(entry, [2]))
        self.assertEqual(len(sent), 1)
        self.assertIn("已整理·待确认", sent[0][1])
        self.assertEqual(sent[0][2].get("category"), "failure")


if __name__ == "__main__":
    unittest.main()
