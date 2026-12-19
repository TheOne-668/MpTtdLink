import pathlib, re, threading, time
src = (pathlib.Path(__file__).resolve().parent.parent / '__init__.py').read_text(encoding='utf-8')
# extract scheduler methods
start = src.index('    def _schedule_organize_115')
end = src.index('    def _events_watch_once')
code = src[start:end]
# dedent 4
code = '\n'.join(l[4:] if l.startswith('    ') else l for l in code.splitlines())
class L:
    def info(self,*a): print('INFO',*a)
    def warning(self,*a): print('WARN',*a)
ns = {'threading': threading, 'time': time, 'logger': L(),
      'ORGANIZE_IMMEDIATE_DELAY': 0.2, 'ORGANIZE_IMMEDIATE_SOURCE': '115网盘'}
exec(code, ns)

class Fake:
    _organize_immediate_115 = True
    _ttd_token = 'x'
    _wb_stop = threading.Event()
    def __init__(self):
        self._organize_imm_lock = threading.Lock()
        self._organize_imm_pending = False
        self._organize_imm_running = False
        self._organize_imm_queued = False
        self._organize_imm_reasons = []
        self.calls = []
    _schedule_organize_115 = ns['_schedule_organize_115']
    _organize_imm_worker = ns['_organize_imm_worker']
    def _ttd_request(self, method, path, json=None, timeout=10, retries=3):
        self.calls.append((method, path, json))
        return True, 200, {'success': True, 'message': '已开始'}

f = Fake()
# 防抖: 3次合并1轮
assert f._schedule_organize_115('a'); assert f._schedule_organize_115('b'); assert f._schedule_organize_115('a')
time.sleep(0.6)
assert len(f.calls) == 1, f.calls
assert f.calls[0][1] == '/api/organize-history/run'
assert f.calls[0][2] == {'source': '115网盘', 'confirmed': False}
# 开关关不触发
f._organize_immediate_115 = False
assert f._schedule_organize_115('c') is False
time.sleep(0.4); assert len(f.calls) == 1
# 运行中排队
f._organize_immediate_115 = True
orig = f._ttd_request
done=[]
def slow(*a, **k):
    if not done:
        done.append(1); f._schedule_organize_115('during-run')
    return orig(*a, **k)
f._ttd_request = slow
assert f._schedule_organize_115('d')
time.sleep(1.2)
assert len(f.calls) == 3, f.calls  # d轮 + 排队轮
print('ALL PASS', f.calls)
