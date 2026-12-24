# -*- coding: utf-8 -*-
"""v2.5.24 表述优化：成对全称、开关默认说明、Re0 定稿文案。"""
import json, os, unittest
from _harness import ROOT, PLUGIN_PATH, package_path, package_version
class Wording2524Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=open(PLUGIN_PATH,encoding="utf-8").read()
        cls.cfg=open(os.path.join(ROOT,"frontend/src/Config.vue"),encoding="utf-8").read()
        cls.app=open(os.path.join(ROOT,"frontend/src/AppPage.vue"),encoding="utf-8").read()
    def test_version_and_pair_names(self):
        self.assertIn(f'plugin_version = "{package_version()}"',self.src)
        self.assertIn("ttd-toolbox（MP-TTD联动工具箱）",self.src)
        self.assertIn("MpTtdLink 插件（MP-TTD联动）配置",self.cfg)
        self.assertNotIn("MP-TTD 联动",self.src+self.cfg+self.app)
    def test_defaults_labelled(self):
        for t in ("启用插件（默认关）","发送通知（总开关，默认开）","选片执行器（默认关）",
                  "同一集只转存一次（去重，默认开）","Emby 账本（快速通道，默认开）"):
            self.assertIn(t,self.src); self.assertIn(t.replace("发送通知（总开关，默认开）","发送通知（总开关，默认开）"),self.cfg) if "发送" in t or "启用" in t or "选片" in t else None
    def test_re0_wording(self):
        self.assertIn("gate（解锁门控）",self.app)
        self.assertIn("免费/0 分直接转存（不看状态/已有/下载转存中，同链接也转）",self.app)
        self.assertIn("REO 频道积分阈值」（TTD 设置项原名",self.app)
        self.assertNotIn("四重“缺”判断",self.app)
        self.assertNotIn("Phase 1",self.cfg)
    def test_package(self):
        pkg=json.load(open(package_path(),encoding="utf-8"))
        self.assertEqual(pkg["MpTtdLink"]["version"],package_version())
        self.assertIn("v"+package_version(),pkg["MpTtdLink"]["history"])
if __name__=="__main__": unittest.main()
