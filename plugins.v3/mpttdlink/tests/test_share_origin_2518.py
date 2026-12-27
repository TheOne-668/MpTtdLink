# -*- coding: utf-8 -*-
"""2.5.18 分享整理最初来源标注：沧元图 E107/E108 实例。

MP 下载→传115→分享整理入库，分享行来源保留 115/分享整理，
origin 标注 MP-PT/站名+时间，继承 HQ/10bit/体积，积分不重复。
"""
import unittest

from _harness import load_plugin

M = load_plugin()


def _share(eps, at, fname):
    return {"title": "沧元图", "sid": 1, "eps": eps, "at_raw": at,
            "source": "115 分享整理", "resolution": "2160p",
            "quality": "WEB-DL", "size": "", "torrent_name": fname,
            "points": None, "status": "最新入库", "channel": "cloud"}


def _pt(eps, at, site, tname, size):
    return {"title": "沧元图", "sid": 1, "eps": eps, "at_raw": at,
            "source": "MP-PT", "source_sub": site, "resolution": "2160p",
            "quality": "WEB-DL", "size": size, "torrent_name": tname,
            "points": None, "status": "已入库", "channel": "pt"}


class ShareOriginTest(unittest.TestCase):
    def test_cangyuantu_e107_e108(self):
        transfers = [
            _share("S01E108", "2026-12-18 13:02:00",
                   "Cang.Yuan.Tu.S01E108.2160p.WEB-DL.SDR.H.265.10-bit.AAC.2.0-UBWEB.strm"),
            _share("S01E107", "2026-12-18 12:49:00",
                   "Cang.Yuan.Tu.S01E107.2160p.WEB-DL.SDR.H.265.10-bit.AAC.2.0-ADWeb.strm"),
        ]
        downloads = [
            _pt("S01E108", "2026-12-18 10:12:00", "UBits",
                "Cang Yuan Tu S01E108 2160p HQ WEB-DL H265 10bit AAC-UBWEB", "2.8 GB"),
            _pt("S01E107", "2026-12-11 10:14:00", "观众",
                "Cang Yuan Tu S01E107 2160p HQ WEB-DL H265 10bit AAC-ADWeb", "335.6 MB"),
        ]
        M.MpTtdLink._annotate_share_origin(transfers, downloads)
        e108, e107 = transfers
        self.assertEqual(e107["source"], "MP-PT/观众")  # 2.6.28 来源列回填最初来源
        self.assertEqual(e107["origin_source"], "MP-PT/观众")
        self.assertEqual(e107["origin_at_raw"], "2026-12-11 10:14:00")
        self.assertEqual(e107["size"], "335.6 MB")
        self.assertIn("HQ", e107["quality"])
        self.assertIn("10bit", e107["quality"])
        self.assertIsNone(e107["points"])
        self.assertEqual(e108["origin_source"], "MP-PT/UBits")
        self.assertEqual(e108["origin_at_raw"], "2026-12-18 10:12:00")
        self.assertEqual(e108["size"], "2.8 GB")
        self.assertIn("HQ", e108["quality"])

    def test_active_subscribe_and_monitor(self):
        transfers = [
            _share("S01E05", "2026-12-18 12:00:00", "Show.S01E05.1080p.WEB-DL.mkv"),
            {"title": "沧元图", "sid": 1, "eps": "S01E05",
             "at_raw": "2026-12-17 09:00:00", "source": "主动订阅（Re0）",
             "resolution": "1080p", "quality": "WEB-DL", "size": "1.2 GB",
             "torrent_name": "Show S01E05 1080p WEB-DL", "points": 5,
             "status": "已转存", "channel": "cloud"},
        ]
        M.MpTtdLink._annotate_share_origin(transfers, [])
        self.assertEqual(transfers[0]["origin_source"], "主动订阅（Re0）")
        self.assertEqual(transfers[0]["size"], "1.2 GB")
        # 积分只计原始来源一次，分享行不重复
        self.assertIsNone(transfers[0]["points"])

    def test_no_origin_no_fabrication(self):
        transfers = [_share("S01E01", "2026-12-18 12:00:00", "X.S01E01.mkv")]
        M.MpTtdLink._annotate_share_origin(transfers, [])
        self.assertNotIn("origin_source", transfers[0])

    def test_future_origin_rejected(self):
        transfers = [_share("S01E107", "2026-12-18 12:49:00", "X.S01E107-ADWeb.strm")]
        downloads = [_pt("S01E107", "2026-12-19 10:14:00", "观众",
                         "X S01E107 HQ-ADWeb", "335.6 MB")]
        M.MpTtdLink._annotate_share_origin(transfers, downloads)
        self.assertNotIn("origin_source", transfers[0])


if __name__ == "__main__":
    unittest.main()


class WashDeleteOriginTest(unittest.TestCase):
    def test_wash_two_origins(self):
        wash = _share("S01E107", "2026-12-18 12:49:00",
                      "Cang.S01E107.2160p.WEB-DL.HQ-ADWeb.strm")
        wash["status"] = "洗版入库"
        transfers = [wash]
        downloads = [
            _pt("S01E107", "2026-12-11 10:14:00", "观众",
                "Cang S01E107 2160p HQ WEB-DL-ADWeb", "335.6 MB"),
            _pt("S01E107", "2026-12-01 09:00:00", "UBits",
                "Cang S01E107 1080p WEB-DL-UBWEB", "200 MB"),
        ]
        # 旧版已入库记录（被洗版版本）用分享整理旧行模拟
        old_share = _share("S01E107", "2026-12-02 12:00:00",
                           "Cang.S01E107.1080p.WEB-DL-UBWEB.strm")
        transfers.append(old_share)
        M.MpTtdLink._annotate_share_origin(transfers, downloads)
        self.assertEqual(wash["origin_source"], "MP-PT/观众")
        self.assertEqual(wash["prev_origin_source"], "MP-PT/UBits")
        self.assertEqual(wash["prev_origin_at_raw"], "2026-12-01 09:00:00")

    def test_delete_two_origins(self):
        dele = _share("S01E108", "2026-12-18 13:02:00",
                      "Cang.S01E108.1080p.WEB-DL-XXX.strm")
        dele["status"] = "已删除"
        dele["resolution"] = "1080p"
        transfers = [dele]
        downloads = [
            _pt("S01E108", "2026-12-18 10:12:00", "UBits",
                "Cang S01E108 2160p HQ WEB-DL-UBWEB", "2.8 GB"),
            _pt("S01E108", "2026-12-17 08:00:00", "观众",
                "Cang S01E108 1080p WEB-DL-XXX", "300 MB"),
        ]
        M.MpTtdLink._annotate_share_origin(transfers, downloads)
        # 删除版本最初来源按文件名匹配观众版；保留版本为最近已入库 UBits 版
        self.assertEqual(dele["origin_source"], "MP-PT/观众")
        self.assertEqual(dele["prev_origin_source"], "MP-PT/UBits")
        self.assertEqual(dele["prev_origin_at_raw"], "2026-12-18 10:12:00")
