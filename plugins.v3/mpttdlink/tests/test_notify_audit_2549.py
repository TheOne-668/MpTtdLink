import pathlib
import re
import unittest
from _harness import load_plugin


class NotifyAudit2549Test(unittest.TestCase):
    def test_notify_audit_invariants(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        s = (root / '__init__.py').read_text(encoding='utf-8')
        self.assertIsNotNone(re.search(r'plugin_version = "2\.[56]\.\d+"', s))
        # 洗版原因未知守卫
        self.assertIn('仍未知不编造维度', s)
        # TTD 旧版解析名优先规格字段
        self.assertIn('_ttd_old.get("source_title")', s)
        # 积分行空行中央处理
        self.assertIn('积分行与上面一行中间加空行', s)
        # 转存剧情最后一行
        self.assertIn('转存通知补剧情', s)
        # DV 不叠 HDR10+ / HDR Vivid（v2.5.71 统一收口到 if not dv 分支）
        mod = load_plugin()
        P = mod.MpTtdLink
        self.assertNotIn('HDR10+', P._fmt_quality({'resolution': '2160p', 'dolby_vision': True, 'dyn_tier': 5}))
        self.assertNotIn('HDR Vivid', P._fmt_quality({'resolution': '2160p', 'dolby_vision': True, 'dyn_tier': 4}))
        self.assertIn('DV', P._fmt_quality({'resolution': '2160p', 'dolby_vision': True, 'dyn_tier': 4}))
        self.assertNotIn('HDR10+', P._integrated_title_quality('Movie.2025.2160p.WEB-DL.DV.HDR10+.mkv'))
        self.assertNotIn('HDR Vivid', P._integrated_title_quality('Movie.2025.2160p.WEB-DL.DV.HDR.Vivid.mkv'))
        self.assertNotIn('HDR Vivid', P._integrated_quality_text(
            {'path': '/media/Movie.2025.2160p.WEB-DL.DV.HDR.Vivid.mkv'}, {}, {}))
        # 积分空行逻辑模拟
        def blank(text):
            out = []
            for ln in text.split("\n"):
                if ln.startswith("🪙 积分：") and out and out[-1].strip():
                    out.append("")
                out.append(ln)
            return "\n".join(out)
        self.assertEqual(blank("💾 大小：1GB\n🪙 积分：0分"), "💾 大小：1GB\n\n🪙 积分：0分")
        self.assertEqual(blank("\n🪙 积分：0分"), "\n🪙 积分：0分")


if __name__ == '__main__':
    unittest.main()
