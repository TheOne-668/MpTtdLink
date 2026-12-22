import pathlib, unittest
SRC = pathlib.Path(__file__).resolve().parents[1] / "__init__.py"
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s = SRC.read_text()
    def test_entity_title(self):
        self.assertIn("实体入库（已有Strm资源）", self.s)
        self.assertNotIn('"实体化入库"', self.s)
    def test_name_line(self):
        self.assertGreaterEqual(self.s.count("📝 名称："), 6)
        self.assertNotIn('ep_text += "《%s》"', self.s)
    def test_swap(self):
        self.assertIn("_swap_source_time_lines", self.s)
if __name__ == "__main__": unittest.main()
