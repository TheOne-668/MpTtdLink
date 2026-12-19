# 2.5.42 磁力勾选走离线接口提交115
import unittest
from _harness import load_plugin
MpTtdLink = load_plugin().MpTtdLink
class T(unittest.TestCase):
    def setUp(self):
        self.p = MpTtdLink.__new__(MpTtdLink)
        self.p._allowed_providers = "115,offline"
        self.p._ttd_configured_providers = lambda force=False: {"115"}
        self.calls = []
        self.p._ttd_request = lambda m, u, json=None, timeout=None: self.calls.append((m, u, json)) or (True, 200, {})
    def test_allowed_includes_offline_when_checked(self):
        self.assertEqual(self.p._allowed_candidate_providers(), {"115", "offline"})
    def test_unchecked_excludes_offline(self):
        self.p._allowed_providers = "115"
        self.assertEqual(self.p._allowed_candidate_providers(), {"115"})
    def test_offline_submit_to_115(self):
        ok, st, _ = self.p._ttd_transfer_candidate(
            {"provider": "offline", "source": "guanying",
             "share_url": "magnet:?xt=urn:btih:abc", "title": "饥饿游戏"})
        self.assertTrue(ok)
        m, u, body = self.calls[0]
        self.assertEqual(u, "/api/media/resources/offline")
        self.assertEqual(body["provider"], "115")
        self.assertEqual(body["link"], "magnet:?xt=urn:btih:abc")
    def test_share_still_transfer(self):
        self.p._ttd_transfer_candidate(
            {"provider": "115", "source": "hdhive", "slug": "s",
             "share_url": "https://115.com/s/x", "item_key": "k"})
        self.assertEqual(self.calls[0][1], "/api/media/resources/transfer")
        self.assertEqual(self.calls[0][2]["provider"], "115")
if __name__ == "__main__":
    unittest.main()
