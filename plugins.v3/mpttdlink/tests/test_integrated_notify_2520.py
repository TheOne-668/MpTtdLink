# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.19 整合通知单测（standalone，不连 NAS/MP/TTD）。"""
import copy
import unittest

from _harness import load_plugin, new_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink


def make_plugin():
    plugin = new_plugin(MOD)
    plugin._integrated_notify = True
    plugin._notify_enabled = True
    plugin._notify_switches = {}
    plugin._integrated_pending = {}
    plugin.sent = []
    plugin.post_message = lambda **kw: plugin.sent.append(kw)
    plugin._notify_poster = lambda *a, **kw: ""
    return plugin


def tv_item(ep=1, path=None, quality_path=None):
    path = path or (
        "/media-115-CD2/01-影视-115网盘/02-电视剧/测试剧 (2026)/"
        "Season 01/测试剧 S01E%02d.mkv" % ep)
    return {
        "kind": "tv", "title": "测试剧", "ep_name": "第一集", "year": 2026,
        "season": 1, "episode": ep, "tmdb_id": 12345, "path": path,
        "path_kind": "ttd115", "overview": "剧情简介", "rating": 8.0,
        "genres": ["剧情"], "size_bytes": None,
        "at": "2026-12-19T12:00:00+08:00",
        "key": P._integrated_key("tv", 12345, "测试剧", 1, ep),
    }


def stub_ctx(plugin, cand_by_ep=None, org_by_ep=None, dl_by_ep=None, sid=7):
    ctx = {
        "sid": sid, "link": {}, "subscribe": None, "title": "测试剧",
        "cand_by_ep": cand_by_ep or {}, "org_by_ep": org_by_ep or {},
        "dl_by_ep": dl_by_ep or {}, "tmdb_dict": None,
    }
    plugin._integrated_enrich = lambda items: ctx
    return ctx


class IntegratedNotify2520Test(unittest.TestCase):
    def test_version_and_default_on(self):
        # 2.5.68 发包默认：整合通知默认开（哥哥定）
        self.assertEqual(P.plugin_version, package_version())
        self.assertTrue(P._integrated_notify)
        plugin = make_plugin()
        _form, model = plugin.get_form()
        self.assertIs(model["integrated_notify"], True)

    def test_save_config_switch(self):
        plugin = make_plugin()
        plugin._integrated_notify = False
        saved = {}
        plugin.get_config = lambda: {"enabled": True}
        plugin.update_config = lambda cfg: saved.update(cfg) or True
        resp = plugin.api_save_config({"integrated_notify": True})
        self.assertTrue(resp["success"], resp)
        self.assertTrue(plugin._integrated_notify)
        self.assertTrue(saved["integrated_notify"])

    def test_path_classify(self):
        cases = [
            ("/media/02-电视剧/剧/Season 01/a.mkv", "mp_local", {}),
            ("/media-115-CD2/01-影视-115网盘/02-电视剧/剧/a.mkv", "ttd115", {}),
            ("/media-115-strm/分享影视库/02-电视剧/剧/a.strm", "share", {}),
            # 午夜归档目录通过通用自定义参数 midnight_prefixes 识别（零私服硬编码）
            ("/media-115-CD2/custom-midnight-backup/1-影视剧/a.mkv", "midnight", {"midnight_prefixes": "custom-midnight-backup"}),
            ("/other-unmapped/a.mkv", "unknown", {}),
            ("", "unknown", {}),
        ]
        for path, expected, kw in cases:
            self.assertEqual(P._integrated_classify_path(path, **kw)[0], expected, path)

    def test_event_info(self):
        data = {
            "event": "library.new", "item_type": "TV",
            "item_name": "测试剧 S01E02", "season_id": 1, "episode_id": 2,
            "media_source": "TMDB", "media_id": "12345",
            "item_path": "/media/剧/Season 01/测试剧 S01E02.mkv",
            "json_object": {"Item": {
                "Type": "Episode", "SeriesName": "测试剧", "Name": "第二集",
                "ProductionYear": 2026, "Overview": "剧情",
                "ProviderIds": {"Tmdb": "12345"}}},
        }
        info = P._integrated_event_info(data)
        self.assertEqual(info["kind"], "tv")
        self.assertEqual(info["tmdb_id"], 12345)
        self.assertEqual((info["season"], info["episode"]), (1, 2))
        self.assertEqual(info["ep_name"], "第二集")
        self.assertIsNone(P._integrated_event_info(
            dict(data, event="playback.start")))
        container = copy.deepcopy(data)
        container["json_object"]["Item"]["Type"] = "Series"
        self.assertIsNone(P._integrated_event_info(container))

    def test_template_plot_last_and_source(self):
        plugin = make_plugin()
        stub_ctx(plugin, cand_by_ep={1: {
            "quality": "WEB-DL", "resolution": "2160p",
            "dolby_vision": True, "size": "4.00GB",
            "release_group": "TEST", "channel_title": "频道甲",
            "cand_source": "channel"}})
        plugin._integrated_send_batch([tv_item(1)])
        self.assertEqual(len(plugin.sent), 1)
        text = plugin.sent[0]["text"]
        # 2.5.22 标题只出现一次：标题在 title，正文不重复
        self.assertIn("新入库剧集", plugin.sent[0]["title"])
        self.assertNotIn(plugin.sent[0]["title"], text)
        # 2.6.51 季集行只显季集、名称单独一行
        self.assertIn("📺 季集：S01 E1", text)
        self.assertIn("📝 名称：第一集", text)
        self.assertIn("频道监控 · 频道甲", text)
        self.assertIn("TMDB：12345", text)
        self.assertTrue(text.rstrip().endswith(
            "<blockquote expandable>📝 剧情：剧情简介</blockquote>"), text)
        ledger = plugin._data[MOD.INTEGRATED_LEDGER_KEY]
        item = ledger["items"][tv_item(1)["key"]]
        self.assertTrue(item["sent"])
        self.assertTrue(item["fingerprint"])

    def test_dedup_multi_version_and_wash_evidence(self):
        plugin = make_plugin()
        stub_ctx(plugin, cand_by_ep={1: {
            "quality": "WEB-DL", "resolution": "1080p", "size": "2.00GB",
            "cand_source": "hdhive"}})
        plugin._integrated_send_batch([tv_item(1)])
        self.assertEqual(len(plugin.sent), 1)
        # 同集另一版本、无洗版证据：跳过只发第一条。
        other = tv_item(1, path=(
            "/media-115-CD2/01-影视-115网盘/02-电视剧/测试剧 (2026)/"
            "Season 01/测试剧 S01E01 2160p.mkv"))
        stub_ctx(plugin, cand_by_ep={1: {
            "quality": "WEB-DL", "resolution": "2160p", "size": "4.00GB",
            "cand_source": "hdhive"}})
        plugin._integrated_send_batch([other])
        self.assertEqual(len(plugin.sent), 1)
        ledger = plugin._data[MOD.INTEGRATED_LEDGER_KEY]
        skipped = ledger["items"][other["key"]].get("skipped") or []
        self.assertTrue(any("多版本" in s["reason"] for s in skipped))
        # 有洗版证据：发洗版通知并带旧版对比。
        ledger["wash_evidence"][other["key"]] = {
            "at": "2026-12-19T12:00:00+08:00", "reason": "分辨率提升",
            "fingerprint": "different", "old": {}}
        plugin._data[MOD.INTEGRATED_LEDGER_KEY] = ledger
        plugin._integrated_send_batch([dict(other)])
        self.assertEqual(len(plugin.sent), 2)
        text = plugin.sent[-1]["text"]
        # 2.5.45/2.5.52 定稿：片名第一行、动作第二行，图标后加空格
        self.assertEqual(plugin.sent[-1]["title"],
                         "🔄 《测试剧》(2026)\n洗版入库")
        self.assertNotIn(plugin.sent[-1]["title"], text)
        self.assertIn("1080p", text)
        self.assertIn("2160p", text)
        self.assertTrue(text.rstrip().endswith(
            "<blockquote expandable>📝 剧情：剧情简介</blockquote>"), text)

    def test_share_skipped(self):
        plugin = make_plugin()
        item = tv_item(1, path="/media-115-strm/分享影视库/剧/a.strm")
        plugin._integrated_ingest_event(item)
        self.assertEqual(plugin.sent, [])
        ledger = plugin._data[MOD.INTEGRATED_LEDGER_KEY]
        skipped = ledger["items"][item["key"]].get("skipped") or []
        self.assertTrue(any("分享整理" in s["reason"] for s in skipped))

    def test_failure_classify(self):
        def rec(status, file_name, recognition=None, **kw):
            base = {"id": 1, "source": "115网盘", "status": status,
                    "file_name": file_name,
                    "extra": {"recognition": recognition or {}}}
            base.update(kw)
            return base

        cls_name, _ = P._integrated_classify_failure(rec(
            "failed", "剧 S01E01.mkv",
            {"reason_code": "media_probe_failed",
             "media_probe_error": "https://example.invalid/signed?token=x",
             "context": {"tmdb_id": 1, "keyword": "剧",
                         "identity_confidence": "high"}},
            tmdb_id=1))
        self.assertEqual(cls_name, "auto_retry")
        cls_name, reason = P._integrated_classify_failure(rec(
            "unrecognized", "电影 (2026).iso",
            {"reason_code": "tmdb_no_match",
             "context": {"identity_confidence": "none",
                         "episode_evidence": {}}}))
        self.assertEqual(cls_name, "normal")
        cls_name, _ = P._integrated_classify_failure(rec(
            "unrecognized", "乱七八糟.mkv",
            {"reason_code": "tmdb_no_match",
             "context": {"identity_confidence": "none",
                         "episode_evidence": {}}}))
        self.assertEqual(cls_name, "need_manual")
        cls_name, _ = P._integrated_classify_failure(rec(
            "unrecognized", "剧 S01E01.mkv",
            {"reason_code": "tmdb_no_match",
             "context": {"identity_confidence": "high",
                         "episode_evidence": {"conflict": True,
                                              "episode_num": 1}}}))
        self.assertEqual(cls_name, "need_manual")
        cls_name, _ = P._integrated_classify_failure(rec(
            "failed", "剧 S01E01.mkv",
            {"reason_code": "upstream_failure",
             "tmdb_attempt": {"upstream_failure": True}}))
        self.assertEqual(cls_name, "defer")
        cls_name, _ = P._integrated_classify_failure(rec(
            "unknown", "剧 S01E01.mkv"))
        self.assertEqual(cls_name, "ignore")
        # 签名直链绝不进通知清洗文本。
        self.assertNotIn("example.invalid", P._integrated_sanitize(
            "失败 https://example.invalid/signed?token=x 结束"))

    def test_failure_scan_notify_buttons_and_normal_counted(self):
        plugin = make_plugin()
        jobs = []
        plugin._start_background = lambda fn, *a: jobs.append((fn, a))
        plugin._integrated_failure_scan([
            {"id": 11, "source": "115网盘", "status": "unrecognized",
             "file_name": "电影 (2026).iso",
             "extra": {"recognition": {
                 "reason_code": "tmdb_no_match",
                 "context": {"identity_confidence": "none",
                             "episode_evidence": {}}}}},
            {"id": 12, "source": "115网盘分享", "status": "unrecognized",
             "file_name": "乱七八糟.mkv",
             "extra": {"recognition": {
                 "reason_code": "tmdb_no_match",
                 "context": {"identity_confidence": "none",
                             "episode_evidence": {}}}}},
        ])
        self.assertEqual(len(plugin.sent), 1)
        buttons = plugin.sent[0]["buttons"][0]
        self.assertEqual([b["text"] for b in buttons],
                         ["智能整理", "手动编辑", "忽略"])
        self.assertTrue(all(
            len(b["callback_data"].encode("utf-8")) <= 64 for b in buttons))
        items = plugin._data[MOD.INTEGRATED_FAIL_KEY]["items"]
        self.assertEqual(items["11"]["state"], "counted")
        self.assertEqual(items["12"]["state"], "notified")
        # 重复扫描不重复通知。
        plugin._integrated_failure_scan([
            {"id": 12, "source": "115网盘分享", "status": "unrecognized",
             "file_name": "乱七八糟.mkv", "extra": {}}])
        self.assertEqual(len(plugin.sent), 1)

    def test_smart_organize_known_identity(self):
        plugin = make_plugin()
        plugin._data[MOD.INTEGRATED_FAIL_KEY] = {"items": {"12": {
            "record_id": 12, "state": "retry_pending", "attempts": 0,
            "file_name": "剧 S01E01.mkv", "reason": "x"}}}
        plugin._integrated_detail = lambda rid: {
            "file_name": "剧 S01E01.mkv", "tmdb_id": 12345,
            "media_type": "tv",
            "extra": {"recognition": {"context": {"keyword": "测试剧"}}}}
        calls = []
        plugin._integrated_reorganize = (
            lambda rid, tid, mt, title: calls.append((rid, tid, mt, title))
            or (True, "task1", "已提交"))
        plugin._integrated_poll_task = lambda task_id: "success"
        ok, _msg = plugin._integrated_smart_organize("12", "auto")
        self.assertTrue(ok)
        self.assertEqual(calls, [(12, 12345, "tv", "测试剧")])
        entry = plugin._data[MOD.INTEGRATED_FAIL_KEY]["items"]["12"]
        self.assertEqual(entry["state"], "resolved")
        self.assertEqual(entry["attempts"], 1)

    def test_message_action_ignore_and_wrong_plugin(self):
        plugin = make_plugin()
        plugin._data[MOD.INTEGRATED_FAIL_KEY] = {"items": {"12": {
            "record_id": 12, "state": "notified",
            "file_name": "乱七八糟.mkv"}}}

        class Ev:
            def __init__(self, data):
                self.event_data = data

        plugin._on_message_action(Ev({
            "plugin_id": "Other", "text": "ignore|12", "userid": "1"}))
        self.assertEqual(
            plugin._data[MOD.INTEGRATED_FAIL_KEY]["items"]["12"]["state"],
            "notified")
        plugin._on_message_action(Ev({
            "plugin_id": "MpTtdLink", "text": "ignore|12", "userid": "1",
            "channel": None, "original_chat_id": "1"}))
        self.assertEqual(
            plugin._data[MOD.INTEGRATED_FAIL_KEY]["items"]["12"]["state"],
            "ignored")

    def test_old_ingest_stopped_when_integrated_on(self):
        plugin = make_plugin()

        class Sub:
            name = "测试剧"
            year = 2026
            id = 7

        plugin._notify_ingest(Sub(), {1: [1]}, {}, {})
        self.assertEqual(plugin.sent, [])


if __name__ == "__main__":
    unittest.main()
