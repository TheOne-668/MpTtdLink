import ast, os, pathlib, tempfile, time, types
src = (pathlib.Path(__file__).parent / ".." / "__init__.py").read_text(encoding="utf-8")
tree = ast.parse(src)
fn = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_ad_video_clean_once"][0]
class L:
    def info(self, m): print("INFO", m)
    def warning(self, m): print("WARN", m)
g = {"time": time, "logger": L(), "Dict": dict, "Any": object, "AD_VIDEO_BASES": (), "AD_VIDEO_MAX_MB": 20, "AD_VIDEO_WORD_MAX_MB": 100, "AD_VIDEO_MIN_AGE": 900, "AD_VIDEO_EXTS": (".mp4", ".mkv", ".avi"), "INTEGRATED_AD_STRONG_KEYWORDS": ("请访问", "无水印")}
exec(ast.unparse(fn), g)
clean = g["_ad_video_clean_once"]
with tempfile.TemporaryDirectory() as td:
    old = time.time() - 3600
    def mk(rel, size, mtime=None):
        p = os.path.join(td, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        f = open(p, "wb"); f.truncate(size); f.close()
        mt = old if mtime is None else mtime; os.utime(p, (mt, mt)); return p
    mk("01-a/TTD/八佰/【更多无水印请访问x】.MP4", 300000)
    mk("01-a/TTD/八佰/小样片.mkv", 5000000)
    mk("02-b/剧/正片S01E01.mkv", 800000000)
    mk("02-b/剧/广告请访问.mp4", 50000000)
    mk("03-c/新/刚到.mp4", 1000000, time.time())
    mk("00-d/别碰.mp4", 1000000)
    r = clean(types.SimpleNamespace(), base=td)
    print(r)
    assert r["deleted"] == 3, r
    assert not os.path.exists(os.path.join(td, "01-a/TTD/八佰"))
    assert os.path.exists(os.path.join(td, "02-b/剧/正片S01E01.mkv"))
    assert os.path.exists(os.path.join(td, "03-c/新/刚到.mp4"))
    assert os.path.exists(os.path.join(td, "00-d/别碰.mp4"))
print("test ok")
