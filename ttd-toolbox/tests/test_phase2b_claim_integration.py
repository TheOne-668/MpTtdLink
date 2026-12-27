# -*- coding: utf-8 -*-
"""Phase 2B 专项回归（ttd-toolbox v2.4.0）：
1. re0_gate 免费与付费均接入 MP 统一认领账本（/claim、/claim_confirm、/claim_release）；
2. 冲突跳过不转存、明确失败释放锁、503/超时严禁释放仅报 UNKNOWN_503；
3. 旧版 MP 返回 404 时平滑降级不崩；
4. 清除全部过时文案（v2.2.75 / Re0 上限 4 分）。
"""
import importlib.util
import json
import pathlib
import tempfile
import time
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tb_p2b", ROOT / "plugin.py")
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)


class Phase2BClaimIntegrationTest(unittest.TestCase):
    def test_outdated_copy_cleaned_and_version_240(self):
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        self.assertEqual(tb.PLUGIN_MANIFEST["version"], "2.4.11")
        self.assertNotIn("Re0 监控上限 4 分", src)
        self.assertNotIn("v2.2.75", src)
        self.assertIn("暂停(S)同时阻断免费与付费", src)

    def test_re0_gate_free_conflict_blocked_and_paid_503_never_releases(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            data_dir = root / "plugins" / "mp-ttd-link-toolbox" / "data"
            data_dir.mkdir(parents=True)
            today = time.strftime("%Y-%m-%d")
            (root / "hdhive-daily-ledger.json").write_text(
                json.dumps({"date": today, "total": 0, "sub_total": 0, "transfers": []}),
                encoding="utf-8")
            tb._atomic_write_json(data_dir / tb.RE0_STATE_FILE, {"cursor": 200})

            posts = [
                # 201: 免费帖，但被 MP 统一账本拦重 -> 不得发起 TTD 转存
                {"msg_id": 201, "text": "热剧 S01E01 TMDB: 5001", "slug": "free_dup", "ambiguous_slugs": False},
                # 202: 付费帖，认领成功，但 TTD 转存遇 503 -> 必须调 claim_confirm(unknown_503=True)，严禁调 claim_release！
                {"msg_id": 202, "text": "热剧 S01E02 TMDB: 5001", "slug": "paid_503", "ambiguous_slugs": False},
                # 203: 付费帖，认领成功，TTD 返回 HTTP 200 实扣 3 分 -> 必须调 claim_confirm(points_actual=3)
                {"msg_id": 203, "text": "热剧 S01E03 TMDB: 5001", "slug": "paid_ok", "ambiguous_slugs": False},
            ]
            mp_subs = [
                {"id": 5, "name": "热剧", "type": "电视剧", "season": 1, "state": "R",
                 "media_source": "themoviedb", "media_id": "5001", "note": [], "total_episode": 10, "start_episode": 1},
            ]
            transferred = []
            confirm_calls = []
            release_calls = []

            def fake_claim(mp_base, mp_token, **kw):
                if kw["slug"] == "free_dup":
                    return "conflict", {"ok": False, "message": "MP 站点已认领在途"}
                return "claimed", {"ok": True, "claim_id": "cid_" + kw["slug"], "claim_ids": ["cid_" + kw["slug"]]}

            def fake_http(method, url, body=None, **kw):
                if "/api/media/resources/search" in url:
                    return 200, {"data": {"items": [
                        {"slug": "free_dup", "unlock_points": 0, "is_unlocked": False, "points_known": True},
                        {"slug": "paid_503", "unlock_points": 4, "is_unlocked": False, "points_known": True},
                        {"slug": "paid_ok", "unlock_points": 3, "is_unlocked": False, "points_known": True},
                    ]}}, False
                if "/api/media/resources/transfer" in url:
                    transferred.append(body["slug"])
                    if body["slug"] == "paid_503":
                        return 503, {"error": "session_persistence_failed"}, True
                    return 200, {"success": True, "data": {"points": 3}}, False
                return 200, {}, False

            with mock.patch.object(tb, "_builtin_switch_watchdog", return_value={}), \
                 mock.patch.object(tb, "_fetch_re0_threshold_from_ttd", return_value=10), \
                 mock.patch.object(tb, "_re0_fetch_page", return_value="html"), \
                 mock.patch.object(tb, "_re0_parse_posts", side_effect=[posts, []]), \
                 mock.patch.object(tb, "_mp_get", return_value=(200, mp_subs, False)), \
                 mock.patch.object(tb, "_re0_ledger_check", return_value={"5001:1:2": "missing", "5001:1:3": "missing"}), \
                 mock.patch.object(tb, "_re0_active_eps", return_value=(set(), set())), \
                 mock.patch.object(tb, "_re0_v2_claim", side_effect=fake_claim), \
                 mock.patch.object(tb, "_re0_v2_claim_confirm", side_effect=lambda *a, **k: confirm_calls.append((a[2], k))), \
                 mock.patch.object(tb, "_re0_v2_claim_release", side_effect=lambda *a, **k: release_calls.append((a[2], k))), \
                 mock.patch.object(tb, "_http", side_effect=fake_http):
                res = tb._re0_gate("http://ttd", "ttok", "http://mp", "mtok", False, {}, data_dir)

            # free_dup 被统一账本拦重，未发起转存
            self.assertEqual(transferred, ["paid_503", "paid_ok"])
            self.assertEqual(release_calls, [])  # 503 绝未释放！
            self.assertEqual(len(confirm_calls), 2)
            self.assertTrue(confirm_calls[0][1]["unknown_503"])
            self.assertEqual(confirm_calls[1][1]["points_actual"], 3)
            self.assertFalse(confirm_calls[1][1]["unknown_503"])
            self.assertEqual(res["gate_cursor_after"], 203)

    def test_v2_claim_404_graceful_fallback(self):
        with mock.patch.object(tb, "_re0_mp_plugin_post", return_value=(404, {"detail": "Not Found"}, False)):
            tag, data = tb._re0_v2_claim(
                "http://mp", "tok", sid=1, tmdb_id=100, season=1, eps=[1],
                slug="s", title="t", free=True, points=0, points_known=True, is_unlocked=False)
        self.assertEqual(tag, "unsupported")
        self.assertIsNone(data)


if __name__ == "__main__":
    unittest.main()
