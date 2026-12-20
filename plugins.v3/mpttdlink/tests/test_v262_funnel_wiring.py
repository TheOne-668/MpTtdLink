# -*- coding: utf-8 -*-
"""v2.6.2 专项回归：自动补全三层漏斗接线（D-6 免费 TTD 优先）与 claims.py 冲突消音。"""
import unittest

from _harness import load_plugin

MOD = load_plugin()
P = MOD.MpTtdLink


def _movie_ttd(slug, rank=1080, src_tier=4, quality="WEB-DL", points=0,
               source="guanying", points_known=True, size_gb=8.0, title="霸王别姬 1993"):
    return {
        "source_title": f"{title} {rank}p {quality}" if rank else title,
        "title": "霸王别姬",
        "slug": slug,
        "covers": [1],
        "ep_count": 1,
        "size_bytes": int(size_gb * 1024 ** 3),
        "rank": rank,
        "resolution": f"{rank}p" if rank else "",
        "src_tier": src_tier,
        "quality": quality,
        "points": points,
        "points_known": points_known,
        "source": source,
        "year_status": "known",
    }


def _movie_mp(enclosure, rank=2160, src_tier=4, quality="WEB-DL DV", seeders=30, size_gb=20.0):
    return {
        "source_title": f"霸王别姬 1993 {rank}p {quality}",
        "title": "霸王别姬",
        "enclosure": enclosure,
        "covers": [1],
        "ep_count": 1,
        "size_bytes": int(size_gb * 1024 ** 3),
        "rank": rank,
        "resolution": f"{rank}p",
        "src_tier": src_tier,
        "quality": quality,
        "seeders": seeders,
        "site_name": "HHWEB",
        "year_status": "known",
    }


class V262FunnelWiringTest(unittest.TestCase):
    def test_free_ttd_beats_free_mp_same_or_close_tier(self):
        """第 1 层免费 TTD（1080p/2160p）必须优先于第 2 层免费 MP（2160p DV），不再被混池挤掉。"""
        ttd_free = _movie_ttd("ttd-free-1080", rank=1080, points=0)
        mp_free = _movie_mp("https://pt.example/1.torrent", rank=2160, seeders=50)
        out = P._gapfill_auto_select([mp_free], [ttd_free], [1], "霸王别姬", "movie", 100)
        self.assertEqual(len(out["selected"]), 1)
        ch, res = out["selected"][0]
        self.assertEqual(ch, "ttd")
        self.assertEqual(res["slug"], "ttd-free-1080")
        self.assertEqual(out["points"], 0)

    def test_free_ttd_no_hard_1080p_floor_when_mp_absent(self):
        """老片/未标清标签的免费 TTD 源不再被旧底线（1080p/WEB-DL）一刀切砍光。"""
        ttd_untagged = _movie_ttd("ttd-untagged", rank=0, src_tier=0, quality="", points=0)
        out = P._gapfill_auto_select([], [ttd_untagged], [1], "霸王别姬", "movie", 100)
        self.assertEqual(len(out["selected"]), 1)
        self.assertEqual(out["selected"][0][0], "ttd")
        self.assertEqual(out["selected"][0][1]["slug"], "ttd-untagged")

    def test_re0_unknown_points_treated_as_free_with_force_zero_cap(self):
        """Re0 积分未知默认按 0 分免费尝试进入第 1 层，且强制 _force_zero_points=True（服务端 max_points=0）。"""
        re0_unk = _movie_ttd("re0-unk", rank=2160, points=None, source="re0", points_known=False)
        mp_free = _movie_mp("https://pt.example/2.torrent", rank=2160, seeders=40)
        out = P._gapfill_auto_select([mp_free], [re0_unk], [1], "霸王别姬", "movie", 100,
                                     re0_unknown_points_as_free=True)
        self.assertEqual(len(out["selected"]), 1)
        ch, res = out["selected"][0]
        self.assertEqual(ch, "ttd")
        self.assertTrue(res.get("_force_zero_points"))
        self.assertEqual(out["points"], 0)

        # 关闭开关时必须回退第 2 层 MP
        out_off = P._gapfill_auto_select([mp_free], [re0_unk], [1], "霸王别姬", "movie", 100,
                                         re0_unknown_points_as_free=False)
        self.assertEqual(len(out_off["selected"]), 1)
        self.assertEqual(out_off["selected"][0][0], "mp")
        self.assertIn("积分未知", out_off["reasons"])

    def test_mp_2_tiers_higher_healthy_skips_low_res_ttd_free(self):
        """当 MP 高出 >=2 个分辨率大档（2160p vs 720p）且健康热种时，跳过渣版网盘走第 2 层 MP。"""
        ttd_720 = _movie_ttd("ttd-720", rank=720, points=0)
        mp_4k = _movie_mp("https://pt.example/4k.torrent", rank=2160, seeders=15)
        out = P._gapfill_auto_select([mp_4k], [ttd_720], [1], "霸王别姬", "movie", 100)
        self.assertEqual(len(out["selected"]), 1)
        self.assertEqual(out["selected"][0][0], "mp")

    def test_paid_re0_only_when_no_free_ttd_and_no_mp(self):
        """第 3 层付费 Re0 仅在无免费 TTD 且无 MP 时触发；有 MP 时绝不花分。"""
        re0_paid = _movie_ttd("re0-paid", rank=2160, points=5, source="re0", points_known=True)
        mp_free = _movie_mp("https://pt.example/mp.torrent", rank=1080, seeders=10)
        out_mp = P._gapfill_auto_select([mp_free], [re0_paid], [1], "霸王别姬", "movie", 100)
        self.assertEqual(out_mp["selected"][0][0], "mp")
        self.assertEqual(out_mp["points"], 0)

        out_paid = P._gapfill_auto_select([], [re0_paid], [1], "霸王别姬", "movie", 100)
        self.assertEqual(out_paid["selected"][0][0], "ttd")
        self.assertEqual(out_paid["points"], 5)

    def test_claims_on_conflict_do_nothing_clean(self):
        """claims.py try_claim 重复认领走 ON CONFLICT DO NOTHING，干净返回 already_claimed。"""
        db_mod = P._import_v2_module("db.session")
        claims_mod = P._import_v2_module("ledger.claims")
        db = db_mod.DatabaseAdapter(sqlite_path=":memory:")
        ledger = claims_mod.ClaimLedger(db)
        ok1, info1 = ledger.try_claim(media_type="tv", tmdb_id=223911, season=1, episode=172, owner="re0_gate")
        self.assertTrue(ok1)
        ok2, info2 = ledger.try_claim(media_type="tv", tmdb_id=223911, season=1, episode=172, owner="mp_gateway")
        self.assertFalse(ok2)
        self.assertEqual(info2["reason"], "already_claimed")
        self.assertEqual(info2["existing_claim_id"], info1["claim_id"])
        db.close()


if __name__ == "__main__":
    unittest.main()
