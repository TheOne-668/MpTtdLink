# -*- coding: utf-8 -*-
"""2.4.48 自动扫库单测（2.4.92 同步 unittest 规范与 2.4.66 页面汇总不推 TG 口径）。

覆盖：静默判定 / 断点续扫 / 周期 / 失败队列 / 新入库插队 / 智能排序 / 合并 / 双口径汇总 / 重启续扫。
"""
import time
import unittest

from _harness import load_plugin, new_plugin

m = load_plugin()
P = m.MpTtdLink


class AutoWashScanTest(unittest.TestCase):
    def test_next_due_30d(self):
        self.assertEqual(P._wash_auto_next_due(1_000_000), 1_000_000 + 30 * 86400)

    def test_silent_reason(self):
        base = dict(enabled=True, manual_wash=False, wash_exec=False, gapfill_busy=False,
                    auto_gapfill_busy=False, confirm_busy=False, downloading=False, action_busy="")
        self.assertEqual(P._wash_auto_silent_reason(base), "")
        for k in ("manual_wash", "wash_exec", "gapfill_busy", "auto_gapfill_busy",
                  "confirm_busy", "downloading"):
            f = dict(base)
            f[k] = True
            self.assertNotEqual(P._wash_auto_silent_reason(f), "", f"busy {k}")
        self.assertNotEqual(P._wash_auto_silent_reason(dict(base, enabled=False)), "")
        self.assertNotEqual(P._wash_auto_silent_reason(dict(base, action_busy="一键补全缺集进行中")), "")

    def test_smart_order(self):
        now = time.time()
        metas = [
            {"key": "rest2", "idx": 5, "date_created": 0, "sub_state": "", "min_rank": 2160, "quality_unknown": False},
            {"key": "low", "idx": 4, "date_created": 0, "sub_state": "", "min_rank": 720, "quality_unknown": False},
            {"key": "unknown", "idx": 6, "date_created": 0, "sub_state": "", "min_rank": 2160, "quality_unknown": True},
            {"key": "tracking", "idx": 3, "date_created": 0, "sub_state": "R", "min_rank": 2160, "quality_unknown": False},
            {"key": "recent", "idx": 2, "date_created": now - 86400, "sub_state": "", "min_rank": 2160, "quality_unknown": False},
            {"key": "newq", "idx": 7, "date_created": 0, "sub_state": "", "min_rank": 2160, "quality_unknown": False},
            {"key": "failed", "idx": 8, "date_created": 0, "sub_state": "", "min_rank": 2160, "quality_unknown": False},
            {"key": "rest1", "idx": 1, "date_created": 0, "sub_state": "", "min_rank": 1080, "quality_unknown": False},
        ]
        order = P._wash_auto_order(metas, ["failed"], ["newq"], now)
        self.assertEqual(order[0], "failed")
        self.assertEqual(set(order[1:3]), {"newq", "recent"})
        self.assertEqual(order[3], "tracking")
        self.assertLess(order.index("low"), order.index("rest1"))
        self.assertLess(order.index("unknown"), order.index("rest1"))
        self.assertLess(order.index("rest1"), order.index("rest2"))
        self.assertEqual(len(order), 8)
        self.assertEqual(len(set(order)), 8)

    def test_plan_totals_and_merge(self):
        plans = [
            {"key": "a", "recommended": "mp", "mp_plan": {"total_points": 0, "covered_count": 2,
             "resources": [{"size_bytes": 1000, "download_factor": 0.5}, {"size_bytes": 500}]}},
            {"key": "b", "recommended": "ttd", "ttd_plan": {"total_points": 7, "covered_count": 1,
             "resources": [{"size_bytes": 2000}]}},
            {"key": "c", "recommended": "skip"},
        ]
        t = P._wash_auto_plan_totals(plans)
        self.assertEqual(t, {"count": 3, "points": 7, "size_bytes": 3500,
                             "discounted_bytes": 3000, "eps": 3})

        existing = [{"key": "a", "recommended": "mp"}, {"key": "old_auto", "auto_scan": True},
                    {"key": "manual", "recommended": "ttd"}]
        cands = {"a": {"key": "a", "recommended": "ttd", "auto_scan": True},
                 "n": {"key": "n", "recommended": "mp", "auto_scan": True}}
        merged, choices = P._wash_auto_merge_plans(existing, {"a": "skip"}, cands, prune_auto=True)
        self.assertEqual([p["key"] for p in merged], ["a", "manual", "n"])
        self.assertEqual(choices["a"], "skip")
        self.assertEqual(choices["n"], "mp")

    def test_resume_priority_and_page_summary_without_tg(self):
        old_rest = m.SCAN_BATCH_REST_SECONDS
        m.SCAN_BATCH_REST_SECONDS = 0
        try:
            plugin = new_plugin(m)
            plugin._enabled = True
            plugin._auto_wash_scan = True
            plugin._notify_enabled = True
            notes = []
            plugin.post_message = lambda **kw: notes.append(kw)

            def make_inv(n=25):
                shows, metas = {}, []
                for i in range(n):
                    key = f"{1000+i}:1:tv"
                    shows[key] = {"key": key, "tmdb_id": 1000 + i, "season": 1, "kind": "tv",
                                  "title": f"剧{i}", "library": "电视剧", "existing": {1: {}}}
                    metas.append({"key": key, "idx": i, "date_created": 0, "sub_state": "",
                                  "min_rank": 2160, "quality_unknown": False})
                return {"shows": shows, "metas": metas,
                        "libraries": [{"name": "电视剧"}], "excluded": ["AV（敏感库，未确认不扫）"],
                        "sub_by_tmdb": {}}

            inv = make_inv()
            plugin._wash_auto_inventory = lambda force=False: inv
            scanned_titles = []
            busy_after = {"n": 10}

            def fake_scan_one(show, sub_by_tmdb, excluded):
                scanned_titles.append(show["title"])
                if show["tmdb_id"] % 5 == 0:
                    return {"key": show["key"], "title": show["title"], "recommended": "mp",
                            "mp_plan": {"total_points": 0, "covered_count": 1,
                                        "resources": [{"size_bytes": 100, "download_factor": 0}]},
                            "ttd_plan": {"total_points": 0, "covered_count": 0, "resources": []}}, 2
                return None, 2

            plugin._wash_scan_one = fake_scan_one
            orig_flags = plugin._wash_auto_flags

            def flags_busy_after_first_batch(check_qb=False):
                f = orig_flags(check_qb=False)
                if len(scanned_titles) >= busy_after["n"]:
                    f["manual_wash"] = True
                return f

            plugin._wash_auto_flags = flags_busy_after_first_batch
            plugin._wash_auto_tick_once()
            st = plugin._wash_auto_load()
            self.assertEqual(len(st["scanned"]), 10)
            self.assertEqual(len(scanned_titles), 10)
            self.assertEqual(st["status"], "paused")
            self.assertIn("手动", st["pause_reason"])
            self.assertEqual(len(st["candidates"]), 2)
            self.assertEqual(len(plugin._load_candidate_plans("wash")), 2)  # 2.6.35 候选切 PG

            # 模拟重启：新实例共享同一 plugindata，断点续扫不从头
            plugin2 = new_plugin(m)
            plugin2._data = plugin._data
            plugin2._enabled = True
            plugin2._auto_wash_scan = True
            plugin2.post_message = lambda **kw: notes.append(kw)
            plugin2._wash_auto_inventory = lambda force=False: inv
            plugin2._wash_scan_one = fake_scan_one
            plugin2._wash_auto_flags = lambda check_qb=False: dict(
                enabled=True, manual_wash=False, wash_exec=False, gapfill_busy=False,
                auto_gapfill_busy=False, confirm_busy=False, downloading=False, action_busy="")
            plugin2._wash_auto_enqueue_failed({"key": "1020:1:tv", "tmdb_id": 1020, "season": 1,
                                               "kind": "tv", "title": "剧20"}, "执行失败")
            # 2.4.87 失败队列默认 300s 退避；这里将 next_retry_at 归零以验证退避到期后优先于月轮游标
            _st_fq = plugin2._wash_auto_load()
            for _fq in _st_fq.get("failed_queue") or []:
                _fq["next_retry_at"] = 0
            plugin2._wash_auto_save(_st_fq)
            plugin2._wash_auto_enqueue_new(1024, 1, "tv", "剧24", "MP整理入库")
            before = len(scanned_titles)
            plugin2._wash_auto_tick_once()
            self.assertEqual(scanned_titles[before:before + 2], ["剧20", "剧24"])
            st = plugin2._wash_auto_load()
            self.assertEqual(st["status"], "waiting")
            self.assertEqual(len(st["scanned"]), 25)
            self.assertLess(abs(st["next_due_at"] - (st["completed_at"] + 30 * 86400)), 2)
            # 2.4.66：自动扫库本轮完成在页面提示汇总，不再推送 TG
            self.assertEqual(len(notes), 0)
            notice_msg = (plugin2._last_action_notice or {}).get("message") or ""
            self.assertIn("自动扫库本轮完成", notice_msg)
            self.assertIn("可洗版", notice_msg)
            self.assertEqual(scanned_titles.count("剧0"), 1)
            self.assertEqual(plugin2._wash_auto_summary()["pct"], 100)

            # 等待期不重扫；开关关闭不推进
            n0 = len(scanned_titles)
            plugin2._wash_auto_tick_once()
            self.assertEqual(len(scanned_titles), n0)
            plugin2._auto_wash_scan = False
            plugin2._wash_auto_enqueue_failed({"key": "1001:1:tv", "title": "剧1"}, "x")
            self.assertEqual(len(plugin2._wash_auto_load()["failed_queue"]), 0)
        finally:
            m.SCAN_BATCH_REST_SECONDS = old_rest


if __name__ == "__main__":
    unittest.main(verbosity=2)
