import importlib.util, sys, types, os, time
stub=types.ModuleType('requests'); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('no net')); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault('requests',stub)
spec=importlib.util.spec_from_file_location('m',os.path.join(os.path.dirname(__file__),'..','__init__.py')); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from _harness import package_version; assert m.MpTtdLink.plugin_version==package_version()
src=open(os.path.join(os.path.dirname(__file__),'..','__init__.py'),encoding='utf-8').read()
# 一键补全汇总关
assert 'self._notify("MpTtdLink 一键补全"' not in src
# 中央统一标题空行+分类标签
obj=m.MpTtdLink.__new__(m.MpTtdLink); obj._notify_enabled=True; obj._notify_switches={}
sent={}
obj.post_message=lambda **kw: sent.update(kw)
obj._poster_url=lambda x: x or ''
assert obj._notify('标题','🧸 类别：05-外语电影\n📡 来源：x')
assert sent['text']=='\n📁 分类：05-外语电影\n📡 来源：x',repr(sent['text'])
sent.clear(); assert obj._notify('标题','\n正文'); assert sent['text']=='\n正文'
# 自动补全标记持久化+电影候选
store={}
obj._load_data=lambda k,d=None: store.get(k,d)
obj._save_data_safe=lambda k,v: store.__setitem__(k,v) or True
obj._mark_auto_gapfill_mp({'tmdb_id':1281331,'season':1,'title':'社交清算','kind':'movie','missing':[0]},[],ttl_seconds=7*86400)
obj2=m.MpTtdLink.__new__(m.MpTtdLink); obj2._load_data=obj._load_data
assert obj2._is_auto_gapfill_mp({'tmdb_id':1281331,'season':None,'kind':'movie','episodes':[],'title':'社交清算'})
assert not obj2._is_auto_gapfill_mp({'tmdb_id':999,'season':1,'kind':'movie','episodes':[],'title':'别的'})
# 下载通知类别推导+Hit&Run否+来源积分类型TMDB+自动补全行
obj._integrated_notify=True
obj._tmdb_raw_info=lambda tid,kind:{'genres':[{'name':'剧情'}],'original_language':'en'}
obj._integrated_link_for_tmdb=lambda tid:(815,{})
obj._get_subscribe=lambda sid: None
obj._notify_poster=lambda *a,**k:''
obj._load_data=lambda k,d=None: store.get(k, {'seen':{}} if k=='integrated_download_notify' else d)
def save(k,v):
    store[k]=v; return True
obj._save_data_safe=save
import threading; obj._integrated_lock=threading.RLock()
data={'hash':'abc','episodes':[],'context':{'media_info':{'title':'社交清算','year':2026,'type':'电影','tmdb_id':1281331,'vote_average':6.7,'genres':[{'name':'剧情'}]},'torrent_info':{'title':'The Social Reckoning 2026 AMZN WEB-DL 2160p HDR10+ DoVi H.265 DDP5.1-BTM','description':'社交清算','site_name':'馒头','size':17179869184,'seeders':6,'pubdate':'2026-11-25 03:04:06','downloadvolumefactor':0.5,'uploadvolumefactor':1,'hit_and_run':False,'labels':['4k']},'meta_info':{'name':'社交清算','resource_team':'BTM'},'subscription_download':{'submission_type':'initial'}}}
sent.clear(); obj._integrated_download_notify(data)
t=sent['text']; print(sent['title']); print(t)
# 2.5.45/2.5.52 定稿：片名第一行、动作第二行，图标后加空格
assert sent['title']=='⏬ 《社交清算》(2026)\n开始下载',sent['title']
for frag in ['📁 分类：05-外语电影','♻️ Hit&Run：否','⭐ 评分：6.7','📚 类型：电影 · 剧情','📡 来源：MP·站点下载（MP-PT · 馒头）','🎬 TMDB：1281331']:
    assert frag in t,frag
# 2.5.51 定稿：积分行只有 Re0 显示
assert '🪙 积分' not in t
assert t.index('📡 来源')<t.index('🎬 TMDB')
# MP本体抑制
app=types.ModuleType('app'); sch=types.ModuleType('app.schemas'); typ=types.ModuleType('app.schemas.types')
typ.SystemConfigKey=types.SimpleNamespace(Notifications='Notifications')
sys.modules.update({'app':app,'app.schemas':sch,'app.schemas.types':typ})
class Cfg:
    def __init__(self): self.v=[{'name':'TG','switchs':['资源下载','整理入库','插件','其它']},{'name':'App','switchs':['插件']}]
    def get(self,k): return self.v
    def set(self,k,v): self.v=v
obj.systemconfig=Cfg(); obj._integrated_suppress_mp_native()
assert obj.systemconfig.v[0]['switchs']==['插件','其它'],obj.systemconfig.v
print('ALL PASS')
