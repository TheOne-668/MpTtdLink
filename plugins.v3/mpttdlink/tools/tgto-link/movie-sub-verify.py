"""TTD 电影订阅验证（一次性测试，token 只从容器内 credentials.json 读入内存，绝不打印）。

步骤：为已暂停电影《援军明日到达》(TMDB 1189892) 建一个停用态电影订阅 ->
立即触发一次检查 -> 观察是否正常跑完 -> 删除测试订阅 -> 确认已删除。
只打印 HTTP 状态与业务字段，不打印 token。
"""
import json
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:12366"
CRED = Path("/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/credentials.json")


def req(method, path, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Authorization", "Bearer " + token)
    if data:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=180) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw) if raw else {}
        except ValueError:
            return e.code, {"raw": raw[:300]}


def main():
    creds = json.loads(CRED.read_text(encoding="utf-8"))
    token = str(creds.get("ttd_token") or "").strip()
    assert token, "ttd_token missing in credentials.json"

    # 1. 建停用态电影订阅
    st, body = req("POST", "/api/media/subscriptions", token, {
        "tmdb_id": 1189892, "media_type": "movie",
        "title": "援军明日到达", "enabled": False,
    })
    print("CREATE status:", st)
    print("CREATE body:", json.dumps(body, ensure_ascii=False)[:600])
    sub_id = None
    if isinstance(body, dict):
        sub_id = body.get("id") or (body.get("data") or {}).get("id")
    if not sub_id:
        # 创建未回 ID：按 TMDB 查一遍
        st2, lst = req("GET", "/api/media/subscriptions", token)
        items = lst if isinstance(lst, list) else lst.get("data", [])
        for it in items:
            if isinstance(it, dict) and it.get("tmdb_id") == 1189892:
                sub_id = it.get("id")
                print("FOUND by list, id:", sub_id, "enabled:", it.get("enabled"),
                      "media_type:", it.get("media_type"), "status:", it.get("status"))
                break
    if not sub_id:
        print("RESULT: movie subscription NOT created, stop here")
        return
    # 2. 立即检查一次（停用态也先直接调 run，看服务端是否接受）
    st, body = req("POST", "/api/media/subscriptions/%s/run" % sub_id, token)
    print("RUN status:", st)
    print("RUN body:", json.dumps(body, ensure_ascii=False)[:800])
    # 3. 查一次该订阅当前状态
    st, lst = req("GET", "/api/media/subscriptions", token)
    items = lst if isinstance(lst, list) else lst.get("data", [])
    for it in items:
        if isinstance(it, dict) and it.get("id") == sub_id:
            print("AFTER-RUN:", json.dumps({k: it.get(k) for k in (
                "id", "title", "media_type", "enabled", "status",
                "last_checked_at", "next_check_at")}, ensure_ascii=False))
    # 4. 删除测试订阅
    st, body = req("DELETE", "/api/media/subscriptions/%s" % sub_id, token)
    print("DELETE status:", st, "body:", json.dumps(body, ensure_ascii=False)[:300])
    st, lst = req("GET", "/api/media/subscriptions", token)
    items = lst if isinstance(lst, list) else lst.get("data", [])
    gone = all(not (isinstance(it, dict) and it.get("id") == sub_id) for it in items)
    print("VERIFY-GONE:", gone, "total subs now:", len(items))


if __name__ == "__main__":
    main()
