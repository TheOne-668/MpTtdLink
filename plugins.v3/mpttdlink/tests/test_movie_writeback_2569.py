# v2.5.69 回写治本回归：last_update 空回填、无候选按 Emby 实文件补优先级
import pathlib
import re
import unittest


class MovieWriteback2569Test(unittest.TestCase):
    def test_writeback_invariants(self):
        text = (pathlib.Path(__file__).resolve().parent.parent / '__init__.py').read_text(encoding='utf-8')
        seg = text.split('def _confirm_movie_priority')[1].split('def _mp_tv_obtained')[0]
        m = re.search(r'plugin_version = "(\d+)\.(\d+)\.(\d+)"', text)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(tuple(int(x) for x in m.groups()), (2, 5, 70))
        # last_update 不再嵌在 note 由空变有值分支里
        self.assertIn('if not str(getattr(subscribe, "last_update", "") or "").strip():', seg)
        self.assertNotIn('if not _note_old:\n                _payload["last_update"]', seg)
        # 无 TTD 候选 + 优先级为空 -> Emby 实文件回填，低于720显式0
        self.assertTrue('电影优先级回填' in seg and '_cur_pri is None' in seg)
        self.assertIn('"current_priority": int(_pri) if _pri else 0', seg)


if __name__ == '__main__':
    unittest.main()
