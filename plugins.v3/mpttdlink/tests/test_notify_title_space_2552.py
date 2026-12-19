# -*- coding: utf-8 -*-
"""2.5.52 首行标题图标后加空格单测（只有首行，正文/第二行不加）。"""
import unittest
from _harness import load_plugin
MOD = load_plugin(); P = MOD.MpTtdLink

def send(title, text="正文"):
    obj = P.__new__(P)
    obj._notify_enabled = True
    obj._notify_switches = {}
    sent = {}
    obj.post_message = lambda **kw: sent.update(kw)
    obj._poster_url = lambda x: x or ""
    assert obj._notify(title, text)
    return sent

class T(unittest.TestCase):
    def test_first_line_space(self):
        self.assertEqual(send("🎬《八佰》(2020)\n新入库电影")["title"],
                         "🎬 《八佰》(2020)\n新入库电影")
        self.assertEqual(send("⏬《凡人修仙传》(2020)\n开始下载")["title"],
                         "⏬ 《凡人修仙传》(2020)\n开始下载")
        self.assertEqual(send("🔄《你是我的眼》(2015)\n洗版入库")["title"],
                         "🔄 《你是我的眼》(2015)\n洗版入库")
    def test_second_line_and_body_untouched(self):
        s = send("🎬《八佰》(2020)\n🔄洗版入库", "🔄 洗版：更优\n🎬 TMDB：508935")
        self.assertEqual(s["title"], "🎬 《八佰》(2020)\n🔄洗版入库")
        self.assertIn("🎬 TMDB：508935", s["text"])
    def test_already_spaced_and_plain(self):
        self.assertEqual(send("⚠️ 测试文件.mkv\n整理失败")["title"],
                         "⚠️ 测试文件.mkv\n整理失败")
        self.assertEqual(send("MpTtdLink\n已联动")["title"], "MpTtdLink\n已联动")
        self.assertEqual(send("🎬 《八佰》\n新入库电影")["title"],
                         "🎬 《八佰》\n新入库电影")
if __name__ == "__main__":
    unittest.main()
