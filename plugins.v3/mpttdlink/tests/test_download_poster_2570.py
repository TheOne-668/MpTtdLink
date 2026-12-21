# -*- coding: utf-8 -*-
"""2.5.70 下载通知海报关联修复。

实证（2026-12-20 07:29《让子弹飞》）：订阅 sid=827、TMDB 51533、海报
都在，但开始下载通知无海报且缺分类/评分/TMDB。根因两层：
1. MP MediaSource.TMDB 的值是 themoviedb，不含子串 tmdb，旧判断
   "tmdb" in source 把 media_id 丢掉；
2. DownloadAdded 的 media_info 稀疏（无 poster_path 等），且
   subscription_download.subscription_id 被解析层丢弃，海报只能靠
   tmdb 反查，tmdb 一丢就无图。
同批《末代皇帝》电影被种子集号误标电视剧 S01 E7，一并覆盖。
"""
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink
POSTER = "https://image.tmdb.org/t/p/w500/p5KiZq5MtGExUhmgPbpwiGFzALt.jpg"


def make_plugin():
    plugin = new_plugin(MOD)
    plugin._integrated_notify = True
    plugin._notify_enabled = True
    plugin._notify_switches = {}
    plugin.sent = []
    plugin.post_message = lambda **kw: plugin.sent.append(kw)
    plugin._load_links = lambda: {"827": {
        "tmdb_id": 51533, "title": "让子弹飞", "year": 2010,
        "kind": "movie", "poster": POSTER}}
    plugin._get_subscribe = lambda sid: SimpleNamespace(
        id=827, name="让子弹飞", year=2010, type="电影",
        media_source="themoviedb", media_id="51533",
        poster=POSTER, vote=7.7) if int(sid) == 827 else None
    plugin._tmdb_raw_info = lambda tid, kind: {
        "poster_path": "/p5KiZq5MtGExUhmgPbpwiGFzALt.jpg",
        "vote_average": 7.7, "original_language": "zh",
        "genres": [{"id": 28, "name": "动作"}, {"id": 35, "name": "喜剧"}]}
    return plugin


def sparse_event(**over):
    media = SimpleNamespace(
        title="让子弹飞", year=2010, type="电影", tmdb_id=None,
        media_source="themoviedb", media_id="51533",
        poster_path="", vote_average=None, category="", genres=[])
    torrent = SimpleNamespace(
        title="Let.The.Bullets.Fly.2010.2160p.WEB-DL.HQ-QHstudIo",
        description="", site_name="UBits", size=12_100_000_000,
        seeders=13, pubdate="", freedate="", freedate_diff="",
        downloadvolumefactor=1, uploadvolumefactor=1,
        volume_factor="", hit_and_run=None, labels=[])
    meta = SimpleNamespace(begin_season=None, begin_episode=None,
                           end_episode=None, episode_list=[],
                           resource_team="QHstudIo", name="让子弹飞",
                           type="电影")
    context = SimpleNamespace(
        media_info=media, torrent_info=torrent, meta_info=meta,
        subscription_download={"subscription_id": 827,
                               "submission_type": "initial"})
    data = {"hash": "bullets1", "context": context, "username": "admin",
            "downloader": "qb", "episodes": [], "source": "Subscribe",
            "task_action": "created"}
    data.update(over)
    return data


class DownloadPoster2570Test(unittest.TestCase):
    def test_version(self):
        self.assertEqual(P.plugin_version, package_version())
        self.assertGreaterEqual(tuple(int(x) for x in P.plugin_version.split(".")), (2, 5, 70))

    def test_is_tmdb_source(self):
        self.assertTrue(MOD._is_tmdb_source("themoviedb"))
        self.assertTrue(MOD._is_tmdb_source("tmdb"))
        self.assertTrue(MOD._is_tmdb_source(
            SimpleNamespace(value="themoviedb")))
        self.assertTrue(MOD._is_tmdb_source("MediaSource.TMDB"))
        self.assertFalse(MOD._is_tmdb_source("douban"))
        self.assertFalse(MOD._is_tmdb_source(""))

    def test_info_parses_themoviedb_and_subscription_id(self):
        info = P._integrated_download_info(sparse_event())
        self.assertEqual(info["tmdb_id"], 51533)
        self.assertEqual(info["subscription_id"], 827)

    def test_sparse_event_gets_poster_and_fields(self):
        plugin = make_plugin()
        plugin._integrated_download_notify(sparse_event())
        self.assertEqual(len(plugin.sent), 1)
        msg = plugin.sent[0]
        self.assertIn("开始下载", msg["title"])
        self.assertTrue(msg.get("image"), msg)
        self.assertIn("p5KiZq5MtGExUhmgPbpwiGFzALt.jpg", msg["image"])
        for needle in ("分类：04-华语电影", "评分：7.7",
                       "类型：电影 · 动作、喜剧", "TMDB：51533",
                       "来源：MP·站点下载（MP-PT · UBits）"):
            self.assertIn(needle, msg["text"])

    def test_movie_not_mislabeled_tv_by_episode(self):
        plugin = make_plugin()
        ev = sparse_event(hash="emperor1")
        ev["context"].media_info.type = ""
        ev["context"].meta_info.type = ""
        ev["context"].meta_info.begin_episode = 7
        ev["episodes"] = [7]
        plugin._integrated_download_notify(ev)
        self.assertEqual(len(plugin.sent), 1)
        self.assertNotIn("季集", plugin.sent[0]["text"])
        self.assertIn("类型：电影", plugin.sent[0]["text"])
        self.assertTrue(plugin.sent[0].get("image"))

    def test_no_subscription_no_wrong_poster(self):
        plugin = make_plugin()
        plugin._load_links = lambda: {}
        plugin._get_subscribe = lambda sid: None
        plugin._tmdb_raw_info = lambda tid, kind: None
        ev = sparse_event(hash="manual1", source="Manual")
        ev["context"].media_info.media_source = "douban"
        ev["context"].media_info.media_id = "12345"
        ev["context"].subscription_download = None
        plugin._integrated_download_notify(ev)
        self.assertEqual(len(plugin.sent), 1)
        self.assertFalse(plugin.sent[0].get("image"))


if __name__ == "__main__":
    unittest.main()
