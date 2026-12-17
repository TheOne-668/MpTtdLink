# -*- coding: utf-8 -*-
"""v2.5.15 电影已入库判定：MP note 有值 OR Emby 按 TMDB ID 查到条目。
湿骑（TMDB 611252）note 空但 Emby 有条目应判已入库；
复仇者联盟5 Emby 无条目仍未入库。只影响显示。"""
import os
import sys
import types
import unittest

from _harness import ROOT, load_plugin


class _FakeRes:
    def __init__(self, items):
        self._items = items

    def json(self):
        return {"Items": self._items}


class _FakeEmby:
    _host = "http://emby.invalid/"
    _apikey = "test-key"


def _install_fake_request_utils(items_by_tmdb):
    """注入假 app.utils.http.RequestUtils，按 AnyProviderIdEquals 返回。"""
    calls = []

    class FakeRequestUtils:
        def get_res(self, url, params=None):
            calls.append((url, params or {}))
            key = str((params or {}).get("AnyProviderIdEquals") or "")
            tmdb = key.removeprefix("tmdb.")
            return _FakeRes(items_by_tmdb.get(tmdb, []))

    app = types.ModuleType("app")
    utils = types.ModuleType("app.utils")
    http = types.ModuleType("app.utils.http")
    http.RequestUtils = FakeRequestUtils
    sys.modules["app"] = app
    sys.modules["app.utils"] = utils
    sys.modules["app.utils.http"] = http
    return calls


class MovieObtained2515Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = load_plugin().MpTtdLink()

    def test_emby_hit_counts_obtained(self):
        # 湿骑：Emby 有 TMDB 611252 条目
        _install_fake_request_utils(
            {"611252": [{"Id": "1", "ProviderIds": {"Tmdb": "611252"}}]})
        self.assertIs(True, self.plugin._movie_in_emby(_FakeEmby(), 611252, "湿骑"))

    def test_emby_miss_stays_unobtained(self):
        _install_fake_request_utils({"999999": []})
        self.assertIs(False, self.plugin._movie_in_emby(_FakeEmby(), 999999, "复仇者联盟5"))

    def test_provider_mismatch_not_counted(self):
        # 服务端过滤串片时逐条核 ProviderIds，不误判
        _install_fake_request_utils(
            {"611252": [{"Id": "2", "ProviderIds": {"Tmdb": "12345"}}]})
        self.assertIs(False, self.plugin._movie_in_emby(_FakeEmby(), 611252, "湿骑"))

    def test_no_service_returns_none(self):
        class NoHost:
            _host = None
            _apikey = None
        self.assertIsNone(self.plugin._movie_in_emby(NoHost(), 611252, "湿骑"))

    def test_snapshot_source_or_logic(self):
        with open(os.path.join(ROOT, "__init__.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("_movie_in_emby(", src)
        self.assertIn("_hit_unobtained_movie", src)


if __name__ == "__main__":
    unittest.main()
