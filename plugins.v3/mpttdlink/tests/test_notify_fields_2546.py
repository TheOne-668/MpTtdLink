import importlib.util, sys, types, os, tempfile
stub=types.ModuleType('requests'); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('no net')); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault('requests',stub)
spec=importlib.util.spec_from_file_location('m',os.path.join(os.path.dirname(__file__),'..','__init__.py')); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
P=m.MpTtdLink._integrated_plot_line
assert P('剧情内容')=='**>📝 剧情：剧情内容||'
assert P('')==''
# size fallback local file
with tempfile.NamedTemporaryFile(suffix='.mkv',delete=False) as f:
    f.write(b'x'*1024); f.truncate(20*1024*1024); path=f.name
try:
    assert m.MpTtdLink._integrated_size_text({'path':path,'kind':'movie'},{},{})=='20.0MB'
    assert m.MpTtdLink._integrated_size_text({'path':path+'.strm','kind':'movie'},{},{})==''
finally:
    os.unlink(path)
# ctx fallback movie any key
obj=m.MpTtdLink.__new__(m.MpTtdLink)
import threading; obj._integrated_lock=threading.RLock()
obj._integrated_ledger_load=lambda:{'ctx':{'803266:None:0':{'cand_source':'guanying','points':0,'size':'18.08G','at':'2026-12-19T23:01:10+08:00'}}}
fb=obj._integrated_ctx_fallback(803266,None,[0,1])
assert fb[0]['cand_source']=='guanying' and fb[0]['points']==0, fb
# source label from snapshot cand
L=m.MpTtdLink._integrated_source_label
assert L({'path_kind':'ttd115'},{'cand_source':'guanying','trigger_type':'scheduled'},{},{},818)=='TTD·115网盘整理（TTD搜索 · 观影）'
print('ALL PASS',m.MpTtdLink.plugin_version)
