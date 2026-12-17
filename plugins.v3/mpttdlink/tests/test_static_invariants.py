# -*- coding: utf-8 -*-
"""静态不变量测试：交付前必须长期成立的代码规范。

这些检查对应审计发现的问题类别，防止回归：
- 静默吞异常（except: pass）
- 裸 except
- print 调试残留
- 接口漏鉴权
- 硬编码凭据
- 版本号与 package.v3.json 不一致
"""
import ast
import json
import os
import re
import unittest

from _harness import ROOT, PLUGIN_PATH, load_plugin


class StaticInvariantsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            cls.src = fh.read()
        cls.tree = ast.parse(cls.src)
        cls.module = load_plugin()

    def test_compiles(self):
        compile(self.src, PLUGIN_PATH, "exec")

    def test_no_bare_except(self):
        bare = [n.lineno for n in ast.walk(self.tree)
                if isinstance(n, ast.ExceptHandler) and n.type is None]
        self.assertEqual([], bare, f"存在裸 except：{bare}")

    def test_no_silent_exception_swallow(self):
        """except Exception: pass 必须带日志（否则故障不可观测）。"""
        bad = []
        for n in ast.walk(self.tree):
            if not isinstance(n, ast.ExceptHandler):
                continue
            t = n.type
            is_broad = t is None or (isinstance(t, ast.Name) and t.id in ("Exception", "BaseException"))
            if not is_broad:
                continue
            if len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                bad.append(n.lineno)
        self.assertEqual([], bad, f"存在静默吞异常：{bad}")

    def test_no_print_debug(self):
        prints = [n.lineno for n in ast.walk(self.tree)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"]
        self.assertEqual([], prints, f"存在 print 调试残留：{prints}")

    def test_all_api_endpoints_require_auth(self):
        plugin = self.module.MpTtdLink()
        endpoints = plugin.get_api()
        self.assertGreater(len(endpoints), 10)
        missing = [e.get("path") for e in endpoints if e.get("auth") != "bear"]
        self.assertEqual([], missing, f"以下接口未声明鉴权：{missing}")

    def test_no_hardcoded_credentials(self):
        """不得出现字面量形式的长期凭据（token / api key / password）。"""
        patterns = [
            r'["\']x-api-key["\']\s*:\s*["\'][A-Za-z0-9_\-]{16,}["\']',
            r'Bearer\s+[A-Za-z0-9_\-\.]{20,}',
            r'(?i)password\s*=\s*["\'][^"\']{6,}["\']',
            r'(?i)api[_-]?key\s*=\s*["\'][A-Za-z0-9_\-]{16,}["\']',
        ]
        hits = []
        for pat in patterns:
            for m in re.finditer(pat, self.src):
                hits.append((pat, self.src[:m.start()].count("\n") + 1))
        self.assertEqual([], hits, f"疑似硬编码凭据：{hits}")

    def test_version_matches_package_manifest(self):
        plugin = self.module.MpTtdLink()
        manifest = os.path.join(ROOT, "package.v3.json")
        if not os.path.isfile(manifest):
            self.skipTest("工作区未放置 package.v3.json（部署前由发布脚本校验）")
        data = json.load(open(manifest, encoding="utf-8"))
        declared = data.get("MpTtdLink", {}).get("version")
        self.assertEqual(declared, plugin.plugin_version,
                         f"package.v3.json 版本 {declared} 与代码 {plugin.plugin_version} 不一致")

    def test_critical_data_reads_are_strict(self):
        """关键数据键必须走 _load_data_strict（读失败不得当空数据）。"""
        critical = ("emby_ledger", "gapfill_candidates", "gapfill_choices", "ttd_holds", "links")
        for key in critical:
            pattern = f'self._load_data("{key}"'
            self.assertNotIn(pattern, self.src,
                             f"{key} 仍在用非严格读取（读失败会被当成空数据）")

    def test_ledger_batch_helpers_present(self):
        """账本分片读写的关键实现必须存在（防止被改回整值读写）。"""
        self.assertIn("_ledger_load_shard", self.src)
        self.assertIn("_ledger_save_shard", self.src)
        self.assertIn("_ledger_migrate_legacy", self.src)
        self.assertIn("shards[(tmdb_id, season)]", self.src)
        self.assertIn("applies: List[Tuple[int, int, Dict[str, Any]]] = []", self.src)
        # 整值读写入口必须已删除（只留分片读写）。
        self.assertNotIn("def _ledger_save(", self.src)
        self.assertNotIn("def _ledger_load(", self.src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
