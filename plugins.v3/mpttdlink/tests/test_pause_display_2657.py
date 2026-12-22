"""2.6.57 恢复/暂停订阅显示优化回归。

事故：恢复订阅 MP 已接收落库（21:41:53 接口 200），但控制台要等
35-42 秒全量快照重建才显示新状态，看起来像没反应。

修复：api_snapshot 返回前现读 MP 订阅状态覆盖 shows/unlinked
（轻量增量），totals 状态计数同步重算，不回写存储；前端乐观更新
在 Vue 源码侧（ShowDetail/AppPage），本测试覆盖后端覆盖逻辑。
全 mock，不触真实订阅/网络。
"""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin, new_plugin, package_version

M = load_plugin()


class _FakeSubscribeOper:
    subs = []
    fail = False

    def list(self):
        if _FakeSubscribeOper.fail:
            raise RuntimeError("db down")
        return list(_FakeSubscribeOper.subs)


def _sub(sid, state):
    return types.SimpleNamespace(id=sid, state=state)


class PauseDisplay2657Test(unittest.TestCase):
    def setUp(self):
        self._orig_oper = M.SubscribeOper
        M.SubscribeOper = _FakeSubscribeOper
        _FakeSubscribeOper.fail = False
        _FakeSubscribeOper.subs = [_sub(770, "R"), _sub(771, "S"),
                                   _sub(772, "R")]
        self.plugin = new_plugin(M)

    def tearDown(self):
        M.SubscribeOper = self._orig_oper

    def _snap(self):
        return {
            "shows": [
                {"sid": 770, "state": "S", "range_eps": 195,
                 "have_eps": 195, "missing_eps": 0, "unaired_eps": 13},
                {"sid": 771, "state": "R", "range_eps": 10,
                 "have_eps": 8, "missing_eps": 2, "unaired_eps": 0},
            ],
            "unlinked": [
                {"sid": 772, "state": "S", "kind": "tv",
                 "missing_eps": 3, "reason": "已暂停，缺 3 集"},
            ],
            "totals": {"active_linked": 1, "unlinked_paused": 1},
        }

    def test_overlay_live_states_and_totals(self):
        snap = self._snap()
        orig_row = snap["shows"][0]
        out = self.plugin._overlay_live_subscribe_states(snap)
        self.assertEqual(out["shows"][0]["state"], "R")
        self.assertEqual(out["shows"][1]["state"], "S")
        self.assertEqual(out["unlinked"][0]["state"], "R")
        self.assertEqual(out["unlinked"][0]["reason"], "进行中但未联动")
        # 原行不被改写（只改返回副本）
        self.assertEqual(orig_row["state"], "S")
        t = out["totals"]
        self.assertEqual(t["active_linked"], 1)
        self.assertEqual(t["active_range_eps"], 195)
        self.assertEqual(t["paused_missing_eps"], 2)
        self.assertEqual(t["paused_missing_subs"], 1)
        self.assertEqual(t["unlinked_paused"], 0)
        self.assertEqual(t["unlinked_pending"], 0)

    def test_overlay_no_change_keeps_rows(self):
        _FakeSubscribeOper.subs = [_sub(770, "S"), _sub(771, "R"),
                                   _sub(772, "S")]
        snap = self._snap()
        out = self.plugin._overlay_live_subscribe_states(snap)
        self.assertIs(out["shows"][0], snap["shows"][0])
        self.assertEqual(out["totals"], {"active_linked": 1,
                                          "unlinked_paused": 1})

    def test_overlay_read_failure_returns_snapshot(self):
        _FakeSubscribeOper.fail = True
        snap = self._snap()
        out = self.plugin._overlay_live_subscribe_states(snap)
        self.assertEqual(out["shows"][0]["state"], "S")

    def test_version_matches_package(self):
        self.assertEqual(M.MpTtdLink.plugin_version, package_version())


if __name__ == "__main__":
    unittest.main()
