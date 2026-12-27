# -*- coding: utf-8 -*-
"""v2.5.15 海报墙下集文案：有季数「下集·S01E01 下周一」，
无季数「下集·E01 下周一」（哥哥 2026-12-17 15:32 截图定）。"""
import os
import re
import unittest

from _harness import ROOT

POSTER_VUE = os.path.join(ROOT, "frontend", "src", "components", "PosterWall.vue")


def next_text(season, seasons_total, next_ep, when):
    """与 PosterWall.vue 下集行同口径的纯逻辑复刻，用于格式断言。"""
    season_prefix = f"S{season:02d}" if seasons_total > 1 else ""
    if next_ep > 0:
        return f"下集·{season_prefix}E{next_ep:02d} {when}"
    return "下集 待定"


class NextEpLabel2515Test(unittest.TestCase):
    def test_format_examples(self):
        self.assertEqual("下集·S01E01 下周一", next_text(1, 3, 1, "下周一"))
        self.assertEqual("下集·E01 下周一", next_text(1, 1, 1, "下周一"))
        # 真实快照样本（2026-12-17）：喜人奇妙夜 S3/共3季下集E3周五；
        # 沧元图单季下集E108周五，集号不截断。
        self.assertEqual("下集·S03E03 周五", next_text(3, 3, 3, "周五"))
        self.assertEqual("下集·E108 周五", next_text(1, 1, 108, "周五"))
        self.assertEqual("下集 待定", next_text(1, 1, 0, "待定"))

    def test_posterwall_source_uses_label(self):
        with open(POSTER_VUE, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("下集·${seasonPrefix}E${String(nextEp).padStart(2, '0')}", src)
        # 2.6.18：下集待定改为块形式（同时写 nextEpPart/nextWhenPart 分行显示），文案不变
        self.assertIn("else if (unairedN > 0) {", src)
        self.assertIn("nextText = '下集 待定'", src)
        # 旧文案（不带集号）不得残留
        self.assertIsNone(re.search(r"nextText = `下集 \$\{whenText", src))
        self.assertNotIn("'下集 今天'", src)


if __name__ == "__main__":
    unittest.main()
