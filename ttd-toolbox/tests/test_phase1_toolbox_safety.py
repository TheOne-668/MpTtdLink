# -*- coding: utf-8 -*-
"""Phase 1 专项回归（ttd-toolbox v2.3.21）。

覆盖：
1. P1-TB-1：Re0 points_known=False 前置拦截（D-3）、S 暂停同时阻断免费与付费、
   cursor 不倒退、失败清 pending_paid + 24h TTL、_re0_active_eps 拆 dl/tr 且校验季、
   _read_hdhive_ledger 跨日且日志不可读 fail-closed
2. P1-TB-2（W-05）：_http 异常脱敏 token/api_key/passkey
3. P1-TB-3：唯一 _atomic_write_json（0o600 + 无残留 .tmp）与 _file_lock 互斥锁
"""
import importlib.util
import json
import os
import pathlib
import stat
import tempfile
import time
import unittest
import urllib.error
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tb_p1", ROOT / "plugin.py")
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)


class Phase1ToolboxSafetyTest(unittest.TestCase):
    def test_redact_url_and_http_exception_no_token_leak(self):
        secret = "MP_SUPER_SECRET_TOKEN_987654"
        url = f"http://127.0.0.1:3001/api/v1/subscribe/list?token={secret}&page=1"
        redacted = tb._redact_url(url)
        self.assertNotIn(secret, redacted)
        self.assertIn("token=%2A%2A%2A", redacted)

        with mock.patch.object(tb.urllib.request, "urlopen",
                               side_effect=urllib.error.URLError(f"boom ?token={secret}")):
            with self.assertRaises(RuntimeError) as ctx:
                tb._http("GET", url, retries=0)
        self.assertNotIn(secret, str(ctx.exception))

    def test_atomic_write_json_mode_600_and_no_tmp_leftover(self):
        with tempfile.TemporaryDirectory() as td:
            target = pathlib.Path(td) / "credentials.json"
            tb._atomic_write_json(target, {"a": 1}, mode=0o600)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"a": 1})
            self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)
            leftovers = [p.name for p in pathlib.Path(td).iterdir() if ".tmp" in p.name]
            self.assertEqual(leftovers, [])

    def test_no_duplicate_atomic_write_json_definition(self):
        src = (ROOT / "plugin.py").read_text(encoding="utf-8")
        self.assertEqual(src.count("def _atomic_write_json("), 1)

    def test_prune_pending_paid_24h_ttl(self):
        now = 2_000_000.0
        data = {
            "1:1:1": {"slug": "old", "at_ts": now - 90000},
            "1:1:2": {"slug": "fresh", "at_ts": now - 100},
        }
        pruned = tb._prune_pending_paid(data, now=now)
        self.assertNotIn("1:1:1", pruned)
        self.assertIn("1:1:2", pruned)

    def test_re0_active_eps_splits_known_and_filters_season(self):
        def fake_http(method, url, **kw):
            if "transfer-history" in url:
                return 200, [{"title": "测试剧 S01E05"}, {"title": "测试剧 S02E05"}], False
            return 500, None, False

        # TTD 成功但 MP 失败 -> dl_eps 必须为 None（不能靠 TTD 掩盖）
        with mock.patch.object(tb, "_http", side_effect=fake_http), \
             mock.patch.object(tb, "_mp_get", return_value=(500, None, False)):
            dl, tr = tb._re0_active_eps("http://ttd", "t", "http://mp", "m", "测试剧", target_season=1)
            self.assertIsNone(dl)
            self.assertEqual(tr, {5})

        # 过滤 S02，不污染 S01
        with mock.patch.object(tb, "_http", side_effect=fake_http), \
             mock.patch.object(tb, "_mp_get", return_value=(200, [{"title": "测试剧 S02E08", "progress": 50}], False)):
            dl, tr = tb._re0_active_eps("http://ttd", "t", "http://mp", "m", "测试剧", target_season=1)
            self.assertEqual(dl, set())
            self.assertEqual(tr, {5})

    def test_read_hdhive_ledger_fail_closed_when_stale_and_log_unreadable(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            data_dir = root / "plugins" / "mp-ttd-link-toolbox" / "data"
            data_dir.mkdir(parents=True)
            (root / "hdhive-daily-ledger.json").write_text(
                json.dumps({"date": "2020-01-01", "total": 0}), encoding="utf-8")
            with mock.patch.object(tb, "_read_re0_unlock_log_today", return_value=(None, [])):
                ledger = tb._read_hdhive_ledger(data_dir)
            self.assertFalse(ledger["available"])
            self.assertIn("fail-closed", ledger["reason"])

    def test_re0_gate_blocks_paused_sub_and_unknown_points_and_clears_failed_pending(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            data_dir = root / "plugins" / "mp-ttd-link-toolbox" / "data"
            data_dir.mkdir(parents=True)
            today = time.strftime("%Y-%m-%d")
            (root / "hdhive-daily-ledger.json").write_text(
                json.dumps({"date": today, "total": 0, "sub_total": 0, "transfers": []}),
                encoding="utf-8")
            tb._atomic_write_json(data_dir / tb.RE0_STATE_FILE, {"cursor": 100})

            posts = [
                # 101: 暂停 S 订阅的免费帖 -> 必须拦截
                {"msg_id": 101, "text": "暂停剧 S01E01 TMDB: 1001", "slug": "slug101", "ambiguous_slugs": False},
                # 102: 活跃 R 订阅但 points_known=False 且 unlock_points=0 -> 按 D-3 拦截
                {"msg_id": 102, "text": "活跃剧 S01E02 TMDB: 1002", "slug": "slug102", "ambiguous_slugs": False},
                # 103: 活跃 R 订阅付费帖，但转存 HTTP 400 失败 -> 失败后必须清理 pending_paid
                {"msg_id": 103, "text": "活跃剧 S01E03 TMDB: 1002", "slug": "slug103", "ambiguous_slugs": False},
            ]
            mp_subs = [
                {"id": 1, "name": "暂停剧", "type": "电视剧", "season": 1, "state": "S",
                 "media_source": "themoviedb", "media_id": "1001", "note": [], "total_episode": 10, "start_episode": 1},
                {"id": 2, "name": "活跃剧", "type": "电视剧", "season": 1, "state": "R",
                 "media_source": "themoviedb", "media_id": "1002", "note": [], "total_episode": 10, "start_episode": 1},
            ]
            transfer_slugs = []

            transfer_bodies = []

            def fake_http(method, url, body=None, **kw):
                if "/api/media/resources/search" in url:
                    return 200, {"data": {"items": [
                        {"slug": "slug102", "unlock_points": 0, "is_unlocked": False, "points_known": False},
                        {"slug": "slug103", "unlock_points": 3, "is_unlocked": False, "points_known": True},
                    ]}}, False
                if "/api/media/resources/transfer" in url:
                    transfer_slugs.append(body["slug"])
                    transfer_bodies.append(dict(body))
                    return 400, {"success": False, "message": "bad share"}, False
                return 200, {}, False

            with mock.patch.object(tb, "_builtin_switch_watchdog", return_value={}), \
                 mock.patch.object(tb, "_fetch_re0_threshold_from_ttd", return_value=10), \
                 mock.patch.object(tb, "_re0_fetch_page", return_value="html"), \
                 mock.patch.object(tb, "_re0_parse_posts", side_effect=[posts, []]), \
                 mock.patch.object(tb, "_mp_get", return_value=(200, mp_subs, False)), \
                 mock.patch.object(tb, "_re0_ledger_check", return_value={"1002:1:3": "missing"}), \
                 mock.patch.object(tb, "_re0_active_eps", return_value=(set(), set())), \
                 mock.patch.object(tb, "_http", side_effect=fake_http):
                res = tb._re0_gate("http://ttd", "ttok", "http://mp", "mtok", False, {}, data_dir)

            # Phase 2C 默认策略：slug101(S暂停) 严禁转存；slug102(积分未知) 按 0 分免费尝试且强制 max_points=0 硬顶；slug103 失败清理 pending_paid
            self.assertEqual(transfer_slugs, ["slug102", "slug103"])
            self.assertEqual(transfer_bodies[0].get("max_points"), 0)
            self.assertTrue(transfer_bodies[0].get("enforce_points_limit"))
            reasons = {d["msg_id"]: d["reason"] for d in res["gate_decisions"]}
            self.assertIn("暂停", reasons[101])
            self.assertIn("转存失败", reasons[103])
            # 落盘状态：游标推进至 103，且失败的 1002:1:3 已从 pending_paid 清理
            saved = json.loads((data_dir / tb.RE0_STATE_FILE).read_text(encoding="utf-8"))
            self.assertEqual(saved["cursor"], 103)
            self.assertNotIn("1002:1:3", saved.get("pending_paid") or {})

            # 关闭 re0_unknown_points_as_free=False 时，slug102 必须严格跳过不发起转存
            tb._atomic_write_json(data_dir / tb.RE0_STATE_FILE, {"cursor": 100})
            transfer_slugs.clear()
            with mock.patch.object(tb, "_builtin_switch_watchdog", return_value={}), \
                 mock.patch.object(tb, "_fetch_re0_threshold_from_ttd", return_value=10), \
                 mock.patch.object(tb, "_re0_fetch_page", return_value="html"), \
                 mock.patch.object(tb, "_re0_parse_posts", side_effect=[posts, []]), \
                 mock.patch.object(tb, "_mp_get", return_value=(200, mp_subs, False)), \
                 mock.patch.object(tb, "_re0_ledger_check", return_value={"1002:1:3": "missing"}), \
                 mock.patch.object(tb, "_re0_active_eps", return_value=(set(), set())), \
                 mock.patch.object(tb, "_http", side_effect=fake_http):
                res_strict = tb._re0_gate("http://ttd", "ttok", "http://mp", "mtok", False, {"re0_unknown_points_as_free": False}, data_dir)
            self.assertEqual(transfer_slugs, ["slug103"])
            reasons_strict = {d["msg_id"]: d["reason"] for d in res_strict["gate_decisions"]}
            self.assertIn("积分未知", reasons_strict[102])


if __name__ == "__main__":
    unittest.main()
