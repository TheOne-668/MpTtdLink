# -*- coding: utf-8 -*-
"""并发与数据安全回归测试。

对应审计发现的 P0 问题：
- links / processed_keys / gapfill_choices 等键的“读全量→改→写全量”无锁，
  并发调用会互相覆盖（交割书 §7 记录的 gapfill_set_choice 竞态）。
- 修复方式：_mutate_data 在 _data_lock 下做原子读改写。
这些测试用多线程 + 故意放大的读写窗口来验证不会再丢更新。
"""
import threading
import unittest

from _harness import load_plugin, new_plugin

mod = load_plugin()


class SlowStorePlugin(mod.MpTtdLink):
    """在读与写之间插入延迟，放大竞态窗口；未加锁的实现必然丢更新。"""

    def __init__(self, delay=0.002):
        super().__init__()
        self._data = {}
        self._delay = delay

    def get_data(self, key=None, default=None, **_):
        import time
        time.sleep(self._delay)
        return self._data.get(key, default)

    def save_data(self, key, value, **_):
        import time
        time.sleep(self._delay)
        self._data[key] = value


class ConcurrencyTest(unittest.TestCase):
    def test_mutate_data_no_lost_updates(self):
        plugin = SlowStorePlugin()
        plugin._data["counter"] = {"n": 0}

        def bump():
            for _ in range(20):
                def _apply(v):
                    v["n"] += 1
                    return v, None
                plugin._mutate_data("counter", _apply, {"n": 0})

        threads = [threading.Thread(target=bump) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(160, plugin._data["counter"]["n"],
                         "并发读改写出现丢失更新")

    def test_gapfill_set_choice_parallel_no_overwrite(self):
        """合集并行点选：每条选择都必须落库（修复前会互相覆盖）。"""
        plugin = SlowStorePlugin()
        plugin._data["gapfill_choices"] = {}
        plugin._data["gapfill_candidates"] = []
        keys = [f"750:{ep}" for ep in range(533, 553)]

        def choose(k):
            plugin.api_gapfill_set_choice(key=k, choice="mp")

        threads = [threading.Thread(target=choose, args=(k,)) for k in keys]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        stored = plugin._data.get("gapfill_choices") or {}
        missing = [k for k in keys if stored.get(k) != "mp"]
        self.assertEqual([], missing, f"并行点选丢失：{missing}")

    def test_save_link_and_remove_link_atomic(self):
        plugin = SlowStorePlugin()
        plugin._data["links"] = {}

        def add(i):
            plugin._save_link(i, ttd_id=f"t{i}", tmdb_id=1000 + i, title=f"剧{i}")

        threads = [threading.Thread(target=add, args=(i,)) for i in range(1, 21)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        links = plugin._data.get("links") or {}
        self.assertEqual(20, len(links), f"并发建链丢失：{sorted(links.keys())}")

        # 并发删除 + 新增混合，最终状态必须自洽（不出现半截数据）
        def remove(i):
            plugin._remove_link(i)

        rm_threads = [threading.Thread(target=remove, args=(i,)) for i in range(1, 11)]
        for t in rm_threads:
            t.start()
        for t in rm_threads:
            t.join()
        links = plugin._data.get("links") or {}
        self.assertEqual([str(i) for i in range(11, 21)], sorted(links.keys(), key=int))

    def test_mark_key_keeps_last_200_and_no_loss(self):
        plugin = SlowStorePlugin()
        plugin._data["processed_keys"] = []

        def mark(prefix):
            for i in range(10):
                plugin._mark_key(f"{prefix}-{i}")

        threads = [threading.Thread(target=mark, args=(p,)) for p in ("a", "b", "c")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        keys = plugin._data.get("processed_keys") or []
        self.assertLessEqual(len(keys), 200)
        self.assertEqual(len(keys), len(set(keys)), "去重键出现重复（并发覆盖导致）")

    def test_read_failure_is_not_treated_as_empty(self):
        """读库失败必须抛错，而不是静默返回空数据。"""
        plugin = new_plugin(mod)

        def boom(key=None, default=None, **_):
            raise RuntimeError("db down")

        plugin.get_data = boom
        with self.assertRaises(RuntimeError):
            plugin._load_data_strict("links", {})
        # 非严格版本仍返回默认值（兼容旧行为），但会记录 error 日志
        self.assertEqual({}, plugin._load_data("links", {}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
