# -*- coding: utf-8 -*-
"""MP-TTD 联动工具箱冒烟测试：manifest 同步、动作齐全、纯函数解析。"""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
toolbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolbox)


class ManifestTest(unittest.TestCase):
    def test_plugin_json_matches_manifest(self):
        on_disk = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk, toolbox.PLUGIN_MANIFEST)

    def test_six_actions(self):
        action = next(i for i in toolbox.PLUGIN_MANIFEST["inputs"] if i["name"] == "action")
        self.assertEqual(
            [o["value"] for o in action["options"]],
            ["reconcile", "backfill", "run_due", "re0_gate", "deeplink_guard", "sync_guard"],
        )

    def test_no_private_identifiers(self):
        text = (ROOT / "plugin.py").read_text(encoding="utf-8")
        for needle in ("192." + "168.", "100." + "81.", "Hana" + "-local"):
            self.assertNotIn(needle, text)


class PureFunctionTest(unittest.TestCase):
    def test_parse_json(self):
        self.assertEqual(toolbox._parse_json('{"a": 1}'), {"a": 1})
        self.assertIsNone(toolbox._parse_json(""))
        self.assertIn("_raw", toolbox._parse_json("not json"))

    def test_as_int(self):
        self.assertEqual(toolbox._as_int("42"), 42)
        self.assertIsNone(toolbox._as_int("x"))
        self.assertEqual(toolbox._as_int(None, 7), 7)

    def test_missing_text(self):
        self.assertTrue(toolbox._missing_text([1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
