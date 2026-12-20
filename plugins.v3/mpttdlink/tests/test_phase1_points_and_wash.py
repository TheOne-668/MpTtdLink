# -*- coding: utf-8 -*-
"""Phase 1 专项回归：Re0 points_known=False 拦截（D-3）与洗版绝不扣积分（规则 #3）。"""
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


class Phase1PointsAndWashTest(unittest.TestCase):
    def _make_plugin(self):
        plugin = new_plugin(MOD)
        plugin._ttd_token = "tok"
        plugin._allowed_providers = "115"
        plugin._ttd_configured_providers = lambda force=False: {"115"}
        plugin._get_subscribe = lambda sid: SimpleNamespace(id=sid, state="R", name="测试剧", note=[])
        return plugin

    def test_is_re0_unknown_points_matrix(self):
        # Re0 + 未解锁 + points_known=False -> 必须拦截
        self.assertTrue(P._is_re0_unknown_points(
            {"source": "hdhive", "points_known": False, "is_unlocked": False, "unlock_points": 0}))
        self.assertTrue(P._is_re0_unknown_points(
            {"source": "re0", "points_known": False, "is_unlocked": False}))
        self.assertTrue(P._is_re0_unknown_points(
            {"channel_title": "oneonefivewpfx", "points_known": False}))
        # 已解锁 -> 放行
        self.assertFalse(P._is_re0_unknown_points(
            {"source": "hdhive", "points_known": False, "is_unlocked": True}))
        # 积分已知 -> 放行
        self.assertFalse(P._is_re0_unknown_points(
            {"source": "hdhive", "points_known": True, "is_unlocked": False, "unlock_points": 0}))
        # 非 Re0 免费源（115 / guanying / mp）-> 不拦截
        self.assertFalse(P._is_re0_unknown_points(
            {"source": "guanying", "provider": "115", "points_known": False}))
        self.assertFalse(P._is_re0_unknown_points(
            {"channel": "mp", "points_known": False}))

    def test_evaluate_candidate_blocks_re0_unknown_and_paid_wash(self):
        # Phase 2C：Re0 未知积分默认按 0 分免费尝试（并强制服务端 max_points=0 硬顶），
        # 关闭 re0_unknown_points_as_free=False 时则严格跳过
        res_unknown = {
            "channel": "ttd", "source": "hdhive", "provider": "115",
            "points_known": False, "is_unlocked": False, "points": 0,
            "quality": "WEB-DL", "rank": 2160,
        }
        MOD.RUNTIME_CFG["re0_unknown_points_as_free"] = True
        action, _ = P._evaluate_candidate({"state": "missing"}, dict(res_unknown))
        self.assertEqual(action, "worth_free")

        MOD.RUNTIME_CFG["re0_unknown_points_as_free"] = False
        try:
            action2, reason2 = P._evaluate_candidate({"state": "missing"}, dict(res_unknown))
            self.assertEqual(action2, "skip")
            self.assertIn("积分未知", reason2)
        finally:
            MOD.RUNTIME_CFG["re0_unknown_points_as_free"] = True

        # 规则 #3: 已有资源洗版（state != "missing"）绝不允许付费（哪怕 2 分且画质更高）
        res_paid = {
            "channel": "ttd", "source": "hdhive", "provider": "115",
            "points_known": True, "is_unlocked": False, "points": 2,
            "quality": "Remux", "rank": 2160,
        }
        action, reason = P._evaluate_candidate(
            {"state": "present", "quality": "WEB-DL", "rank": 1080}, res_paid)
        self.assertEqual(action, "skip")
        self.assertIn("洗版", reason)

    def test_gapfill_execute_blocks_re0_unknown_and_paid_wash(self):
        p = self._make_plugin()
        ttd_calls = []
        p._ttd_request = lambda *a, **k: ttd_calls.append(a) or (True, 200, {})
        plan = {"title": "测试剧", "season": 1, "kind": "tv", "sid": 10}

        # 1) Re0 积分未知：默认按 0 分尝试并强制传 max_points=0 + enforce_points_limit=True；关闭开关时拦截
        res_unknown = {
            "provider": "115", "source": "hdhive", "covers": [1], "slug": "s1",
            "points_known": False, "is_unlocked": False, "unlock_points": 0,
        }
        ttd_payloads = []
        p._ttd_request = lambda *a, **k: (ttd_calls.append(a), ttd_payloads.append(k.get("json") or {})) and (True, 200, {})
        ctx = {"transferred": set(), "spent": {"total": 0}, "chain": None, "purpose": "gapfill"}
        p._re0_unknown_points_as_free = True
        out_free = p._gapfill_execute_resources(plan, "ttd", [res_unknown], ctx)
        self.assertEqual(len(out_free["ok_eps"]), 1)
        self.assertEqual(ttd_payloads[-1].get("max_points"), 0)
        self.assertTrue(ttd_payloads[-1].get("enforce_points_limit"))

        ttd_calls.clear()
        p._re0_unknown_points_as_free = False
        ctx_strict = {"transferred": set(), "spent": {"total": 0}, "chain": None, "purpose": "gapfill"}
        out = p._gapfill_execute_resources(plan, "ttd", [res_unknown], ctx_strict)
        self.assertEqual(ttd_calls, [])
        self.assertEqual(len(out["failed"]), 1)
        self.assertTrue(any("积分未知" in e for e in out["errors"]))
        p._re0_unknown_points_as_free = True

        # 2) 洗版场景付费资源拦截
        res_paid = {
            "provider": "115", "source": "hdhive", "covers": [1], "slug": "s2",
            "points_known": True, "is_unlocked": False, "unlock_points": 5,
        }
        ctx_wash = {"transferred": set(), "spent": {"total": 0}, "chain": None, "purpose": "wash"}
        out_wash = p._gapfill_execute_resources(plan, "ttd", [res_paid], ctx_wash)
        self.assertEqual(ttd_calls, [])
        self.assertEqual(len(out_wash["failed"]), 1)
        self.assertTrue(any("洗版" in e for e in out_wash["errors"]))


if __name__ == "__main__":
    unittest.main()
