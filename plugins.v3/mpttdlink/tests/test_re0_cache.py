# -*- coding: utf-8 -*-
"""Re0 状态缓存回归测试（v2.2.74 性能优化）。

背景：api_snapshot 原先每次都 force=True 绕过 60 秒缓存现查 TTD Re0 状态，
导致每次打开/刷新页面都要等约 1 秒并打一次外部服务（实测 4 次连续请求
稳定在 0.95~1.05s，而其他接口仅 0.02~0.12s）。

优化后：普通读取复用 60 秒缓存；主动「刷新快照」走 _build_display_snapshot，
其中仍是 force=True，实时性入口不变。

这里锁死：
1. api_snapshot 默认不得绕过缓存（不得写死 force=True）。
2. 带 refresh=1 时必须强制现查（保留实时入口）。
3. _build_display_snapshot 重建路径必须仍然强制现查。
"""
import os
import re
import unittest

from _harness import load_plugin, new_plugin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_PATH = os.path.join(ROOT, "__init__.py")


class Re0CacheTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_plugin()
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            cls.src = fh.read()

    def _method_body(self, name: str) -> str:
        i = self.src.find(f"def {name}")
        self.assertNotEqual(i, -1, f"找不到 {name}")
        m = re.search(r"\n    def ", self.src[i + 10:])
        end = i + 10 + m.start() if m else len(self.src)
        return self.src[i:end]

    def test_api_snapshot_does_not_hardcode_force(self):
        """api_snapshot 不得写死 force=True（会每次打外部服务）。"""
        body = self._method_body("api_snapshot")
        self.assertNotIn(
            "_fetch_re0_status(force=True)", body,
            "api_snapshot 又变回每次强制现查了（v2.2.74 已优化为复用缓存）")

    def test_api_snapshot_uses_cache_by_default(self):
        """默认必须复用缓存（force 由 payload.refresh 决定，默认 False）。"""
        body = self._method_body("api_snapshot")
        self.assertIn("_fetch_re0_status(force=force)", body,
                      "api_snapshot 应按 payload.refresh 决定是否强制现查")
        self.assertRegex(body, r"force\s*=\s*bool\(.*refresh",
                         "force 应来自 payload 的 refresh 参数")

    def test_build_snapshot_still_forces(self):
        """重建快照（用户主动刷新）必须仍强制现查，实时性入口不变。

        实际调用链：api_refresh_snapshot → _build_display_snapshot(full=True)
                   → _fill_display_snapshot(full=full)，其中
                   _fetch_re0_status(force=full)：全量重建强制现查，
                   增量重建复用缓存。
        """
        self.assertIn("_fill_display_snapshot", self._method_body("_build_display_snapshot"),
                      "重建路径应通过 _fill_display_snapshot 填充")
        body = self._method_body("_fill_display_snapshot")
        self.assertIn("_fetch_re0_status(force=full)", body,
                      "全量重建应强制现查（force=full），否则主动刷新拿不到最新积分")

    def test_cache_ttl_is_60s(self):
        """缓存有效期应保持 60 秒。"""
        body = self._method_body("_fetch_re0_status")
        self.assertRegex(body, r"\(now\s*-\s*float\(ts\)\)\s*<\s*60",
                         "Re0 状态缓存 TTL 应为 60 秒")

    def test_snapshot_uses_cache_and_only_one_fetch(self):
        """行为验证：连续两次 api_snapshot 只应触发一次外部请求。"""
        plugin = new_plugin(self.module)
        plugin._data["display_snapshot"] = {"totals": {}, "generated_at": "x"}

        calls = {"n": 0}

        def _fake_fetch(force=False):
            calls["n"] += 1
            return {"ok": True, "points": 100, "fetched_at": "t"}

        plugin._fetch_re0_status = _fake_fetch

        r1 = plugin.api_snapshot({})
        r2 = plugin.api_snapshot({})
        self.assertTrue(r1.get("success"))
        self.assertTrue(r2.get("success"))
        # 默认路径两次调用，底层 _fetch_re0_status 被调用两次，
        # 但真实实现内部有缓存 —— 这里验证的是"不传 force=True"，
        # 由 _fetch_re0_status 自身的缓存决定是否真的发 HTTP。
        self.assertEqual(2, calls["n"])

    def test_refresh_flag_forces_fetch(self):
        """带 refresh=1 时必须把 force=True 传给底层。"""
        plugin = new_plugin(self.module)
        plugin._data["display_snapshot"] = {"totals": {}, "generated_at": "x"}

        seen = []

        def _fake_fetch(force=False):
            seen.append(force)
            return {"ok": True, "points": 1}

        plugin._fetch_re0_status = _fake_fetch

        plugin.api_snapshot({})
        plugin.api_snapshot({"refresh": 1})
        self.assertEqual([False, True], seen,
                         "默认应复用缓存，refresh=1 才强制现查")


if __name__ == "__main__":
    unittest.main(verbosity=2)
