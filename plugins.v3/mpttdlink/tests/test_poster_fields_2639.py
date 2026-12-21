# v2.6.39 后端透传守卫：shows[] best_version/current_priority/last_update
import pathlib
import unittest

from _harness import package_version

SRC = pathlib.Path(__file__).resolve().parent.parent / "__init__.py"


class PosterFields2639(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SRC.read_text(encoding="utf-8")

    def test_version(self):
        # 2.6.41：版本断言与 package 对碰，不再硬编码旧版
        self.assertIn(f'plugin_version = "{package_version()}"' , self.text)

    def test_basic_fields(self):
        self.assertIn('"best_version": int(getattr(sub, "best_version", 0) or 0)', self.text)
        self.assertIn('"current_priority": int(', self.text)
        self.assertIn('"last_update": str(', self.text)

    def test_last_update_max(self):
        self.assertIn("海报 last_update 取最大值", self.text)
        self.assertIn('("已入库", "洗版入库", "已洗版"', self.text)


if __name__ == "__main__":
    unittest.main()
