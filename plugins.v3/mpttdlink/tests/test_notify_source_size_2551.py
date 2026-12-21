# -*- coding: utf-8 -*-
"""2.5.51 社交清算来源未知+缺大小修复单测。"""
import unittest
from _harness import load_plugin
MOD = load_plugin(); P = MOD.MpTtdLink
class T(unittest.TestCase):
    def test_subscription_evidence_origin(self):
        label = P._integrated_source_label({"path_kind":"mp_local"},{},{},
            {"note_source":"","has_subscription":True,"subscription_id":815,"site":"馒头"}, None)
        self.assertEqual(label, "MP·站点下载（MP-PT · 馒头）")
    def test_manual_still_manual(self):
        label = P._integrated_source_label({"path_kind":"mp_local"},{},{},
            {"note_source":"Manual","site":"馒头"}, None)
        self.assertEqual(label, "MP·站点下载（MP-PT 主动搜索 · 馒头）")
    def test_unknown_still_unknown(self):
        label = P._integrated_source_label({"path_kind":"mp_local"},{},{},
            {"note_source":"","site":"馒头"}, None)
        self.assertEqual(label, "MP·站点下载（MP-PT · 馒头）")
    def test_size_media_path_remap(self):
        import os, tempfile
        # 映射候选不存在时不编造
        self.assertEqual(P._integrated_size_text(
            {"path":"/media/05-外语电影/nope (2026)/nope.mp4","kind":"movie"},{},{}), "")
if __name__ == "__main__":
    unittest.main()
