# -*- coding: utf-8 -*-
"""账本分片读写回归测试（P1-10 的守卫）。

背景：账本曾是单个整值 JSON（实测约 3.3MB / 2800+ 行），每次写全量重写。
分片后：分片键 `emby_ledger:<tmdb_id>:<season>`（一剧一季一个小值），
全局元数据与分片索引在 `emby_ledger:meta`（小值），旧整值键只作迁移源。
这些测试用计数桩断言“读写次数与剧数成正比、与总行数脱钩，且绝不读写整值键”，
防止被改回整值读写。
"""
import unittest

from _harness import load_plugin, new_plugin

mod = load_plugin()


class LedgerCountingPlugin(mod.MpTtdLink):
    """给分片账本读写与外部依赖打桩并计数。"""

    def __init__(self):
        super().__init__()
        self._data = {}
        # 类级可变状态必须显式落到实例，否则会跨实例/跨用例残留
        # （这正是审计发现并修复的缺陷之一）。
        self._ledger_pending = {}
        self._inflight = set()
        self.shard_load_calls = 0
        self.shard_save_calls = 0
        self.meta_load_calls = 0
        self.meta_save_calls = 0
        self.query_calls = 0
        self.apply_calls = 0
        self._ledger_enabled = True
        self._dedup_enabled = True
        self._ledger_full_days = 7
        # 本测试只测分片读写，跳过一次性迁移（迁移另有 test_ledger_sharding.py）。
        self._ledger_migration_checked = True

    # --- 分片账本读写计数 ---
    def _ledger_load_shard(self, tmdb_id, season):
        self.shard_load_calls += 1
        return {
            "version": 1,
            "tmdb_id": int(tmdb_id),
            "season": int(season),
            "server_name": "Test",
            "server_id": None,
            "updated_at": None,
            "unlinked_at": None,
            "rows": {},
        }

    def _ledger_save_shard(self, shard):
        self.shard_save_calls += 1

    def _ledger_load_meta(self):
        self.meta_load_calls += 1
        return {
            "version": 1,
            "server_name": "Test",
            "server_id": None,
            "built_at": None,
            "updated_at": None,
            "last_light_reconcile_at": None,
            "last_full_reconcile_at": None,
            "shards": [],
            "migrated_from_legacy": True,
            "migrated_at": None,
            "migrated_rows": 0,
        }

    def _ledger_save_meta(self, meta):
        self.meta_save_calls += 1

    # --- 外部依赖桩 ---
    def _ledger_emby_service(self):
        return object()

    def _ledger_query_emby(self, emby, tmdb_id, season, title, year, light=False):
        self.query_calls += 1
        return {"status": "ok", "episodes": set(), "server_id": "srv-1"}

    def _ledger_apply_emby(self, ledger, tmdb_id, season, query, now):
        self.apply_calls += 1
        return {"checked": 10, "in_emby": 5, "newly_in_emby": 1, "marked_deleted": 0}

    def _get_subscribe(self, sid):
        class Sub:
            id = sid
            name = f"剧{sid}"
            year = 2024
            season = 1
            type = "电视剧"

        return Sub()

    def _tmdb_id_of(self, sub):
        return 1000 + int(getattr(sub, "id", 0))

    def _load_links(self):
        return getattr(self, "_links_stub", {})


class LedgerBatchingTest(unittest.TestCase):
    def test_light_reconcile_reads_and_writes_one_shard_per_show(self):
        plugin = LedgerCountingPlugin()
        plugin._links_stub = {str(i): {"ttd_id": f"t{i}", "tmdb_id": 1000 + i} for i in range(1, 28)}
        summary = plugin._ledger_reconcile(full=False)
        self.assertEqual(27, summary["shows"])
        self.assertEqual(27, plugin.query_calls)
        # 每剧只读一次本剧分片、只写一次本剧分片（小值），不再读写整值账本。
        self.assertEqual(27, plugin.shard_load_calls, "轻量对账每剧应只读一次本剧分片")
        self.assertEqual(27, plugin.shard_save_calls, "轻量对账每剧应只写一次本剧分片")
        self.assertEqual(1, plugin.meta_load_calls, "轻量对账元数据只读一次")
        self.assertEqual(1, plugin.meta_save_calls, "轻量对账元数据只写一次")
        self.assertNotIn("emby_ledger", plugin._data, "轻量对账不得读写旧整值键")

    def test_light_reconcile_skips_failed_queries(self):
        plugin = LedgerCountingPlugin()

        def failing_query(emby, tmdb_id, season, title, year):
            plugin.query_calls += 1
            return {"status": "failed"}

        plugin._ledger_query_emby = failing_query
        plugin._links_stub = {str(i): {} for i in range(1, 6)}
        summary = plugin._ledger_reconcile(full=False)
        self.assertEqual(0, summary["shows"])
        self.assertEqual(5, len(summary["errors"]))
        # 查询失败的剧不读不写分片（只写一次元数据记时间）。
        self.assertEqual(0, plugin.shard_load_calls)
        self.assertEqual(0, plugin.shard_save_calls)
        self.assertEqual(1, plugin.meta_save_calls)

    def test_update_pending_batches_ledger_io(self):
        plugin = LedgerCountingPlugin()
        plugin._links_stub = {}
        for sid in range(1, 11):
            plugin._ledger_pending[sid] = {
                "transferred": {sid: {"item_key": f"k{sid}", "transferred_at": "2026-12-09T00:00:00"}},
                "organized": {},
            }
        summary = plugin._ledger_update_pending()
        self.assertEqual(10, summary["episodes"])
        # 每剧两阶段各一次分片读 + 一次分片写（转存阶段 + Emby 复核阶段）；
        # 次数与剧数成正比，与总行数脱钩。
        self.assertEqual(20, plugin.shard_load_calls, "增量更新每剧每阶段应只读一次分片")
        self.assertEqual(20, plugin.shard_save_calls, "增量更新每剧每阶段应只写一次分片")
        self.assertEqual(10, plugin.query_calls)
        self.assertEqual(10, plugin.apply_calls)
        self.assertNotIn("emby_ledger", plugin._data, "增量更新不得读写旧整值键")

    def test_update_pending_no_recheck_when_nothing_new(self):
        plugin = LedgerCountingPlugin()
        plugin._links_stub = {}
        plugin._ledger_pending[1] = {"transferred": {}, "organized": {}}
        summary = plugin._ledger_update_pending()
        self.assertEqual(0, summary["episodes"])
        # 无新增转存时不读不写任何分片（旧实现还会整值读改写一次）。
        self.assertEqual(0, plugin.shard_load_calls)
        self.assertEqual(0, plugin.shard_save_calls)
        self.assertEqual(0, plugin.query_calls)

    def test_ledger_check_loads_once_per_group(self):
        plugin = LedgerCountingPlugin()
        checks = [{"tmdb_id": 129272, "season": 1, "episode": ep} for ep in range(1, 51)]
        result = plugin.api_ledger_check({"checks": checks})
        self.assertTrue(result.get("success"))
        self.assertEqual(50, len(result.get("results") or []))
        self.assertEqual(1, plugin.shard_load_calls, "同一 (tmdb, season) 组应只读一次分片")
        self.assertEqual(0, plugin.shard_save_calls, "查账本是只读操作")

    def test_ledger_check_loads_once_per_group_multi_group(self):
        plugin = LedgerCountingPlugin()
        checks = ([{"tmdb_id": 111, "season": 1, "episode": ep} for ep in range(1, 11)]
                  + [{"tmdb_id": 222, "season": 2, "episode": ep} for ep in range(1, 11)])
        result = plugin.api_ledger_check({"checks": checks})
        self.assertTrue(result.get("success"))
        self.assertEqual(20, len(result.get("results") or []))
        self.assertEqual(2, plugin.shard_load_calls, "两组应各读一次分片，不多读")

    def test_ledger_check_rejects_oversize_batch(self):
        plugin = LedgerCountingPlugin()
        checks = [{"tmdb_id": 1, "season": 1, "episode": ep} for ep in range(1, 202)]
        result = plugin.api_ledger_check({"checks": checks})
        self.assertFalse(result.get("success"))
        self.assertEqual(0, plugin.shard_load_calls)

    def test_reclaim_uses_shard_cache_for_reads(self):
        """回收任务应按 (tmdb, season) 懒加载分片；没有任何失败记录时不应读账本。"""
        plugin = LedgerCountingPlugin()
        plugin._load_data_strict = lambda key, default=None: (
            [] if key == "reclaimed_fail_ids" else {}
        )
        summary = plugin._reclaim_failed_episodes([])
        self.assertEqual(0, summary["checked"])
        self.assertEqual(0, plugin.shard_load_calls)


if __name__ == "__main__":
    unittest.main(verbosity=2)
