# -*- coding: utf-8 -*-
"""Phase 2C 回归测试：通用可配策略、Emby 三阶段验真、5 阶段追踪、熔断器、统一通知与开源去硬编码校验。"""
import datetime
import os
import pathlib
import tempfile
import unittest

from _harness import load_plugin, new_plugin


class Phase2CVerifierNotifyAndConfigTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_plugin()
        cls.plugin_cls = cls.mod.MpTtdLink

    def _new_db_ledger(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        db_path = os.path.join(td.name, "p2c.sqlite3")
        db_mod = self.plugin_cls._import_v2_module("db.session")
        cl_mod = self.plugin_cls._import_v2_module("ledger.claims")
        db = db_mod.DatabaseAdapter(sqlite_path=db_path)
        return db, cl_mod.ClaimLedger(db)

    def test_re0_unknown_points_default_free_with_zero_cap_and_opt_out(self):
        ev = self.plugin_cls._import_v2_module("scoring.evaluator")
        dec = self.plugin_cls._import_v2_module("funnel.decider")
        cand = {
            "source": "re0", "provider": "115", "slug": "unk123",
            "title": "Sample.2026.2160p.WEB-DL.DV", "points_known": False,
            "is_unlocked": False, "unlock_points": 0, "size_bytes": 10 * 1024**3,
        }
        # 默认 re0_unknown_points_as_free=True：按 0 分/免费尝试，并强制服务端 max_points=0 硬顶
        res = dec.decide_missing_target(ttd_candidates=[cand], mp_candidates=[], re0_unknown_points_as_free=True)
        self.assertEqual(res["action"], "submit")
        self.assertEqual(res["tier"], 1)
        self.assertEqual(res["points"], 0)
        self.assertTrue(res["enforce_points_limit"])
        self.assertEqual(res["max_points"], 0)

        # 关闭 re0_unknown_points_as_free=False：严格跳过
        res_strict = dec.decide_missing_target(ttd_candidates=[cand], mp_candidates=[], re0_unknown_points_as_free=False)
        self.assertEqual(res_strict["action"], "none")
        self.assertTrue(ev.is_re0_unknown_points(cand, treat_as_free=False))
        self.assertFalse(ev.is_re0_unknown_points(cand, treat_as_free=True))

    def test_wash_custom_size_gain_pct_and_never_block_subtitle_or_dv_upgrade(self):
        ev = self.plugin_cls._import_v2_module("scoring.evaluator")
        cur = {"title": "Film.2026.2160p.WEB-DL.SDR.mkv", "size_bytes": 10 * 1024**3}
        # 同规格换压制组 +15%：默认 20% 门槛拦截，自定义 10% 门槛放行
        reencode_15 = {"title": "Film.2026.2160p.WEB-DL.SDR.OtherGrp.mkv", "size_bytes": int(11.5 * 1024**3)}
        ok20, msg20 = ev.compare_upgrade(cur, reencode_15, wash_min_size_gain_pct=20)
        self.assertFalse(ok20)
        self.assertIn("20%", msg20)
        ok10, _ = ev.compare_upgrade(cur, reencode_15, wash_min_size_gain_pct=10)
        self.assertTrue(ok10)

        # 仅差 0.1% 体积但补中文字幕 → 绝不被物理同文件守卫误杀！
        sub_up = {"title": "Film.2026.2160p.WEB-DL.SDR.特效中字.mkv", "has_cnsub": True, "size_bytes": int(10.01 * 1024**3)}
        ok_sub, msg_sub = ev.compare_upgrade(cur, sub_up, wash_min_size_gain_pct=30)
        self.assertTrue(ok_sub, msg_sub)
        self.assertIn("中文字幕", msg_sub)

        # 仅差 2% 体积但 SDR→杜比视界 → 不卡体积差，放行！
        dv_up = {"title": "Film.2026.2160p.WEB-DL.DoVi.mkv", "size_bytes": int(10.2 * 1024**3)}
        ok_dv, msg_dv = ev.compare_upgrade(cur, dv_up, wash_min_size_gain_pct=30)
        self.assertTrue(ok_dv, msg_dv)
        self.assertIn("杜比视界", msg_dv)

    def test_storage_stage_classifier_generic_and_conflict(self):
        vm = self.plugin_cls._import_v2_module("verifier.emby_verifier")
        clf = vm.StorageStageClassifier(
            local_prefixes="/data/local,/media",
            cloud_prefixes="/CloudNAS/115",
            strm_prefixes="/strm-lib",
            midnight_prefixes="/CloudNAS/backup",
        )
        self.assertEqual(clf.classify_path("/data/local/Movies/A.mkv"), ("LOCAL", "mp_local"))
        self.assertEqual(clf.classify_path("/CloudNAS/115/Movies/A.mkv"), ("CD2_115", "ttd115"))
        self.assertEqual(clf.classify_path("/CloudNAS/backup/Movies/A.mkv"), ("CD2_115", "midnight"))
        # 任何目录只要 .strm 扩展名即自动识别为 SHARE_STRM（零配置开箱即用）
        self.assertEqual(clf.classify_path("/any/other/dir/A.strm"), ("SHARE_STRM", "share"))

        # 2.6.19 真双源：不同版本且实文件验存在才标冲突
        clf._exists_fn = lambda p: True
        ev_res = clf.evaluate_sources([
            {"Path": "/data/local/Movies/A.1080p.BluRay.mkv", "Size": 10**10},
            {"Path": "/strm-lib/Movies/A.2160p.WEB-DL.strm", "Size": 120},
        ])
        self.assertEqual(ev_res["storage_stage"], "STRM_CONFLICT")
        self.assertTrue(ev_res["has_conflict"])

    def test_emby_verifier_three_stage_wash_baseline_and_five_stage_progression(self):
        _, ledger = self._new_db_ledger()
        vm = self.plugin_cls._import_v2_module("verifier.emby_verifier")
        verifier = vm.EmbyMediaVerifier(ledger, warn_grace_minutes=15)

        # 1) 补缺：整理 20 分钟后 Emby 仍未扫到 → VERIFY_WARN
        ok, info = ledger.try_claim(
            media_type="tv", tmdb_id=2001, season=1, episode=5, sid=12,
            purpose="gapfill", engine="ttd_115", channel="re0", owner="re0_gate",
            version_snapshot={"origin": "115 · Re0", "title": "测试剧"},
        )
        self.assertTrue(ok)
        cid = info["claim_id"]
        ledger.confirm_submitted(cid)
        ledger.mark_organized(cid, storage_stage="CD2_115")
        cl = ledger.get_claim(cid)
        cl["organized_at_ts"] = 1000.0
        r_warn = verifier.verify_claim(cl, [], now_ts=1000.0 + 16 * 60)
        self.assertEqual(r_warn["status"], "verify_warn")
        self.assertEqual(ledger.get_claim(cid)["state"], "VERIFY_WARN")

        # 2) Emby 扫到后 → VERIFIED_IN_EMBY (CD2_115)，再经 04:00 巡检推进到 SHARE_STRM 且 origin 永不覆盖
        r_ok = verifier.verify_claim(ledger.get_claim(cid), [{"Path": "/media-115-CD2/TV/Show.S01E05.2160p.HDR.mkv", "Size": 4 * 1024**3}])
        self.assertEqual(r_ok["status"], "verified")
        self.assertEqual(ledger.get_claim(cid)["storage_stage"], "CD2_115")

        r_strm = verifier.reconcile_storage_stage(ledger.get_claim(cid), [{"Path": "/media-115-strm/TV/Show.S01E05.2160p.HDR.strm", "Size": 120}])
        self.assertTrue(r_strm["changed"])
        cl_final = ledger.get_claim(cid)
        self.assertEqual(cl_final["storage_stage"], "SHARE_STRM")
        self.assertEqual(cl_final["version_snapshot"]["origin"], "115 · Re0")

        # 3) 洗版基线校验：Emby 仍是旧文件时不误判洗版成功
        ok2, info2 = ledger.try_claim(
            media_type="movie", tmdb_id=3001, season=0, episode=0, sid=15,
            purpose="wash", engine="mp_qb", channel="mp", owner="mp_download",
            baseline={"path": "/media/Movies/Old.1080p.mkv", "size_bytes": 5 * 1024**3, "quality": "1080p"},
        )
        self.assertTrue(ok2)
        cid2 = info2["claim_id"]
        ledger.confirm_submitted(cid2)
        ledger.mark_organized(cid2, storage_stage="LOCAL")
        r_old = verifier.verify_claim(ledger.get_claim(cid2), [{"Path": "/media/Movies/Old.1080p.mkv", "Size": 5 * 1024**3}], now_ts=100.0)
        self.assertEqual(r_old["status"], "pending")
        r_new = verifier.verify_claim(ledger.get_claim(cid2), [{"Path": "/media/Movies/New.2160p.DV.mkv", "Size": 18 * 1024**3}])
        self.assertEqual(r_new["status"], "verified")

    def test_circuit_breaker_and_unified_notification_renderer(self):
        cb_mod = self.plugin_cls._import_v2_module("core.circuit")
        cb = cb_mod.ServiceCircuitBreaker(failure_threshold=2, cooldown_seconds=60)
        self.assertTrue(cb.allow_request("cd2", now=100))
        cb.record_failure("cd2", "timeout", now=101)
        self.assertTrue(cb.allow_request("cd2", now=102))
        cb.record_failure("cd2", "timeout", now=103)
        self.assertFalse(cb.allow_request("cd2", now=120))
        self.assertTrue(cb.allow_request("cd2", now=170))  # half_open
        cb.record_success("cd2", now=171)
        self.assertTrue(cb.snapshot(now=172)["cd2"]["ok"])

        nr_mod = self.plugin_cls._import_v2_module("notify.renderer")
        nr = nr_mod.NotificationRenderer()
        # 电影绝不输出「1集」或「季集」
        msg = nr.render_verified_ingest({
            "title": "末代皇帝", "year": "1987", "media_type": "movie",
            "episode_label": "S01E07", "origin": "MP · 示例站", "storage_stage": "LOCAL",
            "quality": "2160p 杜比视界", "size_text": "73.4 GB",
        })
        self.assertEqual(msg["title"], "✅ 《末代皇帝》(1987)\n新入库电影")
        self.assertNotIn("季集", msg["text"])
        self.assertNotIn("S01E07", msg["text"])
        self.assertTrue(msg["text"].startswith("\n🕐 时间："))

        # 取消按钮必须用 cancel 而非 ignore
        org_fail = nr.render_organize_failure({"record_id": "99", "file_name": "demo.mkv"})
        cb_datas = [b["callback_data"] for row in org_fail["buttons"] for b in row]
        self.assertTrue(any("cancel" in x for x in cb_datas))
        self.assertFalse(any("ignore" in x for x in cb_datas))

        # 夜间静默：普通消息缓存早报，紧急告警立即发
        qq = nr_mod.QuietHoursQueue(enabled=True, start_hhmm="00:00", end_hhmm="07:30")
        dt_night = datetime.datetime(2026, 12, 20, 2, 30)
        self.assertTrue(qq.should_defer("verified_ingest", dt_night))
        self.assertFalse(qq.should_defer("verify_warn", dt_night))
        qq.enqueue(msg)
        digest = qq.flush_digest()
        self.assertIsNotNone(digest)
        self.assertIn("共 1 条", digest["title"])

        # 测试样例共用生产渲染器
        samples = nr.render_test_samples()
        self.assertEqual(len(samples), 5)
        self.assertTrue(all(s["title"].startswith("【测试】") for s in samples))

    def test_plugin_v2_summary_wash_counter_fix_and_no_private_hardcoding(self):
        p = new_plugin(self.mod)
        # 修复验收登记的角标计数：candidates 置空但 candidates_count=1295 应返回 1295
        s = p._wash_auto_summary(state={"status": "waiting", "scanned": ["a"], "queue": ["a"], "candidates": {}, "candidates_count": 1295})
        self.assertEqual(s["candidates"], 1295)

        # 默认版本与网关激活
        import json as _json, os as _os
        from _harness import ROOT as _ROOT
        with open(_os.path.join(_ROOT, "package.v3.json"), encoding="utf-8") as _fh:
            self.assertEqual(p.plugin_version, _json.load(_fh)["MpTtdLink"]["version"])
        self.assertEqual(p._v2_gateway_mode, "active")

        # 回归测试 POST /verify_refresh 空路径回退分支正确调度 _confirm_transferred_job(None)
        bg_calls = []
        confirm_calls = []
        p._confirm_transferred_job = lambda sid: confirm_calls.append(sid)
        p._start_background = lambda fn, *a: bg_calls.append((fn, a))
        vr = p.api_v2_verify_refresh({})
        self.assertTrue(vr["success"], vr)
        self.assertEqual(len(bg_calls), 1)
        # 2.6.18：空路径回退经 _run_verify 闭包同步进度后调 _confirm_transferred_job(None)
        bg_calls[0][0](*bg_calls[0][1])
        self.assertEqual(confirm_calls, [None])

        # 回归测试分渠道保底切片：350 条 115 网盘整理排在最前，主动订阅记录绝不被挤没
        flood = [{"source": "115 网盘整理", "source_cat": "115", "status": "已入库"} for _ in range(350)]
        active_recs = [{"source": "主动订阅（Re0）", "source_cat": "主动订阅", "status": "已入库"} for _ in range(12)]
        sliced = self.plugin_cls._slice_recent_transfers_balanced(flood + active_recs, 200)
        active_in_sliced = [r for r in sliced if r.get("source_cat") == "主动订阅"]
        self.assertEqual(len(active_in_sliced), 12)

        # 回归测试下发层即时补标 5 阶段 storage_stage
        ui_cloud = p._enrich_snapshot_records_for_ui([
            {"source": "115 分享整理", "status": "已入库"},
            {"source": "115 网盘整理", "status": "已洗版"},
            {"source": "主动订阅（Re0）", "status": "已转存"},
        ], channel="cloud")
        self.assertEqual(ui_cloud[0]["storage_stage"], "SHARE_STRM")
        self.assertEqual(ui_cloud[1]["storage_stage"], "CD2_115")
        self.assertNotIn("storage_stage", ui_cloud[2])
        ui_pt = p._enrich_snapshot_records_for_ui([{"source": "MP-PT", "status": "已入库"}], channel="pt")
        self.assertEqual(ui_pt[0]["storage_stage"], "LOCAL")

        # 回归测试电影精准匹配：彻底拦截《保持爱你 (2009)》(Love Connected) 错配 Connected 2008（保持通话）
        matched, exact = self.plugin_cls._movie_name_matches({"connected"}, {"保持爱你", "loveconnected"})
        self.assertFalse(matched)
        self.assertFalse(exact)
        matched_ok, exact_ok = self.plugin_cls._movie_name_matches({"loveconnected"}, {"保持爱你", "loveconnected"})
        self.assertTrue(matched_ok)
        self.assertTrue(exact_ok)
        # 存量洗版候选实时清雷：Connected 2008 对《保持爱你 (2009)》返回错片剔除
        self.assertTrue(self.plugin_cls._wash_stale_movie_mismatch(
            {"kind": "movie", "title": "保持爱你", "year": 2009},
            {"title": "Connected 2008 BluRay 1080p 2Audio DTS-HD MA 5.1 x265 10bit-BeiTai"},
        ))
        self.assertFalse(self.plugin_cls._wash_stale_movie_mismatch(
            {"kind": "movie", "title": "保持爱你", "year": 2009},
            {"title": "Love Connected 2009 BluRay 1080p x265"},
        ))

        # 开源仓库去私服硬编码校验（默认配置与前端源码不得含私服名/私网 IP/个人目录）
        root = pathlib.Path(__file__).resolve().parent.parent
        forbidden = ("TheOne（New）", "自动转存-源文件- TTD- UG", "168-绿联云-NAS备份", "192.168.31.107", "100.81.109.17", "172.19.0.1")
        for rel in ("frontend/src/Config.vue", "frontend/src/components/PlanCard.vue", "verifier/emby_verifier.py", "notify/renderer.py", "core/circuit.py"):
            txt = (root / rel).read_text(encoding="utf-8")
            for bad in forbidden:
                self.assertNotIn(bad, txt, f"{rel} 不应包含私服/个人硬编码: {bad}")
        # __init__.py 默认常量不再写死私服名与个人目录
        self.assertEqual(self.mod.LEDGER_DEFAULT_SERVER, "")
        self.assertEqual(self.mod.AD_VIDEO_BASES, ())


    def test_whitelist_sync_advanced_scene_adapts_raw_regex_and_keeps_manual(self):
        p = new_plugin(self.mod)
        posted = []
        raw = "^(?=.*保留剧)(?=.*2024).*$|^(?=.*历史残留)(?=.*1996).*$|^(?=.*已退订)(?=.*2020).*$|^手动关键词.*$"
        p._load_data = lambda key, default=None: {"ENV_FILTER_115": [["保留剧", "2024"], ["已退订", "2020"]]}
        p._save_data_safe = lambda key, value: True

        def fake_req(method, path, json=None, timeout=None):
            if method == "GET":
                return True, 200, {"current": {
                    "parse_mode": "advanced", "all_mode": False,
                    "advanced_raw_regex": raw, "raw_regex": raw, "rules": []}}
            posted.append(json)
            return True, 200, {"ok": True}

        p._ttd_request = fake_req
        result = p._sync_whitelist_scene("ENV_FILTER_115", {
            ("tv", "111"): {"tmdb_id": "111", "media_type": "tv", "title": "保留剧", "year": "2024"},
            ("movie", "222"): {"tmdb_id": "222", "media_type": "movie", "title": "新增片", "year": "2026"},
        })
        self.assertEqual((result["added"], result["removed"]), (1, 2))
        self.assertEqual(posted[0]["parse_mode"], "advanced")
        self.assertNotIn("历史残留", posted[0]["advanced_raw_regex"])
        self.assertIn("手动关键词", posted[0]["advanced_raw_regex"])
        self.assertIn("新增片", posted[0]["advanced_raw_regex"])
        self.assertNotIn("已退订", posted[0]["advanced_raw_regex"])
        # 过滤理由只写可判定证据
        self.assertIn("合集", p._channel_filter_reason("某剧 Complete 合集", "tv"))
        self.assertIn("未返回具体命中规则", p._channel_filter_reason("某剧 S01E01 2160p", "tv"))


if __name__ == "__main__":
    unittest.main()
