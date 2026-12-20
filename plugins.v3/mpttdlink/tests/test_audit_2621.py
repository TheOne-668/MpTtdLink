# -*- coding: utf-8 -*-
"""2.6.21 全流程审查 8 处回归（MP 侧）。"""
import os, types, unittest
from _harness import ROOT, load_plugin
M = load_plugin()

class Audit2621Test(unittest.TestCase):
    def test_emby_eps_initialized_before_try(self):
        src = open(os.path.join(ROOT, "__init__.py"), encoding="utf-8").read()
        seg = src[src.index("def _confirm_one"):]
        self.assertIn("_emby_eps: List[int] = []", seg[:seg.index("_direct_ready_eps")])

    def test_tv_obtained_ignores_stale_lack(self):
        sub = types.SimpleNamespace(total_episode=3, start_episode=1, lack_episode=2)
        got = M.MpTtdLink._mp_tv_obtained(sub, {}, {1: 10, 2: 10, 3: 10})
        self.assertEqual(got, {1: 10, 2: 10, 3: 10})
        self.assertEqual(M.MpTtdLink._mp_tv_obtained(sub, {}, {1: 10}), {})

    def test_probing_lock_and_complete_cleanup_wired(self):
        src = open(os.path.join(ROOT, "__init__.py"), encoding="utf-8").read()
        self.assertIn("_new_sub_probing[int(sid)] = time.time() + 45", src)
        self.assertIn("self._link_deleted_job, int(sid), info, True", src)
        self.assertIn("逐集求差集", src)
        self.assertNotIn("priority=1, scene=\"mpttdlink_emby_sync\"", src)

    def test_direct_writeback_refreshes_last_update_on_new_ep(self):
        src = open(os.path.join(ROOT, "__init__.py"), encoding="utf-8").read()
        seg = src[src.index("def _tv_direct_writeback"):src.index("def _confirm_one")]
        self.assertIn("if _new_eps or not str", seg)

if __name__ == "__main__":
    unittest.main()
