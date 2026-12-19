# -*- coding: utf-8 -*-
"""2.5.66 转存待定（哥哥 2026-12-20 批准）回归测试。

覆盖：提交进 P 登记、整理成功解除、失败终局解除释放、2 小时超时解除
（含未识别）、剧集部分集未提交集继续补缺、暂停不覆盖、重复发现不刷事件。
多来源仲裁在订阅助手 tests/test_transfer_pending_105.py 覆盖。
"""
import pathlib
import time
import types
import unittest

from _harness import load_plugin, new_plugin

MOD = load_plugin()


def make_sub(sid=1, state="R", kind="tv", note=None, ep_pri=None, cp=0):
    return types.SimpleNamespace(
        id=sid, name="测试剧" if kind == "tv" else "测试电影",
        state=state, type="电视剧" if kind == "tv" else "电影",
        season=1, note=list(note or []),
        episode_priority=dict(ep_pri or {}), current_priority=cp,
        media_source="themoviedb", media_id="12345", year="2026",
        poster="")


class TransferPending2566Test(unittest.TestCase):
    def setUp(self):
        self.plugin = new_plugin(MOD)
        self.sub = make_sub()
        self.events = []
        self.notifies = []
        self.updates = []
        self.plugin._get_subscribe = lambda sid: self.sub
        self.plugin._transfer_pending_send_event = (
            lambda action, sid, eps, at, via, reason:
            self.events.append((action, sid, list(eps), via, reason)) or True)
        self.plugin._notify = (
            lambda title, text, image="", category="", **kw:
            self.notifies.append((title, text, category)) or True)
        self.plugin._notify_poster = lambda *a, **kw: ""
        self.plugin._tp_update_subscribe = (
            lambda sid, payload: self.updates.append((sid, payload)) or True)
        self.plugin._hold_release = lambda *a, **kw: {"released": 0}

    def test_submit_marks_pending_and_records_eps(self):
        ok = self.plugin._transfer_pending_mark(
            1, [3, 4], False, "测试剧", "补全转存提交", priority=90, season=1)
        self.assertTrue(ok)
        self.assertEqual(self.events[0][0], "transfer_pending_mark")
        self.assertEqual(self.events[0][2], [3, 4])
        self.assertEqual(self.plugin._transfer_pending_eps(1), {3, 4})
        record = self.plugin._data["transfer_pending"]["1"]
        self.assertEqual(record["batches"][0]["eps"], [3, 4])
        self.assertGreater(record["batches"][0]["submitted_at"], 0)

    def test_partial_eps_unsubmitted_stay_inflight_free(self):
        # 部分集只锁已提交集：inflight 只含已提交，未提交缺集继续补。
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交", season=1)
        inflight = self.plugin._gapfill_inflight_eps(self.sub)
        self.assertIn(3, inflight)
        missing = [e for e in [1, 2, 3, 4, 5] if e not in inflight]
        self.assertEqual(missing, [1, 2, 4, 5])

    def test_organize_success_clears_partial_then_all(self):
        self.plugin._transfer_pending_mark(
            1, [3, 4], False, "测试剧", "补全转存提交", season=1)
        self.events.clear()
        # 部分集整理成功：只解除该集，不发整部解除事件，剩余继续待定。
        self.assertTrue(self.plugin._transfer_pending_clear(
            1, [3], reason="整理成功"))
        self.assertEqual(self.events, [])
        self.assertEqual(self.plugin._transfer_pending_eps(1), {4})
        # 剩余集整理成功：整部解除事件。
        self.assertTrue(self.plugin._transfer_pending_clear(
            1, [4], reason="整理成功"))
        self.assertEqual(self.events[0][0], "transfer_pending_clear")
        self.assertEqual(self.plugin._transfer_pending_eps(1), set())

    def test_failure_terminal_releases_written_movie(self):
        # 电影失败终局：note[1]/current_priority 释放回提交前（电影回收补齐）。
        self.sub = make_sub(kind="movie", note=[], cp=0)
        self.plugin._transfer_pending_mark(
            1, [1], True, "测试电影", "补全转存提交", priority=100)
        # 模拟提交后写下载事实。
        self.sub.note = [1]
        self.sub.current_priority = 100
        self.assertTrue(self.plugin._transfer_pending_clear_for_tmdb(
            12345, "整理失败（智能整理3次仍失败）"))
        self.assertEqual(self.events[-1][0], "transfer_pending_clear")
        payload = self.updates[-1][1]
        self.assertEqual(payload.get("note"), [])
        self.assertEqual(payload.get("current_priority"), 0)

    def test_failure_terminal_keeps_wash_prev(self):
        # 洗版失败：prev 已有 note/cp 不误删，只回退到洗版前档位。
        self.sub = make_sub(kind="movie", note=[1], cp=84)
        self.plugin._transfer_pending_mark(
            1, [1], True, "测试电影", "一键洗版转存", priority=100)
        self.sub.current_priority = 100
        self.plugin._transfer_pending_clear(
            1, [1], reason="整理失败需人工", release_written=True)
        payload = self.updates[-1][1]
        self.assertNotIn("note", payload)
        self.assertEqual(payload.get("current_priority"), 84)

    def test_timeout_two_hours_clears_and_notifies(self):
        # 未识别（整理成功复核为空）同样 2 小时超时解除 + 通知动作第一行。
        past = time.time() - 2 * 3600 - 60
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交",
            submitted_at=past, season=1)
        self.sub.note = [3]
        self.sub.episode_priority = {"3": 90}
        self.plugin._ttd_organized = lambda *a, **kw: {}
        self.events.clear()
        summary = self.plugin._transfer_pending_tick()
        self.assertEqual(summary["timeout"], 1)
        self.assertEqual(self.events[-1][0], "transfer_pending_clear")
        self.assertEqual(self.plugin._transfer_pending_eps(1), set())
        self.assertTrue(self.notifies)
        self.assertTrue(self.notifies[-1][0].startswith("⚠️ 转存待入库超时"))
        payload = self.updates[-1][1]
        self.assertEqual(payload.get("note"), [])

    def test_timeout_not_reached_keeps_pending(self):
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交",
            submitted_at=time.time() - 3600, season=1)
        self.plugin._ttd_organized = lambda *a, **kw: {}
        summary = self.plugin._transfer_pending_tick()
        self.assertEqual(summary["timeout"], 0)
        self.assertEqual(self.plugin._transfer_pending_eps(1), {3})

    def test_tick_organized_success_clears_before_timeout(self):
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交",
            submitted_at=time.time() - 3600, season=1)
        self.plugin._ttd_organized = lambda *a, **kw: {(1, 3): {"id": 1}}
        summary = self.plugin._transfer_pending_tick()
        self.assertEqual(summary["cleared"], 1)
        self.assertEqual(self.plugin._transfer_pending_eps(1), set())
        self.assertEqual(self.notifies, [])

    def test_paused_subscribe_not_overridden(self):
        self.sub.state = "S"
        self.assertTrue(self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交", season=1))
        self.assertEqual(self.events, [])
        self.assertEqual(self.plugin._transfer_pending_eps(1), {3})

    def test_duplicate_discovery_no_event_spam(self):
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交", season=1)
        self.sub.state = "P"
        self.events.clear()
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "监控/主动转存发现", season=1)
        self.assertEqual(self.events, [])
        record = self.plugin._data["transfer_pending"]["1"]
        self.assertEqual(len(record["batches"]), 1)

    def test_reassert_when_event_lost(self):
        past = time.time() - 600
        self.plugin._transfer_pending_mark(
            1, [3], False, "测试剧", "补全转存提交",
            submitted_at=past, season=1)
        record = self.plugin._data["transfer_pending"]["1"]
        record["last_assert_at"] = past
        record["last_success_check_at"] = time.time()
        self.events.clear()
        summary = self.plugin._transfer_pending_tick()
        self.assertEqual(summary["reasserted"], 1)
        self.assertEqual(self.events[0][0], "transfer_pending_mark")

    def test_submit_and_clear_hooks_present(self):
        text = (pathlib.Path(__file__).resolve().parent.parent
                / "__init__.py").read_text(encoding="utf-8")
        for needle in (
            '"一键洗版转存" if ctx.get("purpose") == "wash"',
            '"电影一次性搜索转存"',
            '"监控选片转存"',
            '"监控/主动转存发现"',
            '"回写收养已转存未整理"',
            'self._transfer_pending_tick()',
            '"整理失败（智能整理3次仍失败）"',
            '"整理失败需人工"',
            'TRANSFER_PENDING_TIMEOUT = 2 * 3600',
        ):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
