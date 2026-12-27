"""2.6.100 TTD手动来源/触发、双行去重、类别校验。"""
import ast, pathlib, re, unittest
SRC=pathlib.Path(__file__).resolve().parent.parent/'__init__.py'
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=SRC.read_text(encoding='utf-8')
        tree=ast.parse(cls.src); cls.funcs={}
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef):
                cls.funcs.setdefault(node.name,node)
    def _exec(self,names,extra=None):
        from typing import Optional as _Opt; ns={'re':re,'Any':object,'Optional':_Opt}
        if extra: ns.update(extra)
        code='\n'.join(ast.unparse(self.funcs[n]) for n in names)
        exec(code,ns); return ns
    def test_version(self): self.assertIn('plugin_version = "2.6.100"',self.src)
    def test_manual_source_trigger(self):
        self.assertIn('"ttd_search", "manual"',self.src)
        self.assertIn('手动转存',self.src)
        self.assertIn('rec["source_cat"] = "TTD搜索"',self.src)
    def test_category_logic(self):
        ns=self._exec(('_category_animation_signal','_candidate_category_blocked'))
        ns['MpTtdLink']=type('M',(),{'_category_animation_signal':staticmethod(ns['_category_animation_signal'])})
        # re-exec blocked with MpTtdLink bound
        ns2={'re':re,'Any':object,'MpTtdLink':ns['MpTtdLink']}
        exec(ast.unparse(self.funcs['_candidate_category_blocked']),ns2)
        blocked=ns2['_candidate_category_blocked']
        self.assertTrue(blocked(True,'国产剧'))       # 国漫订阅 vs 电视剧候选
        self.assertTrue(blocked(False,'国漫'))
        self.assertFalse(blocked(True,'国漫'))
        self.assertFalse(blocked(True,''))            # 未知放行
        self.assertFalse(blocked(None,'国产剧'))      # 订阅未知放行
        self.assertFalse(blocked(True,'1080p WEB-DL'))
    def test_dedup_and_collect_guards(self):
        self.assertIn('无 claim 手动转存双行去重',self.src)
        self.assertIn('direct_fallback',self.src)
        self.assertIn('_candidate_category_blocked(\n                        self._subscribe_is_animation(subscribe)',self.src)
        self.assertIn('return "类别不对应"',self.src)
        self.assertIn('expected_animation=self._subscribe_is_animation(subscribe)',self.src)
if __name__=='__main__': unittest.main()
