# -*- coding: utf-8 -*-
"""v2.5.23 显示名统一：MP-TTD联动，插件 ID 不变。"""
import json
import os
import re
import unittest

from _harness import PLUGIN_PATH, package_path


class DisplayName2523Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            cls.src = fh.read()

    def test_plugin_name_and_id(self):
        self.assertIn('plugin_name = "MP-TTD联动"', self.src)
        self.assertIn("class MpTtdLink(_PluginBase):", self.src)
        self.assertIn('plugin_config_prefix = "mpttdlink_"', self.src)

    def test_sidebar_and_console_title(self):
        self.assertIn('"title": "MP-TTD联动"', self.src)
        self.assertIn('"text": "MP-TTD联动控制台"', self.src)
        self.assertNotIn('"TTD 联动"', self.src)

    def test_package_metadata(self):
        with open(package_path(), encoding="utf-8") as fh:
            pkg = json.load(fh)
        self.assertIn("MpTtdLink", pkg)
        self.assertEqual(pkg["MpTtdLink"]["name"], "MP-TTD联动")
        m = re.search(r'plugin_version = "([^"]+)"', self.src)
        self.assertIsNotNone(m)
        self.assertEqual(pkg["MpTtdLink"]["version"], m.group(1))


if __name__ == "__main__":
    unittest.main()
