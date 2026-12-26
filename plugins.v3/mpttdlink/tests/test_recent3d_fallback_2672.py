# -*- coding: utf-8 -*-
"""2.6.72 近三日全量兜底回归：哥哥定机制，当日/近三日全部
处理不受上限截断，上限 80 只约束三日外存量分批轮转。"""
import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "mpttdlink-2659"))
from _harness import load_plugin
M = load_plugin(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "__init__.py"))
P = M.MpTtdLink


def _rec(tid, days_ago):
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return {"status": "已入库", "storage_stage": "LOCAL",
            "title": f"剧{tid}", "eps": "S01E01", "tmdb_id": tid,
            "organize_at": dt.strftime("%Y-%m-%d %H:%M:%S")}


def _plugin(calls):
    p = P.__new__(P)
    p._enabled = True
    p._v2_claim_ledger = lambda: type("L", (), {
        "get_claim": lambda self, cid: {}})()
    def union(entry):
        calls.append(entry["tmdb_id"])
        return {1: [f"/media/{entry['tmdb_id']}/S01E01.mkv"]}
    p._emby_paths_union = union
    return p


class Recent3dFallback2672Test(unittest.TestCase):
    def test_recent_all_processed_beyond_cap(self):
        calls = []
        p = _plugin(calls)
        recs = [_rec(1000 + i, 0) for i in range(120)]  # 今日 120 组 >80
        recs += [_rec(2000 + i, 10) for i in range(100)]  # 存量 100 组
        n = p._enrich_pending_union_fallback(recs)
        self.assertEqual(len([c for c in calls if c < 2000]), 120)
        self.assertEqual(len([c for c in calls if c >= 2000]), 80)
        self.assertEqual(n, 200)

    def test_older_rotation_covers_all(self):
        calls = []
        p = _plugin(calls)
        # 存量查不到证据（union 返回空）时游标轮转覆盖全部
        p._emby_paths_union = lambda e: calls.append(e["tmdb_id"]) or {}
        for _ in range(2):
            recs = [_rec(2000 + i, 10) for i in range(100)]
            p._enrich_pending_union_fallback(recs)
        self.assertEqual(set(calls), set(range(2000, 2100)))

    def test_today_11_all(self):
        calls = []
        p = _plugin(calls)
        recs = [_rec(3000 + i, 0) for i in range(11)]
        n = p._enrich_pending_union_fallback(recs)
        self.assertEqual((len(calls), n), (11, 11))


if __name__ == "__main__":
    unittest.main()
