# -*- coding: utf-8 -*-
"""2.6.59 CD2 搬运后精准刷新离线测试：模拟目录变化，不触网。"""
import os
import shutil
import sys
import tempfile

_here = os.path.dirname(os.path.abspath(__file__))
_root = _here if os.path.exists(os.path.join(_here, "__init__.py")) \
    else os.path.dirname(_here)
sys.path.insert(0, _here)
sys.path.insert(0, os.path.join(_root, "tests"))
import _harness

mod = _harness.load_plugin(os.path.join(_root, "__init__.py"))


def make_plugin(tmp):
    p = _harness.new_plugin(mod)
    local = os.path.join(tmp, "local")
    dest = os.path.join(tmp, "dest")
    os.makedirs(local)
    os.makedirs(dest)
    p._cd2_move_enabled = True
    p._cd2_move_mappings = f"{local}|{dest}|/media|/media-115-CD2/01-影视"
    p._cd2_move_interval_minutes = 5
    p._cd2_move_verify_timeout_minutes = 15
    p._cd2_move_require_dest = True
    p._cd2_move_cleanup_old = True
    p._cd2_move_alert = True
    p._cd2_move_max_per_round = 500
    p._cd2_base = ""
    p._cd2_token = ""
    p.updates = []
    p._cd2_move_emby_updated = lambda u: p.updates.extend(u) or True
    p.scheduled = []
    p._schedule_cd2_move_verify = lambda g: p.scheduled.append(g) or True
    p.notified = []
    p._notify = lambda t, x, category="": p.notified.append((t, x)) or True
    return p, local, dest


def write(root, rel, data=b"x" * 100):
    fp = os.path.join(root, rel)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "wb") as fh:
        fh.write(data)
    return fp


def main():
    # 映射解析
    m = mod.MpTtdLink._cd2_move_parse_mappings(
        "/a|/b|/media|/cd2 ; /c|/d ; bad|relative ; /e|/f|/only3")
    assert len(m) == 3, m
    assert m[1]["emby_dest"] == "/d" and m[1]["emby_local"] == ""
    assert mod.MpTtdLink._cd2_move_parse_mappings("") == []
    ident = mod.MpTtdLink._cd2_move_identity(
        "01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01/家在澳门.S01E08.mkv")
    assert ident == {"tmdb_id": 279592, "season": 1, "ep": 8,
                     "title": "家在澳门", "kind": "tv"}, ident
    print("parse/identity ok")

    tmp = tempfile.mkdtemp(prefix="cd2move-")
    try:
        p, local, dest = make_plugin(tmp)
        rel1 = "01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01/家在澳门.S01E01.mkv"
        rel2 = "01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01/家在澳门.S01E02.mkv"
        rel3 = "04-华语电影/某电影 (2025) {tmdb-123}/某电影.mkv"
        for rel in (rel1, rel2, rel3):
            write(local, rel)
        # 首轮基线不触发
        r = p._cd2_move_check_once()
        assert r["baseline"] and not r["moved"] and not p.updates, r
        # dry-run 不写不刷
        r = p._cd2_move_check_once(dry_run=True)
        assert not r["moved"], r
        # 模拟 CD2 搬运：目标出现 + 本地删源（E1/E2 + 电影）
        for rel in (rel1, rel2, rel3):
            write(dest, rel)
            os.remove(os.path.join(local, rel))
        r = p._cd2_move_check_once()
        assert len(r["moved"]) == 3, r
        created = [u["Path"] for u in p.updates
                   if u["UpdateType"] == "Created"]
        deleted = [u["Path"] for u in p.updates
                   if u["UpdateType"] == "Deleted"]
        assert "/media-115-CD2/01-影视/01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01" in created, created
        assert len(deleted) == 3 and all(
            d.startswith("/media/") for d in deleted), deleted
        assert len(p.scheduled) == 2, p.scheduled
        tv = [g for g in p.scheduled if g["kind"] == "tv"][0]
        assert tv["eps"] == {1, 2} and tv["tmdb_id"] == 279592, tv
        # 重复轮次不重复触发
        p.updates.clear()
        r = p._cd2_move_check_once()
        assert not r["moved"] and not p.updates, r
        print("baseline/move/refresh/dedup ok")

        # 目标未见：等待不刷新；目标出现后下一轮处理
        rel4 = "01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01/家在澳门.S01E03.mkv"
        write(local, rel4)
        p._cd2_move_check_once()  # 进快照
        os.remove(os.path.join(local, rel4))
        r = p._cd2_move_check_once()
        assert len(r["waiting"]) == 1 and not r["moved"], r
        write(dest, rel4)
        r = p._cd2_move_check_once()
        assert len(r["moved"]) == 1, r
        print("waiting-then-moved ok")

        # 本地源根不可读：保留快照不误判
        shutil.rmtree(local)
        r = p._cd2_move_check_once()
        assert r["skipped"] and not r["moved"], r
        print("missing-root guard ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 验真：STRM 路径不算搬运版进库，目标前缀才算；超时告警去重
    tmp = tempfile.mkdtemp(prefix="cd2move2-")
    try:
        p, local, dest = make_plugin(tmp)
        p._claim_advance = lambda **kw: 1
        p._request_snapshot_refresh = lambda reason: None
        entry = {"kind": "tv", "tmdb_id": 279592, "season": 1,
                 "title": "家在澳门", "eps": {1, 2},
                 "emby_dest": "/media-115-CD2/01-影视",
                 "dirs": {"/media-115-CD2/01-影视/01-国产剧/x/Season 01"},
                 "attempt": 0, "first_at": 0, "due": 0}
        import time
        entry["first_at"] = time.time()
        p._cd2_move_emby_paths = lambda e: {
            1: ["/media-115-CD2/01-影视/01-国产剧/x/Season 01/e1.mkv"],
            2: ["/media-115-strm/分享影视库/x/e2.strm"]}
        p._cd2_move_verify_round(dict(entry, eps={1, 2}))
        pending = p.__dict__.get("_cd2_move_verify_pending") or {}
        assert pending, "缺集应排下一档复查"
        nxt = list(pending.values())[0]
        assert nxt["eps"] == {2}, nxt
        # 超时：告警一次，去重第二次不发
        entry["first_at"] = time.time() - 16 * 60
        p._cd2_move_verify_round(dict(entry, eps={2}))
        assert len(p.notified) == 1, p.notified
        p._cd2_move_verify_round(dict(entry, eps={2}))
        assert len(p.notified) == 1, p.notified
        # 查询失败不判缺不告警（超时也只记日志）
        p._cd2_move_emby_paths = lambda e: None
        p._cd2_move_verify_round(dict(entry, eps={2}))
        assert len(p.notified) == 1, p.notified
        print("verify/alert-dedup ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASS")


if __name__ == "__main__":
    main()
