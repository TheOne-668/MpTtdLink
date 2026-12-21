# -*- coding: utf-8 -*-
"""补搜作业级 deadline 测试（2.4.92 同步逐剧双方案 gapfill_plans 模型）。

覆盖：deadline 纯函数边界、collect 作业超时部分完成、collect 正常完成、
execute 作业超时部分完成（未执行剧留表且不重采）、execute 正常完成。
"""
import unittest

from _harness import load_plugin, new_plugin

mod = load_plugin()


class FakeSub:
    def __init__(self, sid, name):
        self.id = sid
        self.name = name
        self.year = 2024
        self.season = 1
        self.type = "电视剧"
        self.state = "R"
        self.note = []
        self.total_episode = 10


class FakeSubscribeOper:
    def __init__(self, subs):
        self._subs = subs

    def list(self):
        return list(self._subs)


def _plan(sid, title, eps=(1, 2)):
    return {
        "key": str(sid),
        "sid": sid,
        "kind": "tv",
        "title": title,
        "season": 1,
        "missing_eps": list(eps),
        "missing_count": len(eps),
        "recommended": "ttd",
        "mp_plan": {"covered_count": 0, "resources": [], "total_size_bytes": 0, "total_points": 0},
        "ttd_plan": {
            "covered_count": len(eps),
            "resources": [{"covers": list(eps), "slug": f"s{sid}", "points": 0, "size_bytes": 1024}],
            "total_size_bytes": 1024,
            "total_points": 0,
        },
    }


class DeadlineCollectPlugin(mod.MpTtdLink):
    def __init__(self, hit_after_calls=2):
        super().__init__()
        self._data = {}
        self._ledger_pending = {}
        self._inflight = set()
        self._deadline_calls = 0
        self._hit_after = hit_after_calls
        self.notices = []
        self._ledger_enabled = True
        self._dedup_enabled = True

    def _pre_collect_sync(self, label):
        return None

    def _gapfill_deadline_hit(self, started_mono, now_mono=None, deadline=None):
        self._deadline_calls += 1
        return self._deadline_calls >= self._hit_after

    def _ledger_emby_service(self):
        return None

    def _gapfill_collect_one(self, sub, emby_svc):
        return _plan(sub.id, sub.name), 2

    def _notify(self, title, text, image=None, **kwargs):
        self.notices.append((title, text))


class DeadlineExecutePlugin(mod.MpTtdLink):
    def __init__(self, hit_after_calls=3):
        super().__init__()
        self._data = {}
        self._ledger_pending = {}
        self._inflight = set()
        self._deadline_calls = 0
        self._hit_after = hit_after_calls
        self.recollect_calls = 0
        self.notices = []
        self._ledger_enabled = True
        self._dedup_enabled = True
        self._writeback = False

    def _gapfill_deadline_hit(self, started_mono, now_mono=None, deadline=None):
        self._deadline_calls += 1
        return self._deadline_calls >= self._hit_after

    def _gapfill_exec_ctx(self, need_mp, need_ttd):
        return {}

    def _gapfill_execute_resources(self, plan, ch, res_list, ctx):
        eps = list(plan.get("missing_eps") or [1])
        return {"ok_eps": eps, "points": 0, "errors": [], "failed": False}

    def _gapfill_recollect_failed(self, failed_plans):
        self.recollect_calls += 1
        return 0

    def _notify(self, title, text, image=None, **kwargs):
        self.notices.append((title, text))


class GapfillDeadlineTest(unittest.TestCase):
    def test_deadline_hit_boundaries(self):
        hit = mod.MpTtdLink._gapfill_deadline_hit
        self.assertFalse(hit(1000.0, 1000.0))
        self.assertFalse(hit(1000.0, 1000.0 + 899.0))
        self.assertTrue(hit(1000.0, 1000.0 + 900.0))
        self.assertTrue(hit(1000.0, 1000.0 + 901.0))
        self.assertEqual(900, mod.GAPFILL_JOB_DEADLINE_SECONDS)
        self.assertFalse(hit(1000.0, 1000.0 + 60, deadline=120.0))
        self.assertTrue(hit(1000.0, 1000.0 + 120, deadline=120.0))

    def test_collect_reports_partial_on_deadline(self):
        plugin = DeadlineCollectPlugin(hit_after_calls=2)
        subs = [FakeSub(1, "剧A"), FakeSub(2, "剧B"), FakeSub(3, "剧C")]
        old_oper = mod.SubscribeOper
        mod.SubscribeOper = lambda: FakeSubscribeOper(subs)
        try:
            plugin._gapfill_collect_job()
        finally:
            mod.SubscribeOper = old_oper
        plans = plugin._load_candidate_plans("gapfill")
        self.assertEqual(1, len(plans))
        self.assertEqual(1, plans[0]["sid"])
        self.assertTrue(plugin._data.get("gapfill_ready"))
        notice = plugin._last_action_notice or {}
        msg = notice.get("message") or ""
        self.assertIn("收集完成", msg)
        self.assertIn("1 部", msg)

    def test_collect_completes_normally_without_deadline(self):
        plugin = DeadlineCollectPlugin(hit_after_calls=100)
        subs = [FakeSub(1, "剧A"), FakeSub(2, "剧B"), FakeSub(3, "剧C")]
        old_oper = mod.SubscribeOper
        mod.SubscribeOper = lambda: FakeSubscribeOper(subs)
        try:
            plugin._gapfill_collect_job()
        finally:
            mod.SubscribeOper = old_oper
        plans = plugin._load_candidate_plans("gapfill")
        self.assertEqual(3, len(plans))
        notice = plugin._last_action_notice or {}
        self.assertTrue(notice.get("ok"))
        self.assertEqual("ok", (plugin._data.get("task_status") or {}).get("gapfill", {}).get("result"))

    def test_execute_keeps_unexecuted_on_deadline_without_recollect(self):
        plugin = DeadlineExecutePlugin(hit_after_calls=3)
        plans = [_plan(1, "剧A"), _plan(2, "剧B"), _plan(3, "剧C")]
        plugin._save_candidate_plans("gapfill", list(plans))
        plugin._data["gapfill_choices"] = {p["key"]: "ttd" for p in plans}
        plugin._gapfill_execute_job()
        kept = plugin._load_candidate_plans("gapfill")
        self.assertEqual(["3"], [p["key"] for p in kept])
        self.assertEqual(0, plugin.recollect_calls)
        self.assertTrue(plugin._data.get("gapfill_ready"))

    def test_execute_completes_normally_without_deadline(self):
        plugin = DeadlineExecutePlugin(hit_after_calls=100)
        plans = [_plan(1, "剧A"), _plan(2, "剧B")]
        plugin._save_candidate_plans("gapfill", list(plans))
        plugin._data["gapfill_choices"] = {p["key"]: "ttd" for p in plans}
        plugin._gapfill_execute_job()
        self.assertEqual([], plugin._load_candidate_plans("gapfill"))
        self.assertEqual(0, plugin.recollect_calls)


if __name__ == "__main__":
    unittest.main(verbosity=2)
