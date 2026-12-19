# -*- coding: utf-8 -*-
"""2.3.18：版本四处源头一致（manifest/plugin.json/README）+ 同步关系文案。"""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AuditBatch2318Test(unittest.TestCase):
    def test_versions(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "tb2318", os.path.join(ROOT, "plugin.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with open(os.path.join(ROOT, "plugin.json"), encoding="utf-8") as fh:
            version = json.load(fh)["version"]
        self.assertEqual(mod.PLUGIN_MANIFEST["version"], version)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        self.assertIn(f"当前版本 **{version}**", readme)
        self.assertIn("max_points` 是本页本地可改项，不随 MP 同步", readme)
        self.assertIn("target_provider` **只读·MP 同步派生**", readme)


if __name__ == "__main__":
    unittest.main()
