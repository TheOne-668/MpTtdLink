import unittest
from _harness import load_plugin


class NotifyTtdSearch2643Test(unittest.TestCase):
    def test_ttd_side_renamed_mp_side_kept(self):
        m = load_plugin()
        # TTD 侧：整理入库 / 转存 / claim ttd_115 均显 TTD搜索
        L = m.MpTtdLink._integrated_source_label
        self.assertEqual(
            L({'path_kind': 'ttd115'}, {'cand_source': 'guanying'}, {}, {}, 1),
            'TTD·115网盘整理（TTD搜索 · 观影）')
        self.assertEqual(
            L({'path_kind': 'ttd115'}, {}, {}, {}, 1,
              claim={'engine': 'ttd_115', 'channel': 're0'}),
            'TTD·115网盘整理（TTD搜索 · Re0）')
        T = m.MpTtdLink._integrated_transfer_source
        self.assertEqual(T({'source': 'hdhive'}, default_origin='主动订阅'),
                         'TTD·115转存（TTD搜索 · Re0）')
        # 频道监控/手动链接不受影响
        self.assertEqual(
            T({'source': 'hdhive', 'channel_title': '某频道'},
              default_origin='主动订阅'),
            'TTD·115转存（频道监控 · Re0）')
        # MP 站点下载侧保留主动订阅（MP 订阅下载语义，防线禁 TTD 字样）
        D = m.MpTtdLink._integrated_download_source
        self.assertEqual(
            D({'source': 'Subscribe', 'has_subscription': True,
               'site': '观众'})[0],
            'MP·站点下载（MP-PT · 观众）')
        self.assertEqual(
            L({'path_kind': 'mp_local'}, {},
              {}, {'note_source': 'Subscribe', 'site': '馒头',
                   'downloader': 'qb'}, 1),
            'MP·站点下载（MP-PT · 馒头）')
        # 内部口径不变
        self.assertEqual(m._origin_label({'trigger_type': 'scheduled'}),
                         '主动订阅')
        self.assertEqual(m._notify_origin_display('主动订阅'), 'TTD搜索')
        self.assertEqual(m._notify_origin_display('频道监控'), '频道监控')
