# -*- coding: utf-8 -*-
"""2.5.12 网盘入库 MP 完成标记单测：无更好完成 / 有更好不完成 / 搜站失败不完成。"""
import types
import unittest

from _harness import load_plugin, new_plugin


def _sub(state="R", total=0, start=1, lack=0):
    return types.SimpleNamespace(state=state, name="片", year="1982",
                                 total_episode=total, start_episode=start,
                                 lack_episode=lack, best_version=1)


class TestMpCompletionCheck(unittest.TestCase):
    def setUp(self):
        self.mod = load_plugin()
        self.p = new_plugin(self.mod)
        self.store = {}
        self.p._load_data = lambda k, d=None: self.store.get(k, d)
        self.p._mutate_data = lambda k, fn, d=None: self._mutate(k, fn, d)
        self.marked = []
        self.p._mp_mark_complete = lambda sid, sub, title, is_movie, obtained: (
            self.marked.append((sid, obtained)) or True)
        self.candidates = []
        self.collect_ok = True

        def fake_collect(sub, eps, is_movie=False):
            self.p._mp_collect_ok = self.collect_ok
            return list(self.candidates)
        self.p._mp_collect_resources = fake_collect

    def _mutate(self, key, fn, default):
        new_value, result = fn(self.store.get(key, default))
        if new_value is not None:
            self.store[key] = new_value
        return result

    def test_no_mp_resource_completes(self):
        self.assertTrue(self.p._mp_completion_check(809, _sub(), "片", True, {0: 86}))
        self.assertEqual(self.marked, [(809, {0: 86})])

    def test_mp_not_better_completes(self):
        self.candidates = [{"pri": 86, "seeders": 5, "covers": [0], "site_name": "站"},
                           {"pri": 99, "seeders": 0, "covers": [0], "site_name": "死种站"}]
        self.assertTrue(self.p._mp_completion_check(809, _sub(), "片", True, {0: 86}))

    def test_mp_better_does_not_complete_and_throttles(self):
        self.candidates = [{"pri": 94, "seeders": 3, "covers": [0], "site_name": "站"}]
        self.assertFalse(self.p._mp_completion_check(
            809, _sub(), "片", True, {0: 86}, trigger_search=False))
        self.assertEqual(self.marked, [])
        # 同档位 24 小时内不重复比对
        self.candidates = []
        self.assertFalse(self.p._mp_completion_check(809, _sub(), "片", True, {0: 86}))
        self.assertEqual(self.marked, [])

    def test_search_failure_does_not_complete(self):
        self.collect_ok = False
        self.assertFalse(self.p._mp_completion_check(809, _sub(), "片", True, {0: 86}))
        self.assertEqual(self.marked, [])

    def test_unknown_pri_does_not_complete(self):
        self.candidates = [{"pri": None, "seeders": 2, "covers": [0], "site_name": "站"}]
        self.assertFalse(self.p._mp_completion_check(809, _sub(), "片", True, {0: 86}))
        self.assertEqual(self.marked, [])

    def test_paused_does_not_complete(self):
        self.assertFalse(self.p._mp_completion_check(809, _sub(state="S"), "片", True, {0: 86}))
        self.assertEqual(self.marked, [])

    def test_tv_obtained_requires_all_target_eps(self):
        sub = _sub(total=3, start=1, lack=0)
        self.assertEqual(self.p._mp_tv_obtained(sub, {"1": 86, "2": 86}, {3: 91}),
                         {1: 86, 2: 86, 3: 91})
        self.assertEqual(self.p._mp_tv_obtained(sub, {"1": 86}, {}), {})
        # 2.6.21 P1-3：lack 是旧快照，逐集都有档位时以事实为准
        self.assertEqual(self.p._mp_tv_obtained(_sub(total=3, lack=1),
                                                {"1": 86, "2": 86, "3": 86}, {}),
                         {1: 86, 2: 86, 3: 86})


if __name__ == "__main__":
    unittest.main()
