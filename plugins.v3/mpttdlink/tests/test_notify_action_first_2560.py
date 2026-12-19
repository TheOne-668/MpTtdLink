import pathlib
src=pathlib.Path(__file__).resolve().parents[1].joinpath("__init__.py").read_text()
assert "🔁 新增订阅已提交" in src and "🔁 新增订阅未补上" in src
assert "%s\\n🎬 《%s》%s" in src
assert "⚠️ 分享扫描冲突\\nMpTtdLink" in src
assert "🔄 一键洗版执行完成\\nMpTtdLink" in src
assert "⚠️ 整理失败【测试】\\n测试文件" in src
# 入库类不变
assert "新入库" in src and "开始下载" in src
print("ok")
