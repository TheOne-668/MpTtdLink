# -*- coding: utf-8 -*-
"""2.5.67/2.5.68: 115整理后Emby延迟重刷（900 兜底，2.5.68 起 60 秒首刷）。"""
import pathlib, re
src = (pathlib.Path(__file__).resolve().parent.parent / "__init__.py").read_text(encoding="utf-8")
assert re.search(r'plugin_version = "2\.[56]\.\d+"', src)
# 2.5.68 现行：60 秒首刷 + 900 秒兜底
assert "(60, 900)[min(int(x.get(\"n\") or 0), 1)]" in src
# 旧两档逻辑不得残留
assert "(120 if int(x.get(\"n\") or 0) == 0 else 300)" not in src
# 延迟判定模拟：n=0->120, n=1->300, n=2->900, n>=3 钳到900（但 n<3 守卫保证不再入队）
delays = (60, 900)
assert [delays[min(n, 1)] for n in (0, 1, 2)] == [60, 900, 900]
print("ALL PASS")
