# -*- coding: utf-8 -*-
"""2.6.85 鬼影战士记录来源存量回填：unknown claim 按活动证据
展示层重分类（15:18 refresh→MP-RSS，16:52 manual search→MP搜索）。"""
import ast, json, pathlib, re, unittest
from datetime import datetime, timezone, timedelta
SRC = pathlib.Path(__file__).resolve().parents[1] / "__init__.py"

def load():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    keep_assign = {"CHANNEL_LABELS", "_SIMPLE_CHANNEL_MAP",
                   "_MP_SEARCH_TRIGGER", "_OWNER_TRIGGER",
                   "_EXPLICIT_TRIGGERS"}
    keep_fn = {"_simple_source_label", "_explicit_trigger_label",
               "_source_label_with_trigger", "_channel_name_from_message_url",
               "_classify_origin_channel", "_channel_result"}
    nodes = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id in keep_assign
                for t in node.targets):
            nodes.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in keep_fn:
            node.decorator_list = []
            nodes.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "MpTtdLink":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name in (
                        "_parse_time", "_match_historical_activity",
                        "_claim_source_fields"):
                    item.decorator_list = []
                    nodes.append(item)
    g = {"Any": object, "Dict": dict, "Tuple": tuple, "json": json,
         "re": re, "datetime": datetime, "timezone": timezone,
         "timedelta": timedelta}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SRC), "exec"), g)
    g["MpTtdLink"] = type("MpTtdLink", (), {
        "_parse_time": staticmethod(g["_parse_time"])})
    return g

G = load()

def claim(site):
    return {"engine": "mp_qb", "channel": "mp", "owner": "mp_download_added",
            "version_snapshot": {"origin_channel": "unknown",
                                 "origin_detail": site,
                                 "origin": "mp_qb/mp",
                                 "trigger_type": "unknown"}}

class TestBackfill2685(unittest.TestCase):
    def test_ghost_rss_and_search(self):
        rows = [
            {"kind": "refresh", "source": "automatic", "status": "completed",
             "started_at": "2026-12-26T07:18:28.222+00:00",
             "finished_at": "2026-12-26T07:18:34.111+00:00",
             "counts": json.dumps({"submitted": 1})},
            {"kind": "search", "source": "manual", "status": "completed",
             "started_at": "2026-12-26T07:22:33.294+00:00",
             "finished_at": "2026-12-26T08:52:28.576+00:00",
             "counts": json.dumps({"submitted": 1})},
        ]
        ts1 = datetime(2026, 12, 26, 7, 18, 33, 880558,
                       tzinfo=timezone.utc).timestamp()
        ts2 = datetime(2026, 12, 26, 8, 52, 28, 4998,
                       tzinfo=timezone.utc).timestamp()
        self.assertEqual(G["_match_historical_activity"](rows, ts1),
                         ("refresh", "automatic"))
        self.assertEqual(G["_match_historical_activity"](rows, ts2),
                         ("search", "manual"))
        f1 = G["_claim_source_fields"](claim("高清杜比"),
                                      activity=("refresh", "automatic"))
        self.assertEqual(f1["origin_channel"], "mp_rss")
        self.assertEqual(f1["source_cat"], "MP-RSS")
        self.assertIn("MP-RSS", f1["source"])
        f2 = G["_claim_source_fields"](claim("猫站"),
                                      activity=("search", "manual"))
        self.assertEqual(f2["origin_channel"], "mp_search")
        self.assertEqual(f2["source_cat"], "MP搜索")

    def test_no_evidence_no_guess(self):
        rows = [{"kind": "refresh", "source": "automatic",
                 "status": "empty",
                 "started_at": "2026-12-26T07:18:28+00:00",
                 "finished_at": "2026-12-26T07:18:34+00:00",
                 "counts": json.dumps({"submitted": 0})}]
        ts = datetime(2026, 12, 26, 7, 18, 33,
                      tzinfo=timezone.utc).timestamp()
        self.assertEqual(G["_match_historical_activity"](rows, ts), ("", ""))
        f = G["_claim_source_fields"](claim("高清杜比"))
        self.assertEqual(f["origin_channel"], "unknown")
        self.assertEqual(f["source_cat"], "MP-PT")

    def test_wiring(self):
        text = SRC.read_text(encoding="utf-8")
        self.assertIn("_resolved_claim_source_fields(claim)", text)
        self.assertIn("submitted", text)
        self.assertIn('plugin_version = "2.6.87"', text)

if __name__ == "__main__":
    unittest.main()
