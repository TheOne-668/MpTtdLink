import types
import unittest
from _harness import load_plugin


class SourceThreeLayer2536Test(unittest.TestCase):
    def test_source_labels_and_auto_gapfill_movie_wording(self):
        m = load_plugin()
        L = m.MpTtdLink._integrated_source_label
        info = {'path_kind': 'ttd115'}
        self.assertEqual(L(info, {'cand_source': 'hdhive'}, {'source_path': '02-监控转存-频道- TTD/光阴之外/Season 01'}, {}, 439), 'TTD·115网盘整理（频道监控 · Re0）')
        self.assertEqual(L(info, {'cand_source': 'hdhive'}, {'source_path': '01-链接转存-机器人-TTD/x'}, {}, 440), 'TTD·115网盘整理（TTD搜索 · Re0）')
        self.assertEqual(L(info, {'cand_source': 'hdhive', 'trigger_type': 'scheduled'}, {'source_path': '02-监控转存-频道/x'}, {}, 439), 'TTD·115网盘整理（TTD搜索 · Re0）')
        self.assertEqual(L(info, {'channel_title': 'QukanMovie', 'cand_source': 'channel'}, {}, {}, 1), 'TTD·115网盘整理（频道监控 · QukanMovie）')
        self.assertEqual(L(info, {}, {'source_path': '01-链接转存/x'}, {}, None), 'TTD·115网盘整理（手动链接）')
        self.assertEqual(L(info, {'cand_source': 'guanying'}, {}, {}, 1), 'TTD·115网盘整理（TTD搜索 · 观影）')
        self.assertEqual(L(info, {'cand_source': 'hdhive'}, {}, {}, None), 'TTD·115网盘整理（未知 · Re0）')

        T = m.MpTtdLink._integrated_transfer_source
        self.assertEqual(T({'source': 'hdhive'}, default_origin='主动订阅'), 'TTD·115转存（TTD搜索 · Re0）')
        self.assertEqual(T({'source': 'hdhive', 'channel_title': '某频道'}, default_origin='主动订阅'), 'TTD·115转存（频道监控 · Re0）')
        self.assertEqual(T({'source': 'channel', 'channel_title': 'QukanMovie'}), 'TTD·115转存（频道监控 · QukanMovie）')
        self.assertEqual(T({'source': 'manual'}), 'TTD·115转存（手动链接）')

        D = m.MpTtdLink._integrated_download_source
        self.assertEqual(D({'submission_type': 'upgrade', 'has_subscription': True, 'site': '观众'})[0], 'MP·站点下载（MP-PT · 洗版 · 观众）')
        self.assertEqual(D({'source': 'Manual', 'site': '观众'})[0], 'MP·站点下载（MP-PT 主动搜索 · 观众）')

        # auto gapfill unsubmitted（v2.5.71 修正电影不再误标 "1集"）
        obj = m.MpTtdLink.__new__(m.MpTtdLink)
        obj._tmdb_id_of = lambda sub: 1281331
        obj._tmdb_raw_info = lambda tid, kind: {'vote_average': 6.7}
        obj._mp_category_name = lambda d, k: '05-外语电影'
        sub = types.SimpleNamespace(year=2026)
        title, body = obj._auto_gapfill_notify_text(sub, '社交清算', 'movie', [], set(), 0, [0], {'season': 1, 'year': 2026})
        self.assertEqual(title, '🔁 新增订阅未补上\n🎬 《社交清算》(2026)')
        self.assertTrue(body.startswith('🕐 时间：'))
        self.assertIn('📡 来源：MP+TTD · 联动候选（TTD搜索）', body)
        self.assertIn('📁 分类：05-外语电影', body)
        self.assertTrue(body.endswith('⚠️ 未补上：已进候选表，MP站点与TTD暂无匹配资源，后续监控到再下载/转存'), repr(body))

        # submitted TTD channel观影 + leftover warning
        item = {'channel': 'ttd', 'points': 0, 'res': {'covers': [0], 'source': 'guanying', 'provider': '115', 'quality': 'WEB-DL', 'rank': 2160, 'size': '10GB', 'release_group': 'TEST'}}
        title, body = obj._auto_gapfill_notify_text(sub, '社交清算', 'movie', [item], {0}, 0, [0], {'season': 1})
        self.assertTrue(title.startswith('🔁 新增订阅已提交'), repr(title))
        self.assertIn('📡 来源：TTD·115转存（TTD搜索 · 观影）', body)
        self.assertIn('⚠️ 未补上：已进候选表，MP站点与TTD暂无匹配资源，后续监控到再下载/转存', body)


if __name__ == '__main__':
    unittest.main()
