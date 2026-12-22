# -*- coding: utf-8 -*-
"""任务排序优化回归（哥哥 2026-12-22 批准）。

顺序：回写轮询 > 全量对账 > Emby验真刷新 > 一键补全 > 一键洗版
> 洗版自动扫库。统一优先级闸门：同类立即请求合并、运行中只排
一次尾随、低优先级启动让路高优先级、自动扫库最先让。
不改首次订阅流程框架、不改选片规则（本文件只测调度）。
"""
import os
import threading
import time
import unittest

from _harness import load_plugin, new_plugin, PLUGIN_PATH

mod = load_plugin()


class PriorityGateTest(unittest.TestCase):
    def setUp(self):
        self.plugin = new_plugin(mod)
        self.captured = []
        self.plugin._start_background = (
            lambda func, *args: self.captured.append((func, args)) or True)

    def run_next(self):
        self.assertTrue(self.captured, "没有待运行的后台回调")
        func, args = self.captured.pop(0)
        func(*args)

    def run_all(self):
        while self.captured:
            self.run_next()

    def test_rank_order_matches_approved(self):
        rank = self.plugin._PRIO_RANK
        order = ["writeback", "reconcile", "emby_verify",
                 "gapfill", "wash", "wash_auto"]
        self.assertEqual(order, sorted(order, key=lambda k: rank[k]))

    def test_low_queued_and_promoted_in_priority_order(self):
        p = self.plugin
        ran = []
        p._prio_begin("writeback")  # 回写轮询运行中
        self.assertEqual("queued", p._prio_dispatch(
            "wash", lambda: ran.append("wash")))
        self.assertEqual("queued", p._prio_dispatch(
            "gapfill", lambda: ran.append("gapfill")))
        self.assertEqual("queued", p._prio_dispatch(
            "emby_verify", lambda: ran.append("emby_verify")))
        self.assertEqual("queued", p._prio_dispatch(
            "reconcile", lambda: ran.append("reconcile")))
        # 同类重复请求合并，不多排
        self.assertEqual("merged", p._prio_dispatch(
            "gapfill", lambda: ran.append("gapfill-dup")))
        self.assertEqual([], self.captured)
        p._prio_end("writeback")
        # 只提升最高优先级的对账，其余继续排队
        self.assertEqual(1, len(self.captured))
        self.run_next()
        self.assertEqual(["reconcile"], ran)
        self.run_next()
        self.assertEqual(["reconcile", "emby_verify"], ran)
        self.run_next()
        self.assertEqual(["reconcile", "emby_verify", "gapfill"], ran)
        self.run_next()
        self.assertEqual(
            ["reconcile", "emby_verify", "gapfill", "wash"], ran)
        self.assertEqual({"running": {}, "pending": []}, p._prio_snapshot())

    def test_high_starts_despite_low_running(self):
        p = self.plugin
        ran = []
        p._prio_begin("gapfill")  # 一键补全已在跑，不阻塞回写/对账
        self.assertEqual("started", p._prio_dispatch(
            "writeback", lambda: ran.append("writeback")))
        self.assertEqual("queued", p._prio_dispatch(
            "reconcile", lambda: ran.append("reconcile")))
        self.run_next()  # 回写跑完提升对账（补全仍在跑也不挡）
        self.assertEqual(["writeback"], ran)
        self.run_next()
        self.assertEqual(["writeback", "reconcile"], ran)
        p._prio_end("gapfill")

    def test_same_kind_only_one_trailing(self):
        p = self.plugin
        ran = []
        self.assertEqual("started", p._prio_dispatch(
            "writeback", lambda: ran.append(1)))
        self.assertEqual("queued", p._prio_dispatch(
            "writeback", lambda: ran.append(2)))
        self.assertEqual("merged", p._prio_dispatch(
            "writeback", lambda: ran.append(3)))
        self.run_all()
        self.assertEqual([1, 2], ran)

    def test_writeback_requests_merge_sids(self):
        p = self.plugin
        immediate, manual = [], []
        p._immediate_writeback_job = lambda sid: immediate.append(sid)
        p._confirm_transferred_job = lambda sid: manual.append(sid)
        self.assertEqual("started", p._request_writeback(2))
        self.assertEqual("queued", p._request_writeback(1))
        self.assertEqual("merged", p._request_writeback(2))
        self.run_all()
        self.assertEqual([1, 2], immediate)  # 合并一轮、每剧一次
        self.assertEqual([], manual)

    def test_writeback_all_supersedes_single(self):
        p = self.plugin
        immediate, manual = [], []
        p._immediate_writeback_job = lambda sid: immediate.append(sid)
        p._confirm_transferred_job = lambda sid: manual.append(sid)
        p._request_writeback(5)
        p._request_writeback(None, manual=True)
        self.run_all()
        self.assertEqual([], immediate)
        self.assertEqual([None], manual)

    def test_reconcile_manual_merges_into_startup_queue(self):
        p = self.plugin
        ran = []
        p._reconcile_job = lambda: ran.append("manual")
        p._reconcile_startup_run = lambda: ran.append("startup")
        p._prio_begin("writeback")
        self.assertEqual("queued", p._request_reconcile(manual=False))
        self.assertEqual("merged", p._request_reconcile(manual=True))
        p._prio_end("writeback")
        self.run_all()
        self.assertEqual(["manual"], ran)  # 只跑一轮且保留手动回执口径

    def test_emby_recheck_coalesces_and_trailing_once(self):
        p = self.plugin
        calls = []
        entered = threading.Event()
        release = threading.Event()

        def fake_recheck(sid):
            calls.append(sid)
            if len(calls) == 1:
                entered.set()
                release.wait(5)
            return 0

        p._ledger_recheck_pending = fake_recheck
        old_delay = mod.EMBY_RECHECK_DELAY
        mod.EMBY_RECHECK_DELAY = 0.01
        try:
            p._schedule_emby_recheck(1)
            self.assertTrue(entered.wait(5))
            # 运行中多剧请求合并为一次尾随（此前同 key 直接丢弃）
            p._schedule_emby_recheck(3)
            p._schedule_emby_recheck(2)
            p._schedule_emby_recheck(3)
            release.set()
            deadline = time.time() + 5
            while getattr(p, "_emby_recheck_worker_running", False) \
                    and time.time() < deadline:
                time.sleep(0.01)
            self.assertFalse(p._emby_recheck_worker_running)
            self.assertEqual([1, 2, 3], calls)
        finally:
            mod.EMBY_RECHECK_DELAY = old_delay

    def test_snapshot_blocks_only_wash_auto(self):
        p = self.plugin
        p._prio_begin("snapshot")
        self.assertEqual("started", p._prio_dispatch("gapfill", lambda: None))
        self.assertEqual("queued", p._prio_dispatch("wash_auto", lambda: None))
        self.assertIn("快照刷新", p._prio_yield_reason("wash_auto"))
        self.assertEqual("", p._prio_yield_reason("gapfill"))
        self.run_next()  # gapfill 跑完
        p._prio_end("snapshot")
        self.run_all()  # wash_auto 被提升
        self.assertEqual({"running": {}, "pending": []}, p._prio_snapshot())

    def test_wash_auto_flags_yield_to_reconcile_and_pending_gapfill(self):
        p = self.plugin
        p._wash_auto_qb_cache = (time.time(), False)
        p._get_action_progress = lambda: None
        p._wash_auto_external_busy = lambda: {}
        p._prio_begin("reconcile")
        flags = p._wash_auto_flags()
        self.assertIn("全量对账", flags["prio_busy"])
        self.assertIn("全量对账", p._wash_auto_silent_reason(flags))
        p._prio_end("reconcile")
        # 补全排队中（未真正开跑）自动扫库也要让
        p._prio_begin("writeback")
        self.assertEqual("queued", p._prio_dispatch("gapfill", lambda: None))
        p._prio_end("writeback")  # 提升补全，回调已捕获未运行=运行预留
        flags = p._wash_auto_flags()
        self.assertIn("一键补全", flags["prio_busy"])
        self.run_all()

    def test_prio_wait_yield_caps_and_clears(self):
        p = self.plugin
        p._prio_begin("writeback")
        started = time.monotonic()
        reason = p._prio_wait_yield("gapfill", timeout=0.05, poll=0.01)
        self.assertIn("回写轮询", reason)
        self.assertLess(time.monotonic() - started, 1.0)
        p._prio_end("writeback")
        self.assertEqual("", p._prio_wait_yield("gapfill", timeout=0.05))

    def test_api_confirm_merged_runs_once(self):
        p = self.plugin
        p._writeback = True
        ran = []
        p._confirm_transferred_job = lambda sid: ran.append(sid)
        r1 = p.api_confirm_transferred({})
        r2 = p.api_confirm_transferred({})
        self.assertTrue(r1["success"])
        self.assertTrue(r2["data"].get("merged"))
        self.run_all()
        self.assertEqual([None], ran)

    def test_api_reconcile_queued_behind_writeback(self):
        p = self.plugin
        ran = []
        p._reconcile_job = lambda: ran.append("reconcile")
        p._prio_begin("writeback")
        r1 = p.api_reconcile({})
        r2 = p.api_reconcile({})
        self.assertTrue(r1["data"].get("queued"))
        self.assertTrue(r2["data"].get("merged"))
        self.assertEqual([], ran)
        p._prio_end("writeback")
        self.run_all()
        self.assertEqual(["reconcile"], ran)

    def test_manual_snapshot_queues_trailing_when_building(self):
        p = self.plugin
        requested = []
        p._request_snapshot_refresh = lambda reason: requested.append(reason)
        self.assertTrue(p._snapshot_lock.acquire(blocking=False))
        try:
            resp = p.api_refresh_snapshot({})
        finally:
            p._snapshot_lock.release()
        self.assertTrue(resp["success"])
        self.assertTrue(resp["data"].get("queued"))
        self.assertEqual(["手动刷新显示"], requested)

    def test_wash_auto_tick_trailing_once(self):
        p = self.plugin
        calls = []
        entered = threading.Event()
        release = threading.Event()

        def fake_inner():
            calls.append(1)
            if len(calls) == 1:
                entered.set()
                release.wait(5)

        p._wash_auto_tick_inner = fake_inner
        t = threading.Thread(target=p._wash_auto_tick_once)
        t.start()
        self.assertTrue(entered.wait(5))
        p._wash_auto_tick_once()  # 运行中触发：合并排一次尾随
        p._wash_auto_tick_once()
        release.set()
        t.join(5)
        self.assertEqual(2, len(calls))

    def test_queued_collect_cancelled_by_clear_gen(self):
        p = self.plugin
        ran = []
        p._gapfill_collect_job = lambda: ran.append("gapfill")
        self.assertTrue(p._claim_collect("gapfill"))
        gen = p._table_gen("gapfill")
        p._bump_table_gen("gapfill")  # 排队期间清空
        p._gapfill_collect_job_claimed(gen)
        self.assertEqual([], ran)
        self.assertFalse(p._gapfill_collect_claimed)

        p._wash_collect_job_inner = lambda: ran.append("wash")
        self.assertTrue(p._claim_collect("wash"))
        gen = p._table_gen("wash")
        p._bump_table_gen("wash")
        p._wash_collect_job(gen)
        self.assertEqual([], ran)
        self.assertFalse(p._wash_collect_claimed)

    def test_entry_wiring_in_source(self):
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            src = fh.read()
        import re
        self.assertGreaterEqual(
            len(re.findall(r'_prio_dispatch\(\s*"gapfill"', src)), 2)
        self.assertGreaterEqual(
            len(re.findall(r'_prio_dispatch\(\s*"wash"', src)), 2)
        self.assertIn('_prio_dispatch("emby_verify"', src)
        self.assertIn("_request_writeback(sid, manual=True)", src)
        self.assertIn("_request_writeback(sid)", src)
        self.assertIn("_request_reconcile(manual=True)", src)
        self.assertIn('_prio_wait_yield("gapfill")', src)
        self.assertIn('_prio_wait_yield("wash")', src)
        self.assertIn('_prio_yield_reason("wash_auto")', src)
        # 版本号不在本任务改动范围（由前端子任务升版）
        self.assertTrue(os.path.exists(PLUGIN_PATH))


if __name__ == "__main__":
    unittest.main()
