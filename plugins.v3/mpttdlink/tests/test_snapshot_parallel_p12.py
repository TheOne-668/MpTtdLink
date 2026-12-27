# -*- coding: utf-8 -*-
"""P1-2 快照构建并行化回归测试（v2.3.15）。

证明三件事：
1. 一致性：同一 fixture 输入下，并行版快照与串行版逐项一致
   （除 generated_at / duration_sec / fetched_at 三个时间字段）。
2. 降级：任一读源超时/报错时快照仍能完成（partial + errors，不中断整轮）。
3. 安全：并行任务里不写任何共享状态（plugindata 读写只发生在主线程）。

夹具为合成小规模数据（3 部剧：2 电视剧 + 1 电影），覆盖 candidates、
整理历史（3 路 + 跨查询去重）、频道监控（过滤/已转存）、订阅事件失败、
Emby light 查询与 TMDB 已播；大规模真实数据对比见 measure_p12.py。
"""
import copy
import os
import threading
import time
import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from _harness import load_plugin, new_plugin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG_PATH = os.path.join(ROOT, "__init__.py.orig")
NEW_PATH = os.path.join(ROOT, "__init__.py")
SLEEP = 0.005  # 每调用模拟延迟：足够让线程真正重叠，又保持单测快

TODAY = "2026-12-10"

SHOWS = [
    {"sid": 11, "title": "剧甲", "tmdb_id": 1001, "season": 1, "ttd_id": 1,
     "state": "R", "total": 12, "start": 1, "max_aired": 10,
     "have_list": [1, 2, 3], "emby_missing_list": [5], "kind": "tv"},
    {"sid": 22, "title": "剧乙", "tmdb_id": 1002, "season": 1, "ttd_id": 2,
     "state": "S", "total": 8, "start": 1, "max_aired": 8,
     "have_list": [1, 2], "emby_missing_list": [], "kind": "tv"},
    {"sid": 33, "title": "电影丙", "tmdb_id": 1003, "season": 1, "ttd_id": 3,
     "state": "R", "total": 0, "start": 1, "max_aired": 0,
     "have_list": [], "emby_missing_list": [], "kind": "movie"},
]


class FakeTransport:
    """桩版 _ttd_request：按 URL 路由返回夹具数据，每调用 sleep 模拟延迟。"""

    def __init__(self, fail=None):
        # fail: {(category, key): mode}，mode 为 "error"（返回失败）或 "raise"（抛错）
        self.fail = fail or {}
        self.calls = []

    def _maybe_fail(self, category, key=""):
        mode = self.fail.get((category, key)) or self.fail.get((category, ""))
        if mode == "raise":
            raise RuntimeError(f"fake {category} boom")
        if mode == "error":
            return True
        return False

    def _org_rec(self, show, ep, status, source, rid):
        return {
            "id": rid, "tmdb_id": show["tmdb_id"], "season_num": 1,
            "episode_num": ep, "status": status, "source": source,
            "file_name": f"{show['title']}.S01E{ep:02d}.1080p.WEB-DL.mkv",
            "event_time": f"{TODAY}T02:00:00Z", "created_at": f"{TODAY}T02:00:00Z",
            "title": show["title"], "message": "", "file_size": 1500000000,
        }

    def _cand(self, show, ep):
        return {
            "status": "transferred", "transferred_at": f"{TODAY} 10:00:00",
            "first_seen_at": f"{TODAY} 09:00:00", "item_key": f"ck-{show['ttd_id']}-{ep}",
            "candidate": {
                "episode": {"episode_num": ep, "season_num": 1},
                "resolution_rank": "1080p", "quality": "WEB-DL", "source": "115",
                "size": "1.5GB", "is_unlocked": False, "unlock_points": 0,
                "points_known": True, "dolby_vision": False,
                "technical_tags": [], "resource_specs": {},
                "_subscription": {"decision": {
                    "action": "transferred", "transfer": {"success": True}, "reason": ""}},
            },
        }

    def request(self, method, path, json=None, retries=3, timeout=10, budget=None):
        self.calls.append(path)
        time.sleep(SLEEP)
        p = urlparse(path)
        q = parse_qs(p.query)
        page = int((q.get("page") or ["1"])[0])
        if p.path == "/api/media/subscriptions" and "candidates" not in path:
            if self._maybe_fail("subs"):
                return False, 500, None
            return True, 200, [
                {"id": s["ttd_id"], "enabled": True, "status": "ok",
                 "last_checked_at": f"{TODAY}T00:00:00Z",
                 "next_check_at": "2026-12-10T08:00:00Z", "interval_minutes": 360}
                for s in SHOWS]
        if p.path == "/api/re0/status":
            return True, 200, {"user": {"points": 100, "checked_in_today": True,
                                        "signin_days_total": 3}}
        if p.path == "/api/media/settings":
            return True, 200, {"data": {"max_points": 10, "media_transfer_targets": {
                "115": {"configured": True}}}}
        if p.path == "/api/media/subscriptions/candidates":
            ttd_id = int((q.get("subscription_id") or ["0"])[0])
            if self._maybe_fail("cand", ttd_id):
                return False, 500, None
            show = next((s for s in SHOWS if s["ttd_id"] == ttd_id), None)
            if show is None or show["kind"] == "movie":
                return True, 200, []
            return True, 200, [self._cand(show, 1), self._cand(show, 2)]
        if p.path == "/api/organize-history":
            source = (q.get("source") or [""])[0]
            keyword = (q.get("keyword") or [None])[0]
            status_f = (q.get("status") or [None])[0]
            if keyword is not None:
                if self._maybe_fail("org_show", keyword):
                    return False, 500, None
                show = next((s for s in SHOWS if s["title"] == keyword), None)
                if show is None:
                    return True, 200, {"total_pages": 1, "records": []}
                if page >= 2:
                    return True, 200, {"total_pages": 2, "records": [
                        self._org_rec(show, 1, "success", source,
                                      f"org-{show['sid']}-{source}-last")]}
                recs = [self._org_rec(show, (i % 5) + 1, "success", source,
                                      f"org-{show['sid']}-{source}-{page}-{i}")
                        for i in range(100)]
                # 一条非媒体扩展名（应被过滤）、一条 tmdb 不匹配（应被过滤）
                recs[0] = dict(recs[0], file_name="notes.txt")
                recs[1] = dict(recs[1], tmdb_id=999999)
                return True, 200, {"total_pages": 2, "records": recs}
            if self._maybe_fail("org_cloud", source + ("|failed" if status_f else "")):
                return False, 500, None
            if page >= 3:
                show = SHOWS[0]
                return True, 200, {"total_pages": 3, "records": [
                    self._org_rec(show, 1, "failed" if status_f else "success",
                                  source, f"cloud-{source}-last-{status_f}")]}
            recs = []
            for i in range(100):
                show = SHOWS[(page * 100 + i) % 2]  # 只在两部电视剧间分布
                st = "failed" if status_f else "success"
                rid = f"cloud-{source}-{page}-{i}-{status_f}"
                if status_f and i < 2:
                    rid = f"cloud-115网盘-{page}-{i}-None"  # 与首个查询同一条记录
                    st = "failed"
                elif not status_f and i < 2:
                    st = "failed"  # 首个查询里这 2 条本身就是 failed
                recs.append(self._org_rec(show, (i % 9) + 1, st, source, rid))
            return True, 200, {"total_pages": 3, "records": recs}
        if p.path == "/api/transfer-history":
            if self._maybe_fail("th"):
                return False, 500, None
            if page >= 2:
                return True, 200, {"total_pages": 2, "records": []}
            recs = []
            for i in range(100):
                show = SHOWS[i % 2]
                if i % 10 == 0:
                    recs.append({
                        "id": f"th-{i}", "transfer_time": f"{TODAY} 11:{i % 60:02d}:00",
                        "date": TODAY, "transfer_status": "过滤",
                        "transfer_result": f"{show['title']} (2024) S01E{(i % 9) + 1} 1080p",
                        "title": f"{show['title']} (2024) S01E{(i % 9) + 1}",
                        "channel": "115频道监控", "source": "115网盘"})
                else:
                    recs.append({
                        "id": f"th-{i}", "transfer_time": f"{TODAY} 11:{i % 60:02d}:00",
                        "date": TODAY, "transfer_status": "已转存",
                        "transfer_result": f"{show['title']} (2024) S01E{(i % 9) + 1} 1080p",
                        "title": f"{show['title']} (2024) S01E{(i % 9) + 1}",
                        "channel": "115频道监控", "source": "115网盘"})
            return True, 200, {"total_pages": 2, "records": recs}
        if p.path == "/api/media/subscriptions/events":
            if self._maybe_fail("events"):
                return False, 500, None
            return True, 200, [
                {"id": "ev1", "event_type": "transfer_failed", "status": "failed",
                 "created_at": f"{TODAY}T01:00:00Z", "subscription_id": 1,
                 "subscription_title": "剧甲 (2024)",
                 "detail": {"scope": {"key": "S01E03"}}, "message": "转存失败：超时"},
                {"id": "ev2", "event_type": "transferred", "status": "ok",
                 "created_at": f"{TODAY}T01:00:00Z", "subscription_id": 1,
                 "subscription_title": "剧甲 (2024)",
                 "detail": {"scope": {"key": "S01E01"}}, "message": "ok"},
            ]
        return False, 404, None


def make_plugin(module, fail=None):
    plugin = new_plugin(module)
    ft = FakeTransport(fail)
    plugin._ttd_request = ft.request
    plugin._data = {
        "links": {str(s["sid"]): {"ttd_id": s["ttd_id"], "title": s["title"]}
                  for s in SHOWS},
        "confirmed": {},
        "selection_decisions": [],
        "selection_audit": {},
        "selection_waste_audit": {},
        "writeback_daily": {"date": TODAY, "written": 0, "rounds": 0},
        "last_status": "",
        "re0_signin_tracker": {"last_date": TODAY, "last_checked_in": True,
                               "last_points": 100, "last_spent_total": 0,
                               "earned_date": "", "today_earned": None},
        "selection_spent": {"date": TODAY, "total": 0, "transfers": []},
    }
    subs = {}
    for s in SHOWS:
        subs[s["sid"]] = SimpleNamespace(
            id=s["sid"], name=s["title"], season=s["season"],
            total_episode=s["total"], start_episode=s["start"], state=s["state"],
            note=list(s["have_list"]), poster="", year=None,
            type="电影" if s["kind"] == "movie" else "电视剧",
            media_source="themoviedb", media_id=s["tmdb_id"], episode_group="")

    plugin._get_subscribe = lambda sid: subs.get(int(sid))
    plugin._ledger_emby_service = lambda: SimpleNamespace(_host="", _apikey="")

    def fake_query_emby(emby, tmdb_id, season, title, year, light=False):
        time.sleep(SLEEP)
        show = next((s for s in SHOWS if s["tmdb_id"] == tmdb_id), None)
        if show is None:
            return {"status": "not_found", "episodes": set()}
        missing = set(show["emby_missing_list"])
        mx = show["max_aired"]
        return {"status": "ok",
                "episodes": {e for e in range(1, mx + 1) if e not in missing}}

    def fake_aired(subscribe):
        time.sleep(SLEEP)
        show = next((s for s in SHOWS
                     if s["tmdb_id"] == getattr(subscribe, "media_id", None)), None)
        mx = show["max_aired"] if show else 0
        return {"known": True,
                "air_dates": {str(e): "2026-06-01" for e in range(1, mx + 1)},
                "max_aired": mx, "today": TODAY}

    plugin._ledger_query_emby = fake_query_emby
    plugin._tmdb_aired_info = fake_aired
    return plugin, ft


def normalize(snap):
    s = copy.deepcopy(snap)
    s.pop("generated_at", None)
    s.pop("duration_sec", None)
    if isinstance(s.get("re0_status"), dict):
        s["re0_status"].pop("fetched_at", None)
    return s


def assert_snap_equal(testcase, a, b, path=""):
    """逐项比对两份快照（dict/list/标量递归），定位第一个差异。"""
    testcase.assertEqual(type(a), type(b), f"类型不同 @{path}: {type(a)} vs {type(b)}")
    if isinstance(a, dict):
        testcase.assertEqual(sorted(a.keys()), sorted(b.keys()), f"键不同 @{path}")
        for k in sorted(a.keys()):
            assert_snap_equal(testcase, a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        testcase.assertEqual(len(a), len(b), f"长度不同 @{path}: {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            assert_snap_equal(testcase, x, y, f"{path}[{i}]")
    else:
        testcase.assertEqual(a, b, f"值不同 @{path}: {a!r} != {b!r}")


class SnapshotParallelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 原版模块只用于一次性 A/B 比对：__init__.py.orig 存在时才加载
        # （合并进源码库后原版文件不存在，相关测试自动跳过；其余测试只用新版）。
        cls.mod_orig = None
        cls._orig_tmpdir = None
        if os.path.exists(ORIG_PATH):
            import shutil
            import tempfile
            cls._orig_tmpdir = tempfile.mkdtemp(prefix="mpttdlink-p12-orig-")
            _orig_py = os.path.join(cls._orig_tmpdir, "mpttdlink_orig.py")
            shutil.copyfile(ORIG_PATH, _orig_py)
            cls.mod_orig = load_plugin(_orig_py)
        cls.mod_new = load_plugin(NEW_PATH)

    @classmethod
    def tearDownClass(cls):
        if cls._orig_tmpdir:
            import shutil
            shutil.rmtree(cls._orig_tmpdir, ignore_errors=True)

    def _require_orig(self):
        if self.mod_orig is None:
            self.skipTest("无 __init__.py.orig（已合并），跳过串行 A/B 比对")

    def test_parallel_equals_serial(self):
        """并行版与串行版快照逐项一致（同一 fixture、同一输入）。"""
        self._require_orig()
        p_orig, _ = make_plugin(self.mod_orig)
        p_new, _ = make_plugin(self.mod_new)
        snap_orig = normalize(p_orig._build_display_snapshot())
        snap_new = normalize(p_new._build_display_snapshot())
        self.assertTrue(snap_orig.get("ok"), f"串行版快照本身失败: {snap_orig.get('errors')}")
        self.assertTrue(snap_new.get("ok"), f"并行版快照本身失败: {snap_new.get('errors')}")
        assert_snap_equal(self, snap_orig, snap_new)

    def test_parallel_faster_than_serial(self):
        """同等延迟下并行版明显快于串行版（结构回归守卫，非精确计时）。"""
        self._require_orig()
        import sys
        _self_mod = sys.modules[__name__]
        old_sleep = _self_mod.SLEEP
        _self_mod.SLEEP = 0.08
        try:
            p_orig, _ = make_plugin(self.mod_orig)
            p_new, _ = make_plugin(self.mod_new)
            t0 = time.time()
            p_orig._build_display_snapshot()
            serial_dt = time.time() - t0
            t0 = time.time()
            p_new._build_display_snapshot()
            parallel_dt = time.time() - t0
        finally:
            _self_mod.SLEEP = old_sleep
        self.assertLess(parallel_dt, serial_dt * 0.7,
                        f"并行未达预期加速：串行 {serial_dt:.1f}s，并行 {parallel_dt:.1f}s")

    def test_candidates_fail_for_one_show(self):
        """一剧 candidates 全失败：该剧按零转存降级（_ttd_candidates 自带兜底），
        快照仍完成，其余剧正常，不级联。"""
        p_new, _ = make_plugin(self.mod_new, fail={("cand", 1): "error"})
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("ok"), f"快照不应失败: {snap.get('errors')}")
        by_title = {b["title"]: b for b in snap["shows"]}
        self.assertEqual(by_title["剧甲"]["transferred_eps"], 0)
        self.assertGreater(by_title["剧乙"]["transferred_eps"], 0)

    def test_fill_show_exception_marks_partial(self):
        """单剧聚合抛错（模拟处理内未预料异常）：记 error、标 partial，
        该剧仍追加（与串行一致：失败也追加），其余剧正常。"""
        p_new, _ = make_plugin(self.mod_new)
        orig_fill = p_new._snapshot_fill_show

        def flaky_fill(b, *args, **kwargs):
            if b["sid"] == 11:
                raise RuntimeError("fake fill boom")
            return orig_fill(b, *args, **kwargs)

        p_new._snapshot_fill_show = flaky_fill
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("partial"))
        self.assertTrue(any("剧甲" in e for e in snap.get("errors", [])),
                        f"应记录剧甲聚合失败: {snap.get('errors')}")
        titles = [b["title"] for b in snap["shows"]]
        self.assertIn("剧甲", titles)
        self.assertIn("剧乙", titles)
        self.assertIn("电影丙", titles)

    def test_build_basic_exception_matches_serial(self):
        """basics 构建抛错：并行版与串行版行为一致（整轮失败、报“快照生成失败”）。"""
        self._require_orig()

        def run(module):
            plugin, _ = make_plugin(module)
            orig_bd = plugin._episode_breakdown

            def flaky_bd(sub, *args, **kwargs):
                if getattr(sub, "name", "") == "剧甲":
                    raise RuntimeError("fake breakdown boom")
                return orig_bd(sub, *args, **kwargs)

            plugin._episode_breakdown = flaky_bd
            return plugin._build_display_snapshot()

        snap_orig = run(self.mod_orig)
        snap_new = run(self.mod_new)
        for snap in (snap_orig, snap_new):
            self.assertFalse(snap.get("ok"))
            self.assertTrue(any("快照生成失败" in e for e in snap.get("errors", [])),
                            f"应报快照生成失败: {snap.get('errors')}")
        self.assertEqual(snap_orig.get("errors"), snap_new.get("errors"))

    def test_cloud_query_fails(self):
        """一路整理历史全失败：本路按空处理，快照仍完成，其余路记录仍在。"""
        p_new, _ = make_plugin(self.mod_new,
                               fail={("org_cloud", "115网盘分享|"): "error"})
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("ok") or snap.get("partial"))
        self.assertEqual(len(snap["shows"]), 3)
        self.assertGreater(snap.get("recent_transfers_total_90d") or 0, 0)  # 2.6.35 快照只留近7天，90天总数另计

    def test_mid_pagination_failure_keeps_fetched_pages(self):
        """分页中途失败：已拉到的页保留，不丢数据、不中断快照。"""
        p_new, ft = make_plugin(self.mod_new)
        orig_request = p_new._ttd_request

        def flaky(method, path, json=None, retries=3, timeout=10, budget=None):
            if "organize-history?source=" in path and "page=2" in path:
                return False, 500, None
            return orig_request(method, path, json=json, retries=retries,
                                timeout=timeout, budget=budget)

        p_new._ttd_request = flaky
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("ok") or snap.get("partial"))
        self.assertEqual(len(snap["shows"]), 3)

    def test_budget_truncation(self):
        """预算耗尽：聚合截断、标 partial、报超时错误，basics 仍完整。"""
        p_new, _ = make_plugin(self.mod_new)
        p_new._SNAPSHOT_BUDGET_SEC = 0  # 实例级覆盖：fill 开始即超预算
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("partial"))
        self.assertTrue(any("超时" in e for e in snap.get("errors", [])),
                        f"应报超时错误: {snap.get('errors')}")
        self.assertEqual(snap["shows"], [])

    def test_no_shared_writes_from_workers(self):
        """并行任务里不读写 plugindata：所有 _load_data/_save_data_safe 调用
        都发生在主线程（共享状态不进任务的运行时守卫）。"""
        p_new, _ = make_plugin(self.mod_new)
        main_ident = threading.get_ident()
        bad = []
        orig_load = p_new._load_data
        orig_save = p_new._save_data_safe

        def traced_load(key, default=None):
            if threading.get_ident() != main_ident:
                bad.append(("load", key))
            return orig_load(key, default)

        def traced_save(key, value):
            if threading.get_ident() != main_ident:
                bad.append(("save", key))
            return orig_save(key, value)

        p_new._load_data = traced_load
        p_new._save_data_safe = traced_save
        snap = p_new._build_display_snapshot()
        self.assertTrue(snap.get("ok"), f"快照失败: {snap.get('errors')}")
        self.assertEqual(bad, [], f"工作线程读写了共享状态: {bad}")

    def test_run_concurrent_order_and_errors(self):
        """_run_concurrent：按提交顺序返回；单个任务异常不影响其他任务。"""
        mod = self.mod_new
        results = mod.MpTtdLink._run_concurrent([
            lambda: time.sleep(0.03) or "first",
            lambda: 1 / 0,
            lambda: "third",
        ], max_workers=2)
        self.assertEqual([ok for ok, _ in results], [True, False, True])
        self.assertEqual(results[0][1], "first")
        self.assertIsInstance(results[1][1], ZeroDivisionError)
        self.assertEqual(results[2][1], "third")
        self.assertEqual(mod.MpTtdLink._run_concurrent([]), [])

    def test_run_concurrent_respects_max_workers(self):
        """并发数上限：同时运行任务数不超过 max_workers。"""
        mod = self.mod_new
        active = {"n": 0, "peak": 0}
        lock = threading.Lock()

        def work():
            with lock:
                active["n"] += 1
                active["peak"] = max(active["peak"], active["n"])
            time.sleep(0.02)
            with lock:
                active["n"] -= 1
            return True

        mod.MpTtdLink._run_concurrent([work] * 12, max_workers=4)
        self.assertLessEqual(active["peak"], 4)
        self.assertGreater(active["peak"], 1)


if __name__ == "__main__":
    unittest.main()
