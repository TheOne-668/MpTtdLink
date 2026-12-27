"""2.6.96 同名异版防串版：2021真人版不得串入2026动漫订阅。"""
import ast, pathlib, re, unittest
SRC=pathlib.Path(__file__).resolve().parent.parent/'__init__.py'
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=SRC.read_text(encoding='utf-8')
        tree=ast.parse(cls.src)
        cls.funcs={}
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef) and node.name in ('_title_years','_title_year_mismatch','_candidate_year_blocked'):
                cls.funcs[node.name]=node
    def test_version(self): self.assertIn('plugin_version = "2.6.96"',self.src)
    def test_year_logic(self):
        ns={'re':re,'Any':object}
        # exec extracted static methods in stub class namespace
        code='\n'.join(ast.unparse(self.funcs[n]) for n in ('_title_years','_title_year_mismatch'))
        exec(code,ns); ns['MpTtdLink']=type('M',(),{'_title_years':staticmethod(ns['_title_years'])})
        mismatch=ns['_title_year_mismatch']
        self.assertTrue(mismatch('Sword Snow Stride 2021 S01E01-E12',2026))
        self.assertFalse(mismatch('Fierce Sabre In The Snow 2026 S01E01-E09',2026))
        self.assertFalse(mismatch('Sword Snow Stride S01 2160p',2026))
        self.assertFalse(mismatch('Show 2025 S01',2026))
    def test_collect_guards(self):
        self.assertIn('or (expected_year if _target_season == 1 else None)',self.src)
        self.assertIn('if season == 1 else None',self.src)
        self.assertIn('存量订阅此前只在新增时体检',self.src)
        self.assertIn('登记订阅体检结果失败',self.src)
    def test_strict_guard(self):
        self.assertIn('第1季候选显式年份与订阅年差>1即同名异版',self.src)
        self.assertIn('if single_season or _res_season == 1:',self.src)
if __name__=='__main__': unittest.main()
