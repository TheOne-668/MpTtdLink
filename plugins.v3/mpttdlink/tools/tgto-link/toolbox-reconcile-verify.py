"""工具箱 v1.0.7 手动触发一次 reconcile（dry_run），轮询任务完成，
打印 last-run.json 的摘要与未纳入监控清单。token 只从 credentials.json
读入内存，绝不打印。"""
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:12366"
CRED = Path("/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/credentials.json")
PLUGIN_ID = "mp-ttd-link-toolbox"


def req(method, path, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Authorization", "Bearer " + token)
    if data:
        r.add_header("Content-Type", "application/json")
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
    token = str(json.loads(CRED.read_text(encoding="utf-8")).get("ttd_token") or "").strip()
    assert token
    st, body = req("POST", "/api/toolbox/plugins/%s/run" % PLUGIN_ID, token,
                   {"params": {"action": "reconcile", "dry_run": True}})
    print("RUN-TRIGGER status:", st)
    print("RUN-TRIGGER body:", json.dumps(body, ensure_ascii=False)[:400])
    job = (body.get("job") or {}) if isinstance(body, dict) else {}
    job_id = job.get("id") or job.get("job_id")
    if not job_id:
        print("NO JOB ID, stop")
        return
    for _ in range(40):
        time.sleep(5)
        st, jb = req("GET", "/api/toolbox/plugins/jobs/%s" % job_id, token)
        status = (jb.get("job") or {}).get("status") if isinstance(jb, dict) else None
        print("JOB poll:", st, status)
        if status in ("success", "error", "timeout", "cancelled", "interrupted"):
            break
    lr = json.loads(Path(
        "/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/last-run.json"
    ).read_text(encoding="utf-8"))
    print("SUMMARY:", lr.get("summary"))
    print("COUNTS: mp_total=%s mp_tv_active=%s with_missing=%s missing_eps=%s "
          "ttd_existing=%s planned=%s not_monitored=%s"
          % (lr.get("mp_subscriptions_total"), lr.get("mp_tv_active"),
             lr.get("mp_with_missing"), lr.get("missing_episodes_total"),
             lr.get("ttd_subscriptions_existing"),
             lr.get("ttd_subscriptions_planned"),
             len(lr.get("not_monitored") or [])))
    for e in lr.get("not_monitored") or []:
        print("NOT-MONITORED:", json.dumps(e, ensure_ascii=False))
    print("NOTES-tail:", (lr.get("notes") or [])[-2:])
    print("LINKED-DISABLED:", json.dumps(lr.get("linked_disabled"), ensure_ascii=False))


if __name__ == "__main__":
    main()
