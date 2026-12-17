# -*- coding: utf-8 -*-
"""前端主题令牌化回归测试（2026-12-09 交付前新增）。

背景：前端产物原本 0 处主题适配，浅色主题下白字落白底几乎不可读（实机截图取证）。
本次把硬编码颜色换成 CSS 设计令牌。为防止被改回或误改，这里锁死四条铁律：

1. 深色令牌值必须**严格等于**原硬编码值 —— 深色主题（当前唯一可用状态）零变化。
2. 默认（无 data-glass-color-scheme 属性）必须走深色 —— MP 改版不再输出该属性时，
   退回当前可用外观，而不是变成不可读的浅色。
3. 浅色文字令牌在白底上的对比度必须 >= 4.5:1（WCAG AA）。
4. 固定深/彩底上的浅色前景（海报角标、吸顶表头）必须保留字面量，
   否则浅色主题下深灰字压深灰底会不可读。
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME_CSS = os.path.join(ROOT, "frontend", "src", "styles", "theme.css")
HELPERS_JS = os.path.join(ROOT, "frontend", "src", "utils", "helpers.js")
POSTER_VUE = os.path.join(ROOT, "frontend", "src", "components", "PosterWall.vue")

# 原硬编码值 -> 期望令牌（与 theme.css 保持一致）
HEX_TOKEN = {
    "#ffffff": "--mpt-text-0",
    "#f8fafc": "--mpt-text-1",
    "#f1f5f9": "--mpt-text-1b",
    "#e2e8f0": "--mpt-text-2",
    "#e0e6ed": "--mpt-text-2b",
    "#cbd5e1": "--mpt-text-2c",
    "#94a3b8": "--mpt-text-3",
    "#7d8ca3": "--mpt-text-4",
    "#fbbf24": "--mpt-gold",
    "#fde68a": "--mpt-gold-sub",
    "#34d399": "--mpt-green",
    "#2dd4bf": "--mpt-teal",
    "#38bdf8": "--mpt-blue",
    "#60a5fa": "--mpt-blue-2",
    "#93c5fd": "--mpt-blue-sub",
    "#a78bfa": "--mpt-purple",
    "#c084fc": "--mpt-purple-2",
    "#d8b4fe": "--mpt-purple-sub",
    "#22d3ee": "--mpt-cyan",
    "#f472b6": "--mpt-pink",
    "#f87171": "--mpt-red",
    "#fb923c": "--mpt-orange",
}

SURFACE_ALPHAS = [
    "0.01", "0.014", "0.015", "0.016", "0.018", "0.02", "0.022", "0.024",
    "0.025", "0.028", "0.03", "0.045", "0.05", "0.06", "0.07", "0.08",
    "0.1", "0.11", "0.12", "0.14", "0.16",
]

# 固定深/彩底上的浅色前景，必须保留字面量（不得令牌化）
MUST_STAY_LITERAL = [
    ('["已暂停", "rgba(51, 65, 85, 0.86)", "#e2e8f0"]', "已暂停徽章"),
    ('["待定", "rgba(58, 110, 165, 0.78)", "#dbeafe"]', "待定徽章"),
    ('["未开始", "rgba(71, 85, 105, 0.75)", "#cbd5e1"]', "未开始徽章"),
    ('"rgba(217, 119, 6, 0.90)", "#fffbeb"', "缺集徽章"),
    ('["已完结", "rgba(71, 85, 105, 0.86)", "#e2e8f0"]', "已完结徽章"),
]


def _rel_lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast_ratio(a: str, b: str) -> float:
    l1, l2 = sorted([_rel_lum(a), _rel_lum(b)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


class ThemeTokenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = _read(THEME_CSS)
        cls.helpers = _read(HELPERS_JS)
        cls.poster = _read(POSTER_VUE)

    def _blocks(self):
        dark = re.search(
            r':root,\s*\nhtml\[data-glass-color-scheme="dark"\]\s*\{(.*?)\n\}',
            self.css, re.S)
        light = re.search(
            r'html\[data-glass-color-scheme="light"\]\s*\{(.*?)\n\}',
            self.css, re.S)
        self.assertIsNotNone(dark, "缺少深色令牌块")
        self.assertIsNotNone(light, "缺少浅色令牌块")
        parse = lambda blk: {k: v.strip() for k, v in re.findall(r"(--mpt-[\w-]+):\s*([^;]+);", blk)}
        return parse(dark.group(1)), parse(light.group(1))

    def test_token_block_present(self):
        self.assertIn("MpTtdLink 设计令牌", self.css)

    def test_dark_is_default(self):
        """铁律 2：默认必须走深色，属性缺失时退回当前可用外观。"""
        dark, _ = self._blocks()
        m = re.search(r":root,\s*\nhtml\[data-glass-color-scheme=\"dark\"\]", self.css)
        self.assertIsNotNone(m, ":root 必须与深色选择器同组（默认深色）")

    def test_dark_values_equal_original_hardcoded(self):
        """铁律 1：深色令牌值严格等于原硬编码值（深色零变化）。"""
        dark, _ = self._blocks()
        for hexv, tok in HEX_TOKEN.items():
            self.assertEqual(dark.get(tok, "").lower(), hexv,
                             f"{tok} 深色值应为 {hexv}，实际 {dark.get(tok)!r}")

    def test_dark_surfaces_equal_original(self):
        dark, _ = self._blocks()
        for a in SURFACE_ALPHAS:
            tok = "--mpt-w-" + a.replace(".", "")
            self.assertEqual(dark.get(tok), f"rgba(255, 255, 255, {a})",
                             f"{tok} 深色表面应保持原值")

    def test_light_text_contrast_aa(self):
        """铁律 3：浅色文字在白底上对比度 >= 4.5:1。"""
        _, light = self._blocks()
        checked = 0
        for tok, val in light.items():
            if not val.startswith("#"):
                continue
            ratio = contrast_ratio(val, "#ffffff")
            self.assertGreaterEqual(
                ratio, 4.5,
                f"浅色令牌 {tok}={val} 对白底对比度仅 {ratio:.2f}:1（需 >=4.5）")
            checked += 1
        self.assertGreater(checked, 10, "浅色令牌数量异常")

    def test_fixed_dark_bg_foreground_stays_literal(self):
        """铁律 4：固定深/彩底上的浅色前景必须保留字面量。"""
        for literal, label in MUST_STAY_LITERAL:
            self.assertIn(literal, self.helpers,
                          f"{label} 的前景色被令牌化了，浅色主题下会不可读：{literal}")
        self.assertIn("color: #FBBF24", self.poster, "海报深底最新集角标应保留亮黄字面量")

    def test_theme_selector_is_verified_attribute(self):
        """主题信号必须是实测确认的 data-glass-color-scheme，而非猜测的类名。"""
        self.assertIn('html[data-glass-color-scheme="light"]', self.css)
        self.assertIn('html[data-glass-color-scheme="dark"]', self.css)

    def test_apppage_imports_theme_css(self):
        """联邦入口 AppPage.vue 必须直接 import theme.css（确保打进远端 CSS）。"""
        app_vue = _read(os.path.join(ROOT, "frontend", "src", "AppPage.vue"))
        self.assertIn("import './styles/theme.css'", app_vue)

    def test_no_white_text_on_theme_surface_left(self):
        """主题表面组件样式上不应残留硬编码白色边框/文字（浅色主题下会不可读）。"""
        for rel in ("frontend/src/components/ShowDetail.vue",
                    "frontend/src/components/PlanCard.vue"):
            src = _read(os.path.join(ROOT, rel))
            # 仅检查 <style> 段内是否还有未令牌化的高透明白色文字（tooltip 深底内联不计）
            m = re.search(r"<style[^>]*>(.*)</style>", src, re.S)
            if not m:
                continue
            bad = re.findall(r"color:\s*rgba\(255,\s*255,\s*255,\s*0\.[5-9]\d*\s*\)", m.group(1))
            self.assertEqual(bad, [], f"{rel} 仍有未令牌化的白色文字：{bad[:3]}")


if __name__ == "__main__":
    unittest.main()
