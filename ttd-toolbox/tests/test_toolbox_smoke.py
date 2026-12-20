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

    def test_actions(self):
        inputs = {i["name"]: i for i in toolbox.PLUGIN_MANIFEST["inputs"]}
        self.assertEqual(
            [o["value"] for o in inputs["action_common"]["options"]],
            ["backfill", "sync_config", "re0_gate"],
        )
        self.assertEqual(
            [o["value"] for o in inputs["action"]["options"]],
            ["", "reconcile", "run_due", "deeplink_guard", "sync_guard", "re0_gate", "share_ledger"],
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


class ConfigSync236Test(unittest.TestCase):
    """2.3.6 MP 唯一配置源：只读拉取、令牌只存凭据文件、失败告警。"""

    def test_sync_ok_stores_token_not_in_state(self):
        import tempfile, os, stat
        orig = toolbox._http
        toolbox._http = lambda *a, **k: (200, {"success": True, "data": {
            "source": "MpTtdLink", "version": "2.5.17",
            "sync_at": "2026-12-18 14:00:00",
            "ttd_base_url": "http://127.0.0.1:12366",
            "mp_base_url": "http://127.0.0.1:3001",
            "ttd_token": "test-ttd-token", "ttd_token_configured": True}}, False)
        try:
            with tempfile.TemporaryDirectory() as td:
                state = toolbox._sync_config_from_mp(
                    "http://127.0.0.1:3001", "test-mp-token", pathlib.Path(td))
                self.assertEqual(state["status"], "ok")
                self.assertNotIn("test-ttd-token", json.dumps(state))
                creds = json.loads((pathlib.Path(td) / "credentials.json").read_text())
                self.assertEqual(creds["ttd_token"], "test-ttd-token")
                mode = stat.S_IMODE(os.stat(pathlib.Path(td) / "credentials.json").st_mode)
                self.assertEqual(mode, 0o600)
                saved = json.loads((pathlib.Path(td) / "sync_state.json").read_text())
                self.assertNotIn("test-ttd-token", json.dumps(saved))
        finally:
            toolbox._http = orig

    def test_sync_failure_is_visible(self):
        import tempfile
        orig = toolbox._http
        toolbox._http = lambda *a, **k: (401, {"success": False, "message": "unauthorized"}, False)
        try:
            with tempfile.TemporaryDirectory() as td:
                state = toolbox._sync_config_from_mp(
                    "http://127.0.0.1:3001", "bad", pathlib.Path(td))
                self.assertEqual(state["status"], "error")
                self.assertIn("401", state["error"])
        finally:
            toolbox._http = orig

    def test_readonly_labels(self):
        for name in ("ttd_base_url", "ttd_token", "mp_base_url", "mp_token"):
            inp = next(i for i in toolbox.PLUGIN_MANIFEST["inputs"] if i["name"] == name)
            self.assertIn("只读", inp["label"])

    def test_run_ignores_form_tokens(self):
        import os, tempfile
        orig = toolbox._sync_config_from_mp
        seen = {}

        def fake_sync(mp_base, mp_token, data_dir, dry_run=False):
            seen["mp_base"] = mp_base
            seen["mp_token"] = mp_token
            return {"status": "ok", "sync_at": "2026-12-18 14:00:00"}

        toolbox._sync_config_from_mp = fake_sync
        old_env = {k: os.environ.pop(k, None)
                   for k in ("MP_API_TOKEN", "TGTO_OPENAPI_TOKEN",
                             "MP_BASE_URL", "TGTO_OPENAPI_BASE_URL")}
        try:
            with tempfile.TemporaryDirectory() as td:
                pathlib.Path(td, "credentials.json").write_text(json.dumps(
                    {"mp_token": "private-mp-token",
                     "ttd_token": "private-ttd-token"}), encoding="utf-8")
                result = toolbox.run(
                    {"action": "sync_config", "mp_token": "bogus-form-token",
                     "ttd_token": "bogus-form-token",
                     "mp_base_url": "http://invalid.example:9998"},
                    {"data_dir": td})
                self.assertEqual(result["config_sync"]["status"], "ok")
                self.assertEqual(seen["mp_token"], "private-mp-token")
                self.assertEqual(seen["mp_base"], "http://127.0.0.1:3001")
        finally:
            toolbox._sync_config_from_mp = orig
            for k, v in old_env.items():
                if v is not None:
                    os.environ[k] = v
