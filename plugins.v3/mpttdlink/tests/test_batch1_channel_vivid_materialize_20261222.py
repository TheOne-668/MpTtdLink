# -*- coding: utf-8 -*-
"""批次1（哥哥 2026-12-22 批准提前修复第2/5/6项）回归：
2 渠道行为口径+来源简化+存量重分类；5 Vivid 与 HDR10 同档；
6 实体化通知标题+整包合并。"""
import unittest

from _harness import load_plugin, new_plugin

M = load_plugin()
P = M.MpTtdLink


def make_plugin():
    plugin = new_plugin(M)
    plugin._integrated_notify = True
    plugin._notify_enabled = True
    plugin._notify_switches = {}
    plugin._integrated_pending = {}
    plugin.sent = []
    plugin.post_message = lambda **kw: plugin.sent.append(kw)
    plugin._notify_poster = lambda *a, **kw: ""
    return plugin


def tv_item(ep, path=None):
    path = path or (
        "/media-115-CD2/01-影视-115网盘/02-电视剧/吞噬星空 (2020)/"
        "Season 01/吞噬星空 S01E%03d.mkv" % ep)
    return {
        "kind": "tv", "title": "吞噬星空", "ep_name": "", "year": 2020,
        "season": 1, "episode": ep, "tmdb_id": 999, "path": path,
        "path_kind": "ttd115", "overview": "", "rating": None,
        "genres": [], "size_bytes": None,
        "at": "2026-12-22T12:00:00+08:00",
        "key": P._integrated_key("tv", 999, "吞噬星空", 1, ep),
    }


class ChannelBehaviorTest(unittest.TestCase):
    def test_re0_channel_post_vs_ttd_search(self):
        # Re0 频道帖推来（re0_gate）=频道监控 · Re0
        claim = {"engine": "ttd_115", "channel": "re0",
                 "owner": "re0_gate",
                 "version_snapshot": {"origin_channel": "ttd_search",
                                      "trigger_type": "ttd_search",
                                      "origin_detail": "Re0"}}
        f = P._claim_source_fields(claim)
        self.assertEqual(f["origin_channel"], "channel_monitor")
        self.assertEqual(f["source"], "频道监控 · Re0")
        # TTD 主动搜到 Re0（无 re0_gate 证据）=TTD搜索 · Re0
        claim2 = {"engine": "ttd_115", "channel": "re0",
                  "owner": "auto_gapfill",
                  "version_snapshot": {"origin_channel": "ttd_search",
                                       "trigger_type": "ttd_search",
                                       "origin_detail": "Re0"}}
        f2 = P._claim_source_fields(claim2)
        self.assertEqual(f2["source"], "TTD搜索 · Re0")
        # 通知来源同口径
        self.assertEqual(
            P._integrated_source_label({"path_kind": "ttd115"}, {}, {},
                                       {}, 1, claim=claim),
            "频道监控 · Re0")
        self.assertEqual(
            P._integrated_source_label({"path_kind": "ttd115"}, {}, {},
                                       {}, 1, claim=claim2),
            "TTD搜索 · Re0")
        # _origin_label：owner 证据优先于归属
        self.assertEqual(M._origin_label(
            {"owner": "re0_gate", "cand_source": "re0"}, sid=7),
            "频道监控")
        self.assertEqual(M._origin_label(
            {"trigger_type": "scheduled", "cand_source": "re0"}, sid=7),
            "主动订阅")

    def test_source_simplified(self):
        self.assertEqual(M._simple_source_label("MP-RSS", "观众"),
                         "MP-RSS · 观众")
        self.assertEqual(M._three_layer_source(
            "MP·站点下载", "MP-PT RSS 监控", "观众"), "MP-RSS · 观众")
        self.assertEqual(M._three_layer_source(
            "TTD·115网盘整理", "频道监控", "Re0"), "频道监控 · Re0")
        # 下载阶段 RSS 触发（炼气十万年 E405 漏标案例）
        label, wash = P._integrated_download_source({
            "source": "Subscribe", "has_subscription": True,
            "site": "观众", "subscription_activity": "refresh"})
        self.assertEqual((label, wash), ("MP-RSS · 观众", False))
        label, _ = P._integrated_download_source({
            "source": "Subscribe", "site": "观众",
            "origin_channel": "mp_rss"})
        self.assertEqual(label, "MP-RSS · 观众")
        label, _ = P._integrated_download_source({
            "source": "Manual", "site": "馒头"})
        self.assertEqual(label, "MP搜索 · 馒头")
        # 入库通知 MP-RSS
        self.assertEqual(
            P._integrated_source_label(
                {"path_kind": "mp_local"}, {}, {},
                {"note_source": "Subscribe", "site": "观众",
                 "subscription_activity": "refresh",
                 "downloader": "qb"}, 1),
            "MP-RSS · 观众")

    def test_download_info_carries_activity(self):
        data = {
            "source": "Subscribe", "hash": "abc", "episodes": [405],
            "context": {
                "media_info": {"title": "炼气十万年", "type": "电视剧",
                               "tmdb_id": 1},
                "torrent_info": {"title": "炼气十万年 S01E405",
                                 "site_name": "观众"},
                "meta_info": {"begin_season": 1, "begin_episode": 405},
                "subscription_download": {
                    "subscription_id": 3,
                    "subscription_activity": "refresh",
                    "origin_channel": "mp_rss",
                    "trigger_type": "rss_refresh"},
            },
        }
        info = P._integrated_download_info(data)
        self.assertEqual(info["subscription_activity"], "refresh")
        self.assertEqual(info["origin_channel"], "mp_rss")
        self.assertEqual(P._integrated_download_source(info)[0],
                         "MP-RSS · 观众")

    def test_legacy_reclassify_counts(self):
        recs = [
            {"origin_channel": "ttd_search", "owner": "re0_gate",
             "source_sub": "Re0"},
            {"origin_channel": "ttd_search", "owner": "auto_gapfill",
             "source_sub": "Re0"},
            {"origin_channel": "unknown", "source_sub": "观众",
             "subscription_activity": "refresh"},
            {"origin_channel": "mp_search", "source_sub": "馒头"},
        ]
        out = M._reclassify_legacy_channel_records(recs)
        self.assertEqual(out["changed"], 2)
        self.assertEqual(out["before"],
                         {"ttd_search": 2, "unknown": 1, "mp_search": 1})
        self.assertEqual(out["after"],
                         {"channel_monitor": 1, "ttd_search": 1,
                          "mp_rss": 1, "mp_search": 1})
        self.assertEqual(recs[0]["source"], "频道监控 · Re0")
        self.assertEqual(recs[1]["origin_channel"], "ttd_search")
        self.assertEqual(recs[2]["source"], "MP-RSS · 观众")
        # 幂等：再跑无变化
        self.assertEqual(
            M._reclassify_legacy_channel_records(recs)["changed"], 0)


class VividTest(unittest.TestCase):
    def test_parse_spellings(self):
        for name in ("HDR.Vivid", "HDR_Vivid", "HDR Vivid",
                     "HDR-Vivid", "HDRVivid", "菁彩"):
            self.assertEqual(
                P._dyn_tier("剧 2160p WEB-DL %s HQ" % name), 4, name)
            self.assertIn("HDR Vivid",
                          P._integrated_title_quality(
                              "剧.2160p.WEB-DL.%s.HQ.mkv"
                              % name.replace(" ", ".")), name)
        # 通知如实双标 HDR Vivid HQ（HQ 不需体积佐证）
        q = P._integrated_title_quality(
            "剧.2026.2160p.WEB-DL.HDR.Vivid.HQ.mkv")
        self.assertIn("HDR Vivid", q)
        self.assertIn("HQ", q)

    def test_vivid_same_tier_as_hdr10_no_wash(self):
        vivid = {"quality": "WEB-DL", "rank": 2160, "dyn_tier": 4,
                 "size_bytes": 5 * 1024 ** 3, "ep_count": 1}
        hdr10 = {"quality": "WEB-DL", "rank": 2160, "dyn_tier": 3,
                 "size_bytes": 5 * 1024 ** 3, "ep_count": 1}
        # 同档：Vivid 不优于 HDR10、HDR10 也不优于 Vivid
        self.assertEqual(P._sel_cmp(P._sel_key(vivid),
                                    P._sel_key(hdr10)), 0)
        self.assertEqual(P._sel_cmp(P._sel_key(hdr10),
                                    P._sel_key(vivid)), 0)
        # HDR10+ 仍高于 Vivid；Vivid 仍高于 HDR
        plus = dict(hdr10, dyn_tier=5)
        hdr = dict(hdr10, dyn_tier=2)
        self.assertEqual(P._sel_cmp(P._sel_key(plus),
                                    P._sel_key(vivid)), 1)
        self.assertEqual(P._sel_cmp(P._sel_key(vivid),
                                    P._sel_key(hdr)), 1)
        # 洗版原因不把 Vivid 说成动态范围提升
        self.assertNotIn("动态范围提升",
                         P._wash_reason_from_keys(vivid, hdr10))


class MaterializeTest(unittest.TestCase):
    def test_detect(self):
        info = tv_item(255)
        self.assertTrue(P._is_materialize_event(
            {"sent": True, "path": "/x/a.strm"}, info))
        self.assertTrue(P._is_materialize_event(
            {"skipped": [{"path": "/x/a.strm",
                          "reason": "分享整理跳过"}]}, info))
        self.assertFalse(P._is_materialize_event(None, info))
        self.assertFalse(P._is_materialize_event(
            {"sent": True, "path": "/x/a.mkv"}, info))
        self.assertFalse(P._is_materialize_event(
            {"materialized": True, "path": "/x/a.strm"}, info))

    def test_whole_pack_one_notice_title_materialize(self):
        plugin = make_plugin()
        ctx = {"sid": 7, "link": {}, "subscribe": None,
               "title": "吞噬星空", "cand_by_ep": {}, "org_by_ep": {},
               "dl_by_ep": {}, "tmdb_dict": None}
        plugin._integrated_enrich = lambda items: ctx
        # 预置 STRM 已在库台账（255 集分 5 批到达的合并结果：
        # 聚合窗内整包一次 send_batch 只发一条）
        ledger = {"items": {}, "wash_evidence": {}, "ctx": {}}
        items = []
        for ep in range(1, 256):
            it = tv_item(ep)
            ledger["items"][it["key"]] = {
                "key": it["key"], "sent": False,
                "skipped": [{"reason": "分享整理跳过",
                             "path": "/media-115-strm/吞噬星空/"
                                     "S01E%03d.strm" % ep}]}
            items.append(it)
        plugin._data[M.INTEGRATED_LEDGER_KEY] = ledger
        plugin._integrated_send_batch(items)
        self.assertEqual(len(plugin.sent), 1)
        self.assertIn("实体入库（已有Strm资源）", plugin.sent[0]["title"])
        self.assertNotIn("新入库", plugin.sent[0]["title"])
        # 台账已标 materialized，重复实文件不重复发实体化
        saved = plugin._data[M.INTEGRATED_LEDGER_KEY]["items"]
        self.assertTrue(all(v.get("materialized")
                            for v in saved.values()))

    def test_mixed_new_and_materialize_separate(self):
        plugin = make_plugin()
        ctx = {"sid": 7, "link": {}, "subscribe": None,
               "title": "吞噬星空", "cand_by_ep": {}, "org_by_ep": {},
               "dl_by_ep": {}, "tmdb_dict": None}
        plugin._integrated_enrich = lambda items: ctx
        old = tv_item(1)
        new = tv_item(2)
        plugin._data[M.INTEGRATED_LEDGER_KEY] = {
            "items": {old["key"]: {
                "key": old["key"],
                "skipped": [{"path": "/x/S01E001.strm"}]}},
            "wash_evidence": {}, "ctx": {}}
        plugin._integrated_send_batch([old, new])
        titles = [m["title"] for m in plugin.sent]
        self.assertEqual(len(titles), 2)
        self.assertTrue(any("实体入库（已有Strm资源）" in t for t in titles))
        self.assertTrue(any("新入库剧集" in t for t in titles))


if __name__ == "__main__":
    unittest.main()
