# v2.6.15 回归：《沙丘2》自动补全直转无 transferred 候选未回写 MP
import pathlib
import re
import unittest


class MovieDirectWriteback2615Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (pathlib.Path(__file__).resolve().parent.parent
                    / '__init__.py').read_text(encoding='utf-8')
        cls.seg = cls.text.split('def _confirm_movie_priority')[1] \
            .split('def _mp_tv_obtained')[0]

    def test_version(self):
        m = re.search(r'plugin_version = "(\d+)\.(\d+)\.(\d+)"', self.text)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(tuple(int(x) for x in m.groups()), (2, 6, 15))

    def test_direct_fallback_constructs_candidate(self):
        # 整理或 Emby 确认入库 + note/优先级已有 -> 构造候选，不提前 return
        self.assertIn('_organized = self._ttd_movie_organized(int(tmdb_id), title)',
                      self.seg)
        self.assertIn('(_organized or _in_emby is True)', self.seg)
        self.assertIn('_note_has or (_cur_pri or 0) > 0 or _organized', self.seg)
        self.assertIn('best_cand = dict(_info)', self.seg)
        self.assertIn('if best_cand is None or best_pri is None:', self.seg)
        # 构造后继续走 last_update / 下载历史 / 完成判定
        self.assertIn('_record_ttd_movie_history', self.seg)
        self.assertIn('_mp_completion_check', self.seg)

    def test_async_confirm_after_pending_clear(self):
        tick = self.text.split('def _transfer_pending_tick')[1] \
            .split('def _transfer_pending_reassert')[0] \
            if 'def _transfer_pending_reassert' in self.text else \
            self.text.split('def _transfer_pending_tick')[1][:6000]
        self.assertIn('target=self._confirm_transferred, args=(sid,)', tick)

    def test_retention_keeps_free_active_ingested(self):
        self.assertIn('_pkeep', self.text)
        self.assertIn('"已入库" in _pstatus or "洗版入库" in _pstatus', self.text)


if __name__ == '__main__':
    unittest.main()
