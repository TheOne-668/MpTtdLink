# -*- coding: utf-8 -*-
"""2.6.87 来源渠道治本：长活动证据窗 + 中央解析 + 网关回调 +
巡检升级事实层，今后 claim 不再出生/永久 unknown。"""
import ast, json, pathlib, time, unittest
from datetime import datetime, timezone, timedelta
ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "__init__.py"
GW = ROOT / "gateway" / "submission.py"

def load_methods(names):
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    nodes, g = [], {"json": json, "datetime": datetime,
                    "timezone": timezone, "timedelta": timedelta,
                    "Tuple": tuple, "Any": object, "time": time,
                    "_MP_SEARCH_TRIGGER": {"manual": "手动订阅搜索"},
                    "logger": type("L", (), {
                        "debug": staticmethod(lambda *a: None),
                        "info": staticmethod(lambda *a: None),
                        "warning": staticmethod(lambda *a: None)})()}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "MpTtdLink":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name in names:
                    item.decorator_list = []
                    nodes.append(item)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SRC), "exec"), g)
    return g

G = load_methods({"_activity_evidence_for_sid", "_parse_time",
                  "_mp_origin_from_activity", "_resolve_mp_origin",
                  "_repair_unknown_mp_claims_once"})

class FakeTx:
    def __init__(self, rows): self.rows = rows
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def fetchall(self, sql, params): return self.rows

class FakeSelf:
    _parse_time = staticmethod(G["_parse_time"])
    _mp_origin_from_activity = staticmethod(G["_mp_origin_from_activity"])
    def __init__(self, rows): self._rows = rows
    def _v2_db(self):
        rows = self._rows
        return type("DB", (), {"transaction": lambda self: FakeTx(rows)})()
    _activity_evidence_for_sid = G["_activity_evidence_for_sid"]
    _resolve_mp_origin = G["_resolve_mp_origin"]
    _repair_unknown_mp_claims_once = G["_repair_unknown_mp_claims_once"]
    def _activity_evidence_for_claim(self, claim):
        return ("refresh", "automatic") if claim.get("sid") == 852 else ("", "")

def row(kind, source, status, start_min_ago, fin_min_ago=None, submitted=0):
    now = datetime.now(timezone.utc)
    return {"kind": kind, "source": source, "status": status,
            "started_at": (now - timedelta(minutes=start_min_ago)).isoformat(),
            "finished_at": (now - timedelta(minutes=fin_min_ago)).isoformat()
            if fin_min_ago is not None else None,
            "counts": json.dumps({"submitted": submitted})}

class TestEvidenceWindow(unittest.TestCase):
    def ev(self, rows):
        return FakeSelf(rows)._activity_evidence_for_sid(852)
    def test_long_manual_search_running(self):
        # 鬼影战士猫站：search 跑 90 分钟仍 running，必须命中
        self.assertEqual(self.ev([row("search", "manual", "running", 90)]),
                         ("search", "manual"))
    def test_waiting_search(self):
        self.assertEqual(self.ev([row("search", "targeted", "waiting", 300)]),
                         ("search", "targeted"))
    def test_stale_running_refresh_rejected(self):
        self.assertEqual(self.ev([row("refresh", "automatic", "running", 180)]),
                         ("", ""))
    def test_long_search_just_finished(self):
        # 开始 90 分钟前、刚结束且有提交：按 finished 新鲜度认
        self.assertEqual(
            self.ev([row("search", "manual", "completed", 90, 1, 1)]),
            ("search", "manual"))
    def test_old_finished_rejected(self):
        self.assertEqual(
            self.ev([row("refresh", "automatic", "completed", 70, 60, 1)]),
            ("", ""))
    def test_finished_no_submit_rejected(self):
        self.assertEqual(
            self.ev([row("refresh", "automatic", "empty", 2, 1, 0)]),
            ("", ""))

class TestCentralResolve(unittest.TestCase):
    def test_resolve_unknown_via_activity(self):
        fake = FakeSelf([row("refresh", "automatic", "running", 5)])
        self.assertEqual(fake._resolve_mp_origin(852, "unknown"),
                         ("mp_rss", "rss_refresh", "RSS推送"))
    def test_resolve_keeps_existing(self):
        fake = FakeSelf([])
        self.assertEqual(fake._resolve_mp_origin(852, "mp_search", "x", "y"),
                         ("mp_search", "x", "y"))
    def test_repair_sweep_upgrades_fact_layer(self):
        upgraded = []
        class Ledger:
            def list_recent_claims(self, since, limit=5000, engine=""):
                return ([{"claim_id": "c1", "sid": 852,
                          "version_snapshot": {"origin_channel": "unknown",
                                               "origin_detail": "高清杜比"}},
                         {"claim_id": "c2", "sid": 999,
                          "version_snapshot": {"origin_channel": "unknown"}},
                         {"claim_id": "c3", "sid": 852,
                          "version_snapshot": {"origin_channel": "mp_search"}}], 3)
            def upgrade_origin(self, cid, **kw):
                upgraded.append((cid, kw)); return True
        fake = FakeSelf([])
        self.assertEqual(fake._repair_unknown_mp_claims_once(Ledger()), 1)
        self.assertEqual(upgraded[0][0], "c1")
        self.assertEqual(upgraded[0][1]["origin_channel"], "mp_rss")

class TestGatewayCallback(unittest.TestCase):
    def test_gateway_resolves_unknown_itself(self):
        tree = ast.parse(GW.read_text(encoding="utf-8"))
        nodes = [n for n in tree.body
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        g = {"Any": object, "Callable": object, "Dict": dict, "List": list,
             "Optional": object, "Tuple": tuple,
             "ClaimLedger": object, "PointsBudgetLedger": object,
             "make_claim_key": lambda *a: "k",
             "effective_points": lambda d: 0,
             "is_re0_unknown_points": lambda d, treat_as_free=False: False,
             "hashlib": __import__("hashlib")}
        # 注解在运行时求值会炸，剥掉
        for n in ast.walk(ast.Module(body=nodes, type_ignores=[])):
            if isinstance(n, ast.FunctionDef):
                n.returns = None
                for a in n.args.args + n.args.kwonlyargs:
                    a.annotation = None
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(GW), "exec"), g)
        captured = {}
        class Claims:
            def try_claim(self, **kw):
                captured.update(kw); return True, {"claim_id": "x1"}
        gw = g["SubmissionGateway"](
            Claims(), None,
            activity_evidence_fn=lambda sid: ("refresh", "automatic"))
        class Sub: id = 852; state = "R"
        class Ev: cancel = False
        res = gw.intercept_mp_resource_download(
            Ev(), subscribe=Sub(), tmdb_id=1562642, media_type="movie",
            episodes=[0], site_name="高清杜比", origin_channel="unknown")
        self.assertEqual(res["action"], "claimed")
        self.assertEqual(captured["version_snapshot"]["origin_channel"], "mp_rss")

class TestWiring(unittest.TestCase):
    def test_wiring_and_version(self):
        text = SRC.read_text(encoding="utf-8")
        self.assertIn('plugin_version = "2.6.87"', text)
        self.assertIn("activity_evidence_fn=self._activity_evidence_for_sid", text)
        self.assertIn("self._repair_unknown_mp_claims_once(cl)", text)
        # 中央解析两处建账入口
        self.assertGreaterEqual(text.count("self._resolve_mp_origin("), 2)
        pkg = json.loads((ROOT / "package.v3.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["MpTtdLink"]["version"], "2.6.87")

if __name__ == "__main__":
    unittest.main()
