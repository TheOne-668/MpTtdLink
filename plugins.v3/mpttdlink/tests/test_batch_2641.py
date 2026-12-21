# v2.6.41：多来源悬浮详细构成 + 下载中在途并集 + MP 网关认领窗 48h
import unittest

from _harness import load_plugin, package_version


class Batch2641Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_plugin()
        cls.P = cls.mod.MpTtdLink

    def test_version(self):
        self.assertEqual(self.P.plugin_version, package_version())
        self.assertGreaterEqual(
            tuple(int(x) for x in package_version().split(".")),
            (2, 6, 41))

    def test_multi_site_detail_lists_eps_per_site(self):
        rec = {"title": "炼气十万年", "sid": 802,
               "eps": "S01E01,E02,E399,E400,E404",
               "source": "主动订阅", "source_cat": "主动订阅",
               "source_sub": "", "is_ttd_history": True,
               "status": "已入库"}
        ev = [
            {"title": "炼气十万年", "sid": 802, "eps": "S01E404",
             "source_cat": "MP-PT", "source_sub": "观众",
             "status": "最新入库"},
            {"title": "炼气十万年", "sid": 802, "eps": "S01E399",
             "source_cat": "MP-PT", "source_sub": "馒头",
             "status": "已入库"},
        ]
        cat, sub, detail = self.P._detailed_origin_evidence(rec, [rec] + ev)
        self.assertEqual((cat, sub), ("MP-PT", "多站"))
        self.assertIn("多站构成（按集）：", detail)
        self.assertIn("· 观众：S01 E404（1集）", detail)
        self.assertIn("· 馒头：S01 E399（1集）", detail)
        self.assertIn("其余 3 集无详细来源证据", detail)

    def test_multi_source_detail_ranges_and_cats(self):
        rec = {"title": "家在澳门", "sid": 856, "eps": "S01E01-E06",
               "source": "115 网盘整理", "status": "已入库"}
        ev = [
            {"title": "家在澳门", "sid": 856, "eps": "S01E01-E04",
             "source_cat": "MP-PT", "source_sub": "馒头",
             "status": "下载中"},
            {"title": "家在澳门", "sid": 856, "eps": "S01E05-E06",
             "source_cat": "主动订阅", "source_sub": "观影",
             "status": "已入库"},
        ]
        cat, sub, detail = self.P._detailed_origin_evidence(rec, [rec] + ev)
        self.assertEqual(sub, "多来源")
        self.assertIn("多来源构成（按集）：", detail)
        self.assertIn("· MP-PT/馒头：S01 E01-E04（4集）", detail)
        self.assertIn("· TTD搜索/观影：S01 E05-E06（2集）", detail)
        self.assertNotIn("无详细来源证据", detail)

    def test_sparse_single_site_detail(self):
        eps = ",".join("E%02d" % i for i in range(1, 289))
        rec = {"title": "完美世界", "sid": 17, "eps": "S01" + eps,
               "source": "主动订阅", "is_ttd_history": True,
               "status": "已入库"}
        ev = [{"title": "完美世界", "sid": 17, "eps": "S01E288",
               "source_cat": "MP-PT", "source_sub": "憨憨",
               "status": "已入库"}]
        cat, sub, detail = self.P._detailed_origin_evidence(rec, [rec] + ev)
        self.assertEqual((cat, sub), ("MP-PT", "憨憨等"))
        self.assertIn("· 憨憨：S01 E288（1集）", detail)
        self.assertIn("其余 287 集无详细来源证据", detail)

    def test_downloading_ep_keys(self):
        rows = [
            # 家在澳门 E01-E04 长下载（claim 已 TIMED_OUT 场景）
            {"title": "家在澳门", "tmdb_id": "279592",
             "eps": "S01E01-E04", "status": "下载中"},
            {"title": "家在澳门", "tmdb_id": "279592",
             "eps": "S01E05-E06", "status": "已入库·本地"},
            {"title": "某电影", "tmdb_id": "123", "eps": "电影",
             "status": "洗版下载中"},
            {"title": "失败片", "tmdb_id": "9", "eps": "S01E01",
             "status": "下载中", "is_failed": True},
        ]
        keys = self.P._downloading_ep_keys(rows)
        self.assertEqual(len(keys), 5)  # 4 集 + 电影 1
        self.assertIn(("279592", 1, 4), keys)
        self.assertIn(("123", 0, 0), keys)

    def test_gateway_mp_claim_ttl_48h(self):
        import os
        from _harness import ROOT
        with open(os.path.join(ROOT, "gateway", "submission.py"),
                  encoding="utf-8") as fh:
            self.assertIn("ttl_seconds=48 * 3600", fh.read())


if __name__ == "__main__":
    unittest.main()
