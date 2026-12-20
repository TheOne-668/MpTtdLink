# v2.6.16 回归：电视剧首次订阅自动补全直转同类断点
import pathlib
import re
import unittest


class TvDirectWriteback2616Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (pathlib.Path(__file__).resolve().parent.parent
                    / '__init__.py').read_text(encoding='utf-8')
        cls.seg = cls.text.split('def _confirm_one')[1] \
            .split('def _mark_confirmed')[0]

    def test_version(self):
        m = re.search(r'plugin_version = "(\d+)\.(\d+)\.(\d+)"', self.text)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(tuple(int(x) for x in m.groups()), (2, 6, 16))

    def test_best_version_not_skipped(self):
        self.assertNotIn('未开启分集洗版（best_version!=1）', self.seg)
        self.assertIn('_best_version = bool(getattr(subscribe, "best_version", None))',
                      self.seg)
        self.assertIn('_write_pri = priority if _best_version else 1', self.seg)

    def test_direct_fallback_constructs_candidates(self):
        self.assertIn('_organized_eps = {ep for (se, ep) in organized if se == season}',
                      self.seg)
        self.assertIn('sorted((_organized_eps | set(_emby_eps)) - set(best_by_episode))', self.seg)
        self.assertIn('"_direct_fallback": True', self.seg)
        self.assertIn('ep in _direct_ready_eps', self.seg)

    def test_writeback_last_update_history_completion(self):
        self.assertIn('def _tv_direct_writeback', self.text)
        self.assertIn('payload["last_update"]', self.text)
        self.assertIn('def _record_ttd_tv_history', self.text)
        self.assertIn('type="电视剧"', self.text)
        self.assertGreaterEqual(self.seg.count('_tv_direct_writeback('), 2)
        self.assertIn('_mp_completion_check', self.seg)


if __name__ == '__main__':
    unittest.main()
