import pathlib
src = pathlib.Path(__file__).resolve().parent.parent / '__init__.py'
text = src.read_text(encoding='utf-8')

# 抽 _cd2_dirs_for_target 实测目录链推导
start = text.index('    @staticmethod\n    def _cd2_dirs_for_target')
end = text.index('    def _cd2_force_refresh_one')
code = '\n'.join(l[4:] if l.startswith('    ') else l for l in text[start:end].splitlines())
ns = {'Any': object, 'List': list}
exec(code, ns)
dirs = ns['_cd2_dirs_for_target']
# 以他之名实证: 新建欧美电影目录, 逐层刷新 电影 -> 欧美电影 -> 片名
assert dirs('电影 / 欧美电影 / 以他之名 (2026)',
            '/media-115-CD2/01-影视-115网盘/电影/欧美电影/以他之名 (2026)') == [
    '/115open/01-影视-115网盘/电影',
    '/115open/01-影视-115网盘/电影/欧美电影',
    '/115open/01-影视-115网盘/电影/欧美电影/以他之名 (2026)']
# 剧集季目录链截最后 4 层
assert dirs('动漫/国产动漫/2025/片名/Season 1',
            '/media-115-CD2/01-影视-115网盘/动漫/国产动漫/2025/片名/Season 1')[-1] == \
    '/115open/01-影视-115网盘/动漫/国产动漫/2025/片名/Season 1'
# 推导不出不猜
assert dirs('电影/欧美电影/片名', '/elsewhere/xx') == []
assert dirs('', '/a/b') == []

# 静态: 可选配置缺省跳过 + 备注写清只有 CD2 挂载才需要
# 2.6.36 阶段3：get_form 长说明精简，备注在后端保留 1 处；
# Vue Config.vue 仍有 cd2_base/cd2_token 配置项。
assert text.count('只有 Emby 通过 CD2 挂载路径读 115 时才需要') >= 1
_cfg = (pathlib.Path(__file__).resolve().parent.parent
        / 'frontend/src/Config.vue').read_text(encoding='utf-8')
assert 'config.cd2_base' in _cfg and 'config.cd2_token' in _cfg
assert '"cd2_base": ""' in text and '"cd2_token": ""' in text
seg = text.split('def _cd2_refresh_targets')[1].split('def _emby_refresh_115_scan')[0]
assert 'if not getattr(self, "_cd2_base", "") or not getattr(self, "_cd2_token", "")' in seg
# 静态: 60 首刷 + 900 兜底, 旧 120/300 档已退役
scan = text.split('def _emby_refresh_115_scan')[1].split('def api_emby_refresh_115')[0]
assert '(60, 900)[min(int(x.get("n") or 0), 1)]' in scan
assert '(120, 300, 900)' not in scan
assert scan.index('_cd2_refresh_targets(targets)') < scan.index('60 秒后首刷')
# 令牌不进日志: CD2 段无 token 变量打印
cd2seg = text.split('def _cd2_force_refresh_one')[1].split('def _emby_refresh_115_scan')[0]
assert all('token' not in l for l in cd2seg.splitlines() if 'logger.' in l)
print('test_cd2_refresh_2568 ALL PASS')
