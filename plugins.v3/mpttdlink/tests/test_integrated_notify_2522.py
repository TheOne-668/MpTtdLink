# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.22 整合通知五项单测（standalone，不连 NAS/MP/TTD）。

覆盖哥哥批准五项：
1. 下载通知 DownloadAdded（自定义模板全字段/来源区分/洗版对比/积分0/
   海报/去重，integrated 关不发）；
2. 转存通知（频道监控/主动/Re0，水位线初始化不回溯，积分同链接只计一次）；
3. 海报（测试三条/下载/转存/入库）；
4. 标题只出现一次；
5. 同 hash 旧记录只认最新一次提交（_hash_stale_map/_pick_window_time）。
"""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from _harness import load_plugin, new_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink
CST = timezone(timedelta(hours=8))


def make_plugin():
    plugin = new_plugin(MOD)
    plugin._integrated_notify = True
    plugin._notify_enabled = True
    plugin._notify_switches = {}
    plugin._integrated_pending = {}
    plugin.sent = []
    plugin.post_message = lambda **kw: plugin.sent.append(kw)
    return plugin


def download_event(**over):
    media = SimpleNamespace(
        title="你是我的眼", year="2015", type="电视剧", tmdb_id=999,
        season=1, category="国产剧", poster_path="/poster.jpg",
        vote_average=8.0, genres=[{"name": "剧情"}])
    torrent = SimpleNamespace(
        title="You.Are.My.Eyes.S01E01-E32.2160p.WEB-DL.H265-HDSWEB",
        description="[高码率版本] 国语中字", site_name="天空",
        size=72_800_000_000, seeders=42, pubdate="2026-12-18 20:00:00",
        freedate="2026-12-25 20:00:00", freedate_diff="6天",
        downloadvolumefactor=0, uploadvolumefactor=2,
        volume_factor="", hit_and_run=True, labels=["国语", "中字"])
    meta = SimpleNamespace(begin_season=1, begin_episode=1, end_episode=32,
                           episode_list=[], resource_team="HDSWEB",
                           name="你是我的眼", type="电视剧")
    context = SimpleNamespace(
        media_info=media, torrent_info=torrent, meta_info=meta,
        subscription_download={"submission_type": "upgrade"})
    data = {"hash": "abc123", "context": context, "username": "admin",
            "downloader": "qb", "episodes": list(range(1, 33)),
            "source": "Subscribe", "task_action": "created"}
    data.update(over)
    return data


class DownloadNotify2522Test(unittest.TestCase):
    def test_version(self):
        self.assertEqual(P.plugin_version, package_version())

    def test_download_wash_full_fields_poster_dedup(self):
        plugin = make_plugin()
        plugin._downloadhistory_rows = lambda tmdb, season: [{
            "date": "2026-12-15 23:40:08",
            "torrent_name": "You.Are.My.Eyes.S01E01-E32.2160p.WEB-DL.H265-ADWeb",
            "torrent_description": "",
            "episodes": list(range(1, 33)),
            "episodes_str": "E01-E32",
            "hash": "oldhash", "site": "馒头", "submission_type": "initial",
        }]
        plugin._integrated_link_for_tmdb = lambda tid: (None, {})
        plugin._integrated_download_notify(download_event())
        self.assertEqual(len(plugin.sent), 1)
        msg = plugin.sent[0]
        # 2.5.45/2.5.52 定稿：片名第一行、动作第二行，图标后加空格
        self.assertEqual(msg["title"], "🔄 《你是我的眼》(2015)\n洗版下载")
        # 标题只出现一次：正文不含标题行
        self.assertNotIn(msg["title"], msg["text"])
        text = msg["text"]
        for needle in ("S01 E1-E32", "站点：天空", "分类：国产剧",
                       "小组：HDSWEB", "质量：", "HQ", "大小（合计 32 集）：", "单集平均",
                       "洗版：", "高码", "做种：42", "发布：2026-12-18",
                       "免费剩余：6天", "促销：2X免费", "Hit&Run：是",
                       "标签：国语、中字", "名称：", "描述：",
                       "来源：MP·站点下载（MP-PT · 洗版 · 天空）"):
            self.assertIn(needle, text)
        # 2.5.51 定稿：积分行只有 Re0 资源显示，MP 站点下载不显示
        self.assertNotIn("积分：", text)
        # 海报带上（media poster_path）
        self.assertTrue(msg.get("image"), msg)
        self.assertIn("poster.jpg", msg["image"])
        # 去重：同 hash+集数重复事件不重发
        plugin._integrated_download_notify(download_event())
        self.assertEqual(len(plugin.sent), 1)

    def test_download_manual_and_off_and_reused(self):
        plugin = make_plugin()
        plugin._integrated_link_for_tmdb = lambda tid: (None, {})
        ev = download_event(source="Manual", hash="manual1")
        ev["context"].subscription_download = None
        plugin._integrated_download_notify(ev)
        self.assertEqual(len(plugin.sent), 1)
        self.assertIn("开始下载", plugin.sent[0]["title"])
        self.assertIn("MP-PT 主动搜索", plugin.sent[0]["text"])
        # reused 不发
        plugin._integrated_download_notify(
            download_event(hash="manual2", task_action="reused"))
        self.assertEqual(len(plugin.sent), 1)
        # integrated 关不发（保持旧行为）
        plugin._integrated_notify = False
        plugin._integrated_download_notify(download_event(hash="manual3"))
        self.assertEqual(len(plugin.sent), 1)


class TransferNotify2522Test(unittest.TestCase):
    def _candidate_item(self, at, source="hdhive", points=3,
                        item_key="k1", url="https://115.example/s/1"):
        return {
            "status": "transferred", "transferred_at": at,
            "item_key": item_key,
            "candidate": {
                "source": source, "quality": "WEB-DL",
                "resolution": "2160p", "size": "4.00GB",
                "release_group": "TEST", "resource_url": url,
                "source_title": "测试剧 S01E01 2160p WEB-DL-TEST",
                "title": "测试剧 S01E01",
                "unlock_points": points, "points_known": True,
                "is_unlocked": False,
                "episode": {"season_num": 1, "episode_num": 1,
                            "end_episode_num": 1},
                "_subscription": {"decision": {
                    "action": "transferred",
                    "transfer": {"success": True}}},
            },
        }

    def test_watermark_init_no_history_then_new_re0(self):
        plugin = make_plugin()
        now = datetime.now(CST)
        old_at = (now - timedelta(days=2)).isoformat(timespec="seconds")
        plugin._load_links = lambda: {
            "7": {"ttd_id": 11, "tmdb_id": 12345, "title": "测试剧"}}
        sub = SimpleNamespace(name="测试剧", year=2026, id=7, type="电视剧",
                              poster="https://img.example/p.jpg")
        plugin._get_subscribe = lambda sid: sub
        plugin._ttd_candidates = lambda ttd_id: [
            self._candidate_item(old_at)]
        plugin._ttd_request = lambda *a, **k: (True, 200, [])
        plugin._tmdb_raw_info = lambda tid, kind: None
        # 首次：只初始化水位线，历史不补发
        res = plugin._integrated_transfer_watch_once(force=True)
        self.assertTrue(res.get("initialized"))
        self.assertEqual(plugin.sent, [])
        # 新转存（Re0，3 分）→ 发一条带海报
        new_at = (now + timedelta(minutes=5)).isoformat(timespec="seconds")
        plugin._ttd_candidates = lambda ttd_id: [
            self._candidate_item(old_at),
            self._candidate_item(new_at, item_key="k2")]
        res = plugin._integrated_transfer_watch_once(force=True)
        self.assertEqual(res["sent"], 1)
        self.assertEqual(len(plugin.sent), 1)
        msg = plugin.sent[0]
        self.assertIn("新转存剧集", msg["title"])
        self.assertNotIn(msg["title"], msg["text"])
        self.assertIn("TTD·115转存（TTD搜索 · Re0）", msg["text"])
        self.assertIn("积分：3分", msg["text"])
        self.assertIn("S01 E1", msg["text"])
        self.assertTrue(msg.get("image"))
        # 重跑不重复（seen 去重）
        res = plugin._integrated_transfer_watch_once(force=True)
        self.assertEqual(res["sent"], 0)
        self.assertEqual(len(plugin.sent), 1)
        # 同链接再次转存（新 item_key 同 url）：积分只计一次
        newer_at = (now + timedelta(minutes=10)).isoformat(
            timespec="seconds")
        plugin._ttd_candidates = lambda ttd_id: [
            self._candidate_item(newer_at, item_key="k3")]
        res = plugin._integrated_transfer_watch_once(force=True)
        self.assertEqual(res["sent"], 1)
        self.assertIn("积分：0分（同链接只计一次）",
                      plugin.sent[-1]["text"])

    def test_channel_transfer(self):
        plugin = make_plugin()
        now = datetime.now(CST)
        plugin._load_links = lambda: {}
        plugin._tmdb_raw_info = lambda tid, kind: None
        # 初始化
        plugin._ttd_request = lambda *a, **k: (True, 200, [])
        plugin._integrated_transfer_watch_once(force=True)
        at = (now + timedelta(minutes=3)).strftime("%Y-%m-%d %H:%M:%S")
        records = [{
            "id": 501, "status": "已转存", "transfer_time": at,
            "transfer_result": "频道剧 (2026) S01E05 2160p WEB-DL 1.41GB-ADWeb",
            "message_url": "https://t.me/testchannel/123",
        }, {
            "id": 502, "status": "过滤", "transfer_time": at,
            "transfer_result": "过滤剧 S01E01", "message_url": "",
        }]

        def fake_request(method, path, **kw):
            if "transfer-history" in path:
                return True, 200, records
            return True, 200, []
        plugin._ttd_request = fake_request
        res = plugin._integrated_transfer_watch_once(force=True)
        self.assertEqual(res["sent"], 1)
        self.assertEqual(len(plugin.sent), 1)
        text = plugin.sent[0]["text"]
        self.assertIn("频道监控 · testchannel", text)
        # 2.5.51 定稿：积分行只有 Re0 资源显示，频道监控非 Re0 不显示
        self.assertNotIn("积分：", text)
        self.assertIn("S01 E5", text)


class PosterAndTitle2522Test(unittest.TestCase):
    def test_test_button_poster_and_title_once(self):
        plugin = make_plugin()
        plugin._record_action_notice = lambda *a, **k: None
        plugin._integrated_test_poster = \
            lambda: "https://img.example/p.jpg"
        res = plugin.api_test_integrated_notify({})
        self.assertTrue(res["success"], res)
        self.assertEqual(len(plugin.sent), 5)  # 2.5.25 下载/转存/新入库/洗版入库/整理失败
        for msg in plugin.sent:
            self.assertTrue(msg.get("image"), msg)
            self.assertNotIn(msg["title"], msg["text"])

    def test_notify_central_title_strip(self):
        plugin = make_plugin()
        plugin._notify("🎬《测试》新入库", "🎬《测试》新入库\n📺 季集：S01 E1",
                       category="ingest")
        self.assertEqual(plugin.sent[0]["text"], "\n📺 季集：S01 E1")


class SameHash2522Test(unittest.TestCase):
    def test_hash_stale_map_you_are_my_eyes(self):
        # 《你是我的眼》实况：12-15 旧行与 12-18 洗版行同 hash 同集，
        # 中间还有不同 hash 的已入库行。
        entries = [
            {"hash": "same", "date": "2026-12-15 15:35:16", "id": 1,
             "eps": set(range(1, 33))},
            {"hash": "other", "date": "2026-12-15 23:40:08", "id": 2,
             "eps": set(range(1, 33))},
            {"hash": "same", "date": "2026-12-18 23:29:19", "id": 3,
             "eps": set(range(1, 33))},
        ]
        stale = P._hash_stale_map(entries)
        self.assertEqual(stale, {0: "2026-12-18 23:29:19"})

    def test_hash_stale_map_appended_disjoint_not_stale(self):
        entries = [
            {"hash": "same", "date": "2026-12-15 15:35:16", "id": 1,
             "eps": {1}},
            {"hash": "same", "date": "2026-12-15 16:00:00", "id": 2,
             "eps": {2}},
        ]
        self.assertEqual(P._hash_stale_map(entries), {})

    def test_pick_window_time(self):
        times = [("2026-12-15 20:00:00", "a"),
                 ("2026-12-19 01:00:00", "b")]
        # 旧行窗口 [12-15 15:35, 12-18 23:29)：只认 a，不蹭 b
        self.assertEqual(
            P._pick_window_time(times, "2026-12-15 15:35:16",
                                "2026-12-18 23:29:19"),
            ("2026-12-15 20:00:00", "a"))
        # 最新行窗口无上界：认 b
        self.assertEqual(
            P._pick_window_time(times, "2026-12-18 23:29:19", ""),
            ("2026-12-19 01:00:00", "b"))
        # 窗口内无证据
        self.assertEqual(
            P._pick_window_time(times, "2026-12-16 00:00:00",
                                "2026-12-18 23:29:19"),
            ("", ""))


if __name__ == "__main__":
    unittest.main()
