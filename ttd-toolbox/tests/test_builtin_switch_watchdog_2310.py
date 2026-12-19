# -*- coding: utf-8 -*-
"""v2.3.10 内置 Re0 监控开关看门狗（插件内部逻辑）回归。

覆盖：开关开→自动关+备份+通知一次；开关关→无动作；
关闭失败→告警且同一事件不刷屏；dry_run 不改文件不通知。
"""
import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mp_ttd_toolbox", ROOT / "plugin.py")
toolbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolbox)

KEY = toolbox.RE0_BUILTIN_SWITCH_KEY


class WatchdogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = pathlib.Path(self.tmp.name) / "user.env"
        self.sent = []

    def tearDown(self):
        self.tmp.cleanup()

    def notify(self, text):
        self.sent.append(text)
        return True, ""

    def write_env(self, switch):
        self.env.write_text(
            "ENV_OTHER=keep-me\n%s=%s\nENV_TG_BOT_TOKEN=fake\n" % (KEY, switch),
            encoding="utf-8")

    def test_switch_on_auto_disabled_and_notified_once(self):
        self.write_env("1")
        state = {}
        r = toolbox._builtin_switch_watchdog(
            state, env_path=self.env, notify_fn=self.notify,
            now_str="2026-12-19 14:00:00")
        self.assertEqual(r["action"], "disabled")
        self.assertTrue(r["notified"])
        self.assertEqual(toolbox._read_builtin_switch(self.env), "0")
        # 其他配置原样保留
        self.assertIn("ENV_OTHER=keep-me", self.env.read_text())
        # 改前备份存在且含原值
        backup = self.env.with_name(r["backup"])
        self.assertTrue(backup.exists())
        self.assertIn(KEY + "=1", backup.read_text())
        self.assertEqual(len(self.sent), 1)
        self.assertIn("已自动关闭", self.sent[0])
        # 下一轮开关已关：无动作、不再通知
        r2 = toolbox._builtin_switch_watchdog(
            state, env_path=self.env, notify_fn=self.notify,
            now_str="2026-12-19 14:05:00")
        self.assertEqual(r2["action"], "none")
        self.assertEqual(len(self.sent), 1)

    def test_switch_off_no_action(self):
        self.write_env("0")
        r = toolbox._builtin_switch_watchdog(
            {}, env_path=self.env, notify_fn=self.notify)
        self.assertEqual(r["action"], "none")
        self.assertEqual(self.sent, [])

    def test_disable_failure_alerts_once(self):
        self.write_env("1")
        orig = toolbox._disable_builtin_switch
        toolbox._disable_builtin_switch = lambda p, n=None: (False, "模拟失败", "x.bak")
        try:
            state = {}
            r = toolbox._builtin_switch_watchdog(
                state, env_path=self.env, notify_fn=self.notify,
                now_str="2026-12-19 14:00:00")
            self.assertEqual(r["action"], "disable_failed")
            self.assertEqual(len(self.sent), 1)
            self.assertIn("自动关闭失败", self.sent[0])
            # 同一事件下一轮不刷屏
            r2 = toolbox._builtin_switch_watchdog(
                state, env_path=self.env, notify_fn=self.notify,
                now_str="2026-12-19 14:05:00")
            self.assertEqual(r2["action"], "disable_failed")
            self.assertEqual(len(self.sent), 1)
        finally:
            toolbox._disable_builtin_switch = orig

    def test_dry_run_no_change_no_notify(self):
        self.write_env("1")
        r = toolbox._builtin_switch_watchdog(
            {}, dry_run=True, env_path=self.env, notify_fn=self.notify)
        self.assertEqual(r["action"], "would_disable")
        self.assertEqual(toolbox._read_builtin_switch(self.env), "1")
        self.assertEqual(self.sent, [])

    def test_version_bumped(self):
        self.assertEqual(toolbox.PLUGIN_MANIFEST["version"],
                         json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"])


if __name__ == "__main__":
    unittest.main()
