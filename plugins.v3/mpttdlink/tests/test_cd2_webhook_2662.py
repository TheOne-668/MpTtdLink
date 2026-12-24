# -*- coding: utf-8 -*-
"""2.6.62 CD2 Webhook 主通道离线测试：鉴权/防重放/去重/防抖/
目录映射/删除清死路径/rename/轮询降频，不触网。"""
import os
import shutil
import sys
import tempfile
import time

_here = os.path.dirname(os.path.abspath(__file__))
_root = _here if os.path.exists(os.path.join(_here, "__init__.py")) \
    else os.path.dirname(_here)
sys.path.insert(0, _here)
sys.path.insert(0, os.path.join(_root, "tests"))
import _harness

mod = _harness.load_plugin(os.path.join(_root, "__init__.py"))
SECRET = "test-secret-2662"
REL = "01-国产剧/家在澳门 (2026) {tmdb=279592}/Season 01/家在澳门.S01E01.mkv"


def make_plugin(tmp):
    p = _harness.new_plugin(mod)
    local = os.path.join(tmp, "影视中心（已整理）")
    dest = os.path.join(tmp, "dest")
    os.makedirs(local)
    os.makedirs(dest)
    p._cd2_move_enabled = True
    p._cd2_move_mappings = f"{local}|{dest}|/media|/media-115-CD2/01-影视-115网盘"
    p._cd2_move_require_dest = True
    p._cd2_move_cleanup_old = True
    p._cd2_mount_prefix = "/115open"
    p._cd2_move_api_interval_seconds = 60
    p._cd2_webhook_enabled = True
    p._cd2_webhook_secret = SECRET
    p._cd2_webhook_debounce_seconds = 10
    p._cd2_webhook_max_wait_seconds = 60
    p._cd2_webhook_dedup_ttl_seconds = 600
    p._cd2_webhook_replay_window_seconds = 600
    p._cd2_webhook_poll_interval_seconds = 300
    p._cd2_webhook_path_map = ""
    p.notified = []
    p._emby_precise_notify = lambda u, source="": \
        p.notified.append((list(u), source)) or True
    p.scheduled = []
    p._schedule_cd2_move_verify = lambda g: p.scheduled.append(g) or True
    return p, local, dest


def payload(events, ts=None):
    return {"device_name": "demo-nas", "user_name": "demo-user",
            "version": "1.2.4", "event_category": "file",
            "event_name": "notify",
            "event_time": str(int(ts if ts is not None else time.time())),
            "data": events}


def ev(action, path, is_dir="false", dest=""):
    return {"action": action, "is_dir": is_dir,
            "source_file": path, "destination_file": dest}


def main():
    tmp = tempfile.mkdtemp(prefix="cd2wh-")
    try:
        p, local, dest = make_plugin(tmp)
        hdr = {"authorization": "Bearer " + SECRET}
        dest_cd2 = "/115open/01-影视-115网盘/" + REL
        local_cd2 = "/影视中心（已整理）/" + REL

        # 轮询降频：webhook 开 300，关回 60
        assert p._cd2_webhook_effective_poll_interval() == 300
        p._cd2_webhook_enabled = False
        assert p._cd2_webhook_effective_poll_interval() == 60
        code, _ = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)]), hdr)
        assert code == 403, code
        p._cd2_webhook_enabled = True
        print("poll-interval/disabled ok")

        # 鉴权拒：无头/错 secret；secret 未配 fail-closed
        code, _ = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)]), {})
        assert code == 401, code
        code, _ = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)]),
            {"x-cd2-webhook-secret": "wrong"})
        assert code == 401, code
        p._cd2_webhook_secret = ""
        code, _ = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)]), hdr)
        assert code == 503, code
        p._cd2_webhook_secret = SECRET
        print("auth ok")

        # 防重放：过期 event_time 拒；窗口内放行
        code, _ = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)],
                    ts=time.time() - 3600), hdr)
        assert code == 400, code
        print("replay ok")

        # 目标侧 create：接受，防抖未到期不发，flush 后
        # Created 目标目录 + 排验真
        code, body = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)]), hdr)
        assert code == 200 and body["accepted"] == 1, body
        assert not p.notified, "防抖期内不应立即刷新"
        # 去重：同事件同 event_time 再发被去重
        ts = int(time.time())
        code, body = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)], ts=ts), hdr)
        # event_time 不同秒可能不去重；用同 payload 再发必去重
        code2, body2 = p._cd2_webhook_handle(
            payload([ev("create", dest_cd2)], ts=ts), hdr)
        assert body2["deduped"] == 1 and body2["accepted"] == 0, body2
        r = p._cd2_webhook_flush()
        assert r["updates"] == 1, r
        ups, source = p.notified[-1]
        assert source == "CD2 Webhook"
        assert ups == [{
            "Path": "/media-115-CD2/01-影视-115网盘/01-国产剧/"
                    "家在澳门 (2026) {tmdb=279592}/Season 01",
            "UpdateType": "Created"}], ups
        assert len(p.scheduled) == 1
        assert p.scheduled[0]["eps"] == {1}
        assert p.scheduled[0]["tmdb_id"] == 279592
        print("create/debounce/dedup/verify ok")

        # 本地 delete 且目标存在：Created+Deleted+验真
        os.makedirs(os.path.dirname(os.path.join(dest, REL)),
                    exist_ok=True)
        open(os.path.join(dest, REL), "wb").write(b"x")
        p.notified.clear(); p.scheduled.clear()
        code, body = p._cd2_webhook_handle(
            payload([ev("delete", local_cd2)]), hdr)
        assert body["accepted"] == 1, body
        p._cd2_webhook_flush()
        ups, _ = p.notified[-1]
        types = {(u["Path"], u["UpdateType"]) for u in ups}
        assert ("/media/" + REL, "Deleted") in types, types
        assert any(t == "Created" for _, t in types), types
        assert len(p.scheduled) == 1
        print("local-delete-moved ok")

        # 目标 delete：Deleted 清死路径
        p.notified.clear()
        code, body = p._cd2_webhook_handle(
            payload([ev("delete", dest_cd2)]), hdr)
        assert body["accepted"] == 1, body
        p._cd2_webhook_flush()
        ups, _ = p.notified[-1]
        assert ups == [{
            "Path": "/media-115-CD2/01-影视-115网盘/" + REL,
            "UpdateType": "Deleted"}], ups
        print("dest-delete ok")

        # rename 目标侧：源 Deleted + 目标 Created
        rel2 = REL.replace("E01", "E02")
        p.notified.clear(); p.scheduled.clear()
        code, body = p._cd2_webhook_handle(payload([ev(
            "rename", dest_cd2,
            dest="/115open/01-影视-115网盘/" + rel2)]), hdr)
        assert body["accepted"] == 1, body
        p._cd2_webhook_flush()
        ups, _ = p.notified[-1]
        types = {(u["Path"], u["UpdateType"]) for u in ups}
        assert ("/media-115-CD2/01-影视-115网盘/" + REL,
                "Deleted") in types, types
        assert any(t == "Created" for _, t in types), types
        assert p.scheduled and p.scheduled[0]["eps"] == {2}
        print("rename ok")

        # 忽略类：本地 create、非媒体、映射外、隐藏文件
        code, body = p._cd2_webhook_handle(payload([
            ev("create", local_cd2),
            ev("create", "/115open/01-影视-115网盘/x/readme.txt"),
            ev("create", "/115open/其他库/x.mkv"),
            ev("create", "/115open/01-影视-115网盘/.hidden.mkv"),
        ]), hdr)
        assert body["accepted"] == 0 and body["ignored"] == 4, body
        print("ignore ok")

        # 防抖合并：多集 create 合并一次通知、验真合并集号
        p.notified.clear(); p.scheduled.clear()
        evs = [ev("create", "/115open/01-影视-115网盘/"
                  + REL.replace("E01", f"E0{i}"))
               for i in (3, 4, 5)]
        code, body = p._cd2_webhook_handle(payload(evs), hdr)
        assert body["accepted"] == 3, body
        r = p._cd2_webhook_flush()
        assert len(p.notified) == 1, p.notified
        assert p.scheduled[0]["eps"] == {3, 4, 5}, p.scheduled
        print("debounce-merge ok")

        # 路径翻译配置覆盖
        p._cd2_webhook_path_map = "/cloud|/media-115-CD2/01-影视-115网盘"
        hit = p._cd2_webhook_translate(
            "/cloud/" + REL,
            p._cd2_move_parse_mappings(p._cd2_move_mappings))
        assert hit and hit[1] == "dest" and hit[2] == REL, hit
        assert p._cd2_webhook_parse_path_map("bad|relative") == []
        print("path-map ok")

        # 状态不含 secret
        st = p._cd2_webhook_status()
        assert st["enabled"] and st["secret_set"]
        assert SECRET not in str(st)
        assert st["effective_poll_interval_seconds"] == 300
        print("status ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASS")


if __name__ == "__main__":
    main()
