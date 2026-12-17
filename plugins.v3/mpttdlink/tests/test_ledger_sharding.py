# -*- coding: utf-8 -*-
"""账本分片迁移与保留测试（P1-10）。

覆盖：一次性迁移（逐行核对、删旧键、防重复跑、校验失败不删旧键）、
取消订阅保留 30 天（标记、到期清理、30 天内重新订阅找回数据）、
只写脏分片（写一剧不碰其他剧）。
用真实实现 + 内存 plugindata，不触网。
"""
import copy
import unittest
from datetime import datetime, timedelta

from _harness import load_plugin, new_plugin

mod = load_plugin()


def _row(tmdb_id, season, episode, **extra):
    row = {
        "tmdb_id": tmdb_id,
        "season": season,
        "episode": episode,
        "mp_sid": 1,
        "ttd_id": "t1",
        "series_id": [],
        "episode_item_id": None,
        "server_name": "TheOne（New）",
        "server_id": None,
        "in_emby": False,
        "emby_library": None,
        "file_path": None,
        "emby_first_seen_at": None,
        "emby_last_verified_at": None,
        "emby_verified_by": None,
        "resolution_rank": None,
        "resolution": None,
        "quality": None,
        "dolby_vision": None,
        "dolby_atmos": None,
        "size": None,
        "emby_provider_ids": {"tmdb": tmdb_id},
        "source": "unknown",
        "source_detail": None,
        "transferred": False,
        "transferred_at": None,
        "last_checked_at": None,
        "stale": True,
        "deleted_in_emby_at": None,
    }
    row.update(extra)
    return row


def _legacy_ledger():
    """18 行旧整值账本：剧 111 S1（10 集，仍联动）、剧 222 S1（5 集）+ S2（3 集，均已取消订阅）。"""
    rows = {}
    for ep in range(1, 11):
        rows[f"111:1:{ep}"] = _row(111, 1, ep, transferred=True, source="ttd_115")
    for ep in range(1, 6):
        rows[f"222:1:{ep}"] = _row(222, 1, ep, mp_sid=2)
    for ep in range(1, 4):
        rows[f"222:2:{ep}"] = _row(222, 2, ep, mp_sid=2)
    return {
        "version": 1,
        "server_name": "TheOne（New）",
        "server_id": "srv-9",
        "built_at": "2026-12-01T00:00:00",
        "updated_at": "2026-12-09T00:00:00",
        "last_light_reconcile_at": "2026-12-09T00:00:00",
        "last_full_reconcile_at": "2026-12-02T00:00:00",
        "rows": rows,
    }


def _seed_legacy(plugin):
    """往内存 plugindata 里放旧整值账本 + 只含剧 111 的链接表。"""
    plugin._data["emby_ledger"] = _legacy_ledger()
    plugin._data["links"] = {"1": {"ttd_id": "t1", "tmdb_id": 111, "title": "剧A"}}


class LedgerShardingTest(unittest.TestCase):
    def _migrated_plugin(self):
        plugin = new_plugin(mod)
        _seed_legacy(plugin)
        with plugin._ledger_lock:
            plugin._ledger_ensure_migrated()
        return plugin

    def test_migrate_splits_rows_and_deletes_legacy(self):
        plugin = new_plugin(mod)
        _seed_legacy(plugin)
        legacy_rows = copy.deepcopy(plugin._data["emby_ledger"]["rows"])
        with plugin._ledger_lock:
            plugin._ledger_ensure_migrated()
        # 旧整值已物理删除。
        self.assertNotIn("emby_ledger", plugin._data)
        # 元数据：迁移标记 + 行数 + 分片索引 + 旧全局字段原样带走。
        meta = plugin._data["emby_ledger:meta"]
        self.assertTrue(meta["migrated_from_legacy"])
        self.assertEqual(18, meta["migrated_rows"])
        self.assertEqual(["111:1", "222:1", "222:2"], sorted(meta["shards"]))
        self.assertEqual("srv-9", meta["server_id"])
        self.assertEqual("2026-12-01T00:00:00", meta["built_at"])
        # 逐行核对：每个分片的行与旧账本完全一致，一行不丢、不多。
        total = 0
        for shard_id, prefix in (("111:1", "111:1:"), ("222:1", "222:1:"), ("222:2", "222:2:")):
            shard = plugin._data[f"emby_ledger:{shard_id}"]
            expect = {k: v for k, v in legacy_rows.items() if k.startswith(prefix)}
            self.assertEqual(expect, shard["rows"], f"分片 {shard_id} 行不一致")
            total += len(shard["rows"])
        self.assertEqual(18, total)
        # 取消订阅的剧（links 里无 222）迁移时即记 unlinked_at，仍联动的剧不记。
        self.assertIsNone(plugin._data["emby_ledger:111:1"]["unlinked_at"])
        self.assertIsNotNone(plugin._data["emby_ledger:222:1"]["unlinked_at"])
        self.assertIsNotNone(plugin._data["emby_ledger:222:2"]["unlinked_at"])

    def test_migrate_is_idempotent(self):
        plugin = self._migrated_plugin()
        before = copy.deepcopy(plugin._data)
        with plugin._ledger_lock:
            plugin._ledger_ensure_migrated()
        self.assertEqual(before, plugin._data, "重复跑迁移不得改动任何数据")
        # 模拟进程重启（新实例、同一份数据）：标记已在，只读标记，不动数据。
        plugin2 = new_plugin(mod)
        plugin2._data = plugin._data
        with plugin2._ledger_lock:
            plugin2._ledger_ensure_migrated()
        self.assertEqual(before, plugin._data)

    def test_migrate_fresh_install_is_noop(self):
        plugin = new_plugin(mod)
        with plugin._ledger_lock:
            plugin._ledger_ensure_migrated()
        meta = plugin._data.get("emby_ledger:meta")
        self.assertIsNotNone(meta)
        self.assertTrue(meta["migrated_from_legacy"])
        self.assertEqual(0, meta["migrated_rows"])
        self.assertNotIn("emby_ledger", plugin._data)

    def test_migrate_skips_unparseable_row_keys(self):
        plugin = new_plugin(mod)
        _seed_legacy(plugin)
        plugin._data["emby_ledger"]["rows"]["garbage"] = _row(0, 0, 0)
        plugin._data["emby_ledger"]["rows"]["1:2"] = _row(1, 2, 0)
        with plugin._ledger_lock:
            summary = plugin._ledger_migrate_legacy(plugin._data["emby_ledger"])
        self.assertEqual(2, summary["skipped"])
        self.assertEqual(18, summary["rows"])
        self.assertNotIn("emby_ledger", plugin._data)

    def test_migrate_verification_failure_keeps_legacy(self):
        """模拟分片落库丢失：校验失败时不删旧键、不写标记，下次可重试。"""
        class DroppingPlugin(mod.MpTtdLink):
            def save_data(self, key, value, **kw):
                if key == "emby_ledger:111:1":
                    return  # 模拟该分片写库丢失
                return super().save_data(key, value, **kw)

        plugin = DroppingPlugin()
        plugin._data = {}
        plugin._enabled = True
        plugin._ledger_enabled = True
        plugin._dedup_enabled = True
        _seed_legacy(plugin)
        with plugin._ledger_lock:
            with self.assertRaises(RuntimeError):
                plugin._ledger_ensure_migrated()
        # 旧键仍在、无迁移标记、可重试。
        self.assertIn("emby_ledger", plugin._data)
        self.assertFalse((plugin._data.get("emby_ledger:meta") or {}).get("migrated_from_legacy", False))
        self.assertFalse(plugin._ledger_migration_checked)
        # 恢复写库后重试成功。
        DroppingPlugin.save_data = mod.MpTtdLink.save_data
        with plugin._ledger_lock:
            plugin._ledger_ensure_migrated()
        self.assertNotIn("emby_ledger", plugin._data)
        self.assertEqual(18, plugin._data["emby_ledger:meta"]["migrated_rows"])

    def test_save_shard_only_writes_dirty_shard(self):
        plugin = self._migrated_plugin()
        before = copy.deepcopy(plugin._data)
        with plugin._ledger_lock:
            shard = plugin._ledger_load_shard(111, 1)
            shard["rows"]["111:1:1"]["transferred"] = False
            plugin._ledger_save_shard(shard)
        # 只有 111:1 分片变了；其他分片与元数据（索引已有该分片）原样不动。
        self.assertNotEqual(before["emby_ledger:111:1"], plugin._data["emby_ledger:111:1"])
        self.assertEqual(before["emby_ledger:222:1"], plugin._data["emby_ledger:222:1"])
        self.assertEqual(before["emby_ledger:222:2"], plugin._data["emby_ledger:222:2"])
        self.assertEqual(before["emby_ledger:meta"], plugin._data["emby_ledger:meta"])

    def test_load_all_aggregates_shards(self):
        plugin = self._migrated_plugin()
        with plugin._ledger_lock:
            whole = plugin._ledger_load_all()
        self.assertEqual(18, len(whole["rows"]))
        self.assertEqual("TheOne（New）", whole["server_name"])
        self.assertEqual("srv-9", whole["server_id"])

    def test_unlinked_retention_and_purge(self):
        plugin = self._migrated_plugin()
        # 标记取消订阅：111 当天标记一次；重复标记不刷新计时。
        with plugin._ledger_lock:
            marked = plugin._ledger_mark_unlinked_for_tmdb(111)
            self.assertEqual(1, marked["marked"])
            first_at = plugin._data["emby_ledger:111:1"]["unlinked_at"]
            marked2 = plugin._ledger_mark_unlinked_for_tmdb(111)
            self.assertEqual(0, marked2["marked"])
            self.assertEqual(first_at, plugin._data["emby_ledger:111:1"]["unlinked_at"])
            # 未到 30 天不清理。
            purged = plugin._ledger_purge_expired_unlinked()
            self.assertEqual(0, purged["purged_shards"])
        # 29 天：仍保留；30 天整：到期清理。
        with plugin._ledger_lock:
            shard = plugin._ledger_load_shard(111, 1)
            shard["unlinked_at"] = (datetime.now() - timedelta(days=29)).isoformat(timespec="seconds")
            plugin._ledger_save_shard(shard)
            self.assertEqual(0, plugin._ledger_purge_expired_unlinked()["purged_shards"])
            shard = plugin._ledger_load_shard(111, 1)
            shard["unlinked_at"] = (datetime.now() - timedelta(days=30)).isoformat(timespec="seconds")
            plugin._ledger_save_shard(shard)
            purged = plugin._ledger_purge_expired_unlinked()
        self.assertEqual(1, purged["purged_shards"])
        self.assertEqual(10, purged["purged_rows"])
        self.assertNotIn("emby_ledger:111:1", plugin._data)
        self.assertNotIn("111:1", plugin._data["emby_ledger:meta"]["shards"])
        # 其他分片不受影响（222 的 unlinked_at 是迁移当天，未到期）。
        self.assertIn("emby_ledger:222:1", plugin._data)

    def test_resubscribe_recovers_retained_rows(self):
        """30 天内重新订阅：建账清掉取消标记，保留的行原样找回。"""
        plugin = self._migrated_plugin()

        class Sub:
            id = 2
            name = "剧B"
            year = 2024
            season = 1
            type = "电视剧"
            total_episode = 5
            start_episode = 1

        plugin._get_subscribe = lambda sid: Sub()
        plugin._ledger_emby_service = lambda: object()
        plugin._ledger_query_emby = lambda emby, tmdb, season, title, year: {
            "status": "ok", "episodes": {1, 2}, "server_id": "srv-9"}
        plugin._ttd_candidates = lambda ttd_id: []
        plugin._transferred_episodes = lambda cands, season: {}
        plugin._ttd_organized = lambda tmdb, season, title: {}
        plugin._ledger_crosscheck_mediaserveritem = lambda *a: None
        plugin._tmdb_id_of = lambda sub: 222
        plugin._data["links"] = {"2": {"ttd_id": "t2", "tmdb_id": 222, "title": "剧B"}}
        # 迁移时 222 已记 unlinked_at；建账前行里有一集已转存。
        with plugin._ledger_lock:
            shard = plugin._ledger_load_shard(222, 1)
            shard["rows"]["222:1:3"]["transferred"] = True
            shard["rows"]["222:1:3"]["source"] = "ttd_115"
            plugin._ledger_save_shard(shard)
        result = plugin._ledger_build_show(2)
        self.assertTrue(result.get("ok"))
        with plugin._ledger_lock:
            shard = plugin._ledger_load_shard(222, 1)
        self.assertIsNone(shard["unlinked_at"], "重新订阅应清掉取消标记")
        self.assertTrue(shard["rows"]["222:1:3"]["transferred"], "保留的行应原样找回")
        self.assertEqual("ttd_115", shard["rows"]["222:1:3"]["source"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
