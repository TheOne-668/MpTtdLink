# -*- coding: utf-8 -*-
"""2.6.69 CD2搬运监测洗版删旧不误报：逆天邪神E69实证样本。"""
import os, shutil, sys, tempfile
_here=os.path.dirname(os.path.abspath(__file__)); _root=os.path.dirname(_here)
sys.path.insert(0,_here); import _harness
mod=_harness.load_plugin(os.path.join(_root,"__init__.py"))
def make(tmp):
    p=_harness.new_plugin(mod); local=os.path.join(tmp,"local"); dest=os.path.join(tmp,"dest")
    os.makedirs(local); os.makedirs(dest)
    p._cd2_move_enabled=True; p._cd2_move_mappings=f"{local}|{dest}|/media|/media-115-CD2/01-影视"
    p._cd2_move_interval_minutes=5; p._cd2_move_verify_timeout_minutes=15
    p._cd2_move_require_dest=True; p._cd2_move_cleanup_old=True; p._cd2_move_alert=True
    p._cd2_move_max_per_round=500; p._cd2_base=""; p._cd2_token=""
    p.updates=[]; p._cd2_move_emby_updated=lambda u: p.updates.extend(u) or True
    p.scheduled=[]; p._schedule_cd2_move_verify=lambda g: p.scheduled.append(g) or True
    p.notified=[]; p._notify=lambda t,x,category="": p.notified.append((t,x)) or True
    p._cd2_move_force_cd2_dirs=lambda m,d: None
    return p,local,dest
def write(root,rel):
    fp=os.path.join(root,rel); os.makedirs(os.path.dirname(fp),exist_ok=True)
    open(fp,"wb").write(b"x"*100); return fp
tmp=tempfile.mkdtemp()
try:
    p,local,dest=make(tmp)
    d="07-国漫/逆天邪神 (2023) {tmdb=235643}/Season 01"
    old=f"{d}/逆天邪神.S01E69.2160p.WEB-DL.H265.AAC-ADWeb.mkv"
    new=f"{d}/逆天邪神.S01E69.2160p.WEB-DL HDRVivid.H265 10bit.AAC-UBWEB.mp4"
    write(local,old); p._cd2_move_check_once()
    # 洗版：新版入本地、旧版删
    write(local,new); os.remove(os.path.join(local,old))
    r=p._cd2_move_check_once()
    assert not r["waiting"] and not p.notified, (r,p.notified)
    assert any("洗版" in x.get("reason","") for x in r["skipped"]), r
    # 多轮不告警
    for _ in range(3):
        r=p._cd2_move_check_once(); assert not r["waiting"] and not p.notified
    print("wash-replacement-local ok")
    # 真丢：无新版消失仍等待
    rel=f"{d}/逆天邪神.S01E70.2160p.WEB-DL.H265.AAC-ADWeb.mkv"
    write(local,rel); p._cd2_move_check_once(); os.remove(os.path.join(local,rel))
    r=p._cd2_move_check_once(); assert len(r["waiting"])==1, r
    print("true-missing-still-waits ok")
    # 新版已在115目标、本地旧版消失
    p2,local2,dest2=make(tmp+"b")
    write(local2,old); p2._cd2_move_check_once()
    write(dest2,new); os.remove(os.path.join(local2,old))
    r=p2._cd2_move_check_once()
    assert not r["waiting"] and not p2.notified, (r,p2.notified)
    print("wash-replacement-dest ok")
    print("ALL PASS")
finally:
    shutil.rmtree(tmp,ignore_errors=True); shutil.rmtree(tmp+"b",ignore_errors=True)
