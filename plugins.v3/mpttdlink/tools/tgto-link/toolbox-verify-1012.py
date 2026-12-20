"""工具箱 v1.0.12 验证：触发一次 reconcile（dry_run），核对 last-run.json 与
任务结果 UI：海报墙 8 张（MP 海报上图）、剧集详情组（3 张详情卡顶部有图）、
最近转存表；并核对帮助文字已精简、去重后的短句。
改自 toolbox-verify-1010.py：加详情卡图片计数与新短句检查。
token 只从 credentials.json 读入内存，绝不打印。"""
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


def walk(node, found):
    if isinstance(node, dict):
        t = node.get("type")
        if t in ("image", "grid", "group", "table", "heading"):
            found.append(node)
        for v in node.values():
            walk(v, found)
    elif isinstance(node, list):
        for v in node:
            walk(v, found)


def count_type(node, t):
    n = 0
    if isinstance(node, dict):
        if node.get("type") == t:
            n += 1
        for v in node.values():
            n += count_type(v, t)
    elif isinstance(node, list):
        for v in node:
            n += count_type(v, t)
    return n


def main():
    token = str(json.loads(CRED.read_text(encoding="utf-8")).get("ttd_token") or "").strip()
    assert token
    st, body = req("POST", "/api/toolbox/plugins/%s/run" % PLUGIN_ID, token,
                   {"params": {"action": "reconcile", "dry_run": True}})
    print("RUN-TRIGGER status:", st)
    job = (body.get("job") or {}) if isinstance(body, dict) else {}
    job_id = job.get("id") or job.get("job_id")
    print("JOB-ID:", job_id)
    if not job_id:
        print("NO JOB ID, stop")
        return
    final = None
    for _ in range(40):
        time.sleep(5)
        st, jb = req("GET", "/api/toolbox/plugins/jobs/%s" % job_id, token)
        final = jb
        status = (jb.get("job") or {}).get("status") if isinstance(jb, dict) else None
        print("JOB poll:", st, status)
        if status in ("success", "error", "timeout", "cancelled", "interrupted"):
            break
    lr = json.loads(Path(
        "/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/last-run.json"
    ).read_text(encoding="utf-8"))
    print("SUMMARY:", lr.get("summary"))
    print("COUNTS: mp_tv_active=%s with_missing=%s missing_eps=%s ttd_existing=%s"
          % (lr.get("mp_tv_active"), lr.get("mp_with_missing"),
             lr.get("missing_episodes_total"),
             lr.get("ttd_subscriptions_existing")))
    rt = lr.get("recent_transfers") or {}
    print("RECENT available:", rt.get("available"), "rows:", len(rt.get("rows") or []))
    for r in (rt.get("rows") or [])[:4]:
        print("  RECENT:", json.dumps(r, ensure_ascii=False))
    ui = None
    if isinstance(final, dict):
        ui = ((final.get("job") or {}).get("result") or {}).get("ui") \
            or (final.get("job") or {}).get("ui") or final.get("ui")
    if ui is None:
        ui = lr.get("ui")
    if ui is None:
        print("UI: not found in job result nor last-run.json (keys:",
              list(lr.keys())[:20], ")")
        return
    comps = ui.get("components") if isinstance(ui, dict) else ui
    found = []
    walk(comps, found)
    imgs = [n for n in found if n.get("type") == "image"]
    grids = [n for n in found if n.get("type") == "grid"]
    groups = [n for n in found if n.get("type") == "group"]
    tables = [n for n in found if n.get("type") == "table"]
    detail = next((g for g in groups if "剧集详情" in str(g.get("label"))), None)
    detail_imgs = count_type(detail, "image") if detail else 0
    detail_cards = len(detail.get("children") or []) if detail else 0
    print("UI: images=%d grids=%s detail_groups=%s recent_tables=%s"
          % (len(imgs), [len(g.get("children") or []) for g in grids],
             [g.get("label") for g in groups if "剧集详情" in str(g.get("label"))],
             [t.get("label") for t in tables if "最近转存" in str(t.get("label"))]))
    print("UI: detail cards=%d detail images=%d (expect 3 cards, images=3 if all have posters)"
          % (detail_cards, detail_imgs))
    print("UI: image src sample:",
          [i.get("src") for i in imgs[:3]])
    uitext = json.dumps(comps, ensure_ascii=False)
    print("UI: dedup new reconcile line present:",
          "对账只看不写：没建订阅、没搜资源。" in uitext)
    print("UI: dedup new schedule line present:",
          "定时计划各用各的参数，改表单不会影响计划" in uitext)
    print("UI: old long lines gone:",
          all(s not in uitext for s in (
              "切到「补搜缺集」才会建订阅并搜索",
              "注意：定时计划用的不是表单上保存的设置")))
    print("UI: total components (cap 200):",
          json.dumps(comps, ensure_ascii=False).__len__())


if __name__ == "__main__":
    main()
