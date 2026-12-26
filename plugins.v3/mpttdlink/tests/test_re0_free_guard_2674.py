# -*- coding: utf-8 -*-
"""2.6.74 沧元图 E109：重复副本不报洗版降级、积分 0 如实、
质量不优于判定。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import load_plugin, package_version

m = load_plugin()
C = m.MpTtdLink
assert C.plugin_version == package_version() == "2.6.74", C.plugin_version

# 同规格仅 HQ 标记差异 + 大小微差 = 不优于（同编码换容器）
assert C._quality_not_better(
    "WEB-DL 2160p", "WEB-DL 2160p HQ", "2.2GB", "2.2GB") is True
assert C._quality_not_better(
    "WEB-DL 2160p", "WEB-DL 2160p",
    2398855706, 2398605264) is True
# 真更优不拦截
assert C._quality_not_better(
    "WEB-DL 2160p HQ", "WEB-DL 1080p", "2.2GB", "300MB") is False
assert C._quality_not_better(
    "Remux 2160p", "WEB-DL 2160p HQ") is False
# 真降级判不优于
assert C._quality_not_better(
    "WEB-DL 1080p", "WEB-DL 2160p HQ") is True
# 质量未知不凭未知拦截
assert C._quality_not_better("", "WEB-DL 2160p HQ") is False

# claim 积分 0 如实
assert C._claim_points({"points_actual": 0}) == 0
assert C._claim_points({"points_reserved": 0}) == 0
assert C._claim_points({"decision_reason": "免费 0 分认领"}) == 0
assert C._claim_points({"points_actual": 5}) == 5
assert C._claim_points(None) is None
assert C._claim_points({}) is None

# 旧路径映射不到不猜
assert C._integrated_path_exists("/media-115-strm/x.mkv") is None
assert C._integrated_path_exists("") is None

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "__init__.py"), encoding="utf-8").read()
assert "同集重复副本不优于已有版（旧版仍在）" in src
assert "_claim_points(_claim_notify)" in src
assert '"not_better"' in src and "existing_quality" in src
print("ok test_re0_free_guard_2674")
