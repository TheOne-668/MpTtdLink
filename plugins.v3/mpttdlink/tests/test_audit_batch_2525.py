# -*- coding: utf-8 -*-
"""2.5.25 全面检查批回归：start_ep_back=0、配置 12 字段、整合通知
五条样例/大小口径/积分未知、单项积分 ≤10、规则文案定稿。"""
import os
import re
import unittest

from _harness import ROOT, PLUGIN_PATH, load_plugin, package_version

FIELDS12 = ["auto_wash_scan", "sync_toolbox", "emby_public_host",
            "max_sel_points", "daily_points_cap", "pack_text_fallback",
            "log_display_limit", "ttd_search_timeout",
            "ledger_transferred_ttl_days", "single_ep_max_gb",
            "max_pack_episodes", "allowed_providers"]


class AuditBatch2525Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            cls.src = fh.read()
        cls.mod = load_plugin()
        cfg_path = os.path.join(ROOT, "frontend", "src", "Config.vue")
        with open(cfg_path, encoding="utf-8") as fh:
            cls.config_vue = fh.read()

    def test_version(self):
        self.assertEqual(self.mod.MpTtdLink.plugin_version, package_version())

    def test_start_ep_back_zero_not_or(self):
        self.assertNotIn('config.get("start_ep_back", 3) or 3', self.src)
        self.assertIn('_raw_back_cfg is None', self.src)

    def test_config_12_fields_in_vue_and_defaults(self):
        for f in FIELDS12:
            self.assertIn(f, self.config_vue, f)
        # 保存合并提交：initialConfig 未知键不被冲掉
        self.assertIn("{ ...(props.initialConfig || {}), ...config.value }",
                      self.config_vue)

    def test_max_sel_points_capped_10(self):
        self.assertIn('_cfg_int("max_sel_points", MAX_SEL_POINTS, 1, 10)',
                      self.src)
        self.assertNotIn("[5, 10, 15, 20]", self.src)
        app = open(os.path.join(ROOT, "frontend", "src", "AppPage.vue"),
                   encoding="utf-8").read()
        self.assertNotIn("[5, 10, 15, 20]", app)

    def test_size_line_scope(self):
        f = self.mod.MpTtdLink._integrated_size_line
        self.assertIn("合计 32 集", f("72.80GB", 32, "63.69GB", 32))
        line = f("72.80GB", 32, "1.99GB", 1)
        self.assertIn("单集平均", line)
        self.assertIn("合计 32 集", line)
        self.assertIn("合计 4 集", f("8GB", 4))
        self.assertEqual(f("1.41GB", 1), "💾 大小：1.41GB")

    def test_test_samples_five(self):
        for kw in ("开始下载【测试】", "新转存剧集【测试】",
                   "新入库剧集【测试】", "洗版入库【测试】",
                   "整理失败【测试】"):
            self.assertIn(kw, self.src)
        # 失败样例文件名只在标题出现一次（正文无文件行）
        self.assertEqual(self.src.count("📄 文件：测试文件"), 0)

    def test_rules_wording_final(self):
        # 2.6.36 阶段3：旧 JSON get_page 规则卡已删，规则文案以
        # Vue AppPage 联动规则为准（免费直转/付费四条件/P·S 不付费）。
        import os
        from _harness import ROOT
        with open(os.path.join(ROOT, "frontend/src/AppPage.vue"),
                  encoding="utf-8") as fh:
            vue = fh.read()
        for kw in ("免费直转（先过统一认领）",
                   "付费须四条件全满（无已有/无下载/无转存/最先到达）",
                   "待定(P)/暂停(S) 不付费"):
            self.assertIn(kw, vue)
        self.assertNotIn("标黄色", self.src)

    def test_points_unknown_explicit(self):
        self.assertIn('"🪙 积分：未知"', self.src)

    def test_today_points_season_key(self):
        self.assertIn('"season": season,', self.src)
        self.assertIn("(tr_title, tr_season, tr_ep)", self.src)


if __name__ == "__main__":
    unittest.main()
