# -*- coding: utf-8 -*-
"""2.6.92 快捷配置与插件配置联动 + 说明右对齐。"""
import os
import unittest

from _harness import ROOT, load_plugin

QUICK = ["allowed_providers", "max_sel_points", "daily_points_cap",
         "hdhaven_daily_points_cap", "pack_text_fallback", "auto_wash_scan",
         "wash_exclude_iso", "wash_exclude_bdmv", "wash_exclude_sensitive",
         "wash_exclude_protect", "wash_exclude_strm_no_info", "paid_strategy",
         "wash_min_size_gain_pct", "re0_unknown_points_as_free"]


class QuickConfigLinkage2692Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_plugin()
        with open(os.path.join(ROOT, "frontend/src/AppPage.vue"),
                  encoding="utf-8") as fh:
            cls.vue = fh.read()
        with open(os.path.join(ROOT, "frontend/src/Config.vue"),
                  encoding="utf-8") as fh:
            cls.cfg = fh.read()

    def test_form_and_config_page_cover_quick_keys(self):
        plugin = self.mod.MpTtdLink()
        form, model = plugin.get_form()
        text = repr(form)
        for k in QUICK:
            self.assertIn(k, text, f"get_form 缺快捷键 {k}")
            self.assertIn(k, model, f"get_form model 缺 {k}")
            self.assertIn("config." + k, self.cfg, f"Config.vue 缺 {k}")

    def test_save_config_readback_applies_runtime(self):
        plugin = self.mod.MpTtdLink()
        store = {"enabled": True, "paid_strategy": "balanced"}
        plugin.get_config = lambda: dict(store)
        plugin.update_config = lambda full: store.update(full) or True
        resp = plugin.api_save_config({"paid_strategy": "quality",
                                       "daily_points_cap": 200})
        self.assertTrue(resp["success"], resp)
        self.assertEqual(store["paid_strategy"], "quality")
        self.assertEqual(store["daily_points_cap"], 200)
        self.assertEqual(plugin._paid_strategy, "quality")
        self.assertEqual(self.mod.RUNTIME_CFG["daily_points_cap"], 200)
        self.assertEqual(resp["data"]["saved"]["paid_strategy"], "quality")

    def test_save_config_readback_mismatch_not_applied(self):
        plugin = self.mod.MpTtdLink()
        plugin._paid_strategy = "balanced"
        plugin.get_config = lambda: {"paid_strategy": "balanced"}
        plugin.update_config = lambda full: True  # 落库丢失模拟
        resp = plugin.api_save_config({"paid_strategy": "save"})
        self.assertFalse(resp["success"], resp)
        self.assertEqual(plugin._paid_strategy, "balanced")

    def test_frontend_linkage_and_note_align(self):
        self.assertIn("与插件配置联动", self.vue)
        self.assertIn("保存回执缺字段", self.vue)
        self.assertIn("delete cleared[k]", self.vue)
        self.assertIn("JSON.stringify(s?.quick_config", self.vue)
        self.assertIn(".qc-td-note > span { display: block; text-align: right; }",
                      self.vue)
        self.assertIn("width: 168px; padding: 0 20px 0 6px !important; "
                      "text-align: right !important", self.vue)


if __name__ == "__main__":
    unittest.main()
