# -*- coding: utf-8 -*-
"""v2.3.18 表述优化：页签顺序、下拉精简、默认值、gate/REO 注。"""
import importlib.util, json, os, unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec=importlib.util.spec_from_file_location("toolbox",os.path.join(ROOT,"plugin.py"))
toolbox=importlib.util.module_from_spec(spec); spec.loader.exec_module(toolbox)
M=toolbox.PLUGIN_MANIFEST
class Wording2317Test(unittest.TestCase):
    def test_name_version_tabs(self):
        self.assertEqual(M["name"],"MP-TTD联动工具箱"); self.assertEqual(M["version"],json.load(open(os.path.join(ROOT,"plugin.json"),encoding="utf-8"))["version"])
        labels=[g["label"] for g in M["ui"]["components"][1]["children"]]
        self.assertEqual(labels,["常用","高级","令牌与地址（只读·MP 同步）","使用说明"])
        # 不限时说明是第一个组件（宿主勾选框之后、页签之前）
        self.assertIn("不限时执行",M["ui"]["components"][0]["text"])
    def test_dropdowns(self):
        inputs={i["name"]:i for i in M["inputs"]}
        common=inputs["action_common"]
        self.assertEqual(common["default"],"backfill")
        self.assertEqual([o["value"] for o in common["options"]],["backfill","sync_config","re0_gate"])
        self.assertIn("（默认）",common["options"][0]["label"])
        adv=inputs["action"]
        self.assertEqual(adv["default"],"")
        # 定时计划独立参数用到的 action 取值必须仍在选项内（服务端校验选项取值）
        for v in ("reconcile","run_due","re0_gate","deeplink_guard"):
            self.assertIn(v,[o["value"] for o in adv["options"]])
    def test_max_points_and_gate_wording(self):
        inputs={i["name"]:i for i in M["inputs"]}
        self.assertIn("补搜新建订阅",inputs["max_points"]["label"])
        self.assertIn("不是 Re0 解锁阈值",inputs["max_points"]["help"])
        self.assertIn("gate（解锁门控）",M["description"])
        self.assertIn("默认开",inputs["re0_gate_enabled"]["label"])
    def test_manifest_json_sync(self):
        d=json.load(open(os.path.join(ROOT,"plugin.json"),encoding="utf-8"))
        self.assertEqual(d,M)
    def test_action_resolution(self):
        # 高级为空用常用；高级选了覆盖；定时只传 action 直达
        import inspect
        src=inspect.getsource(toolbox.run)
        self.assertIn('action = _adv_action or _common_action or "backfill"',src)
if __name__=="__main__": unittest.main()
