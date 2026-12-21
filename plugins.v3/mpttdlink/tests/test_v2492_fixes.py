# -*- coding: utf-8 -*-
"""MpTtdLink v2.4.92 专项回归单测。

覆盖三轮深度审查落地的全部关键修复：
1. _title_seasons：DTS5.1 / Atmos7.1 / Opus2.0 / AVS3 / FPS60 不误判为季号
2. _title_year_mismatch：片名含年份（Blade Runner 2049 / 2012 / 衡阳1944）容差放行
3. _gapfill_inflight_eps：读取 ttd_holds 真实字段 ep（兼容 eps）+ 严格读防误判
4. _apply_start_episode_default：start_ep_back=0 生效不回退 3
5. _gapfill_auto_select：合集 1 集大包 >2GB 拦截、MP 兜底 >=1080p/WEB-DL+、TMDB alt_titles
6. _evaluate_candidate：与 _wash_is_upgrade 对齐（降级守卫、30% 体积门槛、未知片源守卫）
7. _sync_whitelist：(media_type, tmdb_id) 复合键不互相覆盖
8. _link_deleted：同剧多季删单季保留共享 TTD 订阅与未删季账本，且立即异步触发白名单同步
9. _wash_execute_inner：方案 A（原选渠道剔空自动降级跳过，不切付费）+ 保留原跳过项
10. _erotic_verdict：TMDB keywords 失败不永久写死非情色缓存
11. _wash_auto_rest：手动暂停 _wash_pause 立即中止休息
12. _confirm_movie_priority：电影遵循 A∧B，未经 B 侧整理确认不回写
"""
import time
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

mod = load_plugin()
P = mod.MpTtdLink


class V2492FixesTest(unittest.TestCase):
    def test_title_seasons_ignores_audio_codec_and_fps(self):
        self.assertEqual(P._title_seasons("Show.2024.2160p.WEB-DL.DTS5.1.H265"), set())
        self.assertEqual(P._title_seasons("Movie.2025.Atmos7.1.TrueHD.Opus2.0"), set())
        self.assertEqual(P._title_seasons("Clip.AVS3.60fps.FPS60.10bit.HDR"), set())
        self.assertEqual(P._title_seasons("Show.S02E01.DTS5.1.2160p"), {2})
        self.assertEqual(P._title_seasons("Show.S1-S3.Complete.Atmos7.1"), {1, 2, 3})
        self.assertEqual(P._title_seasons("测试剧 第2季 全集 DTS5.1"), {2})

    def test_title_year_mismatch_handles_year_in_title(self):
        # 片名自带历史/未来年份，但同时含正确上映年份 -> 不判错配
        self.assertFalse(P._title_year_mismatch("Blade.Runner.2049.2017.2160p.REMUX", 2017))
        self.assertFalse(P._title_year_mismatch("2012.2009.1080p.BluRay", 2009))
        self.assertFalse(P._title_year_mismatch("衡阳1944 (2025) 2160p WEB-DL", 2025))
        # ±1 年容差
        self.assertFalse(P._title_year_mismatch("Show.2024.2160p", 2025))
        # 确实错配
        self.assertTrue(P._title_year_mismatch("Show.2018.2160p", 2025))
        self.assertTrue(P._title_year_mismatch("2012.2015.1080p", 2009))

    def test_gapfill_inflight_reads_real_ep_field_and_strict(self):
        plugin = new_plugin(mod)
        plugin._data["ttd_holds"] = {
            "101:5": {"sid": 101, "ep": 5, "expires_at": time.time() + 3600},
            "101:pack": {"sid": 101, "eps": [7, 8], "expires_at": time.time() + 3600},
            "101:old": {"sid": 101, "ep": 9, "expires_at": time.time() - 10},
            "202:1": {"sid": 202, "ep": 1, "expires_at": time.time() + 3600},
        }
        sub = SimpleNamespace(id=101, season=1)
        eps = plugin._gapfill_inflight_eps(sub)
        self.assertEqual(eps, {5, 7, 8})

    def test_start_ep_back_zero_respected(self):
        plugin = new_plugin(mod)
        plugin._start_ep_auto = True
        plugin._start_ep_back = 0
        plugin._tmdb_aired_info = lambda sub: {"known": True, "max_aired": 20}
        updated = {}

        class FakeOper:
            def update(self, sid, payload):
                updated["sid"] = sid
                updated["payload"] = payload

        old_op = mod.SubscribeOper
        mod.SubscribeOper = FakeOper
        try:
            sub = SimpleNamespace(
                id=12, type="电视剧", tmdbid=12345, season=1,
                start_episode=None, lack_episode=None, total_episode=24, name="测试剧")
            plugin._apply_start_episode_default(sub)
        finally:
            mod.SubscribeOper = old_op
        self.assertEqual(updated["payload"]["start_episode"], 20)

    def test_gapfill_auto_select_guards_and_alt_titles(self):
        # 1) 合集大包只补 1 集但体积 50GB -> 超 2GB/集拦截
        big_pack = {
            "source_title": "Breaking Bad S01 2008 2160p WEB-DL",
            "slug": "bb-pack",
            "covers": [1],
            "pack_begin": 1,
            "pack_end": 10,
            "ep_count": 10,
            "size_bytes": 50 * 1024 ** 3,
            "rank": 2160,
            "src_tier": 4,
            "quality": "WEB-DL",
            "points": 0,
            "year_status": "known",
            "season_status": "known",
            "explicit_span": True,
        }
        res = P._gapfill_auto_select(
            [], [big_pack], [1], "绝命毒师", "tv", 100,
            alt_titles=["Breaking Bad"])
        self.assertEqual(res["selected"], [])
        self.assertEqual(res["leftover_eps"], [1])
        self.assertIn("包均超约2GB/集", res["reasons"])

        # 2) 单集合理大小 + 仅匹配 TMDB 英文别名 -> 通过
        good_ep = {
            "source_title": "Breaking.Bad.S01E01.2008.1080p.WEB-DL",
            "slug": "bb-e01",
            "covers": [1],
            "ep_count": 1,
            "size_bytes": int(1.5 * 1024 ** 3),
            "rank": 1080,
            "src_tier": 4,
            "quality": "WEB-DL",
            "points": 0,
            "year_status": "known",
            "season_status": "known",
            "explicit_span": True,
        }
        res2 = P._gapfill_auto_select(
            [], [good_ep], [1], "绝命毒师", "tv", 100,
            alt_titles=["Breaking Bad"])
        self.assertEqual(len(res2["selected"]), 1)
        self.assertEqual(res2["leftover_eps"], [])

        # 3) MP 兜底低于 1080p/WEB-DL -> 拦截
        low_mp = {
            "title": "绝命毒师 S01E01 2008 720p HDTV",
            "enclosure": "https://example.invalid/bb.torrent",
            "covers": [1],
            "pack_begin": 1,
            "ep_count": 1,
            "size_bytes": int(0.8 * 1024 ** 3),
            "rank": 720,
            "src_tier": 2,
            "quality": "HDTV",
            "year_status": "known",
            "season_status": "known",
            "explicit_span": True,
        }
        res3 = P._gapfill_auto_select([low_mp], [], [1], "绝命毒师", "tv", 100)
        self.assertEqual(res3["selected"], [])
        self.assertEqual(res3["leftover_eps"], [1])
        self.assertIn("低于质量底线（1080p/WEB-DL）", res3["reasons"])

    def test_evaluate_candidate_aligned_with_wash_guards(self):
        # 1) 分辨率降级即使 mp_pri 更高也拒绝
        mp_cur = {
            "state": "present_known", "mp_pri": 90,
            "rank": 2160, "quality": "WEB-DL", "dyn_tier": 2,
            "high_bitrate": False, "size_bytes": 5_000_000_000,
        }
        cand_down = {
            "points_known": True, "points": 5, "is_unlocked": False,
            "mp_pri": 95, "rank": 1080, "quality": "WEB-DL", "dyn_tier": 2,
            "high_bitrate": False, "size_bytes": 6_000_000_000,
        }
        dec, _ = P._evaluate_candidate(mp_cur, cand_down)
        self.assertEqual(dec, "skip")

        # 2) 同档体积增幅不足 30% -> 拒绝
        cand_small = {
            "points_known": True, "points": 0, "is_unlocked": False,
            "mp_pri": 90, "rank": 2160, "quality": "WEB-DL", "dyn_tier": 2,
            "high_bitrate": False, "size_bytes": int(5_000_000_000 * 1.15),
        }
        dec2, _ = P._evaluate_candidate(mp_cur, cand_small)
        self.assertEqual(dec2, "skip")

        # 3) 现有片源未知 -> WEB-DL 不算提升
        mp_unk = {
            "state": "present_known", "mp_pri": 90,
            "rank": 2160, "quality": "", "dyn_tier": 1,
            "high_bitrate": False, "size_bytes": 5_000_000_000,
        }
        cand_webdl = {
            "points_known": True, "points": 4, "is_unlocked": False,
            "mp_pri": 96, "rank": 2160, "quality": "WEB-DL", "dyn_tier": 1,
            "high_bitrate": False, "size_bytes": 5_200_000_000,
        }
        dec3, _ = P._evaluate_candidate(mp_unk, cand_webdl)
        self.assertEqual(dec3, "skip")

    def test_sync_whitelist_composite_key_no_collision(self):
        plugin = new_plugin(mod)
        plugin._whitelist_sync = True
        posted = []
        deleted = []

        def fake_req(method, path, json=None, timeout=None):
            if method == "GET" and "/whitelist" in path:
                # 现有白名单里已有同 tmdb_id=999 的 movie 和 tv
                return True, 200, {
                    "items": [
                        {"id": 1, "tmdb_id": 999, "media_type": "movie", "title": "同名电影"},
                        {"id": 2, "tmdb_id": 999, "media_type": "tv", "title": "同名剧集"},
                    ]
                }
            if method == "POST":
                posted.append(json)
                return True, 200, {"ok": True}
            if method == "DELETE":
                deleted.append(path)
                return True, 200, {"ok": True}
            return True, 200, {}

        plugin._ttd_request = fake_req
        subs = [
            SimpleNamespace(id=1, name="同名电影", type="电影", media_source="themoviedb", media_id="999", tmdbid=999, state="R"),
            SimpleNamespace(id=2, name="同名剧集", type="电视剧", media_source="themoviedb", media_id="999", tmdbid=999, state="R"),
        ]
        plugin._sync_whitelist(subscribes=subs)
        self.assertGreaterEqual(len(posted), 1)
        keys = {(r.get("media_type"), str(r.get("tmdb_id")))
                for r in (posted[0].get("rules") or [])}
        self.assertEqual(keys, {("movie", "999"), ("tv", "999")},
                         "同 TMDB ID 的电影与剧集必须按复合键同时保留、互不覆盖")

    def test_link_deleted_preserves_shared_ttd_for_multi_season_and_syncs_whitelist(self):
        plugin = new_plugin(mod)
        plugin._enabled = True
        plugin._whitelist_sync = True
        plugin._data["links"] = {
            "101": {"ttd_id": 500, "tmdb_id": 888, "title": "多季剧", "season": 1},
            "102": {"ttd_id": 500, "tmdb_id": 888, "title": "多季剧", "season": 2},
        }
        ttd_deletes = []
        plugin._ttd_request = lambda m, p, **kw: (ttd_deletes.append((m, p)) or (True, 200, {}))
        ledger_unlinked = []
        plugin._ledger_mark_unlinked = lambda tid: ledger_unlinked.append(tid)
        bg_calls = []
        plugin._start_background = lambda fn, *a, **k: bg_calls.append(fn.__name__)
        old_op = mod.SubscribeOper
        mod.SubscribeOper = lambda: SimpleNamespace(list=lambda: [
            SimpleNamespace(id=102, tmdbid=888, type="电视剧", season=2, state="R")
        ])
        try:
            plugin._link_deleted(101, {"title": "多季剧"})
        finally:
            mod.SubscribeOper = old_op
        # 2.5.33 起取消联动前有只读 GET 候选快照，只断言无删除请求
        self.assertEqual([r for r in ttd_deletes if r[0] == "DELETE"], [],
                         "另一季仍在订阅，不应删共享 TTD 订阅")
        self.assertEqual(ledger_unlinked, [], "另一季仍在订阅，不应把整剧账本标未联动")
        self.assertIn("_sync_whitelist", bg_calls)
        self.assertNotIn("101", plugin._data["links"])
        self.assertIn("102", plugin._data["links"])

    def test_wash_execute_plan_a_no_silent_switch_to_paid_and_keeps_skipped(self):
        plugin = new_plugin(mod)
        # 构造两条候选：k1 选了 mp（但在 sanitize 后 mp 被剔空，ttd 有付费 8 分）
        # k2 选了 skip（应原样保留在 wash_plans）
        p1 = {
            "key": "1001:1:tv", "tmdb_id": 1001, "season": 1, "kind": "tv",
            "title": "剧一", "recommended": "mp",
            "mp_plan": {"covered_count": 1, "total_points": 0, "total_size_bytes": 100,
                        "resources": [{"covers": [1], "title": "bad"}]},
            "ttd_plan": {"covered_count": 1, "total_points": 8, "total_size_bytes": 100,
                         "resources": [{"covers": [1], "source_title": "paid", "points": 8}]},
        }
        p2 = {
            "key": "1002:1:tv", "tmdb_id": 1002, "season": 1, "kind": "tv",
            "title": "剧二", "recommended": "skip",
            "mp_plan": {"covered_count": 1, "total_points": 0, "total_size_bytes": 100, "resources": []},
            "ttd_plan": {"covered_count": 0, "total_points": 0, "total_size_bytes": 0, "resources": []},
        }
        plugin._save_candidate_plans("wash", [p1, p2])
        plugin._data["wash_choices"] = {"1001:1:tv": "mp", "1002:1:tv": "skip"}
        plugin._data["wash_protected"] = []
        plugin._data["wash_manual_choices"] = []

        # 模拟 sanitize 后 p1 的 mp_plan 被清空、仅剩付费 ttd_plan
        def fake_sanitize(plans, protected=None, manual=None, choices=None):
            s1 = dict(p1)
            s1["mp_plan"] = {"covered_count": 0, "total_points": 0, "total_size_bytes": 0, "resources": []}
            s1["recommended"] = "ttd"
            return [s1, dict(p2)]

        plugin._wash_sanitize_plans = fake_sanitize
        exec_calls = []
        plugin._gapfill_execute_resources = lambda *a, **k: exec_calls.append(a) or {
            "ok_eps": [], "points": 0, "errors": [], "failed": False}

        plugin._wash_execute_inner()
        self.assertEqual(exec_calls, [], "方案 A：原选 mp 被剔空，绝不擅自切换到付费 ttd")
        notice_msg = (plugin._last_action_notice or {}).get("message") or ""
        self.assertIn("自动跳过 1 部", notice_msg)
        # 两条候选都还在 wash_plans（未执行，不丢失）
        saved_keys = sorted(p["key"] for p in plugin._load_candidate_plans("wash"))
        self.assertEqual(saved_keys, ["1001:1:tv", "1002:1:tv"])

    def test_erotic_verdict_keywords_failure_not_cached_forever(self):
        import sys
        import types
        plugin = new_plugin(mod)
        plugin._data["wash_erotic_cache"] = {}
        plugin._tmdb_raw_info = lambda tid, kind: {"adult": False, "genres": []}
        kw_state = {"calls": 0}

        class FakeMovie:
            def keywords(self, tid):
                kw_state["calls"] += 1
                if kw_state["calls"] == 1:
                    raise RuntimeError("tmdb timeout")
                return [{"name": "softcore"}]

        class FakeTmdbApi:
            movie = FakeMovie()

        fake_mod = types.ModuleType("app.modules.themoviedb.tmdbapi")
        fake_mod.TmdbApi = FakeTmdbApi
        orig_mods = {k: sys.modules.get(k) for k in (
            "app", "app.modules", "app.modules.themoviedb", "app.modules.themoviedb.tmdbapi")}
        for k in ("app", "app.modules", "app.modules.themoviedb"):
            if k not in sys.modules:
                m_pkg = types.ModuleType(k)
                m_pkg.__path__ = []
                sys.modules[k] = m_pkg
        sys.modules["app.modules.themoviedb.tmdbapi"] = fake_mod
        try:
            self.assertFalse(plugin._erotic_verdict(77777, "movie"))
            self.assertNotIn("movie:77777", plugin._erotic_cache(),
                             "keywords 失败不得永久写死 erotic=False 进持久化缓存")
            # 清掉短时内存负缓存后重试，应命中情色
            plugin._erotic_neg_cache = {}
            self.assertTrue(plugin._erotic_verdict(77777, "movie"))
            self.assertTrue(plugin._erotic_cache()["movie:77777"]["erotic"])
            t = getattr(plugin, "_erotic_flush_timer", None)
            if t is not None:
                t.cancel()
        finally:
            for k, v in orig_mods.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v

    def test_wash_auto_rest_stops_immediately_on_manual_pause(self):
        plugin = new_plugin(mod)
        old_rest = mod.SCAN_BATCH_REST_SECONDS
        mod.SCAN_BATCH_REST_SECONDS = 15
        try:
            plugin._wash_pause = True
            t0 = time.monotonic()
            reason = plugin._wash_auto_rest({"scanned": [], "total": 10})
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 2.0)
            self.assertIn("暂停", reason)
        finally:
            mod.SCAN_BATCH_REST_SECONDS = old_rest

    def test_confirm_movie_priority_requires_b_side_organize(self):
        plugin = new_plugin(mod)
        plugin._ledger_enabled = False
        plugin._writeback = True
        plugin._ttd_candidates = lambda ttd_id: [{
            "status": "transferred",
            "transferred_at": "2026-12-13T10:00:00Z",
            "candidate": {
                "title": "Movie.2025.2160p.WEB-DL",
                "resolution_rank": 2160,
                "size_bytes": 10_000_000_000,
                "_subscription": {
                    "decision": {"action": "transferred", "transfer": {"success": True}},
                },
            },
        }]
        plugin._mp_priority = lambda sub, ep, cand: 96
        b_checked = []
        plugin._ttd_movie_organized = lambda tid, title: (b_checked.append((tid, title)) or False)
        sub = SimpleNamespace(
            id=55, name="测试电影", type="电影",
            media_source="themoviedb", media_id="5555", tmdbid=5555,
            best_version=1, current_priority=0, note=[])
        link = {"ttd_id": 900, "tmdb_id": 5555, "title": "测试电影"}
        res = plugin._confirm_movie_priority(55, link, sub, "测试电影")
        self.assertEqual(b_checked, [(5555, "测试电影")])
        self.assertEqual(res["written"], 0)
        self.assertGreaterEqual(res["skipped"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
