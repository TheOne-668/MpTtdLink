# -*- coding: utf-8 -*-
"""MpTtdLink 2.5.14 分类优化单测（方案一+三+四，哥哥 2026-12-17 批准）。

1. 剧集欧美剧语言扩充：es/fr/de/it/pt/ru/nl 与 en 同归 03-欧美剧，
   国产/日韩/纪录/动画/综艺分支回归不变，未映射语言仍 None。
2. 纪录电影归类（2.5.15 纪录片统一后更新）：genres 含 99（含 99+36）
   一律 10-纪录片；脱口秀/真人秀电影维持 None 回退；
   剧集纪录仍 10-纪录片。
3. 「分类推不出」日志去重聚合：同作品每进程只报一次 WARNING
   （带片名+TMDB ID），其余降 debug；分类结果按 (kind,lang,genres) 缓存。
"""
import json
import os
import threading
import unittest
from types import SimpleNamespace

from _harness import load_plugin

mod = load_plugin()
M = mod.MpTtdLink


def tv(lang, genres=(18,)):
    return {"original_language": lang,
            "genres": [{"id": g} for g in genres]}


def movie(lang, genres=(18,)):
    return tv(lang, genres)


class Category2514Test(unittest.TestCase):
    def setUp(self):
        with M._category_lock:
            M._category_cache.clear()
            M._category_warned.clear()

    def test_version_consistent(self):
        self.assertEqual("2.5.16", M.plugin_version)
        pkg_path = os.path.join(os.path.dirname(__file__),
                                "..", "..", "..", "package.v3.json")
        if not os.path.exists(pkg_path):
            pkg_path = os.path.join(os.path.dirname(__file__),
                                    "..", "package.v3.json")
        with open(pkg_path, encoding="utf-8") as f:
            pkg = json.load(f)["MpTtdLink"]
        self.assertEqual("2.5.16", pkg["version"])
        self.assertIn("v2.5.16", pkg["history"])

    # ---- 方案一：剧集欧美剧语言扩充 ----
    def test_tv_western_languages(self):
        for lang in ("en", "es", "fr", "de", "it", "pt", "ru", "nl"):
            self.assertEqual("03-欧美剧",
                             M._mp_category_name(tv(lang), "tv"), lang)
        # 对象形态（MediaInfo genre_ids）同样生效
        info = SimpleNamespace(genre_ids=[18], original_language="es")
        self.assertEqual("03-欧美剧", M._mp_category_name(info, "tv"))

    def test_tv_existing_branches_unchanged(self):
        self.assertEqual("01-国产剧", M._mp_category_name(tv("zh"), "tv"))
        self.assertEqual("01-国产剧", M._mp_category_name(tv("cn"), "tv"))
        self.assertEqual("02-日韩剧", M._mp_category_name(tv("ko"), "tv"))
        self.assertEqual("02-日韩剧", M._mp_category_name(tv("ja"), "tv"))
        self.assertEqual("10-纪录片",
                         M._mp_category_name(tv("en", (99,)), "tv"))
        self.assertEqual("08-日漫",
                         M._mp_category_name(tv("ja", (16,)), "tv"))
        self.assertEqual("07-国漫",
                         M._mp_category_name(tv("zh", (16,)), "tv"))
        self.assertEqual("09-综艺",
                         M._mp_category_name(tv("zh", (10764,)), "tv"))
        # 未映射语言仍推不出（走去重 WARNING + 自编标尺回退）
        self.assertIsNone(M._mp_category_name(tv("th"), "tv"))
        self.assertIsNone(M._mp_category_name(None, "tv"))

    # ---- 方案三：纪录电影归类（2.5.15 统一归纪录片） ----
    def test_documentary_movie_by_language(self):
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("zh", (99,)), "movie"))
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("en", (99,)), "movie"))
        # 99+36（纪录+历史）组合同样映射
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("en", (99, 36)), "movie"))
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("zh", (99, 36)), "movie"))
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("es", (99,)), "movie"))

    def test_talk_reality_movie_still_fallback(self):
        self.assertIsNone(M._mp_category_name(movie("en", (10767,)), "movie"))
        self.assertIsNone(M._mp_category_name(movie("zh", (10764,)), "movie"))

    def test_movie_existing_branches_unchanged(self):
        self.assertEqual("06-动画电影",
                         M._mp_category_name(movie("ja", (16,)), "movie"))
        self.assertEqual("04-华语电影",
                         M._mp_category_name(movie("zh"), "movie"))
        self.assertEqual("05-外语电影",
                         M._mp_category_name(movie("en"), "movie"))

    # ---- 方案四：缓存 + 日志去重 ----
    def test_category_result_cached(self):
        self.assertEqual("03-欧美剧", M._mp_category_name(tv("es"), "tv"))
        self.assertIn(("tv", "es", (18,)), M._category_cache)
        # genres 顺序不同命中同一缓存键
        self.assertEqual("10-纪录片",
                         M._mp_category_name(movie("en", (36, 99)), "movie"))
        self.assertIn(("movie", "en", (36, 99)), M._category_cache)
        # 推不出（None）也缓存，不逐候选重算
        self.assertIsNone(M._mp_category_name(tv("th"), "tv"))
        self.assertIn(("tv", "th", (18,)), M._category_cache)
        self.assertIsNone(M._category_cache[("tv", "th", (18,))])
        # tmdb 为 None 不缓存（数据未知不钉死）
        before = len(M._category_cache)
        self.assertIsNone(M._mp_category_name(None, "tv"))
        self.assertEqual(before, len(M._category_cache))

    def test_warn_dedup_same_work(self):
        with self.assertLogs("MpTtdLink", level="DEBUG") as cm:
            first = M._warn_category_unknown(
                "tv", "th", [18], title="某泰剧", tmdb_id=12345,
                subscribe_id=7)
            second = M._warn_category_unknown(
                "tv", "th", [18], title="某泰剧", tmdb_id=12345,
                subscribe_id=7)
            third = M._warn_category_unknown(
                "tv", "th", [18], title="某泰剧", tmdb_id=12345,
                subscribe_id=7)
        self.assertTrue(first)
        self.assertFalse(second)
        self.assertFalse(third)
        warnings = [r for r in cm.records if r.levelname == "WARNING"]
        debugs = [r for r in cm.records if r.levelname == "DEBUG"]
        self.assertEqual(1, len(warnings))
        self.assertEqual(2, len(debugs))
        self.assertIn("某泰剧", warnings[0].getMessage())
        self.assertIn("12345", warnings[0].getMessage())
        # 另一部作品照常报一次
        with self.assertLogs("MpTtdLink", level="DEBUG"):
            self.assertTrue(M._warn_category_unknown(
                "tv", "th", [18], title="另一部", tmdb_id=99999,
                subscribe_id=8))
        # 无 TMDB/订阅 ID 时按组合去重
        with self.assertLogs("MpTtdLink", level="DEBUG"):
            self.assertTrue(M._warn_category_unknown("movie", "xx", [18]))
            self.assertFalse(M._warn_category_unknown("movie", "xx", [18]))

    def test_warn_dedup_thread_safe(self):
        results = []

        def worker():
            results.append(M._warn_category_unknown(
                "tv", "th", [18], title="并发剧", tmdb_id=555,
                subscribe_id=1))

        threads = [threading.Thread(target=worker) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(1, sum(1 for r in results if r))

    def test_rule_priority_warns_once_per_work(self):
        """调用处接线：_mp_rule_priority 逐候选调用只报一次 WARNING。"""
        plugin = object.__new__(M)
        plugin._mp_rule_groups_cached = lambda: (["g"], {"g": {}}, {})
        plugin._mp_mediainfo_for_subscribe = lambda sub: SimpleNamespace(
            original_language="th", genre_ids=[18],
            title="某泰剧", tmdb_id=12345)
        sub = SimpleNamespace(filter_groups=[], id=7, name="某泰剧",
                              type="电视剧")
        with self.assertLogs("MpTtdLink", level="DEBUG") as cm:
            for _ in range(5):  # 模拟 5 个候选逐个算优先级
                self.assertIsNone(plugin._mp_rule_priority(sub, 1, {}))
        warnings = [r for r in cm.records if r.levelname == "WARNING"]
        self.assertEqual(1, len(warnings))
        self.assertIn("某泰剧", warnings[0].getMessage())
        self.assertIn("12345", warnings[0].getMessage())


if __name__ == "__main__":
    unittest.main(verbosity=2)
