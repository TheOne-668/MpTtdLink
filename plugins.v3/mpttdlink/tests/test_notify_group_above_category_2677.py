# -*- coding: utf-8 -*-
"""2.6.77 哥哥定：小组放在分类上方，下载/入库同口径。"""
import pathlib, unittest
S = (pathlib.Path(__file__).resolve().parents[1] / "__init__.py").read_text(encoding="utf-8")

def seg(start, end):
    return S[S.index(start):S.index(end, S.index(start))]

class T(unittest.TestCase):
    def assert_group_first(self, text):
        self.assertLess(text.index("👥 小组"), text.index("📁 分类"))
    def test_download(self):
        self.assert_group_first(seg("def _integrated_download_notify",
                                    "def _integrated_transfer_state_load"))
    def test_ingest(self):
        self.assert_group_first(seg("def _integrated_notify_batch",
                                    "def _integrated_note_wash_evidence"))
    def test_samples(self):
        samples = seg("def api_test_integrated_notify", "poster = self._integrated_test_poster")
        # 四条带小组/分类的样例均为小组在上
        lines = [l for l in samples.splitlines() if "👥 小组" in l or "📁 分类" in l]
        self.assertEqual(len(lines), 8)
        for i in range(0, 8, 2):
            self.assertIn("👥 小组", lines[i]); self.assertIn("📁 分类", lines[i+1])
if __name__ == "__main__":
    unittest.main()
