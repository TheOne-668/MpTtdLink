#!/usr/bin/env python3
"""2.5.68 发包通知开关默认值（哥哥定，以其现行设置为默认）。

四处一致：NOTIFY_DEFAULTS/类属性、init_plugin 缺字段回退、
get_form 默认模型与标签文案、Vue Config.vue 默认值与标签。
已有显式配置不被覆盖。
"""
import os
import re
import unittest

from _harness import ROOT, load_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink

EXPECTED = {
    "linked": False, "link_failed": True, "unlinked": False,
    "ingest": True, "auto_gapfill": True, "gapfill": False,
    "wash": False, "movie_oneshot": False, "alert": True,
}
LABELS = {
    "linked": "已联动（默认关）", "link_failed": "联动失败（默认开）",
    "unlinked": "已取消联动（默认关）",
    "ingest": "入库（含洗版入库、整理失败，默认开）",
    "auto_gapfill": "新增订阅补全（默认开）",
    "gapfill": "一键补全汇总（默认关）",
    "wash": "一键洗版汇总（默认关）",
    "movie_oneshot": "电影一次性搜索（默认关）",
    "alert": "验真告警与异常（默认开）",
}


class NotifyDefaults2568Test(unittest.TestCase):
    def test_class_defaults(self):
        self.assertEqual(P.plugin_version, package_version())
        self.assertEqual(P.NOTIFY_DEFAULTS, EXPECTED)
        self.assertEqual(P._notify_switches, EXPECTED)
        self.assertIs(P._notify_enabled, True)
        self.assertIs(P._integrated_notify, True)

    def test_init_missing_fields_fall_back(self):
        plugin = P()
        plugin._start_background = lambda *a, **k: None
        plugin.init_plugin({"enabled": False})
        self.assertIs(plugin._notify_enabled, True)
        self.assertIs(plugin._integrated_notify, True)
        self.assertEqual(plugin._notify_switches, EXPECTED)

    def test_init_explicit_values_preserved(self):
        plugin = P()
        plugin._start_background = lambda *a, **k: None
        plugin.init_plugin({
            "enabled": False, "notify": False, "integrated_notify": False,
            "notify_linked": True, "notify_ingest": False,
            "notify_gapfill": True,
        })
        self.assertIs(plugin._notify_enabled, False)
        self.assertIs(plugin._integrated_notify, False)
        self.assertEqual(plugin._notify_switches,
                         {**EXPECTED, "linked": True, "ingest": False,
                          "gapfill": True})

    def test_get_form_model_and_labels(self):
        plugin = P()
        form, model = plugin.get_form()
        self.assertIs(model["notify"], True)
        self.assertIs(model["integrated_notify"], True)
        for cat, want in EXPECTED.items():
            self.assertIs(model["notify_" + cat], want, cat)
        text = repr(form)
        for cat, label in LABELS.items():
            if cat == "alert":
                continue
            self.assertIn("通知：" + label, text, cat)
        self.assertIn("整合通知（接管真入库，默认开）", text)
        self.assertIn("发送通知（总开关，默认开）", text)

    def test_vue_defaults_and_labels(self):
        cfg = open(os.path.join(ROOT, "frontend/src/Config.vue"),
                   encoding="utf-8").read()
        for cat, want in EXPECTED.items():
            if cat == "gapfill":
                # Phase 2C：已移除前端死开关 notify_gapfill，新增独立告警开关 notify_alert
                continue
            m = re.search(r"notify_%s:\s*(true|false)" % cat, cfg)
            self.assertIsNotNone(m, cat)
            self.assertEqual(m.group(1), "true" if want else "false", cat)
            self.assertIn('label="%s"' % LABELS[cat], cfg, cat)
        self.assertIn("integrated_notify: true", cfg)
        self.assertIn("notify: true", cfg)
        self.assertIn("整合通知（下载/转存/真入库，默认开）", cfg)
        self.assertNotIn("默认全开", cfg)

    def test_notify_missing_switches_use_defaults(self):
        plugin = P()
        plugin._notify_enabled = True
        plugin._notify_switches = {}
        sent = []
        plugin.post_message = lambda **kw: sent.append(kw)
        for cat in P.NOTIFY_CATEGORIES:
            plugin._notify("t", "x", category=cat)
        self.assertEqual(len(sent), 4)  # 入库/联动失败/新增订阅补全/验真告警


if __name__ == "__main__":
    unittest.main()
