import pathlib
root=pathlib.Path(__file__).resolve().parent.parent
s=(root/'__init__.py').read_text()
import re as _re; assert _re.search(r'plugin_version = "2\.[56]\.\d+"', s)
assert '"🔄" if is_wash else "🎬"' in s and '"🔄" if is_wash else "⏬"' in s
assert 'dyn == 5' in s and 'dyn >= 5' not in s
assert '实际入库文件名优先' in s
print('ok')
