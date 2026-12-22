import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin
M = load_plugin()
P = M.MpTtdLink

class WashSource2654Test(unittest.TestCase):
    def test_wash_no_suffix_search(self):
        label, wash = P._integrated_download_source({
            "source": "Subscribe", "site": "高清杜比",
            "subscription_activity": "search",
            "submission_type": "upgrade"})
        self.assertEqual((label, wash), ("MP搜索 · 高清杜比 · 自动订阅搜索", True))

    def test_wash_no_suffix_rss(self):
        label, wash = P._integrated_download_source({
            "source": "Subscribe", "site": "观众",
            "subscription_activity": "refresh",
            "submission_type": "upgrade"})
        self.assertEqual((label, wash), ("MP-RSS · 观众 · RSS推送", True))

    def test_wash_no_suffix_unknown(self):
        label, wash = P._integrated_download_source({
            "source": "Subscribe", "site": "高清杜比",
            "submission_type": "upgrade"})
        self.assertEqual((label, wash), ("MP-PT · 高清杜比", True))

if __name__ == "__main__":
    unittest.main()
