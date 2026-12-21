# v2.6.30 必改回归：提交时间台账 / 去重 / 来源归因 / 白名单括号片名
import inspect
import unittest
from _harness import load_plugin

M = load_plugin()
P = M.MpTtdLink


def bare():
    p = P.__new__(P)
    store = {}
    p._load_data = lambda k, d=None: store.get(k, d)
    p._save_data_safe = lambda k, v: store.__setitem__(k, v) or True
    p._store = store
    return p


class SubmitLedgerTest(unittest.TestCase):
    def test_direct_transfer_inherited_by_organize_row(self):
        # 失控玩家形态：07:56:04 提交、07:57:41 整理，pending 解除后
        # 台账仍在，整理行按 sid+集继承真实 transfer_at。
        p = bare()
        self.assertTrue(p._submit_ledger_record(
            "transfer", 42, [1], True, 1, "失控玩家", 999,
            "2026-12-21 07:56:04", "补全转存提交"))
        rec = {"sid": 42, "title": "失控玩家", "eps": "电影",
               "status": "已入库", "transfer_at": "",
               "organize_at": "2026-12-21 07:57:41",
               "at_raw": "2026-12-21 07:57:41"}
        p._apply_submit_ledger([rec], [])
        self.assertEqual(rec["transfer_at"], "2026-12-21 07:56:04")
        self.assertTrue(rec["submit_evidence"])

    def test_pt_submit_inherited_and_no_evidence_stays_empty(self):
        p = bare()
        p._submit_ledger_record(
            "pt", 7, [3], False, 1, "剧", 111,
            "2026-12-21 01:00:00", "PT下载提交", "abc123")
        rec = {"sid": 7, "title": "剧", "eps": "S01E03",
               "status": "已入库", "submit_at": "",
               "organize_at": "2026-12-21 03:00:00",
               "at_raw": "2026-12-21 03:00:00"}
        ghost = {"sid": 8, "title": "无证据", "eps": "S01E01",
                 "status": "已入库", "transfer_at": "", "submit_at": "",
                 "organize_at": "2026-12-21 03:00:00",
                 "at_raw": "2026-12-21 03:00:00"}
        p._apply_submit_ledger([rec, ghost], [])
        self.assertEqual(rec["submit_at"], "2026-12-21 01:00:00")
        self.assertEqual(ghost["transfer_at"], "")
        self.assertEqual(ghost["submit_at"], "")

    def test_backfill_from_download_history_evidence(self):
        p = bare()
        dl = {"sid": 9, "title": "剧", "eps": "S01E02", "tmdb_id": "222",
              "submit_at": "2026-12-20 22:00:00", "download_hash": "h1"}
        p._submit_ledger_backfill([], [dl])
        rec = {"sid": 9, "title": "剧", "eps": "S01E02", "submit_at": "",
               "organize_at": "2026-12-21 02:00:00",
               "at_raw": "2026-12-21 02:00:00", "status": "已入库"}
        p._apply_submit_ledger([rec], [])
        self.assertEqual(rec["submit_at"], "2026-12-20 22:00:00")

    def test_pending_clear_keeps_ledger(self):
        p = bare()
        p._submit_ledger_record("transfer", 42, [1], True, 1, "片", 999,
                                "2026-12-21 07:56:04", "直转")
        pending = {"42": {"sid": 42, "kind": "movie", "title": "片",
                          "batches": [{"eps": [1],
                                       "submitted_at": 1.0}]}}
        p._transfer_pending_load = lambda: pending
        saved = {}
        p._save_data_safe = lambda k, v: saved.__setitem__(k, v) or True
        p._transfer_pending_send_event = lambda *a, **k: True
        self.assertTrue(p._transfer_pending_clear(42, [1], reason="整理成功"))
        self.assertNotIn("42", saved[M.TRANSFER_PENDING_KEY])
        self.assertIn(M.SUBMIT_LEDGER_KEY, p._store)
        self.assertTrue(p._store[M.SUBMIT_LEDGER_KEY])


class DedupGuardTest(unittest.TestCase):
    def test_dedup_key_by_id_without_source(self):
        src = inspect.getsource(P._fill_display_snapshot)
        self.assertIn('(str(r.get("channel") or "cloud"), str(r.get("id")))', src)
        self.assertIn('str(r.get("at_raw") or "")[:16]', src)


class OriginAttributionTest(unittest.TestCase):
    def test_link_path_is_manual(self):
        self.assertEqual(
            M._origin_label({}, "/115/链接转存/片名", 42), "手动链接")
        self.assertEqual(
            M._origin_label({}, "/115/机器人转存/片名", 42), "手动链接")

    def test_fix_labels_bot_path(self):
        p = bare()
        rec = {"title": "片", "eps": "电影", "status": "已入库",
               "source": "115 网盘整理", "organize_method": "115/网盘整理",
               "original_source_path": "/01-影视/链接转存/机器人/片 (2026)",
               "at_raw": "2026-12-21 02:00:00",
               "organize_at": "2026-12-21 02:00:00"}
        p._fix_record_labels([rec], [], [])
        self.assertEqual(rec["source_cat"], "手动链接")
        self.assertEqual(rec["source_sub"], "机器人")

    def test_annotate_ttd_history_time_gate_and_tmdb_fallback(self):
        share = {"title": "异名", "eps": "S01E01", "status": "已入库",
                 "source": "115 分享整理",
                 "organize_method": "115/分享整理",
                 "original_source_path": "/库/片 {tmdb-555}/S01E01.mkv",
                 "at_raw": "2026-12-21 03:00:00",
                 "organize_at": "2026-12-21 03:00:00"}
        hist = {"title": "原名", "eps": "S01E01", "status": "已入库",
                "source": "主动订阅（观影）", "source_cat": "主动订阅",
                "source_sub": "观影", "is_ttd_history": True,
                "tmdb_id": "555",
                "transfer_at": "2026-12-21 01:00:00",
                "at_raw": "2026-12-21 01:00:00"}
        P._annotate_share_origin([share, hist], [])
        self.assertIn("主动订阅", share.get("origin_source") or "")
        self.assertEqual(share.get("transfer_at"), "2026-12-21 01:00:00")
        self.assertEqual(share.get("origin_at_raw"), "2026-12-21 01:00:00")

        share2 = dict(share)
        share2.pop("origin_source", None)
        share2.pop("transfer_at", None)
        share2.pop("origin_at_raw", None)
        hist2 = dict(hist, transfer_at="2026-12-21 02:59:30",
                     at_raw="2026-12-21 02:59:30")
        P._annotate_share_origin([share2, hist2], [])
        self.assertFalse(share2.get("origin_source"))


class WhitelistParenTitleTest(unittest.TestCase):
    def _run(self, raw, desired):
        p = bare()
        captured = {}
        p._ttd_request = lambda m, path, json=None: (
            captured.update(json or {}) or (True, 200, {}))
        cur = {"raw_regex": raw, "rules": [], "all_mode": False}
        r = p._sync_whitelist_scene_advanced("ENV_FILTER_115", cur, desired)
        return r, captured.get("raw_regex", raw)

    def test_paren_title_kept_and_residue_removed(self):
        import re as _re
        keep = "^(?=.*" + _re.escape("片名 (上)") + ")(?=.*2026).*$"
        residue = "^(?=.*" + _re.escape("旧片 (下)") + ")(?=.*2015).*$"
        raw = "|".join([keep, residue, r"^手动关键词.*$"])
        desired = {("movie", "1"): {"title": "片名 (上)", "year": "2026"}}
        r, new_raw = self._run(raw, desired)
        self.assertEqual(r["removed"], 1)
        self.assertIn(_re.escape("片名 (上)"), new_raw)
        self.assertNotIn("旧片", new_raw)
        self.assertIn("手动关键词", new_raw)


if __name__ == "__main__":
    unittest.main()
