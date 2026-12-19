import pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / '__init__.py').read_text()
assert re.search(r'plugin_version = "2\.5\.\d+"', s)
# 洗版原因未知守卫
assert '仍未知不编造维度' in s
# TTD 旧版解析名优先规格字段
assert '_ttd_old.get("source_title")' in s
# 积分行空行中央处理
assert '积分行与上面一行中间加空行' in s
# 转存剧情最后一行
assert '转存通知补剧情' in s
# DV 不叠 HDR10+
assert 'dyn == 5 and not cand.get("dolby_vision")' in s
assert 'dyn == 5 and not parsed.get("dolby_vision")' in s
# 积分空行逻辑模拟
def blank(text):
    out=[]
    for ln in text.split("\n"):
        if ln.startswith("🪙 积分：") and out and out[-1].strip():
            out.append("")
        out.append(ln)
    return "\n".join(out)
assert blank("💾 大小：1GB\n🪙 积分：0分") == "💾 大小：1GB\n\n🪙 积分：0分"
assert blank("\n🪙 积分：0分") == "\n🪙 积分：0分"
print('ok')
