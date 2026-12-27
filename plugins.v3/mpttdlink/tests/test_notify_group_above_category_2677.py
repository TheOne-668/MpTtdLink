# -*- coding: utf-8 -*-
"""2.6.77 小组在分类上方已被 2.6.82 取代：小组移来源下第一顺位。"""
import pathlib, unittest
S = (pathlib.Path(__file__).resolve().parents[1] / "__init__.py").read_text(encoding="utf-8")
def seg(start, end):
    return S[S.index(start):S.index(end, S.index(start))]
class T(unittest.TestCase):
    def assert_group_below_source(self, text):
        self.assertLess(text.index("📡 来源"), text.index("👥 小组"))
    def test_download(self):
        self.assert_group_below_source(seg("def _integrated_download_notify",
                                    "def _integrated_transfer_state_load"))
    def test_ingest(self):
        self.assert_group_below_source(seg("def _integrated_notify_batch",
                                    "def _integrated_note_wash_evidence"))
if __name__ == "__main__":
    unittest.main()
