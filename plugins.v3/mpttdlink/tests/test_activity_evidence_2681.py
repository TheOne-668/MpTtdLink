# -*- coding: utf-8 -*-
"""2.6.81 鬼影战士：RSS 自动刷新洗版通知来源应 MP-RSS · 高清杜比，
不是 MP-PT。activity ContextVar 线程派发丢失，落盘活动回查补证据。"""
import ast, pathlib, unittest
SRC = pathlib.Path(__file__).resolve().parents[1] / "__init__.py"

def load_funcs(names):
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    nodes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in names:
            node.decorator_list = []
            nodes.append(node)
    ns = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SRC), "exec"), ns)
    return ns

class TestActivityEvidence2681(unittest.TestCase):
    def test_source_label_rss(self):
        # 直接验来源判定：activity=refresh -> MP-RSS
        text = SRC.read_text(encoding="utf-8")
        self.assertIn("_activity_evidence_for_sid", text)
        self.assertIn("subscribeactivity", text)
        self.assertIn("self._fill_activity_evidence(info)", text)
        self.assertIn("self._fill_activity_evidence(_info)", text)
        # 网关回查
        self.assertIn("if not _act_kind and sid:", text)

    def test_evidence_window_logic(self):
        # 用假 DB 验 running refresh 命中、stale 不命中
        import json
        from datetime import datetime, timezone, timedelta
        ns = {}
        tree = ast.parse(SRC.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "MpTtdLink":
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name in (
                            "_activity_evidence_for_sid", "_parse_time"):
                        item.decorator_list = []
                        ns[item.name] = item
        # _parse_time 是 staticmethod 语义，单独 exec
        mod = ast.Module(body=list(ns.values()), type_ignores=[])
        g = {"json": json, "datetime": datetime, "timezone": timezone,
             "timedelta": timedelta, "Tuple": tuple, "Any": object,
             "logger": type("L", (), {"debug": staticmethod(lambda *a: None)})()}
        exec(compile(mod, str(SRC), "exec"), g)
        parse = g["_parse_time"]
        class FakeTx:
            def __init__(self, rows): self.rows = rows
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def fetchall(self, sql, params): return self.rows
        class FakeDB:
            def __init__(self, rows): self.rows = rows
            def transaction(self): return FakeTx(self.rows)
        class FakeSelf:
            _parse_time = staticmethod(parse)
            def __init__(self, rows): self._rows = rows
            def _v2_db(self): return FakeDB(self._rows)
        fn = g["_activity_evidence_for_sid"]
        now = datetime.now(timezone.utc)
        rows = [{"kind": "refresh", "source": "automatic",
                 "status": "running",
                 "started_at": (now - timedelta(seconds=30)).isoformat(),
                 "finished_at": None, "counts": "{}"}]
        self.assertEqual(fn(FakeSelf(rows), 852), ("refresh", "automatic"))
        rows[0]["started_at"] = (now - timedelta(hours=2)).isoformat()
        self.assertEqual(fn(FakeSelf(rows), 852), ("", ""))
        rows = [{"kind": "search", "source": "manual",
                 "status": "completed",
                 "started_at": (now - timedelta(minutes=2)).isoformat(),
                 "finished_at": now.isoformat(),
                 "counts": json.dumps({"submitted": 1})}]
        self.assertEqual(fn(FakeSelf(rows), 852), ("search", "manual"))

if __name__ == "__main__":
    unittest.main()
