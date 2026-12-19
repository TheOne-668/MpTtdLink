# -*- coding: utf-8 -*-
"""2.5.54 整理垃圾治理单测：广告命中/剥前缀/英文兜底/字幕白名单/分类。"""
import unittest
from _harness import load_plugin
MOD = load_plugin(); P = MOD.MpTtdLink

MAIN = ("追光寻影（www.sjgy99.com）你好，李焕英 Hi, Mom 2021 "
        "WEB-DL 1080p H264 AAC-国语.中英字幕.mp4")

class T(unittest.TestCase):
    def test_strip_ad_prefix(self):
        self.assertTrue(P._integrated_strip_ad_prefix(MAIN).startswith("你好，李焕英"))
        self.assertTrue(P._integrated_strip_ad_prefix(
            "【高清影视之家发布 www.HDBTHD.com】八佰.The.Eight.Hundred.2020"
            ".2160p.WEB-DL.mkv").startswith("八佰"))
    def test_ad_hit(self):
        self.assertEqual(P._integrated_ad_hit("爸爸看片用什么 高清完整版.mp4"), "strong")
        self.assertEqual(P._integrated_ad_hit(
            "【更多无水印蓝光原盘请访问 www.HDBTHD.com】.MP4"), "strong")
        self.assertEqual(P._integrated_ad_hit(MAIN), "")
        self.assertEqual(P._integrated_ad_hit("你好，李焕英.2021.1080p.srt"), "")
    def test_english_title(self):
        self.assertEqual(P._integrated_english_title(MAIN), "Hi, Mom")
    def test_classify(self):
        cls, _ = P._integrated_classify_failure(
            {"status": "unrecognized", "file_name": "爸爸看片用什么 高清完整版.mp4"})
        self.assertEqual(cls, "ad_context")
        cls, _ = P._integrated_classify_failure(
            {"status": "unrecognized", "file_name": "某片.2021.1080p.WEB-DL.ass"})
        self.assertEqual(cls, "ignore")
        cls, _ = P._integrated_classify_failure(
            {"status": "unrecognized", "file_name": MAIN,
             "extra": {"recognition": {"reason_code": "tmdb_no_match",
                                       "context": {}}}})
        self.assertEqual(cls, "auto_retry")
if __name__ == "__main__":
    unittest.main()
