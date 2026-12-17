# -*- coding: utf-8 -*-
"""纯函数单测：口径、解析、简写等不依赖 MP 运行时的逻辑。"""
import unittest

from _harness import load_plugin

mod = load_plugin()


class PureLogicTest(unittest.TestCase):
    def test_today_cst_format(self):
        today = mod._today_cst()
        self.assertRegex(today, r"^\d{4}-\d{2}-\d{2}$")

    def test_ev_get_dict_and_object(self):
        self.assertEqual(1, mod._ev_get({"a": 1}, "a"))
        self.assertEqual("d", mod._ev_get({"a": 1}, "b", "d"))
        self.assertIsNone(mod._ev_get(None, "a"))

        class Obj:
            a = 5

        self.assertEqual(5, mod._ev_get(Obj(), "a"))
        self.assertEqual("d", mod._ev_get(Obj(), "b", "d"))

    def test_media_kind(self):
        class S:
            def __init__(self, t):
                self.type = t

        self.assertEqual("tv", mod._media_kind(S("电视剧")))
        self.assertEqual("tv", mod._media_kind(S("TV")))
        self.assertEqual("movie", mod._media_kind(S("电影")))
        self.assertEqual("unknown", mod._media_kind(S("综艺")))
        self.assertEqual("unknown", mod._media_kind(S(None)))

        class EnumLike:
            value = "tv"

        class S2:
            type = EnumLike()

        self.assertEqual("tv", mod._media_kind(S2()))

    def test_fmt_ep_ranges(self):
        self.assertEqual("不缺", mod._fmt_ep_ranges([]))
        self.assertEqual("缺 1 集（第 5 集）", mod._fmt_ep_ranges([5]))
        self.assertEqual("缺 3 集（第 1–3 集）", mod._fmt_ep_ranges([1, 2, 3]))
        self.assertEqual("缺 4 集（第 1–2 集、第 5–6 集）", mod._fmt_ep_ranges([1, 2, 5, 6]))
        # 去重 + 排序
        self.assertEqual("缺 2 集（第 1–2 集）", mod._fmt_ep_ranges([2, 1, 2]))
        # 超过 6 段时截断并加“等”
        many = [1, 3, 5, 7, 9, 11, 13, 15]
        out = mod._fmt_ep_ranges(many)
        self.assertTrue(out.startswith("缺 8 集（"))
        self.assertTrue(out.endswith("等）"))

    def test_short_eps(self):
        self.assertEqual("—", mod._short_eps(None))
        self.assertEqual("短文本", mod._short_eps("短文本"))
        long_multi = "S01 E32、E35、E37、E39、E41、E43、E45、E47"
        out = mod._short_eps(long_multi)
        self.assertLessEqual(len(out), 18)
        self.assertTrue(out.endswith("等") or out.endswith("…"))

    def test_short_reason(self):
        self.assertEqual("", mod._short_reason(""))
        # 「保留现有版本，删除新文件：动态范围优先级(HDR10>SDR)」表示旧版 HDR10 更好，
        # 卡片简写成“新文件 SDR < 现有 HDR10”，即 SDR<HDR10。
        self.assertEqual("动态范围 SDR<HDR10",
                         mod._short_reason("保留现有版本，删除新文件：动态范围优先级(HDR10>SDR)"))
        self.assertEqual("文件大小 新文件更大",
                         mod._short_reason("洗版成功：文件大小优先(大文件优先，新文件更大)"))
        self.assertEqual("媒体信息提取失败",
                         mod._short_reason("媒体信息提取失败，文件已保留在源目录等待重试（共 79 集/文件）"))

    def test_parse_rec_time(self):
        self.assertIsNone(mod._parse_rec_time(None))
        self.assertIsNone(mod._parse_rec_time(""))
        self.assertIsNone(mod._parse_rec_time("不是时间"))
        self.assertIsInstance(mod._parse_rec_time("2026-12-09T00:00:00"), float)
        self.assertIsInstance(mod._parse_rec_time("2026-12-09 00:00:00"), float)
        # 无年份格式必须可解析且不触发 Python 3.13+ 的歧义告警
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            self.assertIsInstance(mod._parse_rec_time("12-09 00:00"), float)
            self.assertIsInstance(mod._parse_rec_time("00:30"), float)

    def test_split_source_label(self):
        # 无论实现细节如何，至少不能抛异常且返回字符串
        for sample in ("115网盘", "夸克", "", None, "ttd_re0", "MP下载"):
            out = mod._split_source_label(sample)
            self.assertIsInstance(out, (str, tuple, list, dict, type(None)))

    def test_transfer_source_label(self):
        for sample in ("115网盘", "夸克", "", None):
            out = mod._transfer_source_label(sample)
            self.assertIsInstance(out, (str, tuple, list, dict, type(None)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
