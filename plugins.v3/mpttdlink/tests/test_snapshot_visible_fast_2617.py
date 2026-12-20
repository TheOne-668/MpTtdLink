# v2.6.17 回归：快照刷新提速 + 订阅入库记录默认可见
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
class Test2617(unittest.TestCase):
    def test_fast_snapshot_constants(self):
        s=(ROOT/"__init__.py").read_text()
        self.assertIn("SNAPSHOT_REFRESH_DEBOUNCE = 1",s)
        self.assertIn("SNAPSHOT_MIN_REBUILD_SECONDS = 5",s)
        self.assertRegex(s, r'plugin_version = "2\.6\.(1[7-9]|[2-9]\d)"')
    def test_subscribed_library_record_visible(self):
        s=(ROOT/"frontend/src/components/RecordsCard.vue").read_text()
        self.assertIn("isSubscribedLibraryRecord",s)
        self.assertIn("dispCat(r) === '115网盘' && !isSubscribedLibraryRecord(r)",s)
if __name__=="__main__": unittest.main()
