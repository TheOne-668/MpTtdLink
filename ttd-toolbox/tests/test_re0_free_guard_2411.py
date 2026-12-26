# -*- coding: utf-8 -*-
"""v2.4.11 Re0 免费已有同集守卫（沧元图 E109 实证）。"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "tb2411", os.path.join(ROOT, "plugin.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["tb2411"] = m
spec.loader.exec_module(m)
assert m.PLUGIN_MANIFEST["version"] == "2.4.11"

have = {"229192:1:108": {"state": "have", "not_better": True},
        "229192:1:109": {"state": "have", "not_better": True}}
skip, missing, reason = m._re0_free_guard_decision(
    [108, 109], have, set(), set(), 229192, 1)
assert skip is True and missing == [], reason

# 有缺集放行，认领只记缺集
d = dict(have)
d["229192:1:109"] = {"state": "missing"}
skip, missing, _ = m._re0_free_guard_decision(
    [108, 109], d, set(), set(), 229192, 1)
assert skip is False and missing == [109]

# 候选证明更优（洗版）放行
d = dict(have)
d["229192:1:109"] = {"state": "have", "not_better": False}
skip, _, _ = m._re0_free_guard_decision(
    [108, 109], d, set(), set(), 229192, 1)
assert skip is False

# note 已有也算已有；未知不拦截
skip, _, _ = m._re0_free_guard_decision(
    [108], {}, {108}, set(), 229192, 1)
assert skip is True
skip, _, _ = m._re0_free_guard_decision(
    [108], {"229192:1:108": {"state": "unknown"}},
    set(), set(), 229192, 1)
assert skip is False

assert "2160p" in m._re0_candidate_quality_text(
    {"title": "沧元图 2160p WEB-DL", "quality": "WEB-DL"})
print("ok test_re0_free_guard_2411")
