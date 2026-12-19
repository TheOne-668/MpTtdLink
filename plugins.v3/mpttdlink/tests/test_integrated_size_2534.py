# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.34 真入库大小计算修复单测。"""
import unittest
from _harness import load_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink

class Size2534(unittest.TestCase):
    def test_version(self):
        self.assertEqual(P.plugin_version, package_version())

    def test_pack_size_divided_by_ep_count(self):
        # 光阴之外实证：整包128.5GB覆盖53集，逐集约2.4GB，51集合计约123.6GB非6.4TB
        per = P._integrated_size_text(
            {"kind": "tv"}, {"size": "128.5GB", "ep_count": 53}, {})
        total = P._parse_size(per) * 51
        line = P._integrated_size_line(P._fmt_size(total), 51)
        self.assertIn("合计 51 集", line)
        self.assertNotIn("TB", line)
        self.assertLess(P._parse_size(per), 3 * 1024**3)

    def test_emby_file_size_first(self):
        per = P._integrated_size_text(
            {"kind": "tv", "size_bytes": 2 * 1024**3},
            {"size": "128.5GB", "ep_count": 53}, {})
        self.assertEqual(per, "2.0GB")

    def test_org_file_size_second(self):
        per = P._integrated_size_text(
            {"kind": "tv"}, {"size": "128.5GB", "ep_count": 53},
            {"file_size": 3 * 1024**3})
        self.assertEqual(per, "3.0GB")

    def test_tv_missing_ep_count_no_guess(self):
        self.assertEqual(P._integrated_size_text(
            {"kind": "tv"}, {"size": "128.5GB"}, {}), "")

    def test_movie_pack_is_single(self):
        per = P._integrated_size_text(
            {"kind": "movie"}, {"size": "12.0GB"}, {})
        self.assertEqual(per, "12.0GB")

    def test_old_inflated_snapshot_no_compare(self):
        line = P._integrated_size_line("123.6GB", 51, "128.5GB", 1)
        self.assertNotIn("128.5GB", line)
        self.assertIn("单集平均", line)

    def test_wash_compare_same_scope(self):
        line = P._integrated_size_line("72.8GB", 32, "1.99GB", 1)
        self.assertIn("单集平均", line)

if __name__ == "__main__":
    unittest.main()
