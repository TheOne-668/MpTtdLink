#!/usr/bin/env python3
# v2.5.61 通知分类按整理方：TTD 分类推导 + 落点路径分类段
import ast, io, os, re, sys

src = io.open(os.path.join(os.path.dirname(__file__), "..", "__init__.py"),
              encoding="utf-8").read()
tree = ast.parse(src)
funcs = {}
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in (
            "_ttd_category_name", "_category_from_path", "_mp_category_name"):
        funcs[node.name] = node
assert len(funcs) == 3, funcs.keys()

class _Lock:
    def __enter__(self): return self
    def __exit__(self, *a): return False

from typing import Any, Optional
ns = {"re": re, "Any": Any, "Optional": Optional}
# _mp_category_name uses cache/lock class attrs; provide stubs via class below
code = ast.Module(body=list(funcs.values()), type_ignores=[])
# strip decorators (classmethod/staticmethod) -> plain functions, cls passed manually
for f in funcs.values():
    f.decorator_list = []
exec(compile(code, "extracted", "exec"), ns)

class C:
    _category_lock = _Lock()
    _category_cache = {}

ttd = lambda tmdb, kind: ns["_ttd_category_name"](C, tmdb, kind)
mp = lambda tmdb, kind: ns["_mp_category_name"](C, tmdb, kind)
from_path = ns["_category_from_path"]

def T(lang, genres):
    return {"original_language": lang, "genres": [{"id": g} for g in genres]}

cases = [
    # 心迷宫实证：华语犯罪电影 TTD=国产电影，MP=04-华语电影
    (ttd(T("zh", [80]), "movie"), "国产电影"),
    (mp(T("zh", [80]), "movie"), "04-华语电影"),
    (ttd(T("en", [28]), "movie"), "欧美电影"),
    (ttd(T("ko", [18]), "movie"), "日韩电影"),
    (ttd(T("hi", [18]), "movie"), "其他电影"),
    (ttd(T("zh", [16]), "movie"), "动画电影"),
    (ttd(T("zh", [16]), "tv"), "国产动漫"),
    (ttd(T("ja", [16]), "tv"), "日韩动漫"),
    (ttd(T("zh", [18]), "tv"), "国产剧集"),
    (ttd(T("en", [18]), "tv"), "欧美剧集"),
    (ttd(T("zh", [99]), "movie"), "国产纪录片"),
    (ttd(T("zh", [10764]), "tv"), "国产综艺"),
    (ttd(None, "movie"), None),
    # 落点路径
    (from_path("/media-115-CD2/01-影视-115网盘/电影/国产电影/心迷宫之三重罪 (2026) {tmdb-1810158}/x.mkv"), "国产电影"),
    (from_path("/media/04-华语电影/杯雪·一战成名 (2026)/x.mkv"), "04-华语电影"),
    (from_path("/media/07-国漫/凡人修仙传 (2020)/Season 1/x.mkv"), "07-国漫"),
    (from_path("/media-115-CD2/01-影视-115网盘/动漫/国产动漫/2026/凡人修仙传/Season 1/x.mkv"), "国产动漫"),
    (from_path("/media-115-CD2/168-绿联云-NAS备份/1-影视剧/a.mkv"), ""),
    (from_path(""), ""),
    (from_path(None), ""),
]
import unittest


class CategoryOrganizer2561Test(unittest.TestCase):
    def test_category_cases(self):
        bad = [(got, want) for got, want in cases if got != want]
        self.assertEqual(bad, [], f"failed cases: {bad}")


if __name__ == "__main__":
    unittest.main()
