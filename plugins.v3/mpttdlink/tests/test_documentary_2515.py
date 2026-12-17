# -*- coding: utf-8 -*-
"""v2.5.15 纪录片统一：电影 genre99（含动画纪录片）-> 10-纪录片，
纪录剧不变，普通电影/动画电影不受影响（哥哥 2026-12-17 批准）。"""
import unittest

from _harness import load_plugin

mod = load_plugin()
Cls = mod.MpTtdLink


def tmdb(lang, *genre_ids):
    return {"original_language": lang, "genres": [{"id": g} for g in genre_ids]}


class Documentary2515Test(unittest.TestCase):
    def test_movie_documentary(self):
        self.assertEqual("10-纪录片", Cls._mp_category_name(tmdb("en", 99), "movie"))
        self.assertEqual("10-纪录片", Cls._mp_category_name(tmdb("zh", 99), "movie"))
        self.assertEqual("10-纪录片", Cls._mp_category_name(tmdb("en", 99, 36), "movie"))

    def test_animated_documentary_first(self):
        self.assertEqual("10-纪录片", Cls._mp_category_name(tmdb("ja", 16, 99), "movie"))

    def test_tv_documentary_unchanged(self):
        self.assertEqual("10-纪录片", Cls._mp_category_name(tmdb("en", 99), "tv"))

    def test_others_unchanged(self):
        self.assertEqual("06-动画电影", Cls._mp_category_name(tmdb("ja", 16), "movie"))
        self.assertEqual("04-华语电影", Cls._mp_category_name(tmdb("zh", 18), "movie"))
        self.assertEqual("05-外语电影", Cls._mp_category_name(tmdb("en", 18), "movie"))
        self.assertIsNone(Cls._mp_category_name(tmdb("en", 10767), "movie"))


if __name__ == "__main__":
    unittest.main()
