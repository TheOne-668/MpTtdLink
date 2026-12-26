# -*- coding: utf-8 -*-
"""2.6.76 哥哥定：下载通知名称整段折叠放 TMDB 下方；入库删名称行。"""
import unittest
from _harness import load_plugin, new_plugin
MOD = load_plugin(); P = MOD.MpTtdLink

def make():
    pl = new_plugin(MOD); pl._notify_enabled=True; pl._notify_switches={}
    pl.sent=[]; pl.post_message=lambda **kw: pl.sent.append(kw); return pl

class T(unittest.TestCase):
    def test_fold_helper_and_notify_html(self):
        pl=make(); name="Beyond.Time S01E54 2025 2160p HQ WEB-DL H265 HDR AAC-ADWeb[[国创连载] 光阴之外 第54集 | 类型：动作]"
        fold=P._integrated_name_fold_line(name)
        self.assertTrue(fold.startswith("**>📝 名称：") and fold.endswith("||"))
        self.assertIn("光阴之外 第54集", fold)
        pl._notify("🔄 《光阴之外》 (2025)\n洗版下载",
                   "\n📡 来源：MP-RSS · 观众\n🎬 TMDB：281233\n"+fold)
        text=pl.sent[0]["text"]
        self.assertLess(text.index("TMDB：281233"), text.index("名称："))
        self.assertIn("<blockquote expandable>📝 名称：", text)
        self.assertIn("</blockquote>", text)
        self.assertNotIn("**>", text)
    def test_source_layout(self):
        import pathlib
        s=(pathlib.Path(__file__).resolve().parents[1]/"__init__.py").read_text()
        dl=s[s.index("def _integrated_download_notify"):s.index("def _integrated_transfer_state_load")]
        self.assertLess(dl.index('"🎬 TMDB：%s"'), dl.index("_integrated_name_fold_line(\n                info.get"))
        self.assertNotIn('lines.append("📝 名称：%s" % self._integrated_sanitize(\n                    info["torrent_name"]', dl)
        ing=s[s.index("def _integrated_notify_batch"):s.index("def _integrated_note_wash_evidence")]
        self.assertNotIn("📝 名称：", ing)
if __name__=="__main__": unittest.main()
