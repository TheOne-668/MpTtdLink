# -*- coding: utf-8 -*-
"""2.6.19 同批三修回归：
① 双源验存在（实文件已删/同 stem 演进/无法验证不标双源，真双源才标）
② 详细来源（source_sub 落盘、前端括号兜底、事件按实际渠道不假定 Re0）
③ 分享整理只显示最初来源 + 同一文件多阶段默认隐藏中间阶段、查看全部/筛选/详情显示全部。
"""
import os
import unittest

from _harness import ROOT, load_plugin

M = load_plugin()


def _clf(exists):
    vm = M.MpTtdLink._import_v2_module("verifier.emby_verifier")
    return vm.StorageStageClassifier(
        local_prefixes="/media", cloud_prefixes="/media-115-CD2",
        strm_prefixes="/media-115-strm", exists_fn=exists)


class DualSourceTest(unittest.TestCase):
    def test_deleted_real_file_not_conflict(self):
        clf = _clf(lambda p: False)
        ev = clf.evaluate_sources([
            {"Path": "/media-115-strm/片/Your.Name.2160p.strm"},
            {"Path": "/media/片/Your.Name.1080p.mkv"},
        ])
        self.assertEqual(ev["storage_stage"], "SHARE_STRM")
        self.assertFalse(ev["has_conflict"])

    def test_same_stem_evolution_not_conflict_even_if_exists(self):
        clf = _clf(lambda p: True)
        ev = clf.evaluate_sources([
            {"Path": "/media-115-strm/片/Your.Name.2160p.WEB-DL.strm"},
            {"Path": "/media/片/Your.Name.2160p.WEB-DL.mkv"},
        ])
        self.assertEqual(ev["storage_stage"], "SHARE_STRM")
        self.assertFalse(ev["has_conflict"])

    def test_true_dual_different_version_both_exist(self):
        clf = _clf(lambda p: True)
        ev = clf.evaluate_sources([
            {"Path": "/media-115-strm/片/Your.Name.2160p.WEB-DL.strm"},
            {"Path": "/media/片/Your.Name.1080p.BluRay.mkv"},
        ])
        self.assertEqual(ev["storage_stage"], "STRM_CONFLICT")
        self.assertTrue(ev["has_conflict"])

    def test_unverifiable_conservative_no_conflict(self):
        clf = _clf(lambda p: None)
        ev = clf.evaluate_sources([
            {"Path": "/media-115-strm/片/A.2160p.strm"},
            {"Path": "/media-115-CD2/片/A.1080p.mkv"},
        ])
        self.assertEqual(ev["storage_stage"], "SHARE_STRM")
        self.assertFalse(ev["has_conflict"])
        self.assertTrue(ev["conflict_unverified"])

    def test_path_mapping_candidates(self):
        vm = M.MpTtdLink._import_v2_module("verifier.emby_verifier")
        clf = vm.StorageStageClassifier(
            path_mappings=(("/media", "/downloads/影视中心（已整理）"),
                           ("/media", "/downloads")))
        cands = clf._local_candidates("/media/电影/A.mkv")
        self.assertIn("/downloads/影视中心（已整理）/电影/A.mkv", cands)
        self.assertIn("/downloads/电影/A.mkv", cands)
        # /media-115-CD2 不被 /media 映射误伤（长前缀/边界）
        cands2 = clf._local_candidates("/media-115-CD2/电影/A.mkv")
        self.assertEqual(cands2, ["/media-115-CD2/电影/A.mkv"])


class DetailSourceTest(unittest.TestCase):
    def test_fix_labels_writes_source_sub(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._integrated_ctx_fallback = lambda tmdb, season, eps: (
            {0: {"cand_source": "guanying", "trigger_type": "scheduled"}}
            if str(tmdb) == "13" else {})
        transfers = [{"title": "阿甘正传", "sid": 853, "eps": "电影",
                      "status": "已入库", "source": "115 网盘整理",
                      "channel": "cloud",
                      "organize_at": "2026-12-20 10:00:00",
                      "at_raw": "2026-12-20 10:00:00",
                      "emby_at": "2026-12-20 10:05:00"}]
        shows = [{"sid": 853, "title": "阿甘正传", "tmdb_id": 13, "season": 1}]
        p._fix_record_labels(transfers, [], shows)
        self.assertEqual(transfers[0]["source_cat"], "主动订阅")
        self.assertEqual(transfers[0]["source_sub"], "观影")
        self.assertEqual(transfers[0]["organize_method"], "115/网盘整理")

    def test_split_source_label_origin_formats(self):
        f = M._split_source_label
        self.assertEqual(f("主动订阅 · 观影"), ("主动订阅", "观影"))
        self.assertEqual(f("MP-PT/观众"), ("MP-PT", "观众"))
        self.assertEqual(f("115监控/某频道"), ("115频道监控", "某频道"))
        self.assertEqual(f("主动订阅（SeedHub）"), ("主动订阅", "SeedHub"))

    def test_event_channel_not_assumed_re0(self):
        with open(os.path.join(ROOT, "__init__.py"), encoding="utf-8") as fh:
            s = fh.read()
        self.assertNotIn('"主动订阅（Re0）" if is_paid_transfer_ev', s)
        self.assertIn("_ev_chan = _channel_label", s)
        self.assertIn('"source_sub": _ev_chan', s)
        with open(os.path.join(ROOT, "frontend/src/utils/helpers.js"),
                  encoding="utf-8") as fh:
            h = fh.read()
        # 前端 source_sub 空时解析括号兜底 + 不再默认编造 Re0
        self.assertIn("详细来源兜底", h)
        self.assertNotIn('r.source || "主动订阅（Re0）"', h)


class ShareDisplayMergeTest(unittest.TestCase):
    def _share(self, **kw):
        base = {"title": "你的名字", "sid": 7, "eps": "电影",
                "at_raw": "2026-12-21 03:40:00", "source": "115 分享整理",
                "resolution": "2160p", "quality": "WEB-DL", "size": "8 GB",
                "torrent_name": "Your.Name.2160p.WEB-DL.mkv",
                "points": None, "status": "最新入库", "channel": "cloud",
                "origin_source": "MP-PT/观众",
                "origin_at_raw": "2026-12-20 10:00:00"}
        base.update(kw)
        return base

    def test_share_shows_origin_only(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._integrated_ctx_fallback = lambda *a: {}
        transfers = [self._share()]
        p._fix_record_labels(transfers, [], [])
        r = transfers[0]
        self.assertEqual(r["source"], "MP-PT/观众")
        self.assertEqual(r["source_cat"], "MP-PT")
        self.assertEqual(r["source_sub"], "观众")
        self.assertEqual(r["organize_method"], "115/分享整理")
        self.assertEqual(r["storage_stage"], "SHARE_STRM")

    def test_share_no_origin_stock_not_fabricated(self):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._integrated_ctx_fallback = lambda *a: {}
        transfers = [self._share(origin_source="", origin_at_raw="")]
        p._fix_record_labels(transfers, [], [])
        self.assertEqual(transfers[0]["source"], "115存量")  # 2.6.28 终极规格#13
        self.assertEqual(transfers[0]["organize_method"], "115/分享整理")

    def test_three_stage_merge_one_row(self):
        share = self._share(organize_method="115/分享整理",
                            source="MP-PT/观众", source_cat="MP-PT",
                            source_sub="观众")
        cloud = {"title": "你的名字", "sid": 7, "eps": "电影",
                 "at_raw": "2026-12-20 12:00:00", "source": "115 网盘整理",
                 "organize_method": "115/网盘整理", "resolution": "2160p",
                 "quality": "WEB-DL", "size": "8 GB",
                 "torrent_name": "Your.Name.2160p.WEB-DL.mkv",
                 "status": "已入库", "channel": "cloud"}
        pt = {"title": "你的名字", "sid": 7, "eps": "电影",
              "at_raw": "2026-12-20 10:00:00", "source": "MP-PT",
              "source_sub": "观众", "resolution": "2160p",
              "quality": "WEB-DL", "size": "8 GB",
              "torrent_name": "Your.Name.2160p.WEB-DL.mkv",
              "status": "已入库", "channel": "pt",
              "submit_at": "2026-12-20 09:00:00"}
        t, d = M.MpTtdLink._merge_stage_records([share, cloud], [pt])
        # 不物理删除：三阶段记录全部保留，默认隐藏中间阶段
        self.assertEqual(len(t), 2)
        self.assertEqual(len(d), 1)
        self.assertTrue(share["stage_hidden_default"])
        self.assertTrue(cloud["stage_hidden_default"])
        self.assertEqual(pt["final_status"], "最新入库")
        # 最初行悬停时间线须带最终阶段整理时间，已入库不再待整理
        self.assertEqual(pt["organize_at"], "2026-12-21 03:40:00")
        self.assertEqual(share["source"], "MP-PT/观众")
        self.assertEqual(share["submit_at"], "2026-12-20 09:00:00")
        stages = [c["stage"] for c in share["stage_chain"]]
        self.assertEqual(stages, ["MP下载", "115网盘整理"])

    def test_wash_different_version_not_merged(self):
        share = self._share(organize_method="115/分享整理",
                            source="MP-PT/观众", source_cat="MP-PT",
                            source_sub="观众")
        old_pt = {"title": "你的名字", "sid": 7, "eps": "电影",
                  "at_raw": "2026-12-19 10:00:00", "source": "MP-PT",
                  "source_sub": "观众", "resolution": "1080p",
                  "quality": "BluRay", "size": "3 GB",
                  "torrent_name": "Your.Name.1080p.BluRay.mkv",
                  "status": "已入库", "channel": "pt"}
        t, d = M.MpTtdLink._merge_stage_records([share], [old_pt])
        self.assertEqual(len(t), 1)
        self.assertEqual(len(d), 1)  # 不同版本保留分开
        self.assertFalse(share.get("stage_hidden_default"))
        self.assertFalse(old_pt.get("final_status"))

    def test_active_transfer_cloud_share_merge(self):
        share = self._share(
            title="阿甘正传", sid=853, origin_source="主动订阅 · 观影",
            organize_method="115/分享整理", source="主动订阅 · 观影",
            source_cat="主动订阅", source_sub="观影",
            torrent_name="Forrest.Gump.2160p.WEB-DL.mkv")
        cloud = {"title": "阿甘正传", "sid": 853, "eps": "电影",
                 "at_raw": "2026-12-20 12:00:00", "source": "主动订阅（观影）",
                 "organize_method": "115/网盘整理", "resolution": "2160p",
                 "quality": "WEB-DL", "size": "8 GB",
                 "torrent_name": "Forrest.Gump.2160p.WEB-DL.mkv",
                 "status": "已入库", "channel": "cloud"}
        ev = {"title": "阿甘正传", "sid": 853, "eps": "电影",
              "at_raw": "2026-12-20 11:00:00", "source": "主动订阅（观影）",
              "source_cat": "主动订阅", "source_sub": "观影",
              "resolution": "2160p", "quality": "WEB-DL", "size": "8 GB",
              "torrent_name": "Forrest.Gump.2160p.WEB-DL.mkv",
              "status": "已转存", "channel": "cloud", "points": 0}
        t, d = M.MpTtdLink._merge_stage_records([share, cloud, ev], [])
        self.assertEqual(len(t), 3)  # 全部阶段保留
        self.assertTrue(share["stage_hidden_default"])
        self.assertTrue(cloud["stage_hidden_default"])
        self.assertEqual(ev["final_status"], "最新入库")
        self.assertEqual(share["source_sub"], "观影")


    def test_frontend_stage_display_rules(self):
        with open(os.path.join(ROOT, "frontend/src/components/RecordsCard.vue"),
                  encoding="utf-8") as fh:
            rc = fh.read()
        self.assertIn("stage_hidden_default", rc)
        self.assertIn("originLabel(r)", rc)  # 2.6.28 收口 纯最初来源
        self.assertIn("final_status", rc)
        with open(os.path.join(ROOT, "frontend/src/components/ShowDetail.vue"),
                  encoding="utf-8") as fh:
            sd = fh.read()
        self.assertIn("详情页：全部阶段展开", sd)
        # 已入库悬停不再显示待整理/旧版登记（《现在就出发》实证）
        with open(os.path.join(ROOT, "frontend/src/utils/helpers.js"),
                  encoding="utf-8") as fh:
            hj = fh.read()
        self.assertIn("doneInLibrary", hj)
        self.assertIn("final_status || r.status", hj)


if __name__ == "__main__":
    unittest.main()
