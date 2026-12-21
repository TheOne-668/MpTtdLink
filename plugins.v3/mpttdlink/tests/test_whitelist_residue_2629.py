# v2.6.29 白名单残留根治回归
import unittest
from _harness import load_plugin
M = load_plugin()

class WhitelistResidueTest(unittest.TestCase):
    def _run(self, raw, desired):
        p = M.MpTtdLink.__new__(M.MpTtdLink)
        p._load_data = lambda k, d=None: {}
        p._save_data_safe = lambda k, v: None
        captured = {}
        def req(method, path, json=None):
            captured.update(json or {})
            return True, 200, {}
        p._ttd_request = req
        cur = {"raw_regex": raw, "rules": [], "all_mode": False}
        r = p._sync_whitelist_scene_advanced("ENV_FILTER_115", cur, desired)
        return r, captured.get("raw_regex", raw)

    def test_unmanaged_plugin_residue_removed_manual_kept(self):
        raw = "|".join([
            r"^(?=.*在追剧)(?=.*2026).*$",
            r"^(?=.*旧残留)(?=.*2015).*$",
            r"^(?=.*自定义关键词).*$|(?=.*手动规则)",  # 非插件格式
        ])
        # 上行含 | 会被切分，改用不含分隔的手动正则
        raw = "|".join([
            r"^(?=.*在追剧)(?=.*2026).*$",
            r"^(?=.*旧残留)(?=.*2015).*$",
            r"^手动关键词.*$",
        ])
        desired = {("tv", "1"): {"title": "在追剧", "year": "2026"}}
        r, new_raw = self._run(raw, desired)
        self.assertEqual(r["removed"], 1)
        self.assertIn("在追剧", new_raw)
        self.assertNotIn("旧残留", new_raw)
        self.assertIn("手动关键词", new_raw)

    def test_new_sub_added(self):
        desired = {("movie", "2"): {"title": "新片", "year": "2026"}}
        r, new_raw = self._run("", desired)
        self.assertEqual(r["added"], 1)
        self.assertIn("新片", new_raw)

if __name__ == "__main__":
    unittest.main()
