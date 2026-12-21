# v2.6.31 回归：来源归因（家在澳门实证）
# MP 站点下载入库被直转差集兜底误补 TTD 历史、通知来源标 MpTtdLink-TTD。
import pathlib
import re
import unittest


class SourceAttribution2631Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (pathlib.Path(__file__).resolve().parent.parent
                    / '__init__.py').read_text(encoding='utf-8')

    def test_version(self):
        m = re.search(r'plugin_version = "(\d+)\.(\d+)\.(\d+)"', self.text)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(tuple(int(x) for x in m.groups()), (2, 6, 31))

    def test_mp_download_evidence_helper(self):
        seg = self.text.split('def _mp_download_evidence_eps')[1] \
            .split('def _record_ttd_movie_history')[0]
        self.assertIn('startswith("MpTtdLink-TTD")', seg)
        self.assertIn('torrent_site', seg)
        self.assertIn('downloader', seg)
        self.assertIn('channel', seg)

    def test_direct_fallback_excludes_mp_download(self):
        seg = self.text.split('def _confirm_one')[1] \
            .split('def _mark_confirmed')[0]
        self.assertIn('_mp_dl_eps = self._mp_download_evidence_eps(', seg)
        self.assertIn('if _ep not in _organized_eps and _ep in _mp_dl_eps:',
                      seg)

    def test_record_history_guards(self):
        movie = self.text.split('def _record_ttd_movie_history')[1] \
            .split('def _confirm_movie_priority')[0]
        self.assertIn('_mp_download_evidence_eps(int(tmdb_id), 0)', movie)
        tv = self.text.split('def _record_ttd_tv_history')[1] \
            .split('def _tv_direct_writeback')[0]
        self.assertIn('_mp_eps = self._mp_download_evidence_eps(', tv)
        # 2.6.37 查漏：整理证据豁免已删（牧神记/武神主宰实证，
        # MP 下载传 115 分享整理同样有整理记录），有 MP 证据
        # 一律剔除；证据查询全分页。
        self.assertNotIn('_has_org', tv)
        self.assertIn('if _e in _mp_eps:', tv)
        self.assertIn('def _downloadhistory_query_all', self.text)

    def test_notification_latest_excludes_backfill_real_first(self):
        seg = self.text.split('def _downloadhistory_latest')[1] \
            .split('def _transferhistory_size_by_ep')[0]
        self.assertIn('if _is_ttd_row and note.get("is_backfill"):', seg)
        self.assertIn('cur.get("_is_ttd_row") and not _is_ttd_row', seg)

    def test_source_label_never_mp_ttd_link(self):
        seg = self.text.split('def _integrated_source_label')[1] \
            .split('def _integrated_send_batch')[0]
        self.assertIn('note_source.startswith("MpTtdLink-TTD")', seg)
        # TTD 防线分支必须在通用 note_source 分支之前
        self.assertLess(seg.index('note_source.startswith("MpTtdLink-TTD")'),
                        seg.index('sub = note_source'))


if __name__ == '__main__':
    unittest.main()
