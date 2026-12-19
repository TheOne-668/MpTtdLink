import pathlib
src = pathlib.Path(__file__).resolve().parent.parent / '__init__.py' if '__file__' in globals() and pathlib.Path(__file__).parent.name=='tests' else pathlib.Path('/tmp/mpttd59/__init__.py')
text = src.read_text(encoding='utf-8')
start = text.index('    def _resolve_transfer_kind')
end = text.index('    def _integrated_transfer_candidate_infos')
code = '\n'.join(l[4:] if l.startswith('    ') else l for l in text[start:end].splitlines())
ns={'Any':object}
exec(code, ns)
class Fake:
    _resolve_transfer_kind = ns['_resolve_transfer_kind']
    def __init__(self, db): self.db=db
    def _tmdb_raw_info(self, tid, kind): return self.db.get((tid,kind))
# 心迷宫: 订阅查不到, 无集号, TMDB只有电影
f=Fake({(1810158,'movie'):{'title':'心迷宫之三重罪','release_date':'2026-01-01','poster_path':'/p.jpg'}})
k,d=f._resolve_transfer_kind(1810158,'心迷宫之三重罪','',False)
assert k=='movie' and d['poster_path']=='/p.jpg', (k,d)
# 快照 kind 优先
k,d=f._resolve_transfer_kind(1,'x','movie',True); assert k=='movie'
# 有集号判 tv
f=Fake({(2,'tv'):{'name':'剧'}}); k,d=f._resolve_transfer_kind(2,'剧','unknown',True); assert k=='tv'
# 双查标题匹配 tv
f=Fake({(3,'movie'):{'title':'别的'},(3,'tv'):{'name':'同名剧'}})
k,d=f._resolve_transfer_kind(3,'同名剧','',False); assert k=='tv'
# 无 TMDB 无集号判电影不默认 tv
k,d=Fake({})._resolve_transfer_kind(None,'x','',False); assert k=='movie' and d is None
# 静态: 默认 tv 已清除(转存路)
assert '"kind": meta.get("kind") or "tv"' not in text
assert 'if subscribe else "tv"' not in text.split('_integrated_transfer_watch_once')[1].split('def ')[0]
print('ALL PASS')
