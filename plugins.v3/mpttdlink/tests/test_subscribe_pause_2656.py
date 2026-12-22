"""2.6.56 暂停/恢复订阅缺失方法回归。

事故：2026-12-22 19:27 /subscribe_pause sid=770 报
'MpTtdLink' object has no attribute '_refresh_snapshot_if_idle'。
调用点在 SubscribeOper().update 改 state、manual_paused_sids 保存
之后，所以实际状态已切换、只是接口返回失败且快照没刷新。

修复：补 _refresh_snapshot_if_idle 薄封装，统一走现行
_request_snapshot_refresh（防抖合并 + 构建中排尾随），不先拿
不可重入的 _snapshot_lock。

本测试全 mock，不触真实订阅/网络。
"""
import ast
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin, new_plugin, package_version

M = load_plugin()


class _FakeSubscribeOper:
    updates = []

    def update(self, sid, payload):
        _FakeSubscribeOper.updates.append((sid, dict(payload)))
        return True


class SubscribePause2656Test(unittest.TestCase):
    def setUp(self):
        self._orig_oper = M.SubscribeOper
        M.SubscribeOper = _FakeSubscribeOper
        _FakeSubscribeOper.updates = []
        self.plugin = new_plugin(M)
        self.plugin._get_subscribe = lambda sid: types.SimpleNamespace(
            name="测试剧", tmdbid=12345)
        self.refresh_reasons = []
        self.plugin._request_snapshot_refresh = (
            lambda reason: self.refresh_reasons.append(reason))
        self.background = []

        def _sync_background(func, *args):
            self.background.append(getattr(func, "__name__", str(func)))
            func(*args)
            return True

        self.plugin._start_background = _sync_background
        self.cleared = []
        self.plugin._transfer_pending_clear_for_tmdb = (
            lambda tmdb_id, reason: self.cleared.append((tmdb_id, reason)))

    def tearDown(self):
        M.SubscribeOper = self._orig_oper

    def test_refresh_snapshot_if_idle_exists_and_delegates(self):
        self.assertTrue(callable(
            getattr(self.plugin, "_refresh_snapshot_if_idle", None)))
        self.plugin._refresh_snapshot_if_idle()
        self.assertEqual(len(self.refresh_reasons), 1)
        self.assertIn("暂停/恢复", self.refresh_reasons[0])

    def test_pause_succeeds_and_refreshes_snapshot(self):
        resp = self.plugin.api_subscribe_pause({"sid": 770, "paused": True})
        self.assertTrue(resp["success"], resp)
        self.assertEqual(resp["data"]["state"], "S")
        self.assertTrue(resp["data"]["manual_paused"])
        self.assertEqual(_FakeSubscribeOper.updates,
                         [(770, {"state": "S"})])
        saved = self.plugin._load_data("manual_paused_sids", {})
        self.assertIn("770", saved)
        self.assertEqual(self.background, ["_refresh_snapshot_if_idle"])
        self.assertEqual(len(self.refresh_reasons), 1)

    def test_resume_succeeds_and_refreshes_snapshot(self):
        self.plugin._save_data_safe(
            "manual_paused_sids", {"770": {"at": "2026-12-22 19:27",
                                           "reason": "控制台手动暂停"}})
        resp = self.plugin.api_subscribe_pause({"sid": 770, "paused": False})
        self.assertTrue(resp["success"], resp)
        self.assertEqual(resp["data"]["state"], "R")
        self.assertFalse(resp["data"]["manual_paused"])
        self.assertEqual(_FakeSubscribeOper.updates,
                         [(770, {"state": "R"})])
        saved = self.plugin._load_data("manual_paused_sids", {})
        self.assertNotIn("770", saved)
        self.assertEqual(len(self.cleared), 1)
        self.assertEqual(self.background, ["_refresh_snapshot_if_idle"])
        self.assertEqual(len(self.refresh_reasons), 1)

    def test_version_matches_package(self):
        self.assertEqual(M.MpTtdLink.plugin_version, package_version())

    def test_no_undefined_self_underscore_refs(self):
        """同类守卫：self._xxx 调用/引用必须有类内或实例赋值定义。

        继承自 _PluginBase 的非下划线方法（get_data/save_data 等）
        不在此列；getattr(self, ...) 守卫式访问也不算裸引用。
        """
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "__init__.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        cls = next(n for n in tree.body
                   if isinstance(n, ast.ClassDef) and n.name == "MpTtdLink")
        known = set()
        for node in cls.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                known.add(node.name)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        known.add(t.id)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                known.add(node.target.id)
        for node in ast.walk(cls):
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    elts = t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t]
                    for e in elts:
                        if (isinstance(e, ast.Attribute)
                                and isinstance(e.value, ast.Name)
                                and e.value.id == "self"):
                            known.add(e.attr)
                        if (isinstance(e, ast.Subscript)
                                and isinstance(e.value, ast.Attribute)
                                and e.value.attr == "__dict__"):
                            try:
                                k = ast.literal_eval(e.slice)
                            except Exception:
                                k = None
                            if isinstance(k, str):
                                known.add(k)
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "setattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "self"):
                try:
                    k = ast.literal_eval(node.args[1])
                except Exception:
                    k = None
                if isinstance(k, str):
                    known.add(k)
        missing = {}
        for node in ast.walk(cls):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.ctx, ast.Load)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "self"
                    and node.attr.startswith("_")
                    and node.attr != "__dict__"
                    and node.attr not in known):
                missing.setdefault(node.attr, []).append(node.lineno)
        self.assertEqual(missing, {})


if __name__ == "__main__":
    unittest.main()
