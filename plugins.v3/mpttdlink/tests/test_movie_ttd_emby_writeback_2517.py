# -*- coding: utf-8 -*-
"""2.5.17 TTD 已转存 + Emby 已入库双成立才告知 MP（电影）。

湿骑实例：整理记录 unrecognized 查不到 success，但 Emby 有条目，
应回写 note/last_update/current_priority 并走完成判定；
只转存未入库 / Emby 查询失败不告知、不误报。
"""
import sys
import types
import unittest

from _harness import load_plugin, new_plugin


def _install_fake_subscribe_oper(updates):
    class FakeOper:
        def update(self, sid, payload):
            updates.append((sid, dict(payload)))
            return object()
    for name in ("app", "app.db", "app.db.oper", "app.db.oper.subscribe"):
        if name not in sys.modules or not hasattr(sys.modules[name], "__path__"):
            sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["app.db.oper.subscribe"].SubscribeOper = FakeOper


def _sub(note=None, cp=None, best=1, last_update=None):
    return types.SimpleNamespace(
        name="宇能鸿一郎：湿骑", year="1982", type="电影", state="R",
        note=note, current_priority=cp, best_version=best,
        last_update=last_update,
        media_source="themoviedb", media_id="611252")


CAND_ITEM = {
    "status": "transferred",
    "transferred_at": "2026-12-15T08:00:07+00:00",
    "candidate": {
        "title": "宇能鸿一郎：湿骑 (1982) JPN.BluRay.1080i",
        "resolution": "1080p", "quality": "BluRay", "size": "19.94 GB",
        "_subscription": {"decision": {"action": "transferred",
                                       "transfer": {"success": True}}},
    },
}


class MovieTtdEmbyWriteback2517Test(unittest.TestCase):
    def setUp(self):
        self.mod = load_plugin()
        self.p = new_plugin(self.mod)
        self.updates = []
        # FakeOper 注入 sys.modules 后必须还原，否则污染后续测试
        # （snapshot_parallel 曾因此拿到无 list 的 FakeOper 而失败）。
        _names = ("app", "app.db", "app.db.oper", "app.db.oper.subscribe")
        _prev_modules = {n: sys.modules.get(n) for n in _names}
        _prev_mod = _prev_modules["app.db.oper.subscribe"]
        _had_oper = _prev_mod is not None and hasattr(_prev_mod, "SubscribeOper")
        _prev_oper = getattr(_prev_mod, "SubscribeOper", None)

        def _restore_fake_oper():
            for _n, _m in _prev_modules.items():
                if _m is None:
                    sys.modules.pop(_n, None)
                else:
                    sys.modules[_n] = _m
            if _prev_mod is not None:
                if _had_oper:
                    _prev_mod.SubscribeOper = _prev_oper
                elif hasattr(_prev_mod, "SubscribeOper"):
                    delattr(_prev_mod, "SubscribeOper")

        self.addCleanup(_restore_fake_oper)
        _install_fake_subscribe_oper(self.updates)
        self.p._ttd_candidates = lambda ttd_id: [dict(CAND_ITEM)]
        self.p._mp_priority = lambda sub, ep, cand: 86
        self.p._tmdb_id_of = lambda sub: 611252
        self.p._ledger_emby_service = lambda: object()
        self.history_calls = []
        self.p._record_ttd_movie_history = (
            lambda *a: self.history_calls.append(a) or True)
        self.completion = []
        self.p._mp_completion_check = (
            lambda sid, sub, title, is_movie, obtained: (
                self.completion.append((sid, obtained)) or False))

    def test_transferred_and_emby_informs_mp(self):
        # 整理记录查不到（unrecognized），Emby 有条目 -> 双成立告知
        self.p._ttd_movie_organized = lambda tmdb, title: False
        self.p._movie_in_emby = lambda svc, tmdb, title: True
        self.p._movie_emby_items = {611252: {"Path": "/media/x.iso"}}
        result = self.p._confirm_movie_priority(
            809, {"ttd_id": 42}, _sub(), "宇能鸿一郎：湿骑")
        self.assertEqual(len(self.updates), 1)
        sid, payload = self.updates[0]
        self.assertEqual(sid, 809)
        self.assertEqual(payload["note"], [1])
        self.assertIn("last_update", payload)
        self.assertEqual(payload["current_priority"], 86)
        self.assertEqual(len(self.history_calls), 1)
        self.assertEqual(self.history_calls[0][-1], "emby")
        self.assertEqual(self.completion, [(809, {0: 86})])
        self.assertGreaterEqual(result["written"], 1)

    def test_transferred_not_in_library_no_inform(self):
        # 单 TTD 转存、Emby 无条目 -> 不告知
        self.p._ttd_movie_organized = lambda tmdb, title: False
        self.p._movie_in_emby = lambda svc, tmdb, title: False
        result = self.p._confirm_movie_priority(
            809, {"ttd_id": 42}, _sub(), "宇能鸿一郎：湿骑")
        self.assertEqual(self.updates, [])
        self.assertEqual(self.history_calls, [])
        self.assertEqual(self.completion, [])
        self.assertEqual(result["skipped"], 1)

    def test_emby_query_failure_no_inform(self):
        # Emby 查询失败（None）-> 不告知、不误报
        self.p._ttd_movie_organized = lambda tmdb, title: False
        self.p._movie_in_emby = lambda svc, tmdb, title: None
        result = self.p._confirm_movie_priority(
            809, {"ttd_id": 42}, _sub(), "宇能鸿一郎：湿骑")
        self.assertEqual(self.updates, [])
        self.assertEqual(result["skipped"], 1)

    def test_already_informed_no_refresh(self):
        # 已告知（note=[1]、cp 已达档位、已有 last_update）-> 不重复写、不刷新 last_update
        self.p._ttd_movie_organized = lambda tmdb, title: True
        result = self.p._confirm_movie_priority(
            809, {"ttd_id": 42}, _sub(note=[1], cp=90, last_update="2026-12-18 14:00:00"), "宇能鸿一郎：湿骑")
        self.assertEqual(self.updates, [])
        # 完成判定仍走（存量档位比对），obtained 取 max(86, 90)
        self.assertEqual(self.completion, [(809, {0: 90})])

    def test_cp_only_upgrades(self):
        # 现有 cp 更高时不降档；note 缺失仍补 note/last_update
        self.p._ttd_movie_organized = lambda tmdb, title: True
        self.p._confirm_movie_priority(
            809, {"ttd_id": 42}, _sub(note=None, cp=94), "宇能鸿一郎：湿骑")
        _sid, payload = self.updates[0]
        self.assertNotIn("current_priority", payload)
        self.assertEqual(payload["note"], [1])

    def test_media_info_from_emby_and_candidate(self):
        info = self.mod.MpTtdLink._ttd_movie_media_info(
            {"resolution": "1080p", "quality": "BluRay", "size": "19.94 GB"},
            {"MediaSources": [{"Size": 21400000000, "MediaStreams": [
                {"Type": "Video", "Codec": "h264", "Width": 1920,
                 "Height": 1080, "VideoRange": "SDR"}]}]},
            86)
        self.assertEqual(info["resolution"], "1080p")
        self.assertEqual(info["quality"], "BluRay")
        self.assertEqual(info["codec"], "h264")
        self.assertEqual(info["dynamic_range"], "SDR")
        self.assertEqual(info["size"], 21400000000)
        self.assertEqual(info["priority"], 86)

    def test_media_info_missing_fields_omitted(self):
        info = self.mod.MpTtdLink._ttd_movie_media_info({}, None, None)
        self.assertEqual(info, {})

    def test_history_dedup(self):
        added = []

        class FakeHistoryOper:
            def query(self, filt, page):
                rec = types.SimpleNamespace(
                    note={"source": "MpTtdLink-TTD"})
                return [rec], 1

            def add(self, **kw):
                added.append(kw)

        for name in ("app.db.oper.downloadhistory", "app.schemas",
                     "app.schemas.query"):
            sys.modules.setdefault(name, types.ModuleType(name))
        sys.modules["app.db.oper.downloadhistory"].DownloadHistoryOper = FakeHistoryOper
        sys.modules["app.schemas.query"].DownloadHistoryFilter = (
            lambda **kw: kw)
        sys.modules["app.schemas.query"].QueryPageRequest = (
            lambda **kw: kw)
        ok = self.mod.MpTtdLink._record_ttd_movie_history(
            self.p, 809, _sub(), "宇能鸿一郎：湿骑", 611252,
            {"title": "x", "transferred_at": "2026-12-15T08:00:07+00:00"},
            86, {"Path": "/media/x.iso"}, "emby")
        self.assertFalse(ok)
        self.assertEqual(added, [])


if __name__ == "__main__":
    unittest.main()


class ToolboxSync2517Test(unittest.TestCase):
    def setUp(self):
        self.mod = load_plugin()
        self.p = new_plugin(self.mod)
        self.p._ttd_base = "http://172.19.0.1:12366"
        self.p._ttd_token = "test-token-not-real"
        self.p._sync_toolbox = True

    def test_pull_derives_toolbox_addresses(self):
        resp = self.p.api_toolbox_config()
        self.assertTrue(resp["success"])
        data = resp["data"]
        # 工具箱在 TTD 容器 host 网络：地址派生为回环，不照抄网关地址
        self.assertEqual(data["ttd_base_url"], "http://127.0.0.1:12366")
        self.assertEqual(data["mp_base_url"], "http://127.0.0.1:3001")
        self.assertTrue(data["ttd_token_configured"])
        self.assertIn("sync_at", data)

    def test_sync_switch_off_rejects(self):
        self.p._sync_toolbox = False
        resp = self.p.api_toolbox_config()
        self.assertFalse(resp["success"])
        self.assertIsNone(resp["data"])


class ResourceTypeSync2517Test(unittest.TestCase):
    def test_allowed_providers_unified_payload(self):
        mod = load_plugin()
        p = new_plugin(mod)
        p._ttd_base = "http://172.19.0.1:12366"
        p._ttd_token = "test-token"
        p._sync_toolbox = True
        p._allowed_providers = "115,offline"
        p._ttd_configured_providers = lambda force=False: {"115"}
        data = p.api_toolbox_config()["data"]
        self.assertEqual(data["allowed_providers"], ["115", "offline"])
        self.assertEqual(data["ttd_configured_providers"], ["115"])
        self.assertEqual(data["target_provider"], "115")
        self.assertEqual(data["sources_override"], [])
