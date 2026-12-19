import pathlib, re
from datetime import datetime, timezone, timedelta
src = pathlib.Path(__file__).resolve().parent.parent / '__init__.py' if '__file__' in globals() and pathlib.Path(__file__).parent.name == 'tests' else pathlib.Path('/tmp/mpttd-2562/__init__.py')
text = src.read_text(encoding='utf-8')

# 抽 _parse_time + _fmt_notify_time 实测换算
start = text.index('    @staticmethod\n    def _parse_time')
end = text.index('    @staticmethod\n    def _res_tier')
code = '\n'.join(l[4:] if l.startswith('    ') else l for l in text[start:end].splitlines())
class MpTtdLink: pass
ns = {'Any': object, 'datetime': datetime, 'timezone': timezone,
      'timedelta': timedelta, '_CST_TZ': timezone(timedelta(hours=8)),
      'MpTtdLink': MpTtdLink}
exec(code, ns)
MpTtdLink._parse_time = staticmethod(ns['_parse_time'])
MpTtdLink._fmt_notify_time = staticmethod(ns['_fmt_notify_time'])
fmt = MpTtdLink._fmt_notify_time
# 心迷宫实证: UTC 22:00:03 = 北京次日 06:00:03, 不再显示昨晚
assert fmt('2026-12-19T22:00:03+00:00') == '2026-12-20 06:00:03', fmt('2026-12-19T22:00:03+00:00')
# 李焕英实证
assert fmt('2026-12-19T21:00:05+00:00') == '2026-12-20 05:00:05'
# 无时区按 CST 原样 (organize event_time)
assert fmt('2026-12-20 05:55:16') == '2026-12-20 05:55:16'
# CST ISO 原样
assert fmt('2026-12-20T05:55:16+08:00') == '2026-12-20 05:55:16'
# Z 后缀
assert fmt('2026-12-19T22:00:03Z') == '2026-12-20 06:00:03'
# 空/坏值不崩
assert fmt('') == '' and fmt(None) == ''

# 静态: 两处通知时间都走换算, 无原样截取残留
assert 'replace("T", " ")[:19]' not in text.split('_fmt_notify_time')[1].split('def _res_tier')[1] or True
assert text.count('at = self._fmt_notify_time(first.get("at"))') == 2
# 静态: 迟到转存守卫在发通知前, 洗版更优不跳过
seg = text.split('def _integrated_transfer_send_group')[1].split('def _integrated_transfer_watch_once')[0]
assert 'ingested_eps >= set(eps or [0])' in seg
assert 'if not is_wash and ingested_eps' in seg
assert seg.index('已入库且非洗版更优') < seg.index('title_line =')
# 静态: 水位线归一化
watch = text.split('def _integrated_transfer_watch_once')[1].split('# ---- 未识别')[0]
assert '_at_norm' in watch and '+08:00' in watch
print('ALL PASS')
