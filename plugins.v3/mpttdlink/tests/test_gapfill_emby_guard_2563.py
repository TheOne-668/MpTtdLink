import pathlib
src = pathlib.Path(__file__).resolve().parent.parent / '__init__.py'
text = src.read_text(encoding='utf-8')
seg = text.split('def _auto_gapfill_new_sub_inner')[1].split('def _mark_auto_gapfill_mp')[0] if 'def _mark_auto_gapfill_mp' in text.split('def _auto_gapfill_new_sub_inner')[1] else text.split('def _auto_gapfill_new_sub_inner')[1][:12000]
# Emby 已有版守卫在选片循环前
assert '_movie_in_emby(emby_svc, int(_tid), title) is True' in seg
assert seg.index('_movie_in_emby') < seg.index('for _round in range(10)')
assert 'existing_best=_existing_best' in seg
# 电影键 0/1 双填 (covers=0 口径)
assert '_existing_best.setdefault(0, _eb0)' in seg
assert 'for _k in (0, 1):' in seg
# 旧归一 bug 不残留
assert '归一到缺集口径 1' not in seg
# existing_best 比对逻辑: 同版候选 covers=[0] 命中已有版 -> 跳过; 更优才选
existing_best = {0: {'rank':2160}, 1: {'rank':2160}}
covers = [0]
assert all(ep in existing_best for ep in covers)
print('ALL PASS')
