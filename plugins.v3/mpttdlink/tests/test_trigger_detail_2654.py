# -*- coding: utf-8 -*-
"""2.6.54 触发细化回归：TG 来源「渠道 · 详情 · 触发」+ 悬浮同值。
MP搜索/MP-RSS/TTD搜索/频道监控/手动链接/115网盘具体触发。"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin
M = load_plugin()
P = M.MpTtdLink
C = M._classify_origin_channel
E = M._explicit_trigger_label
S = M._source_label_with_trigger


class TriggerDetail2654Test(unittest.TestCase):
    def test_mp_search_activity_sources(self):
        for src, want in (("fallback", "定时检查"), ("new", "新增订阅搜索"),
                          ("manual", "手动订阅搜索"), ("targeted", "定向补搜")):
            r = C({"mp": True, "site": "高清杜比", "activity": "search",
                   "activity_source": src})
            self.assertEqual(r["trigger_detail"], want)
        self.assertEqual(S("MP搜索", "高清杜比", "定时检查"),
                         "MP搜索 · 高清杜比 · 定时检查")

    def test_mp_rss_and_manual_and_plugin(self):
        self.assertEqual(C({"mp": True, "site": "观众",
                            "activity": "refresh"})["trigger_detail"],
                         "RSS推送")
        self.assertEqual(C({"mp": True, "site": "观众",
                            "activity": "refresh",
                            "activity_source": "manual"})["trigger_detail"],
                         "手动RSS刷新")
        self.assertEqual(C({"mp": True, "site": "馒头",
                            "note_source": "Manual"})["trigger_detail"],
                         "手动搜索下载")
        self.assertEqual(C({"mp": True, "site": "馒头",
                            "plugin_direct": True,
                            "trigger_detail": "一键补全"})["trigger_detail"],
                         "一键补全")

    def test_ttd_channel_manual_stock(self):
        self.assertEqual(C({"ttd": True, "platform": "Re0",
                            "trigger_type": "scheduled"})["trigger_detail"],
                         "TTD定时检查")
        self.assertEqual(C({"ttd": True, "platform": "观影",
                            "trigger_type": "manual"})["trigger_detail"],
                         "TTD手动检查")
        self.assertEqual(C({"channel_name": "Re0"})["trigger_detail"],
                         "频道新帖")
        self.assertEqual(C({"manual": True})["trigger_detail"],
                         "手动提交链接")
        self.assertEqual(C({"stock": True, "sub": "分享整理"})
                         ["trigger_detail"], "分享整理")
        self.assertEqual(S("频道监控", "Re0", "频道新帖"),
                         "频道监控 · Re0 · 频道新帖")
        self.assertEqual(S("115网盘", "分享整理", "分享扫描"),
                         "115网盘 · 分享整理 · 分享扫描")

    def test_legacy_coarse_normalized_no_guess(self):
        self.assertEqual(E("定期/手动搜索（fallback）"), "定时检查")
        self.assertEqual(E("定期/手动搜索（manual）"), "手动订阅搜索")
        self.assertEqual(E("插件直提（首次订阅/补全/洗版）"), "插件直提")
        self.assertEqual(E("插件直提（首次订阅/补全/洗版）", owner="wash_execute"),
                         "一键洗版")
        self.assertEqual(E("触发方式：未知"), "")
        self.assertEqual(S("MP-PT", "高清杜比", "触发方式：未知"),
                         "MP-PT · 高清杜比")

    def test_download_source_trigger_suffix(self):
        label, wash = P._integrated_download_source({
            "source": "Subscribe", "site": "高清杜比",
            "subscription_activity": "search",
            "activity_source": "fallback",
            "submission_type": "upgrade"})
        self.assertEqual((label, wash),
                         ("MP搜索 · 高清杜比 · 定时检查", True))
        label, _ = P._integrated_download_source({
            "source": "Subscribe", "site": "观众",
            "subscription_activity": "refresh"})
        self.assertEqual(label, "MP-RSS · 观众 · RSS推送")

    def test_claim_owner_trigger(self):
        claim = {"engine": "ttd_115", "channel": "re0",
                 "owner": "wash_execute",
                 "version_snapshot": {"origin_channel": "ttd_search",
                                      "trigger_type": "ttd_search",
                                      "trigger_detail": "TTD 搜索转存",
                                      "origin_detail": "Re0"}}
        f = P._claim_source_fields(claim)
        self.assertEqual(f["trigger_detail"], "一键洗版")
        self.assertEqual(f["source"], "TTD搜索 · Re0 · 一键洗版")


if __name__ == "__main__":
    unittest.main()
