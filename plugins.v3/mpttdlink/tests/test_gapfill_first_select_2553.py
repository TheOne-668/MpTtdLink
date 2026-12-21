# -*- coding: utf-8 -*-
"""2.5.53 首次订阅一次选最优 + 来源术语统一。"""
import unittest
from _harness import load_plugin
mod = load_plugin(); P = mod.MpTtdLink

def res(slug, rank, points, source, pri, size_gb):
    return {"source_title": "你好，李焕英 2021 %dp WEB-DL" % rank,
            "title": "你好，李焕英", "slug": slug, "covers": [1],
            "ep_count": 1, "size_bytes": int(size_gb*1024**3),
            "rank": rank, "src_tier": 4, "quality": "WEB-DL",
            "points": points, "points_known": True, "source": source,
            "pri": pri, "year_status": "known"}

class FirstSelect2553Test(unittest.TestCase):
    def test_paid_2160_beats_free_1080_once(self):
        # v2.6.2（D-6 三层漏斗）：第 1 层免费 TTD 0 分最优秒转永远优先于第 3 层付费解锁（入库后由 MP 免费洗版）
        free = res("guanying-1080", 1080, 0, "guanying", 83, 1.77)
        paid = res("re0-2160", 2160, 1, "re0", 89, 31.68)
        out = P._gapfill_auto_select([], [free, paid], [1], "你好，李焕英", "movie", 100)
        self.assertEqual([r["slug"] for _, r in out["selected"]], ["guanying-1080"])
        self.assertEqual(out["points"], 0)
        self.assertEqual(out["leftover_eps"], [])

    def test_same_tier_free_first(self):
        free = res("free-2160", 2160, 0, "guanying", 89, 20)
        paid = res("re0-2160", 2160, 1, "re0", 89, 20)
        out = P._gapfill_auto_select([], [paid, free], [1], "你好，李焕英", "movie", 100)
        self.assertEqual([r["slug"] for _, r in out["selected"]], ["free-2160"])
        self.assertEqual(out["points"], 0)

    def test_existing_2160_blocks_free_1080_resubmit(self):
        free = res("guanying-1080", 1080, 0, "guanying", 83, 1.77)
        existing = {1: {"rank": 2160, "quality": "其他", "size": "31.68 GB",
                        "ep_count": 1}}
        out = P._gapfill_auto_select([], [free], [1], "你好，李焕英", "movie", 100,
                                     existing_best=existing)
        self.assertEqual(out["selected"], [])
        self.assertEqual(out["covered_eps"], [1])
        self.assertEqual(out["leftover_eps"], [])
        self.assertEqual(out["existing_eps"], [1])

    def test_no_zhudong_zhuan_cun_term(self):
        import inspect
        src = inspect.getsource(P._auto_gapfill_notify_text)
        self.assertNotIn("主动转存", src)
        self.assertIn("TTD·115转存（TTD搜索", src)

if __name__ == "__main__":
    unittest.main()
