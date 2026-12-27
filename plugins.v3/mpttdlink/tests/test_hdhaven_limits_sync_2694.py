"""2.6.94 栖影限额联动回归：MP 上限同步 TTD 栖影消息识别限额。"""
import pathlib
import unittest

SRC = pathlib.Path(__file__).resolve().parent.parent / "__init__.py"


class HdhavenLimitsSync2694Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = SRC.read_text(encoding="utf-8")

    def test_version(self):
        self.assertIn('plugin_version = "2.6.94"', self.src)

    def test_sync_method_patches_ttd_and_verifies(self):
        self.assertIn("def _sync_hdhaven_limits_to_ttd", self.src)
        self.assertIn(
            "/api/toolbox/plugins/ttd-hdhaven/media-sources/hdhaven",
            self.src)
        # 保留机器人/频道开关，只改限额
        self.assertIn('"bot": bool(cur.get("bot"))', self.src)
        self.assertIn('"channel": bool(cur.get("channel"))', self.src)
        # 写后回读校验
        self.assertIn("写入后回读 TTD 栖影限额不一致", self.src)

    def test_quick_save_triggers_sync(self):
        self.assertIn('reason="快捷配置保存"', self.src)
        self.assertIn("ttd_hdhaven_limits_sync", self.src)

    def test_init_reconciles(self):
        self.assertIn("mpttdlink-hdhaven-limits-sync", self.src)
        self.assertIn('reason="插件初始化对账"', self.src)


if __name__ == "__main__":
    unittest.main()
