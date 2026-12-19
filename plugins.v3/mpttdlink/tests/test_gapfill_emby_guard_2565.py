# -*- coding: utf-8 -*-
"""2.5.65 心迷宫06:23: 整理后文件名丢WEB-DL/HQ标签, 同一文件被判更优重复提交。"""
import pathlib, unittest
from _harness import load_plugin
P = load_plugin().MpTtdLink
SIZE = int(19.12 * 1024**3)

def cand(**kw):
    d = {"source_title":"心迷宫之三重罪 2026 2160p WEB-DL 杜比视界 HQ DTS",
         "title":"心迷宫之三重罪","slug":"re0-x","covers":[0],"ep_count":1,
         "size_bytes":SIZE,"rank":2160,"src_tier":4,"quality":"WEB-DL",
         "points":0,"points_known":True,"source":"re0","pri":100,
         "year_status":"known","dolby_vision":True,"high_bitrate":True}
    d.update(kw); return d

def existing():
    e = P._parse_title_quality(
        "心迷宫之三重罪 (2026) - 2160p.DoVi P5.H.265.10-bit.24fps.DDP 5.1.mkv")
    e["size_bytes"] = SIZE; e["ep_count"] = 1
    return e

class Guard2565Test(unittest.TestCase):
    def test_same_file_renamed_not_resubmitted(self):
        e = existing()
        self.assertEqual((e["src_tier"], e["dyn_tier"], e["priority"]), (0, 8, 94))
        out = P._gapfill_auto_select([], [cand()], [0], "心迷宫之三重罪",
                                     "movie", 100, existing_best={0:e, 1:e})
        self.assertEqual(out["selected"], [])
        self.assertEqual(out["existing_eps"], [0])
        self.assertEqual(out["leftover_eps"], [])

    def test_src_floor_webdl_tier_blocks(self):
        e = existing(); e["src_tier"] = 4  # 内层垫底后形态, 大小不同也拦
        out = P._gapfill_auto_select([], [cand(size_bytes=SIZE//2)], [0],
                                     "心迷宫之三重罪", "movie", 100,
                                     existing_best={0:e, 1:e})
        self.assertEqual(out["selected"], [])

    def test_true_remux_still_washes(self):
        e = existing(); e["src_tier"] = 4
        r = cand(slug="remux", src_tier=8, quality="Remux",
                 size_bytes=int(45*1024**3),
                 source_title="心迷宫之三重罪 2026 2160p Remux 杜比视界")
        out = P._gapfill_auto_select([], [r], [0], "心迷宫之三重罪",
                                     "movie", 100, existing_best={0:e, 1:e})
        self.assertEqual([x["slug"] for _, x in out["selected"]], ["remux"])

    def test_floor_code_present(self):
        text = (pathlib.Path(__file__).resolve().parent.parent
                / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("_info[\"src_tier\"] = 4", text)
        self.assertIn("def _same_file(ep):", text)

if __name__ == "__main__":
    unittest.main()
