# -*- coding: utf-8 -*-
"""Phase 1 专项回归：状态守卫、TTD enabled=False 默认值、单次搜索锁与无强制启用。"""
import pathlib
import threading
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


class Phase1StateGuardTest(unittest.TestCase):
    def _make_plugin(self):
        plugin = new_plugin(MOD)
        plugin._ttd_token = "tok"
        plugin._ttd_url = "http://127.0.0.1:12366"
        plugin._target_provider = "115"
        plugin._allowed_providers = "115"
        plugin._ttd_configured_providers = lambda force=False: {"115"}
        return plugin

    def test_is_sub_actionable_blocks_deleted_and_paused(self):
        p = self._make_plugin()
        p._get_subscribe = lambda sid: None
        ok, reason = p._is_sub_actionable(101)
        self.assertFalse(ok)
        self.assertIn("不存在", reason)

        p._get_subscribe = lambda sid: SimpleNamespace(id=sid, state="S", name="暂停剧")
        ok, reason = p._is_sub_actionable(102)
        self.assertFalse(ok)
        self.assertIn("暂停", reason)

        for st in ("R", "N", "P"):
            p._get_subscribe = lambda sid, _s=st: SimpleNamespace(id=sid, state=_s, name="活跃剧")
            ok, _ = p._is_sub_actionable(103)
            self.assertTrue(ok, st)

    def test_ttd_create_subscription_defaults_disabled_and_zero_points(self):
        p = self._make_plugin()
        calls = []
        p._ttd_request = lambda method, path, json=None, **kw: calls.append((method, path, json)) or (True, 200, {"data": {"id": 99}})
        sub = SimpleNamespace(id=1, name="测试剧", year="2025", type="电视剧", season=1, media_source="themoviedb", media_id="12345")
        p._tmdb_id_of = lambda s: 12345
        p._ttd_create_subscription(sub, "tv", 12345)
        self.assertEqual(len(calls), 1)
        method, path, body = calls[0]
        self.assertEqual(method, "POST")
        self.assertFalse(body["enabled"])
        self.assertEqual(body["max_points"], 0)

    def test_link_modified_never_force_enables_and_syncs_pause(self):
        p = self._make_plugin()
        patches = []
        p._ttd_patch = lambda ttd_id, patch: patches.append((ttd_id, patch)) or True
        p._load_links = lambda: {"10": {"ttd_id": 500, "title": "测试剧", "kind": "tv", "tmdb_id": 100, "season": 1}}
        p._save_links = lambda links: None

        # R 态绝不强制 PATCH enabled=True
        p._link_modified(10, ["state"], {"state": "R"})
        self.assertFalse(any(b and b.get("enabled") is True for _, b in patches), patches)

        # S 态主动下发 enabled=False
        patches.clear()
        p._link_modified(10, ["state"], {"state": "S"})
        self.assertTrue(any(tid == 500 and b == {"enabled": False} for tid, b in patches), patches)

    def test_search_movie_once_blocks_paused_deleted_and_inflight(self):
        p = self._make_plugin()
        searched = []
        p._mp_search_and_download = lambda *a, **k: searched.append(a)
        p._get_subscribe = lambda sid: SimpleNamespace(id=sid, state="S", name="暂停电影", note=[])
        p._search_movie_once(201, "暂停电影")
        self.assertEqual(searched, [])

        p._get_subscribe = lambda sid: None
        p._search_movie_once(202, "已删电影")
        self.assertEqual(searched, [])

        p._get_subscribe = lambda sid: SimpleNamespace(id=sid, state="R", name="已有电影", note=[1])
        p._search_movie_once(203, "已有电影")
        self.assertEqual(searched, [])

    def test_gapfill_execute_blocks_paused_and_deleted(self):
        p = self._make_plugin()
        ttd_calls = []
        p._ttd_request = lambda *a, **k: ttd_calls.append(a) or (True, 200, {})
        p._get_subscribe = lambda sid: SimpleNamespace(id=sid, state="S", name="暂停剧")
        plan = {"title": "暂停剧", "season": 1, "kind": "tv", "sid": 301}
        res = {"provider": "115", "source": "guanying", "covers": [1], "slug": "abc"}
        ctx = {"transferred": set(), "spent": {"total": 0}, "chain": None, "purpose": "gapfill"}
        out = p._gapfill_execute_resources(plan, "ttd", [res], ctx)
        self.assertEqual(ttd_calls, [])
        self.assertEqual(out["ok_resources"], 0)
        self.assertTrue(any("暂停" in e for e in out["errors"]))

    def test_startup_reconcile_uses_interruptible_wait(self):
        src = (pathlib.Path(__file__).resolve().parent.parent / "__init__.py").read_text(encoding="utf-8")
        seg = src.split("def _reconcile_startup_job")[1].split("def _reconcile_all")[0]
        self.assertIn("_wb_stop.wait(90)", seg)
        self.assertNotIn("time.sleep(90)", seg)


if __name__ == "__main__":
    unittest.main()
