# -*- coding: utf-8 -*-
"""2.6.23：无整理记录纯手动入库新集按需 light=False 补查 Emby path 定档。"""
import os, unittest
from _harness import ROOT

class EmbyPathBackfill2623Test(unittest.TestCase):
    def test_on_demand_full_query_only_when_file_name_missing(self):
        src = open(os.path.join(ROOT, "__init__.py"), encoding="utf-8").read()
        seg = src[src.index("def _confirm_one"):src.index("_direct_ready_eps = set()")]
        # 先 light=True 快查
        self.assertIn("light=True)", seg)
        # 仅当待回写集缺整理 file_name 且无 path 时才补查 light=False
        self.assertIn("_missing_fn_e", seg)
        self.assertIn("if _missing_fn_e:", seg)
        self.assertIn("light=False)", seg)
        # 补查结果合并进 _emby_paths 供定档分组消费
        self.assertIn("_emby_paths.setdefault(int(_k), str(_v))", seg)
        # 补查失败不中断兜底回写
        self.assertIn("Emby path 补查跳过", seg)

if __name__ == "__main__":
    unittest.main()
