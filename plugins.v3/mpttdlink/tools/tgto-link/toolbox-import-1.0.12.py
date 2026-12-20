"""工具箱 v1.0.12 导入（TTD 容器内执行；token 只从 credentials.json 读入内存，绝不打印）。

步骤：查 jobs 确认无正在运行的任务 -> POST /api/toolbox/plugins/import
(multipart file + trusted=true + replace=true) -> 核对返回版本与 metadata。
改自 toolbox-import-1.0.10.py：只改 PLUGIN_FILE 文件名。
"""
import json
import mimetypes
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE = "http://127.0.0.1:12366"
CRED = Path("/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/credentials.json")
PLUGIN_FILE = Path("/tmp/mp-ttd-toolbox-1.0.12.py")
PLUGIN_ID = "mp-ttd-link-toolbox"


def req(method, path, token, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Authorization", "Bearer " + token)
    if data:
        r.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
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

    # 0. 确认无正在运行的任务
    st, jobs = req("GET", "/api/toolbox/plugins/%s/jobs" % PLUGIN_ID, token)
    print("JOBS status:", st)
    items = jobs if isinstance(jobs, list) else jobs.get("jobs", jobs.get("data", []))
    busy = [j for j in (items or [])
            if isinstance(j, dict) and j.get("status") in ("queued", "running")]
    print("BUSY jobs:", len(busy))
    if busy:
        print("ABORT: toolbox task running, import later")
        return

    # 1. multipart 导入
    boundary = "----mpttd" + uuid.uuid4().hex
    fname = "mp-ttd-toolbox.py"
    content = PLUGIN_FILE.read_bytes()
    parts = []
    parts.append(("--%s\r\nContent-Disposition: form-data; name=\"file\"; "
                  "filename=\"%s\"\r\nContent-Type: %s\r\n\r\n"
                  % (boundary, fname,
                     mimetypes.guess_type(fname)[0] or "text/plain")).encode())
    parts.append(content)
    parts.append(("\r\n--%s\r\nContent-Disposition: form-data; "
                  "name=\"trusted\"\r\n\r\ntrue\r\n" % boundary).encode())
    parts.append(("--%s\r\nContent-Disposition: form-data; "
                  "name=\"replace\"\r\n\r\ntrue\r\n" % boundary).encode())
    parts.append(("--%s--\r\n" % boundary).encode())
    body = b"".join(parts)
    r = urllib.request.Request(
        BASE + "/api/toolbox/plugins/import", data=body, method="POST")
    r.add_header("Authorization", "Bearer " + token)
    r.add_header("Content-Type", "multipart/form-data; boundary=%s" % boundary)
    try:
        with urllib.request.urlopen(r, timeout=180) as resp:
            raw = resp.read().decode("utf-8", "replace")
            print("IMPORT status:", resp.status)
            print("IMPORT body:", raw[:800])
    except urllib.error.HTTPError as e:
        print("IMPORT status:", e.code)
        print("IMPORT body:", e.read().decode("utf-8", "replace")[:800])
        return

    # 2. 核对 metadata 与文件 md5
    meta = json.loads(Path(
        "/app/db/toolbox/plugins/mp-ttd-link-toolbox/metadata.json"
    ).read_text(encoding="utf-8"))
    print("METADATA version:", meta.get("manifest", {}).get("version"),
          "revision:", meta.get("revision"))
    import hashlib
    vers = Path("/app/db/toolbox/plugins/mp-ttd-link-toolbox/versions")
    for d in sorted(vers.iterdir()):
        f = d / "plugin.py"
        if f.exists():
            print("VERSION-DIR:", d.name,
                  "md5:", hashlib.md5(f.read_bytes()).hexdigest(),
                  "size:", f.stat().st_size)


if __name__ == "__main__":
    main()
