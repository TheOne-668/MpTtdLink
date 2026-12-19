# 2.5.42 更新：勾选磁力放行走离线，未配置网盘排除；未勾选磁力排除
import unittest
from _harness import load_plugin
MpTtdLink = load_plugin().MpTtdLink
class T(unittest.TestCase):
    def setUp(self):
        self.p = MpTtdLink.__new__(MpTtdLink)
        self.p._allowed_providers = "115,123,guangya,offline"
        self.p._ttd_configured_providers = lambda force=False: {"115"}
    def test_allowed_only_configured(self):
        self.assertEqual(self.p._allowed_candidate_providers(), {"115", "offline"})
    def test_flags_exclude_offline_guangya(self):
        allowed = self.p._allowed_candidate_providers()
        for prov in ("guangya", "123"):
            item = {"candidate": {"provider": prov, "title": "饥饿游戏 2012", "source": "guanying"}}
            self.assertIsNone(MpTtdLink._candidate_flags(item, 2012, enforce_provider=True, allowed_providers=allowed, is_movie=True), prov)
        item = {"candidate": {"provider": "115", "title": "饥饿游戏 2012", "source": "hdhive"}}
        self.assertIsNotNone(MpTtdLink._candidate_flags(item, 2012, enforce_provider=True, allowed_providers=allowed, is_movie=True))
    def test_execute_guard_no_transfer(self):
        self.p._allowed_providers = "115"  # 未勾选磁力
        called = []
        self.p._ttd_request = lambda *a, **k: called.append(a) or (True, 200, {})
        self.p._gapfill_res_points = lambda res: 0
        plan = {"title": "饥饿游戏", "season": 1, "kind": "movie", "sid": 817}
        res = {"provider": "offline", "source": "guanying", "covers": [0], "slug": "x"}
        ctx = {"transferred": set(), "spent": {"total": 0}, "chain": None, "purpose": "gapfill"}
        out = self.p._gapfill_execute_resources(plan, "ttd", [res], ctx)
        self.assertEqual(called, [])
        self.assertEqual(len(out["failed"]), 1)
        self.assertIn("不放行", out["errors"][0])
if __name__ == "__main__":
    unittest.main()
