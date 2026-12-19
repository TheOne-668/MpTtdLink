# 2.5.30 115整理后刷新Emby：落点→Emby 路径映射单测（纯函数，无 MP 依赖时跳过导入插件类）
import ast
import os

SRC = os.path.join(os.path.dirname(__file__), "..", "__init__.py")


def _load_mapper():
    src = open(SRC, encoding="utf-8").read()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_emby_map_target_path":
            ns = {"Any": object, "List": list}
            exec(ast.get_source_segment(src, node), ns)
            return ns["_emby_map_target_path"]
    raise AssertionError("mapper not found")


LOCS = ["/media-115-CD2/01-影视-115网盘/电影/动画电影",
        "/media-115-strm/分享影视库/电影", "/media/电影"]


def test_map_relative_target():
    f = _load_mapper()
    assert f("01-影视-115网盘/电影/动画电影/X (2026)/file.mkv", LOCS) == \
        "/media-115-CD2/01-影视-115网盘/电影/动画电影/X (2026)/file.mkv"


def test_map_absolute_passthrough():
    f = _load_mapper()
    p = "/media-115-CD2/01-影视-115网盘/电影/动画电影/X/file.mkv"
    assert f(p, LOCS) == p


def test_map_partial_overlap_and_unknown():
    f = _load_mapper()
    assert f("电影/动画电影/X/file.mkv", LOCS).endswith("/电影/动画电影/X/file.mkv")
    assert f("unknown/path/file.mkv", LOCS) == "unknown/path/file.mkv"
    assert f("", LOCS) == ""


def test_map_ttd_spaced_relative_target():
    # TTD 记录实测格式：带空格分隔、相对整理库根的目录路径
    f = _load_mapper()
    locs = ["/media-115-CD2/01-影视-115网盘/动漫/国产动漫"]
    assert f("动漫 / 国产动漫 / 2025 / 光阴之外 (2025) {tmdb-281233} / Season 1",
             locs) == ("/media-115-CD2/01-影视-115网盘/动漫/国产动漫/2025/"
                       "光阴之外 (2025) {tmdb-281233}/Season 1")
