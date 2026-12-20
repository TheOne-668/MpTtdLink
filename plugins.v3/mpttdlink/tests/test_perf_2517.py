# -*- coding: utf-8 -*-
"""2.5.17 性能优化单测（哥哥 2026-12-18 批准）：

① _ttd_request 粘性工作地址：成功（可达）后记住首选、后续直用；
   首选失败按原顺序回退并更新；非幂等仍只发一个地址（首选优先）；
   配置地址变更后旧粘性自动失效。
② api_status 快照 meta 内存缓存：缓存空时读库一次并填充，之后免读；
   快照更新后 meta 跟随；无快照时不缓存空值。
③ api_snapshot recent_* 接口截断：各截最近 200 条 + *_total 报总数，
   存储原量不动。
"""
import unittest

from _harness import load_plugin, new_plugin, package_version

mod = load_plugin()

LAN = "http://10.0.0.9:12366"          # 模拟容器内不通的配置地址
GW = "http://172.19.0.1:12366"         # FALLBACK_BASES[0]
LOOP = "http://127.0.0.1:12366"        # FALLBACK_BASES[1]


class _Resp:
    def __init__(self, status_code, body=None):
        self.status_code = status_code
        self._body = body if body is not None else {"ok": True}
        self.text = ""

    def json(self):
        return self._body


class _FakeRequests:
    """按 base 路由的 requests 桩：plan[base] 为 _Resp 或异常实例。"""

    def __init__(self, plan):
        self.plan = plan
        self.calls = []
        self.RequestException = Exception

    def request(self, method, url, headers=None, json=None, timeout=None):
        self.calls.append((method, url))
        for base, outcome in self.plan.items():
            if url.startswith(base):
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
        raise AssertionError(f"未规划的地址: {url}")

    def bases_called(self):
        out = []
        for _m, url in self.calls:
            for base in (LAN, GW, LOOP):
                if url.startswith(base):
                    out.append(base)
                    break
        return out


class StickyBaseTest(unittest.TestCase):
    def setUp(self):
        self.plugin = new_plugin(mod)
        self.plugin._ttd_base = LAN
        self.plugin._ttd_preferred_base = None
        self._orig_requests = mod.requests

    def tearDown(self):
        mod.requests = self._orig_requests

    def _install(self, plan):
        fake = _FakeRequests(plan)
        mod.requests = fake
        return fake

    def test_get_fallback_then_sticky_direct(self):
        fake = self._install({LAN: ConnectionError("timeout"), GW: _Resp(200)})
        ok, status, _ = self.plugin._ttd_request("GET", "/api/media/subscriptions")
        self.assertTrue(ok)
        self.assertEqual(200, status)
        self.assertEqual([LAN, GW], fake.bases_called())
        self.assertEqual((LAN, GW), self.plugin._ttd_preferred_base)
        # 第二次：直用粘性首选，不再撞不通的配置地址
        fake.calls.clear()
        ok, _, _ = self.plugin._ttd_request("GET", "/api/media/subscriptions")
        self.assertTrue(ok)
        self.assertEqual([GW], fake.bases_called())

    def test_preferred_fails_falls_back_and_updates(self):
        self.plugin._ttd_preferred_base = (LAN, GW)
        fake = self._install({GW: ConnectionError("down"), LAN: _Resp(200)})
        ok, _, _ = self.plugin._ttd_request("GET", "/api/env")
        self.assertTrue(ok)
        self.assertEqual([GW, LAN], fake.bases_called())
        self.assertEqual((LAN, LAN), self.plugin._ttd_preferred_base)
        fake.calls.clear()
        self.plugin._ttd_request("GET", "/api/env")
        self.assertEqual([LAN], fake.bases_called())

    def test_non_idempotent_uses_preferred_only_no_resend(self):
        self.plugin._ttd_preferred_base = (LAN, GW)
        fake = self._install({GW: ConnectionError("down"), LAN: _Resp(200)})
        ok, status, _ = self.plugin._ttd_request(
            "POST", "/api/media/subscriptions/1/run")
        self.assertFalse(ok)
        self.assertEqual(0, status)
        # 唯一一次机会押粘性首选，失败绝不换地址重发（2.4.65 防重复）
        self.assertEqual([GW], fake.bases_called())

    def test_non_idempotent_without_sticky_uses_configured_only(self):
        fake = self._install({LAN: _Resp(200), GW: _Resp(200)})
        ok, _, _ = self.plugin._ttd_request("DELETE", "/api/media/subscriptions/1")
        self.assertTrue(ok)
        self.assertEqual([LAN], fake.bases_called())

    def test_config_change_invalidates_sticky(self):
        self.plugin._ttd_preferred_base = (LAN, GW)
        self.plugin._ttd_base = "http://10.0.0.10:12366"
        self.assertEqual(
            ["http://10.0.0.10:12366", GW, LOOP],
            self.plugin._ttd_bases_ordered(True))
        self.assertEqual(["http://10.0.0.10:12366"],
                         self.plugin._ttd_bases_ordered(False))

    def test_gateway_502_not_marked_and_falls_back(self):
        fake = self._install({LAN: _Resp(502), GW: _Resp(200)})
        ok, _, _ = self.plugin._ttd_request("GET", "/api/env")
        self.assertTrue(ok)
        self.assertEqual([LAN, GW], fake.bases_called())
        self.assertEqual((LAN, GW), self.plugin._ttd_preferred_base)

    def test_4xx_proves_reachable_and_marks(self):
        # 401 是业务层失败但证明地址可达：记首选，后续不再付超时探测
        fake = self._install({LAN: _Resp(401), GW: _Resp(200)})
        ok, status, _ = self.plugin._ttd_request("GET", "/api/env")
        self.assertFalse(ok)
        self.assertEqual(401, status)
        self.assertEqual([LAN], fake.bases_called())
        self.assertEqual((LAN, LAN), self.plugin._ttd_preferred_base)


def _snap(transfers=0, downloads=0, generated="2026-12-18T13:00:00"):
    return {
        "generated_at": generated,
        "ok": True,
        "totals": {"mp_total": 32, "unlinked": 2},
        "unlinked": [{"title": "A"}, {"title": "B"}],
        "shows": [],
        "recent_transfers": [{"i": i} for i in range(transfers)],
        "recent_downloads": [{"i": i} for i in range(downloads)],
    }


class SnapMetaCacheTest(unittest.TestCase):
    def setUp(self):
        self.plugin = new_plugin(mod)
        self.plugin._snap_meta_cache = None
        self.loads = []
        orig_get = self.plugin.get_data

        def counting_get(key=None, default=None, **kw):
            self.loads.append(key)
            return orig_get(key, default, **kw)

        self.plugin.get_data = counting_get

    def test_status_loads_snapshot_once_then_cached(self):
        self.plugin._data["display_snapshot"] = _snap(250, 210)
        st1 = self.plugin.api_status()
        self.assertEqual(32, st1["mp_total"])
        self.assertEqual(2, st1["unlinked_count"])
        self.assertEqual([{"title": "A"}, {"title": "B"}], st1["unlinked"])
        self.assertEqual("2026-12-18T13:00:00",
                         st1["display_snapshot_generated_at"])
        self.assertTrue(st1["display_snapshot_ok"])
        self.assertEqual(1, self.loads.count("display_snapshot"))
        st2 = self.plugin.api_status()
        self.assertEqual(st1["mp_total"], st2["mp_total"])
        # 第二次不再全量读 display_snapshot
        self.assertEqual(1, self.loads.count("display_snapshot"))

    def test_meta_update_reflected_without_load(self):
        self.plugin._data["display_snapshot"] = _snap(1, 1)
        self.plugin.api_status()
        self.loads.clear()
        newer = _snap(3, 3, generated="2026-12-18T14:00:00")
        newer["totals"] = {"mp_total": 33, "unlinked": 1}
        newer["unlinked"] = [{"title": "C"}]
        self.plugin._update_snap_meta_cache(newer)
        st = self.plugin.api_status()
        self.assertEqual(33, st["mp_total"])
        self.assertEqual([{"title": "C"}], st["unlinked"])
        self.assertEqual("2026-12-18T14:00:00",
                         st["display_snapshot_generated_at"])
        self.assertNotIn("display_snapshot", self.loads)

    def test_no_snapshot_not_cached_empty(self):
        st = self.plugin.api_status()
        self.assertEqual("", st["display_snapshot_generated_at"])
        self.assertFalse(st["display_snapshot_ok"])
        self.assertEqual([], st["unlinked"])
        # 快照建成后下一次 status 能读到（空值未被缓存钉死）
        self.plugin._data["display_snapshot"] = _snap(1, 1)
        st2 = self.plugin.api_status()
        self.assertEqual(32, st2["mp_total"])


class ApiSnapshotTrimTest(unittest.TestCase):
    def setUp(self):
        self.plugin = new_plugin(mod)
        self.plugin._snap_meta_cache = None
        self.plugin._fetch_re0_status = lambda force=False: {}

    def test_trims_to_200_and_reports_totals_storage_untouched(self):
        self.plugin._data["display_snapshot"] = _snap(250, 210)
        resp = self.plugin.api_snapshot()
        self.assertTrue(resp["success"])
        data = resp["data"]
        # Phase 2C 分渠道保底切片：无渠道标注样本落入 other 桶（配额 100），recent_downloads 仍截 200
        self.assertEqual(100, len(data["recent_transfers"]))
        self.assertEqual(200, len(data["recent_downloads"]))
        self.assertEqual(250, data["recent_transfers_total"])
        self.assertEqual(210, data["recent_downloads_total"])
        # 截头部 = 最近（两表按 at_raw 倒序），首条保留
        self.assertEqual(0, data["recent_transfers"][0]["i"])
        self.assertEqual(99, data["recent_transfers"][-1]["i"])
        self.assertEqual(package_version(), data["version"])
        # 存储原量不动
        stored = self.plugin._data["display_snapshot"]
        self.assertEqual(250, len(stored["recent_transfers"]))
        self.assertEqual(210, len(stored["recent_downloads"]))
        # 顺手填充 meta 缓存
        self.assertIsNotNone(self.plugin._snap_meta_cache)

    def test_small_lists_unchanged_with_totals(self):
        self.plugin._data["display_snapshot"] = _snap(5, 3)
        data = self.plugin.api_snapshot()["data"]
        self.assertEqual(5, len(data["recent_transfers"]))
        self.assertEqual(5, data["recent_transfers_total"])
        self.assertEqual(3, len(data["recent_downloads"]))
        self.assertEqual(3, data["recent_downloads_total"])

    def test_missing_lists_total_zero_and_no_snapshot_null(self):
        snap = _snap(0, 0)
        del snap["recent_transfers"], snap["recent_downloads"]
        self.plugin._data["display_snapshot"] = snap
        data = self.plugin.api_snapshot()["data"]
        self.assertEqual(0, data["recent_transfers_total"])
        self.assertEqual(0, data["recent_downloads_total"])
        self.plugin._data.clear()
        self.assertIsNone(self.plugin.api_snapshot()["data"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
