import importlib.util, sys, types
stub=types.ModuleType('requests'); stub.request=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('no net')); stub.exceptions=types.SimpleNamespace(RequestException=Exception); sys.modules.setdefault('requests',stub)
import os; spec=importlib.util.spec_from_file_location('m',os.path.join(os.path.dirname(__file__),'..','__init__.py')); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
L=m.MpTtdLink._integrated_source_label; info={'path_kind':'ttd115'}
assert L(info,{'cand_source':'hdhive'},{'source_path':'02-监控转存-频道- TTD/光阴之外/Season 01'},{},439)=='TTD·115网盘整理（频道监控 · Re0）'
assert L(info,{'cand_source':'hdhive'},{'source_path':'01-链接转存-机器人-TTD/x'},{},440)=='TTD·115网盘整理（主动订阅 · Re0）'
assert L(info,{'cand_source':'hdhive','trigger_type':'scheduled'},{'source_path':'02-监控转存-频道/x'},{},439)=='TTD·115网盘整理（主动订阅 · Re0）', 'explicit trigger wins over path evidence'
assert L(info,{'channel_title':'QukanMovie','cand_source':'channel'},{},{},1)=='TTD·115网盘整理（频道监控 · QukanMovie）'
assert L(info,{},{'source_path':'01-链接转存/x'},{},None)=='TTD·115网盘整理（手动链接）'
assert L(info,{'cand_source':'guanying'},{},{},1)=='TTD·115网盘整理（主动订阅 · 观影）'
assert L(info,{'cand_source':'hdhive'},{},{},None)=='TTD·115网盘整理（未知 · Re0）', 'Re0 channel does not imply active'
T=m.MpTtdLink._integrated_transfer_source
assert T({'source':'hdhive'},default_origin='主动订阅')=='TTD·115转存（主动订阅 · Re0）'
assert T({'source':'hdhive','channel_title':'某频道'},default_origin='主动订阅')=='TTD·115转存（频道监控 · Re0）'
assert T({'source':'channel','channel_title':'QukanMovie'})=='TTD·115转存（频道监控 · QukanMovie）'
assert T({'source':'manual'})=='TTD·115转存（手动链接）'
D=m.MpTtdLink._integrated_download_source
assert D({'submission_type':'upgrade','has_subscription':True,'site':'观众'})[0]=='MP·站点下载（主动订阅洗版 · 观众）'
assert D({'source':'Manual','site':'观众'})[0]=='MP·站点下载（手动下载 · 观众）'
# auto gapfill unsubmitted定稿
obj=m.MpTtdLink.__new__(m.MpTtdLink)
obj._tmdb_id_of=lambda sub:1281331
obj._tmdb_raw_info=lambda tid,kind:{'vote_average':6.7}
obj._mp_category_name=lambda d,k:'05-外语电影'
sub=types.SimpleNamespace(year=2026)
title,body=obj._auto_gapfill_notify_text(sub,'社交清算','movie',[],set(),0,[0],{'season':1,'year':2026})
# 2.5.60/2.5.64 定稿：动作第一行、片名第二行，表述改新增订阅
assert title=='🔁 新增订阅未补上\n🎬 《社交清算》(2026)',repr(title)
assert body.startswith('🕐 时间：') and '📡 来源：MP+TTD · 联动候选（主动订阅）' in body and '📁 分类：05-外语电影' in body and body.endswith('⚠️ 未补上：1集已进候选表，MP站点与TTD暂无匹配资源，后续监控到再下载/转存'),repr(body)
# submitted TTD channel观影 + leftover warning
item={'channel':'ttd','points':0,'res':{'covers':[0],'source':'guanying','provider':'115','quality':'WEB-DL','rank':2160,'size':'10GB','release_group':'TEST'}}
title,body=obj._auto_gapfill_notify_text(sub,'社交清算','movie',[item],{0},0,[0],{'season':1})
assert title.startswith('🔁 新增订阅已提交'),repr(title)
assert '📡 来源：TTD·115转存（主动订阅 · 观影）' in body,body
assert '⚠️ 未补上：1集已进候选表，MP站点与TTD暂无匹配资源，后续监控到再下载/转存' in body
print('ALL PASS',m.MpTtdLink.plugin_version)
