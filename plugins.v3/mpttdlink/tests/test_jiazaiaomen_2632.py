# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.32 回归（家在澳门复盘，框架不变）。

1. 体积过滤分母 max(covers, pack_eps)：E1-E4 合集包 7.4GB 只覆盖
   E4 不再按 7.4GB/集误杀；包均超标/大包冗余仍拦截，原因分开写。
2. 账本旧错串回洗 + 来源防污染（MP 下载禁拼 MpTtdLink-TTD 尾标）。
3. 无做种停滞判定：进度<5%、做种0/stalledDL、>=2 小时。
4. 汇总文案区分目标覆盖与包内总集数（静态守卫）。
"""
import pathlib
import re
import unittest
from types import SimpleNamespace

from _harness import load_plugin, new_plugin

mod = load_plugin()
P = mod.MpTtdLink
GB = 1024 ** 3


def _pack(**kw):
    base = {
        "source_title": "家在澳门 Here We Belong 2026 S01E01-E04 2160p WEB-DL",
        "slug": "jzam-pack",
        "covers": [4],
        "pack_begin": 1,
        "pack_end": 4,
        "ep_count": 4,
        "size_bytes": int(7.4 * GB),
        "rank": 2160,
        "src_tier": 4,
        "quality": "WEB-DL",
        "points": 0,
        "year_status": "known",
        "season_status": "known",
        "explicit_span": True,
    }
    base.update(kw)
    return base


class VolumeFilter2632Test(unittest.TestCase):
    def test_pack_covering_one_ep_not_killed(self):
        # 7.4GB / 包内 4 集 = 1.85GB/集 < 2GB，应通过并被选中
        res = P._gapfill_auto_select(
            [], [_pack()], [4], "家在澳门", "tv", 100)
        self.assertEqual(len(res["selected"]), 1, res["reasons"])
        self.assertNotIn("包均超约2GB/集", res["reasons"])

    def test_pack_average_over_limit_blocked_with_pack_reason(self):
        res = P._gapfill_auto_select(
            [], [_pack(size_bytes=20 * GB)], [4], "家在澳门", "tv", 100)
        self.assertEqual(res["selected"], [])
        self.assertIn("包均超约2GB/集", res["reasons"])

    def test_huge_redundant_pack_blocked(self):
        # 只缺 1 集、包均合规（100 集 100GB=1GB/集）但冗余过大
        res = P._gapfill_auto_select(
            [], [_pack(pack_end=100, ep_count=100, size_bytes=100 * GB)],
            [4], "家在澳门", "tv", 100)
        self.assertEqual(res["selected"], [])
        self.assertIn("大包冗余过大（只缺1集）", res["reasons"])


class LedgerWash2632Test(unittest.TestCase):
    def test_wash_known_and_generic(self):
        data = {"items": {
            "tv:279592:1:5": {"source": "MP·站点下载（MpTtdLink-TTD · TTD）"},
            "tv:279592:1:6": {"source": "MP·站点下载（MpTtdLink-TTD · TTD）"},
            "tv:1:1:1": {"source": "MP·站点下载（MpTtdLink-TTD · TTD）"},
            "tv:2:1:1": {"source": "MP·站点下载（主动订阅 · 馒头）"},
        }}
        self.assertEqual(P._wash_integrated_ledger_sources(data), 3)
        self.assertEqual(data["items"]["tv:279592:1:5"]["source"],
                         "MP·站点下载（主动订阅 · 馒头）")
        self.assertEqual(data["items"]["tv:279592:1:6"]["source"],
                         "MP·站点下载（主动订阅 · 馒头）")
        self.assertNotIn("MpTtdLink-TTD",
                         data["items"]["tv:1:1:1"]["source"])
        # 幂等
        self.assertEqual(P._wash_integrated_ledger_sources(data), 0)

    def test_source_label_never_mp_ttd_link_tail(self):
        # 真实 mp_download 事实在场时，来源绝不拼 MpTtdLink-TTD 尾标
        info = {"path_kind": "mp_local"}
        dl = {"note_source": "MpTtdLink-TTD", "site": "馒头",
              "has_subscription": True, "subscription_id": 856}
        label = P._integrated_source_label(info, {}, {}, dl, 856)
        self.assertNotIn("MpTtdLink-TTD", label)
        self.assertIn("MP-PT", label)
        self.assertNotIn("主动订阅", label)


class StallAlert2632Test(unittest.TestCase):
    def test_stall_hours(self):
        now = 1_000_000.0
        tor = {"progress": 0.01, "seeders": 0, "state": "stalledDL"}
        self.assertGreaterEqual(
            P._mp_stall_hours(tor, now - 3 * 3600, now), 2)
        # 未满 2 小时不告警
        self.assertEqual(P._mp_stall_hours(tor, now - 3600, now), 0.0)
        # 有做种且非 stalledDL 不告警
        self.assertEqual(P._mp_stall_hours(
            {"progress": 0.01, "seeders": 3, "state": "downloading"},
            now - 3 * 3600, now), 0.0)
        # 进度已过 5% 不告警
        self.assertEqual(P._mp_stall_hours(
            {"progress": 0.5, "seeders": 0, "state": "stalledDL"},
            now - 3 * 3600, now), 0.0)

    def test_stall_alert_once_and_dedup(self):
        plugin = new_plugin(mod)
        plugin._enabled = True
        sent = []
        plugin._notify = lambda *a, **k: sent.append((a, k)) or True
        plugin._mp_downloading_info = {"abc": {
            "title": "家在澳门", "eps": "S01E01-E04",
            "torrent_name": "Here.We.Belong.S01E01-E04.COLAWEB",
            "site": "馒头", "sid": 856, "submit_at": "", "poster": ""}}
        plugin._mp_stall_alerted = {}
        import time as _t
        torrents = {"abc": {"progress": 0.0, "seeders": 0,
                            "state": "stalledDL",
                            "added_on": int(_t.time()) - 3 * 3600,
                            "name": "x"}}
        plugin._mp_stall_alert_once({"abc"}, torrents)
        plugin._mp_stall_alert_once({"abc"}, torrents)
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][1].get("category"), "alert")
        self.assertIn("下载停滞", sent[0][0][0])


class Wording2632Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (pathlib.Path(__file__).resolve().parent.parent
                    / '__init__.py').read_text(encoding='utf-8')

    def test_version(self):
        m = re.search(r'plugin_version = "(\d+)\.(\d+)\.(\d+)"', self.text)
        self.assertGreaterEqual(tuple(int(x) for x in m.groups()), (2, 6, 32))

    def test_target_vs_pack_wording(self):
        self.assertIn("已覆盖目标", self.text)
        self.assertIn("合集包内共", self.text)
        self.assertIn("target_eps=set(todo)", self.text)


if __name__ == '__main__':
    unittest.main()
