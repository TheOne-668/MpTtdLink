# -*- coding: utf-8 -*-
"""v2.6.3 回归测试：缺集补全电影错片守卫、积分实扣明细汇聚、扣分保底切片。"""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))


def _load_plugin_cls():
    from mpttdlink import MpTtdLink
    return MpTtdLink


class TestV263BackendFixes(unittest.TestCase):
    def test_gapfill_stale_movie_mismatch_filters_connected_2008(self):
        cls = _load_plugin_cls()
        inst = object.__new__(cls)
        plans = [
            {
                "key": "sub:1",
                "title": "保持爱你",
                "year": "2009",
                "kind": "movie",
                "recommended": "mp",
                "mp_plan": {
                    "covered_count": 1,
                    "total_size_bytes": 10900000000,
                    "total_points": 0,
                    "resources": [
                        {
                            "title": "Connected 2008 BluRay 1080p 2Audio DTS-HD MA 5 1 x265 10bit-BeiTai",
                            "size_bytes": 10900000000,
                            "covers": [0],
                        }
                    ],
                },
                "ttd_plan": None,
            },
            {
                "key": "sub:2",
                "title": "大鱼海棠",
                "year": "2016",
                "kind": "movie",
                "recommended": "mp",
                "mp_plan": {
                    "covered_count": 1,
                    "total_size_bytes": 8000000000,
                    "total_points": 0,
                    "resources": [
                        {
                            "title": "Big Fish & Begonia 2016 BluRay 1080p x265",
                            "size_bytes": 8000000000,
                            "covers": [0],
                        }
                    ],
                },
                "ttd_plan": None,
            },
        ]
        filtered = inst._filter_gapfill_plans_stale_movies(plans)
        titles = [p["title"] for p in filtered]
        self.assertNotIn("保持爱你", titles)
        self.assertIn("大鱼海棠", titles)

    def test_slice_recent_transfers_preserves_paid_records(self):
        cls = _load_plugin_cls()
        records = [
            {"title": f"片{i}", "source": "115 网盘整理", "source_cat": "115", "points": 0}
            for i in range(260)
        ]
        records.append({
            "title": "大鱼海棠",
            "source": "主动订阅（Re0）",
            "source_cat": "主动订阅",
            "points": 4,
        })
        sliced = cls._slice_recent_transfers_balanced(records, limit=200)
        paid = [r for r in sliced if int(r.get("points") or 0) > 0]
        self.assertEqual(len(paid), 1)
        self.assertEqual(paid[0]["title"], "大鱼海棠")

    def test_points_ledger_list_recent_spent(self):
        from mpttdlink.db.session import DatabaseAdapter
        from mpttdlink.ledger.budget import PointsBudgetLedger

        with tempfile.TemporaryDirectory() as td:
            db = DatabaseAdapter(sqlite_path=os.path.join(td, "pts.db"))
            ledger = PointsBudgetLedger(db)
            ok1, _ = ledger.reserve(claim_id="c1", points=4, title="大鱼海棠", slug="s1")
            self.assertTrue(ok1)
            ledger.commit("c1", 4, reason="转存成功实扣")

            ok2, _ = ledger.reserve(claim_id="c2", points=4, title="八佰", slug="s2")
            self.assertTrue(ok2)
            ledger.refund("c2")

            ok3, _ = ledger.reserve(claim_id="c3", points=1, title="你好，李焕英", slug="s3")
            self.assertTrue(ok3)
            ledger.mark_unknown_503("c3")

            spent = ledger.list_recent_spent(days=90, limit=50)
            titles = {r["title"] for r in spent}
            self.assertEqual(titles, {"大鱼海棠", "你好，李焕英"})

    def test_single_season_ttd_strict_reason_allows_2026_blocks_2021(self):
        cls = _load_plugin_cls()
        res_2026 = {
            "source_title": "雪中悍刀行 (2026) 4K 更至04集",
            "season_status": "unknown",
            "explicit_span": True,
            "covers": [1, 2, 3, 4],
            "size_bytes": 6 * 1024 ** 3,
            "source": "re0",
            "points_known": True,
        }
        res_2021 = {
            "source_title": "雪中悍刀行 (2021) 全38集 4K",
            "season_status": "unknown",
            "explicit_span": True,
            "covers": [1, 2, 3, 4],
            "size_bytes": 40 * 1024 ** 3,
            "source": "re0",
            "points_known": True,
        }
        # 单季剧 TTD 2026 放行
        self.assertEqual(
            cls._gapfill_strict_reason(res_2026, "雪中悍刀行", "tv", "ttd", single_season=True, expected_year=2026),
            "",
        )
        # 单季剧 TTD 2021 同名旧版仍拦截
        self.assertEqual(
            cls._gapfill_strict_reason(res_2021, "雪中悍刀行", "tv", "ttd", single_season=True, expected_year=2026),
            "年份不对应",
        )
        # 多季剧仍严格拦截季数不确定
        self.assertEqual(
            cls._gapfill_strict_reason(res_2026, "雪中悍刀行", "tv", "ttd", single_season=False, expected_year=2026),
            "季数不确定",
        )


if __name__ == "__main__":
    unittest.main()
