# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.55 八佰洗版通知：电影大小不写单集、已有旧版对比
时洗版原因不写无旧版可比。"""
import pathlib
import unittest
from _harness import load_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink
SRC = pathlib.Path(__file__).resolve().parent.parent.joinpath(
    "__init__.py").read_text(encoding="utf-8")


class WashMovieNotify2555(unittest.TestCase):
    def test_version(self):
        self.assertEqual(P.plugin_version, package_version())
        self.assertEqual(P.plugin_version, package_version())

    def test_movie_size_no_single_episode(self):
        line = P._integrated_size_line("36.4GB", 1, "18.38GB", 1, "movie")
        self.assertEqual(line, "💾 大小：18.38GB → 36.4GB")
        self.assertNotIn("单集", line)

    def test_tv_single_episode_unchanged(self):
        line = P._integrated_size_line("36.4GB", 1, "18.38GB", 1, "tv")
        self.assertIn("大小（单集）", line)
        line2 = P._integrated_size_line("72.8GB", 32, "1.99GB", 1)
        self.assertIn("单集平均", line2)

    def test_babai_reason_high_bitrate(self):
        nd = P._parse_title_quality("WEB-DL 2160p DV HDR Vivid HQ")
        nd["high_bitrate"] = True
        nd["size_bytes"] = P._parse_size("36.4GB")
        nd["ep_count"] = 1
        od = P._parse_title_quality("WEB-DL 2160p DV HDR Vivid")
        od["size_bytes"] = P._parse_size("18.38GB")
        od["ep_count"] = 1
        reason = P._wash_reason_from_keys(nd, od)
        self.assertEqual(reason, "高码提升：非高码 → 高码（HQ）")
        self.assertNotIn("无旧版可比", reason)

    def test_download_recompute_guard_present(self):
        # 下载通知旧版兜底补上后重推导、真入库 generic 变体同口径
        self.assertIn("\"无旧版可比\" in wash_reason", SRC)
        self.assertIn("r.startswith(\"按规则组判定为更优版本\")", SRC)
        self.assertEqual(SRC.count("old_size if is_wash else \"\""), 3)


if __name__ == "__main__":
    unittest.main()
