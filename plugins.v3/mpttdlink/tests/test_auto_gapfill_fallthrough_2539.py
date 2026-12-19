import importlib.util, sys, types, os, threading
stub=types.ModuleType('requests'); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('no net')); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault('requests',stub)
spec=importlib.util.spec_from_file_location('m',os.path.join(os.path.dirname(__file__),'..','__init__.py')); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from _harness import package_version; assert m.MpTtdLink.plugin_version==package_version()
src=open(os.path.join(os.path.dirname(__file__),'..','__init__.py'),encoding='utf-8').read()
# 下载标题图标+去自动补全行；真入库第二行
assert '"⏬"' in src and ' 《%s》' in src  # 2.5.52 图标后加空格
assert 'title_line = "🔁 MpTtdLink 自动补全\\n\\n" + title_line' not in src
assert '🎬 《' in src
# 自动补全降级模拟：观影offline免费3条全400，整组排除后MP兜底
def ttd(i,source,provider,pts):
    return {'source_title':'杯雪·一战成名 2026 2160p WEB-DL','title':'杯雪·一战成名 2026 2160p WEB-DL','year_status':'known','rank':2160,'resolution':'2160p','src_tier':4,'covers':[0],'size_bytes':10*1024**3,'points':pts,'effective_points':pts,'points_known':True,'source':source,'provider':provider,'slug':'slug%d'%i if provider=='115' else '','share_url':'magnet:?xt=urn:btih:%040d'%i if provider=='offline' else '','item_key':'item%d'%i,'quality':'WEB-DL','dyn_tier':0,'high_bitrate':False,'dolby_vision':False}
mp={'title':'杯雪·一战成名 2026 2160p WEB-DL','source_title':'杯雪·一战成名 2026 2160p WEB-DL','year_status':'known','rank':2160,'resolution':'2160p','src_tier':4,'covers':[0],'size_bytes':10*1024**3,'points':0,'enclosure':'enc1','site_name':'天空','quality':'WEB-DL','dyn_tier':0,'high_bitrate':False,'dolby_vision':False}
plan={'key':'1','sid':1,'kind':'movie','title':'杯雪·一战成名','season':1,'tmdb_id':1563627,'year':2026,'poster':'','missing_eps':[0],'mp_resources':[mp],'ttd_resources':[ttd(1,'guanying','offline',0),ttd(2,'guanying','offline',0),ttd(3,'guanying','offline',0)]}
obj=m.MpTtdLink.__new__(m.MpTtdLink)
sub=types.SimpleNamespace(id=1,name='杯雪·一战成名',type='电影',year=2026,note=[])
obj._get_subscribe=lambda sid: sub
obj._ledger_emby_service=lambda: None
obj._tmdb_id_of=lambda s: 1563627
obj._tmdb_raw_info=lambda tid,kind: {'title':'杯雪·一战成名','genres':[{'name':'剧情'}],'original_language':'zh'}
obj._gapfill_collect_one=lambda s,e=None: (plan,1)
obj._spent_for_exec=lambda: {'total':0}
obj._gapfill_exec_ctx=lambda a,b: {}
obj._writeback=False
obj._set_status=lambda msg: None
obj._notify_poster=lambda *a,**k: ''
sent={}
obj._notify=lambda title,body,**kw: sent.update(title=title,body=body) or True
calls=[]
def execute(plan_,channel,resources,ctx):
    calls.append((channel,[r.get('item_key') or r.get('enclosure') for r in resources]))
    if channel=='ttd':
        return {'ok_eps':[],'ok_resources':0,'points':0,'errors':['TTD 转存失败（HTTP 400）'],'failed':list(resources),'ok_items':[]}
    return {'ok_eps':[0],'ok_resources':1,'points':0,'errors':[],'failed':[],'ok_items':[{'channel':'mp','res':resources[0],'points':0}]}
obj._gapfill_execute_resources=execute
obj._auto_gapfill_new_sub_inner(1)
print('calls',calls); print(sent)
assert calls[-1][0]=='mp',calls
assert len([c for c in calls if c[0]=='ttd'])==2,calls  # 整组排除，不逐条试第3条
assert sent['title'].startswith('🔁 新增订阅已提交'),sent  # 2.5.64 表述
assert '未补上' not in sent['body'],sent
# MP本体抑制规则层
app=types.ModuleType('app'); sch=types.ModuleType('app.schemas'); typ=types.ModuleType('app.schemas.types')
typ.SystemConfigKey=types.SimpleNamespace(ChannelSettings='ChannelSettings',Notifications='Notifications')
sys.modules.update({'app':app,'app.schemas':sch,'app.schemas.types':typ})
class Cfg:
    def __init__(self): self.v={'ChannelSettings':{'notifications':{'r1':{'message_types':['整理入库','插件'],'rules':[{'message_types':['资源下载','整理入库','插件']},{'message_types':['整理入库']}],'revision':2}}},'Notifications':[{'name':'TG','switchs':['资源下载','整理入库','插件']}]}
    def get(self,k): return self.v.get(k)
    def set(self,k,v): self.v[k]=v
obj.systemconfig=Cfg(); obj._integrated_suppress_mp_native()
route=obj.systemconfig.v['ChannelSettings']['notifications']['r1']
assert route['message_types']==['插件'],route
assert route['rules'][0]['message_types']==['插件'],route
assert route['rules'][1]['message_types']==[],route
assert obj.systemconfig.v['Notifications'][0]['switchs']==['插件']
print('ALL PASS 2.5.41')
