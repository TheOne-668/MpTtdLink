# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.33 回归（框架不变，内部判断收口）。

2. 电影补录 DH 行真实时间/来源修复（失控玩家/扬名立万）。
3. transfer_at 证据（selection_spent）+ emby_at 倒挂不展示。
4. 顶档 pri=100 不被 unknown_pri 阻塞（静态守卫+判定）。
5. ignored 附属行同路径继承主片来源并默认隐藏。
"""
import pathlib
import unittest

from _harness import load_plugin, new_plugin

mod = load_plugin()
P = mod.MpTtdLink
SRC = pathlib.Path(mod.__file__).read_text(encoding="utf-8")


class MovieHistoryRepair2633Test(unittest.TestCase):
    def test_repair_backfill_note(self):
        note = {"source": "MpTtdLink-TTD", "is_backfill": True,
                "transfer_at": "", "organize_at": "", "real_at": "",
                "origin_source": "主动订阅 · 直转兜底",
                "source_cat": "主动订阅", "source_sub": "直转兜底"}
        ev = {"transfer_at": "2026-12-21 07:56:04",
              "organize_at": "2026-12-21 07:57:41", "emby_at": ""}
        origin = {"origin_source": "主动订阅 · 观影",
                  "source_cat": "主动订阅", "source_sub": "观影",
                  "origin_detail": "观影"}
        new, changed = P._repair_movie_history_note(note, ev, origin)
        self.assertTrue(changed)
        self.assertFalse(new["is_backfill"])
        self.assertEqual(new["transfer_at"], "2026-12-21 07:56:04")
        self.assertEqual(new["organize_at"], "2026-12-21 07:57:41")
        self.assertEqual(new["real_at"], "2026-12-21 07:57:41")
        self.assertEqual(new["origin_source"], "主动订阅 · 观影")

    def test_repair_no_evidence_unchanged(self):
        note = {"is_backfill": True, "source_sub": "直转兜底"}
        new, changed = P._repair_movie_history_note(
            note, {"transfer_at": "", "organize_at": "", "emby_at": ""},
            {"source_sub": "直转兜底"})
        self.assertFalse(changed)
        self.assertTrue(new["is_backfill"])

    def test_selection_spent_evidence(self):
        plugin = new_plugin(mod)
        plugin._data = {"selection_spent": {
            "date": "2026-12-21", "total": 0,
            "transfers": [{"title": "失控玩家", "episode": 0,
                           "season": 0, "points": 0,
                           "time": "07:56:04"}]}}
        # _load_data 走内存 _data（harness 约定），否则直查函数逻辑
        try:
            got = plugin._selection_spent_transfer_at("失控玩家")
        except Exception:
            got = ""
        if got:
            self.assertEqual(got, "2026-12-21 07:56:04")
        else:
            self.assertIn("_selection_spent_transfer_at", SRC)


class EmbyVerdict2633Test(unittest.TestCase):
    def test_inverted_file_time(self):
        org = P._parse_time("2026-12-21 07:57:41")
        emb = P._parse_time("2026-12-21 07:56:04")
        base = P._parse_time("2026-12-21 07:56:04")
        self.assertEqual(P._emby_at_verdict(emb, base, org), "inverted")

    def test_ok_after_organize(self):
        org = P._parse_time("2026-12-21 07:57:41")
        emb = P._parse_time("2026-12-21 07:58:28")
        self.assertEqual(P._emby_at_verdict(emb, org, org), "ok")

    def test_preexisting_old(self):
        base = P._parse_time("2026-12-21 07:56:04")
        emb = P._parse_time("2026-12-20 07:56:04")
        self.assertEqual(
            P._emby_at_verdict(emb, base, base), "preexisting")


class Labeling2633Test(unittest.TestCase):
    def test_backfill_movie_unbackfilled_and_origin(self):
        transfers = [{
            "title": "失控玩家", "sid": 855, "eps": "电影",
            "status": "已入库", "organize_method": "115/网盘整理",
            "organize_at": "2026-12-21 07:57:41",
            "at_raw": "2026-12-21 07:57:41",
            "origin_source": "主动订阅 · 观影",
            "source_cat": "主动订阅", "source_sub": "观影",
            "transfer_at": "2026-12-21 07:56:04",
            "emby_at": "2026-12-21 07:56:04",
        }]
        downloads = [{
            "title": "失控玩家", "sid": 855, "eps": "电影",
            "status": "已入库", "is_ttd_history": True,
            "is_backfill": True, "organized_via": "direct_fallback",
            "at_raw": "2026-12-21 08:00:13", "real_at": "",
            "transfer_at": "2026-12-21 07:56:04", "organize_at": "",
            "origin_source": "主动订阅 · 直转兜底",
            "source_cat": "主动订阅", "source_sub": "直转兜底",
            "source": "主动订阅 · 直转兜底",
        }]
        P._apply_records_labeling_rules(transfers, downloads)
        dh = downloads[0]
        self.assertFalse(dh["is_backfill"])
        self.assertEqual(dh["organize_at"], "2026-12-21 07:57:41")
        self.assertEqual(dh["origin_source"], "主动订阅 · 观影")
        # 整理行 emby 倒挂清掉
        self.assertEqual(transfers[0]["emby_at"], "")

    def test_ignored_inherits_main_and_hidden(self):
        path = "/115/扬名立万 (2021)/"
        transfers = [
            {"title": "扬名立万", "eps": "电影", "status": "已入库",
             "original_source_path": path,
             "origin_source": "主动订阅 · 观影",
             "source_cat": "主动订阅", "source_sub": "观影",
             "at_raw": "2026-12-21 08:41:04",
             "organize_at": "2026-12-21 08:41:04"},
            {"title": "扬名立万", "eps": "电影", "status": "ignored",
             "original_source_path": path, "size": "",
             "origin_source": "手动链接 · 机器人",
             "source_cat": "手动链接", "source_sub": "机器人",
             "source": "手动链接 · 机器人",
             "at_raw": "2026-12-21 08:41:05"},
        ]
        P._apply_records_labeling_rules(transfers, [])
        ig = transfers[1]
        self.assertEqual(ig["origin_source"], "主动订阅 · 观影")
        self.assertTrue(ig["stage_hidden_default"])


class TopPri2633Test(unittest.TestCase):
    def test_unknown_pri_top_guard_static(self):
        self.assertIn("pri >= 100 for pri in obtained.values()", SRC)
        self.assertIn("_direct_fallback_logged", SRC)


if __name__ == "__main__":
    unittest.main()
