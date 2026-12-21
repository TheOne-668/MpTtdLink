# v2.6.22 回归：最新记录「主动订阅」无具体来源治本
# 哥哥 2026-12-21 截图：炼气十万年/喜人奇妙夜/完美世界/遮天
# 00:12 直转兜底整季包只显示「主动订阅」，无详细来源。
import unittest

from _harness import load_plugin, new_plugin, package_version


class ActiveSourceDetail2622Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_plugin()

    def setUp(self):
        self.p = new_plugin(self.mod)
        self.p._integrated_ctx_fallback = lambda *a, **k: {}

    def test_version(self):
        self.assertEqual(self.mod.MpTtdLink.plugin_version, package_version())
        self.assertGreaterEqual(
            tuple(int(x) for x in package_version().split(".")), (2, 6, 22))

    def _pack(self, title, sid, eps):
        return {"title": title, "sid": sid, "eps": eps,
                "at_raw": "2026-12-21 00:12:16", "source": "主动订阅",
                "source_cat": "主动订阅", "source_sub": "",
                "origin_source": "主动订阅", "is_ttd_history": True,
                "status": "已入库", "channel": "pt"}

    def test_direct_pack_recovers_mppt_multi_site(self):
        # 炼气十万年整季包：重叠集证据 MP-PT 观众+馒头 -> MP-PT/多站
        pack = self._pack("炼气十万年", 802, "S01E01,E02,E399,E400,E404")
        transfers = [
            {"title": "炼气十万年", "sid": 802, "eps": "S01E404",
             "source": "MP-PT/观众", "source_cat": "MP-PT",
             "source_sub": "观众", "status": "最新入库",
             "at_raw": "2026-12-20 05:18:26"},
        ]
        downloads = [pack,
                     {"title": "炼气十万年", "sid": 802, "eps": "S01E399",
                      "source": "MP-PT", "source_sub": "馒头",
                      "status": "已入库", "at_raw": "2026-12-19 09:53:44"}]
        self.p._fix_record_labels(transfers, downloads, [])
        self.assertEqual(pack["source_cat"], "MP-PT")
        self.assertEqual(pack["source_sub"], "多站")
        self.assertIn("观众", pack["origin_detail"])
        self.assertIn("馒头", pack["origin_detail"])

    def test_direct_pack_single_site_and_sparse_evidence(self):
        # 雪中悍刀行 E01-E04 证据馒头整包覆盖 -> MP-PT/馒头
        pack = self._pack("雪中悍刀行", 849, "S01E01,E02,E03,E04")
        downloads = [pack,
                     {"title": "雪中悍刀行", "sid": 849,
                      "eps": "S01E01-E04", "source": "MP-PT",
                      "source_sub": "馒头", "status": "已入库",
                      "at_raw": "2026-12-20 22:37:46"}]
        self.p._fix_record_labels([], downloads, [])
        self.assertEqual((pack["source_cat"], pack["source_sub"]),
                         ("MP-PT", "馒头"))
        # 完美世界 288 集仅 1 条憨憨证据 -> 憨憨等，不整包冒充单站
        eps = ",".join("E%02d" % i for i in range(1, 289))
        pack2 = self._pack("完美世界", 17, "S01" + eps)
        downloads2 = [pack2,
                      {"title": "完美世界", "sid": 17, "eps": "S01E288",
                       "source": "MP-PT", "source_sub": "憨憨",
                       "status": "已入库", "at_raw": "2026-09-24 18:52:44"}]
        self.p._fix_record_labels([], downloads2, [])
        self.assertEqual((pack2["source_cat"], pack2["source_sub"]),
                         ("MP-PT", "憨憨等"))

    def test_no_evidence_labels_direct_fallback_not_bare(self):
        pack = self._pack("无证据剧", 999, "S01E01,E02")
        self.p._fix_record_labels([], [pack], [])
        self.assertEqual(pack["source_cat"], "主动订阅")
        self.assertEqual(pack["source_sub"], "直转兜底")
        self.assertIn("直转兜底", pack["source"])

    def test_bare_event_duplicate_gets_channel_and_hidden(self):
        bare = {"title": "订阅 #None", "sid": None, "eps": "movie",
                "at_raw": "2026-12-20T00:00:06+00:00",
                "source": "主动订阅", "source_cat": "主动订阅",
                "source_sub": "", "status": "已转存", "channel": "cloud"}
        detailed = dict(bare, source="主动订阅（Re0）", source_sub="Re0")
        self.p._fix_record_labels([bare, detailed], [], [])
        self.assertEqual(bare["source_sub"], "Re0")
        self.assertTrue(bare.get("stage_hidden_default"))

    def test_bare_event_no_evidence_channel_unknown(self):
        bare = {"title": "某电影", "sid": None, "eps": "movie",
                "at_raw": "2026-12-20 06:00:03",
                "source": "主动订阅", "source_cat": "主动订阅",
                "source_sub": "", "status": "已转存", "channel": "cloud"}
        self.p._fix_record_labels([bare], [], [])
        self.assertEqual(bare["source_sub"], "渠道未知")

    def test_note_origin_fields_from_candidate(self):
        f = self.mod.MpTtdLink._note_origin_fields(
            {"cand_source": "guanying", "trigger_type": "scheduled"}, 853)
        self.assertEqual(f["source_cat"], "主动订阅")
        self.assertEqual(f["source_sub"], "观影")
        # 无渠道证据的直转兜底候选：标直转兜底，不编造
        f2 = self.mod.MpTtdLink._note_origin_fields(
            [{"_direct_fallback": True, "title": "x.strm"}], 802)
        self.assertEqual(f2["source_sub"], "直转兜底")
        # 整理落点监控转存 -> 频道监控
        f3 = self.mod.MpTtdLink._note_origin_fields(
            {"org_source_path": "/115/监控转存/某剧"}, 1)
        self.assertEqual(f3["source_cat"], "频道监控")

    def test_split_source_label_mppt_dot_and_paren(self):
        f = self.mod._split_source_label
        self.assertEqual(f("MP-PT · 多站"), ("MP-PT", "多站"))
        self.assertEqual(f("MP-PT（多站）"), ("MP-PT", "多站"))
        self.assertEqual(f("主动订阅 · 直转兜底"),
                         ("主动订阅", "直转兜底"))


if __name__ == "__main__":
    unittest.main()


class TtdHistoryChannelPriorityTest(unittest.TestCase):
    def test_re0_channel_beats_mppt_other_version(self):
        rec = {"title": "大鱼海棠", "sid": 900, "eps": "电影",
               "source": "115 网盘整理", "source_sub": "",
               "is_ttd_history": True, "status": "已入库"}
        ev = [
            {"title": "大鱼海棠", "sid": 900, "eps": "电影",
             "source": "主动订阅（Re0）", "source_cat": "主动订阅",
             "source_sub": "Re0", "status": "已入库"},
            {"title": "大鱼海棠", "sid": 900, "eps": "电影",
             "source": "MP-PT", "source_cat": "",
             "source_sub": "UBits", "status": "已入库"},
        ]
        got = load_plugin().MpTtdLink._detailed_origin_evidence(rec, [rec] + ev)
        self.assertEqual(got[:2], ("主动订阅", "Re0"))
