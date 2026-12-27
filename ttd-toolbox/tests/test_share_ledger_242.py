# -*- coding: utf-8 -*-
"""115 分享 STRM 批次台账（v2.4.2）：日志解析/违规判定/对账/库匹配/日报。"""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)

SCHEDULED = [
    "2026-12-21 03:30:28.021 - __mp_main__ - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 2 个",
    "2026-12-21 03:30:29.225 - __mp_main__ - INFO - [115自建分享STRM] 开始全量扫描：监控文件夹ID=123，原始目录名='01-影视-115网盘'，扫描端=chrome",
    "2026-12-21 03:30:29.783 - __mp_main__ - INFO - [115自建分享STRM] 全量扫描读取完成：监控文件夹ID=123，文件记录数=184，耗时=0.75秒，传输错误数=0，重试数=0，开始检查重复 FID 和本地路径冲突",
    "2026-12-21 03:30:29.786 - __mp_main__ - INFO - [115自建分享STRM] 全量扫描校验通过：监控文件夹ID=123，唯一文件数=184，耗时=0.75秒",
    "2026-12-21 03:31:04.713 - __mp_main__ - INFO - [115自建分享STRM] 完成：视频 184，字幕 0，跳过视频 0，跳过字幕 0，已清理本轮第一层项目 2 个，删除请求 1 次",
    "2026-12-21 03:31:04.716 - __mp_main__ - INFO - [115自建分享STRM] 定时扫描结果：completed",
    "2026-12-21 03:31:04.716 - __mp_main__ - INFO - ⏳ [115自建分享STRM] 等待 2880 分钟后开始下一次扫描...",
]
MANUAL = [
    "2026-12-18 12:35:54.738 - server - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 20 个",
    "2026-12-18 12:35:55.770 - server - INFO - [115自建分享STRM] 开始全量扫描：监控文件夹ID=123，原始目录名='01-影视-115网盘'，扫描端=chrome",
    "2026-12-18 12:35:56.682 - server - INFO - [115自建分享STRM] 全量扫描读取完成：监控文件夹ID=123，文件记录数=158，耗时=1.10秒，传输错误数=0，重试数=0，开始检查重复 FID 和本地路径冲突",
    "2026-12-18 12:36:29.451 - server - INFO - [115自建分享STRM] 完成：视频 158，字幕 0，跳过视频 0，跳过字幕 0，已清理本轮第一层项目 20 个，删除请求 1 次",
]
CONFLICT = [
    "2026-12-18 03:30:31.707 - __mp_main__ - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 20 个",
    "2026-12-18 03:30:33.087 - __mp_main__ - INFO - [115自建分享STRM] 开始全量扫描：监控文件夹ID=123，原始目录名='01-影视-115网盘'，扫描端=chrome",
    "2026-12-18 03:30:33.793 - __mp_main__ - INFO - [115自建分享STRM] 全量扫描读取完成：监控文件夹ID=123，文件记录数=658，耗时=0.91秒，传输错误数=0，重试数=0，开始检查重复 FID 和本地路径冲突",
    "2026-12-18 03:30:33.794 - __mp_main__ - ERROR - [115自建分享STRM] 全量扫描冲突：监控文件夹ID=123，冲突类型=本地路径冲突，文件记录总数=658",
    "2026-12-18 03:30:33.804 - __mp_main__ - ERROR - ❌ [115自建分享STRM] 定时扫描异常: RuntimeError",
]
EMPTY = [
    "2026-12-20 04:14:05.331 - __mp_main__ - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 0 个",
    "2026-12-20 04:14:05.338 - __mp_main__ - INFO - ⏳ [115自建分享STRM] 等待 2880 分钟后开始下一次扫描...",
]
INTERRUPTED = [
    "2026-12-19 03:30:35.234 - __mp_main__ - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 20 个",
    "2026-12-19 03:30:37.305 - __mp_main__ - INFO - [115自建分享STRM] 开始全量扫描：监控文件夹ID=123，原始目录名='01-影视-115网盘'，扫描端=chrome",
    "2026-12-19 03:30:38.063 - __mp_main__ - INFO - [115自建分享STRM] 全量扫描读取完成：监控文件夹ID=123，文件记录数=10，耗时=1.14秒，传输错误数=0，重试数=0，开始检查重复 FID 和本地路径冲突",
    "2026-12-19 03:30:38.069 - __mp_main__ - INFO - ⏳ [115自建分享STRM] 等待 2880 分钟后开始下一次扫描...",
]


class ParseLogTest(unittest.TestCase):
    def test_scheduled_batch(self):
        batches = tb._sl_parse_log_lines(SCHEDULED)
        self.assertEqual(len(batches), 1)
        b = batches[0]
        self.assertEqual(b["trigger"], "scheduled")
        self.assertEqual(b["status"], "completed")
        self.assertEqual(b["scan_files"], 184)
        self.assertEqual(b["video_generated"], 184)
        self.assertEqual(b["cleaned_first_level"], 2)

    def test_manual_batch(self):
        b = tb._sl_parse_log_lines(MANUAL)[0]
        self.assertEqual(b["trigger"], "manual")
        self.assertEqual(b["status"], "completed")
        self.assertEqual(b["scan_files"], 158)

    def test_conflict_batch(self):
        b = tb._sl_parse_log_lines(CONFLICT)[0]
        self.assertEqual(b["status"], "conflict")
        self.assertEqual(b["trigger"], "scheduled")
        self.assertTrue(b["conflict_detail"])

    def test_empty_and_interrupted(self):
        self.assertEqual(tb._sl_parse_log_lines(EMPTY)[0]["status"], "empty")
        b = tb._sl_parse_log_lines(INTERRUPTED)[0]
        self.assertEqual(b["status"], "interrupted")
        self.assertEqual(b["trigger"], "scheduled")

    def test_restart_batch_not_scheduled(self):
        lines = [
            "2026-12-21 12:15:04.002 - __mp_main__ - INFO - [115分享STRM格式迁移，迁移期间无法进行其他操作，请耐心等待] 启动检查：将在 Web 服务启动前迁移旧格式",
            "2026-12-21 12:15:22.514 - __mp_main__ - INFO - [115自建分享STRM] 已记录监控文件夹第一层项目 20 个",
            "2026-12-21 12:15:57.190 - __mp_main__ - INFO - [115自建分享STRM] 完成：视频 11，字幕 0，跳过视频 0，跳过字幕 0，已清理本轮第一层项目 20 个，删除请求 1 次",
            "2026-12-21 12:15:57.197 - __mp_main__ - INFO - [115自建分享STRM] 定时扫描结果：completed",
        ]
        self.assertEqual(tb._sl_parse_log_lines(lines)[0]["trigger"], "restart")

    def test_unknown_empty_batch(self):
        self.assertEqual(tb._sl_parse_log_lines(EMPTY)[0]["trigger"], "unknown")

    def test_batch_id_idempotent(self):
        a = tb._sl_parse_log_lines(SCHEDULED)[0]["batch_id"]
        b = tb._sl_parse_log_lines(SCHEDULED)[0]["batch_id"]
        self.assertEqual(a, b)


class ViolationTest(unittest.TestCase):
    def test_only_explicit_violation(self):
        self.assertTrue(tb._sl_violation_evidence(
            {"check_code": 7, "check_msg": "该文件涉嫌违规，已限制分享"}))
        self.assertEqual(tb._sl_violation_evidence(
            {"check_code": 7, "check_msg": ""}), "")
        self.assertEqual(tb._sl_violation_evidence(
            {"check_code": 0, "check_msg": "分享已取消"}), "")
        self.assertEqual(tb._sl_violation_evidence({"fvs": "1"}), "")

    def test_sanitize_raw_drops_credentials(self):
        raw = tb._sl_sanitize_raw(
            {"fid": "1", "pc": "secret-pc", "fuuid": "9", "uid": "9",
             "check_code": "0", "check_msg": "", "sha": "abc"})
        self.assertNotIn("pc", raw)
        self.assertNotIn("fuuid", raw)
        self.assertNotIn("uid", raw)
        self.assertEqual(raw["check_code"], "0")


def _item(fid, name, rel, tmdb=None, season=None, episode=None, violation=0):
    return {"fid": fid, "name": name, "rel_path": rel, "kind": "video",
            "tmdb_id": tmdb, "title": "测试剧", "year": 2023,
            "season": season, "episode": episode,
            "violation": violation,
            "violation_evidence": "涉嫌违规" if violation else ""}


class ReconcileTest(unittest.TestCase):
    def _batch(self, scan=3, generated=2):
        return {"status": "completed", "scan_files": scan,
                "video_generated": generated, "subtitle_generated": 0,
                "skipped_video": 0, "skipped_subtitle": 0,
                "snapshot_files": scan,
                "started_at": "2026-12-21 03:30:28",
                "finished_at": "2026-12-21 03:31:04",
                "trigger": "scheduled", "cleaned_first_level": 1}

    def test_violation_missing_is_red(self):
        items = [
            _item("1", "测试剧.2023.S01E01.mkv",
                  "剧集/测试剧 (2023) {tmdb-100}/Season 1/测试剧.2023.S01E01.mkv",
                  100, 1, 1),
            _item("2", "测试剧.2023.S01E02.mkv",
                  "剧集/测试剧 (2023) {tmdb-100}/Season 1/测试剧.2023.S01E02.mkv",
                  100, 1, 2),
            _item("3", "测试剧.2023.S01E03.mkv",
                  "剧集/测试剧 (2023) {tmdb-100}/Season 1/测试剧.2023.S01E03.mkv",
                  100, 1, 3, violation=1),
        ]
        records = [
            {"id": 1, "status": "success", "file_name": "测试剧.2023.S01E01.strm",
             "tmdb_id": "100", "season_num": 1, "episode_num": 1,
             "message": "", "error_message": ""},
            {"id": 2, "status": "deleted", "file_name": "测试剧.2023.S01E02.strm",
             "tmdb_id": "100", "season_num": 1, "episode_num": 2,
             "message": "保留现有版本", "error_message": ""},
        ]
        index = {"available": True, "tmdb_ep": {(100, 1, 1), (100, 1, 2)},
                 "tmdb_any": {100}, "title_ep": set(), "title_any": set()}
        detail = tb._sl_reconcile(
            self._batch(), items, records, index, tb._sl_ts("2026-12-21 04:00:00"))
        self.assertTrue(detail["finalized"])
        self.assertEqual(detail["diffs"], [])
        self.assertEqual(len(detail["anomalies"]), 1)
        self.assertEqual(detail["red_count"], 1)
        self.assertEqual(detail["anomalies"][0]["library_has"], 0)

    def test_unexplained_not_violation(self):
        items = [_item("1", "a.mkv", "电影/a.mkv", 200)]
        detail = tb._sl_reconcile(
            self._batch(scan=1, generated=0), items, [],
            {"available": True, "tmdb_ep": set(), "tmdb_any": set(),
             "title_ep": set(), "title_any": set()},
            tb._sl_ts("2026-12-21 04:00:00"))
        self.assertEqual(len(detail["anomalies"]), 1)
        self.assertEqual(detail["red_count"], 0)

    def test_diff_alarm(self):
        detail = tb._sl_reconcile(
            self._batch(scan=184, generated=184), [],
            [{"id": i, "status": "success", "file_name": "x%d.strm" % i,
              "tmdb_id": None, "season_num": None, "episode_num": None,
              "message": "", "error_message": ""} for i in range(180)],
            {"available": False}, tb._sl_ts("2026-12-21 10:00:00"))
        self.assertTrue(detail["finalized"])
        self.assertTrue(any("对不平" in d for d in detail["diffs"]))

    def test_library_low_confidence(self):
        index = {"available": True, "tmdb_ep": set(), "tmdb_any": set(),
                 "title_ep": {(tb._sl_norm_title("测试剧"), 2023, 1, 3)},
                 "title_any": set()}
        has, _match, conf = tb._sl_library_check(
            _item("3", "x.mkv", "x.mkv", None, 1, 3), index)
        self.assertEqual(has, 1)
        self.assertEqual(conf, "low")


class ReportTest(unittest.TestCase):
    def test_daily_report_red_and_merged(self):
        batch = {"started_at": "2026-12-21 03:30:28", "trigger": "scheduled",
                 "status": "completed", "scan_files": 3, "video_generated": 2,
                 "subtitle_generated": 0, "skipped_video": 0,
                 "skipped_subtitle": 0, "cleaned_first_level": 1,
                 "snapshot_confidence": "高置信"}
        anomaly = _item("3", "x.mkv", "剧集/测试剧/x.mkv", 100, 1, 3, violation=1)
        anomaly.update({"library_has": 0, "library_match": "TMDB 100 S1E3 库里没有"})
        detail = {"anomalies": [anomaly], "red_count": 1, "diffs": [],
                  "organize_counts": {"success": 2}}
        text = tb._sl_render_daily_report("2026-12-21", [(batch, detail)], [])
        self.assertTrue(text.startswith("🔴 115分享STRM日报·12-21·需决定补实体库"))
        self.assertIn("扫描3 · 生成2 · 异常1 · 违规1", text)
        self.assertIn("需决定补实体库", text)
        self.assertIn("新入库2 洗版入库0 跳过入库（删新）0", text)
        self.assertNotIn("success", text)
        # 红灯清单置顶：违规行在批次行之前
        self.assertLess(text.index("违规且库里没有"), text.index("03:30"))

    def test_daily_report_green_gap_annotation(self):
        # 2026-12-21 真实三批：扫描531生成529，差2在12:15批（非视频/字幕）
        def b(t, scan, gen):
            return {"started_at": t, "trigger": "scheduled",
                    "status": "completed", "scan_files": scan,
                    "video_generated": gen, "subtitle_generated": 0,
                    "skipped_video": 0, "skipped_subtitle": 0}
        entries = [
            (b("2026-12-21 03:30:28", 184, 184),
             {"anomalies": [], "red_count": 0, "diffs": [],
              "organize_counts": {"deleted": 166, "replace": 5, "success": 13}}),
            (b("2026-12-21 12:15:22", 13, 11),
             {"anomalies": [], "red_count": 0, "diffs": [],
              "organize_counts": {"success": 10, "deleted": 1}}),
            (b("2026-12-21 23:24:53", 334, 334),
             {"anomalies": [], "red_count": 0, "diffs": [],
              "organize_counts": {"deleted": 332, "success": 2}}),
        ]
        text = tb._sl_render_daily_report("2026-12-21", entries, [])
        self.assertTrue(text.startswith("🟢 115分享STRM日报·12-21·全部正常"))
        self.assertIn("扫描531 · 生成529 · 异常0 · 违规0", text)
        self.assertIn("12:15定时触发｜扫描13生成11｜未生成2（非视频/字幕2）"
                      "｜新入库10 洗版入库0 跳过入库（删新）1", text)
        self.assertIn("03:30定时触发｜扫描184生成184"
                      "｜新入库13 洗版入库5 跳过入库（删新）166", text)
        self.assertEqual(text.count("无触发前清单"), 1)
        for word in ("success", "replace", "deleted"):
            self.assertNotIn(word, text)

    def test_daily_report_yellow(self):
        batch = {"started_at": "2026-12-21 03:30:28", "trigger": "scheduled",
                 "status": "completed", "scan_files": 5, "video_generated": 4,
                 "subtitle_generated": 0, "skipped_video": 0,
                 "skipped_subtitle": 0, "snapshot_confidence": "高置信"}
        anomaly = _item("9", "y.mkv", "电影/y.mkv", 300)
        anomaly.update({"library_has": 1, "library_match": "库里已有"})
        detail = {"anomalies": [anomaly], "red_count": 0, "diffs": [],
                  "organize_counts": {"success": 4}}
        text = tb._sl_render_daily_report("2026-12-21", [(batch, detail)], [])
        self.assertTrue(text.startswith("🟡 115分享STRM日报·12-21·有异常待观察"))
        self.assertIn("未生成1（异常1）", text)

    def test_identity_parse(self):
        ident = tb._sl_parse_identity(
            "动漫/国产动漫/仙逆 (2023) {tmdb-223911}/Season 1/"
            "仙逆.2023.S01E01.第1集.2160p.WEB-DL.mkv",
            "仙逆.2023.S01E01.第1集.2160p.WEB-DL.mkv")
        self.assertEqual(ident["tmdb_id"], 223911)
        self.assertEqual(ident["season"], 1)
        self.assertEqual(ident["episode"], 1)
        self.assertEqual(ident["title"], "仙逆")


if __name__ == "__main__":
    unittest.main()
