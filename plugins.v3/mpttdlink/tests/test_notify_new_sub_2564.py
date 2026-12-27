import pathlib
src=pathlib.Path(__file__).resolve().parents[1].joinpath('__init__.py').read_text()
assert '🔁 新增订阅已提交' in src and '🔁 新增订阅未补上' in src
assert '🔁 自动补全已提交' not in src and '🔁 自动补全未补上' not in src
import re; assert re.search(r'plugin_version = "2\.[56]\.\d+"', src)
print('ok')
