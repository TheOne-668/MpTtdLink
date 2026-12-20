# -*- coding: utf-8 -*-
"""v2.5.72 热修回归：

1. 全文件 AST 扫描：任何函数（含嵌套）都不得读取一个在本函数作用域链、模块全局、
   内置名里都找不到定义的名字（v2.5.71 的 collect_only、早先的 _kind_tmdb 都属此类，
   py_compile 抓不到、只在运行时 NameError）。
2. 运行回归：_confirm_one / _audit_transferred_waste_one 对 S 暂停态订阅不再 NameError，
   且不被 _is_sub_actionable 守卫拦截（这两条路径只回写/审计已发生事实，与 v2.5.70 一致）。
"""
import ast
import builtins
import os
import unittest
from types import SimpleNamespace

from _harness import PLUGIN_PATH, load_plugin, new_plugin

MOD = load_plugin()
# Python 3.10+ 才有 match 语法节点；老解释器跳过
_MATCH_NODES = tuple(getattr(ast, n) for n in ("MatchAs", "MatchStar", "MatchMapping") if hasattr(ast, n))


def _module_globals(tree):
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                names.add((a.asname or a.name).split(".")[0])
        elif isinstance(node, (ast.Try, ast.If, ast.With)):
            for sub in ast.walk(node):
                if isinstance(sub, (ast.Import, ast.ImportFrom)):
                    for a in sub.names:
                        names.add((a.asname or a.name).split(".")[0])
                elif isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    names.add(sub.id)
                elif isinstance(sub, (ast.FunctionDef, ast.ClassDef)):
                    names.add(sub.name)
        for sub in ast.walk(node) if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) else ():
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                names.add(sub.id)
    return names


def _bound_in(fn):
    """函数内（含嵌套函数/lambda/推导式/except/import/global）所有绑定名：宽口径，宁漏报不误报。"""
    bound = set()
    for sub in ast.walk(fn):
        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = sub.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs:
                bound.add(arg.arg)
            if a.vararg:
                bound.add(a.vararg.arg)
            if a.kwarg:
                bound.add(a.kwarg.arg)
            if not isinstance(sub, ast.Lambda):
                bound.add(sub.name)
        elif isinstance(sub, ast.ClassDef):
            bound.add(sub.name)
        elif isinstance(sub, ast.Name) and isinstance(sub.ctx, (ast.Store, ast.Del)):
            bound.add(sub.id)
        elif isinstance(sub, ast.ExceptHandler) and sub.name:
            bound.add(sub.name)
        elif isinstance(sub, (ast.Import, ast.ImportFrom)):
            for al in sub.names:
                bound.add((al.asname or al.name).split(".")[0])
        elif isinstance(sub, (ast.Global, ast.Nonlocal)):
            bound.update(sub.names)
        elif _MATCH_NODES and isinstance(sub, _MATCH_NODES) and getattr(sub, "name", None):
            bound.add(sub.name)
    return bound


def find_undefined_names(src):
    tree = ast.parse(src)
    known = _module_globals(tree) | set(dir(builtins)) | {"__file__", "__name__", "__class__"}
    problems = []

    def visit(node, outer):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                scope = outer | _bound_in(child)
                for sub in ast.walk(child):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load) and sub.id not in scope:
                        problems.append((child.name, sub.lineno, sub.id))
                # 嵌套函数已被 ast.walk 覆盖，作用域按宽口径并入外层
            elif isinstance(child, ast.ClassDef):
                visit(child, outer)
            else:
                visit(child, outer)

    visit(tree, known)
    return sorted(set(problems), key=lambda x: x[1])


class UndefinedNameScanTest(unittest.TestCase):
    def test_no_undefined_names_in_plugin(self):
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            src = fh.read()
        problems = find_undefined_names(src)
        self.assertEqual(problems, [], f"发现运行时会 NameError 的未定义名: {problems[:20]}")

    def test_scanner_catches_collect_only_regression(self):
        bad = (
            "class P:\n"
            "    def _confirm_one(self, mp_sid):\n"
            "        if not collect_only:\n"
            "            return 1\n"
            "    def ok(self, collect_only=False):\n"
            "        return collect_only\n"
        )
        probs = find_undefined_names(bad)
        self.assertEqual([(p[0], p[2]) for p in probs], [("_confirm_one", "collect_only")])


class _PastGuard(Exception):
    pass


class HotfixRuntimeTest(unittest.TestCase):
    def _plugin(self, state):
        p = new_plugin(MOD)
        p._get_subscribe = lambda sid: SimpleNamespace(
            id=sid, state=state, name="暂停剧", type="电视剧", season=1,
            media_source="themoviedb", media_id="123", tmdbid=123)
        guard_calls = []
        orig = p._is_sub_actionable
        p._is_sub_actionable = lambda *a, **kw: guard_calls.append(a) or orig(*a, **kw)
        return p, guard_calls

    def test_confirm_one_no_nameerror_and_not_blocked_by_pause(self):
        for state in ("S", "R"):
            p, guard_calls = self._plugin(state)
            orig_kind = MOD._media_kind

            def _boom(_s):
                raise _PastGuard()
            MOD._media_kind = _boom
            try:
                with self.assertRaises(_PastGuard, msg=state):
                    p._confirm_one(1, {"ttd_id": 9}, {}, None)
            finally:
                MOD._media_kind = orig_kind
            self.assertEqual(guard_calls, [], "回写路径不应调用 _is_sub_actionable 守卫")

    def test_audit_waste_one_no_nameerror_and_not_blocked_by_pause(self):
        for state in ("S", "R"):
            p, guard_calls = self._plugin(state)
            orig_kind = MOD._media_kind
            MOD._media_kind = lambda _s: "movie"
            try:
                res = p._audit_transferred_waste_one(1, {"ttd_id": 9})
            finally:
                MOD._media_kind = orig_kind
            self.assertEqual(res.get("errors"), [], state)
            self.assertEqual(guard_calls, [], "审计路径不应调用 _is_sub_actionable 守卫")


if __name__ == "__main__":
    unittest.main()
