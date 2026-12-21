# -*- coding: utf-8 -*-
"""
MP <-> TgtoDrive 联动工具箱插件（兜底 / 批量侧）

作用：对账 MP 订阅的缺集情况，与 TgtoDrive 媒体订阅比对，
缺失的在 TTD 创建订阅，并对缺集调用 TTD 资源搜索找候选。
本插件只做「对账 + 建订阅 + 搜索候选」，不自动转存；
转存仍由 TTD 订阅检查流程或人工在 TTD 网页确认后执行。

运行环境：插件以独立子进程运行在 TgtoDrive 容器内（host 网络），
因此默认用 http://127.0.0.1:12366 访问 TTD、http://127.0.0.1:3001 访问 MP。
注意：绿联 NAS 上从容器/宿主机访问 192.168.31.107（LAN IP）会超时，
不要把地址改成 LAN IP 或 Tailscale IP；MP 容器内则用 host.docker.internal。

「检查到期订阅」（action=run_due，2026-12-05 新增）：
  TTD 本身没有内置的媒体订阅定时调度器（5 分钟主循环不覆盖订阅检查，
  2026-12-04 建联动以来 9 次运行全是 manual，4 条订阅一度过期 2.3–4.8 小时）。
  本动作调用 POST /api/media/subscriptions/run-due，一次检查全部已到期的
  订阅（服务端按各订阅 interval_minutes 与 next_check_at 判定，未到期的
  不动）。dry_run 开启时只 GET 订阅列表并汇报哪些已到期，不调用 run-due。
  配合 TTD 工具箱「定时执行」计划（建议 */30 * * * *，独立参数
  action=run_due、dry_run=false），即可恢复自动检查；令牌走
  data_dir/credentials.json（与表单保存的令牌相同来源），不写进计划参数。

「Re0 解锁 gate」（action=re0_gate，v1.0.9 新增）：
  内置 Re0 监控关闭后，gate 自己拉 Re0 频道公开页（telegram.me/s/
  oneonefivewpfx，走 TTD 的 ENV_WEB_PROXY）并维护自己的游标
  （data_dir/re0_gate_state.json）。每帖按判断链处理：查积分成本
  （0 分免费直接转存；未知跳过不解锁）→ 拆包成集（解析失败跳过）
  → 逐集查缺（MP 账本 /ledger_check + MP note + gate 自己记的已转存集；
  未知不得判缺）→ 有缺集才解锁（单条 ≤4 分）→ 整包转存 → 按集记已转存。
  转存前自查当日花费（熔断台账 + gate 当日已花），合计超 100 分跳过。
  dry_run 时不转存、不推进游标、不记已转存。转存 503/失败时游标照常
  推进、不重试（缺集由订阅引擎兜底）；搜索/查缺等读失败时停在本帖，
  下轮重试。

令牌来源（优先级从高到低，绝不写死在代码里）：
  1. 插件表单 password 字段（ttd_token / mp_token）
  2. 环境变量 TGTO_OPENAPI_TOKEN / MP_API_TOKEN
     （地址：TGTO_OPENAPI_BASE_URL / MP_BASE_URL）
  3. 插件 data_dir 下的私有文件 credentials.json
     {"ttd_token": "...", "mp_token": "..."}（仅本插件可读，不要分享）
令牌绝不输出到日志或返回结果中。

积分规则（2026-12-04 已核实，以影视发现配置为准）：
  - 搜索默认不传 sources，让服务端按影视发现已配置的资源源检索；
    如需限定来源，在 sources_override 里填逗号分隔的来源名。
  - HDHive 解锁积分阈值默认 10（ENV_123_HDHIVE_MAX_POINTS=10、
    HDHIVE_MAX_Points=10、HDHIVE_MANUAL_MAX_Points=10，超阈值跳过）；
    插件在新建订阅的 rules 里写 max_points，并把 max_points 放进
    搜索 preferences 作提示，最终以 TTD 服务端规则为准。
  - 搜索默认源行为在公开接口说明中未写明，需令牌到位后实测确认。

重试规则：TTD 每天 03:30 重启，调用设超时 + 有限重试；
  POST 遇到 503 session_persistence_failed 时不盲目重试，
  先记为“结果未知”，需人工到 TTD 网页核对后再决定是否补跑。
"""

import json
import os
import re
import time
import html as _html
import urllib.error
import urllib.request
from pathlib import Path

PLUGIN_MANIFEST = {
    "schema_version": 1,
    "id": "mp-ttd-link-toolbox",
    "name": "MP-TTD 联动工具箱",
    "version": "1.0.12",
    "description": "每天自动对账 MoviePilot 与 TgtoDrive 的追剧缺集：汇报缺哪些集、今日积分与洗版；只汇报，不自动转存（Re0 解锁 gate 例外：只转存确实缺集的包）。",
    "author": "Hana-local",
    "timeout": 900,
    "ui": {
        "layout": "stack",
        "width": "wide",
        "components": [
            {"type": "heading", "text": "联动工具箱：缺集对账与补搜"},
            {"type": "markdown", "text": "先跑「只对账」看看缺哪些集，没问题再跑「补搜缺集」；候选资源去 TTD 网页确认后转存，本插件不自动转存。"},
            {"type": "alert", "text": "试运行开着时只汇报、不真写。定时计划各用各的参数，改这里不会影响定时计划。", "style": {"tone": "warning"}},
            {"type": "tabs", "children": [
                {"type": "group", "label": "常用", "children": [
                    {"type": "field", "name": "action"},
                    {"type": "field", "name": "dry_run"},
                    {"type": "field", "name": "max_items"},
                    {"type": "field", "name": "tmdb_ids"},
                ]},
                {"type": "group", "label": "令牌与地址", "children": [
                    {"type": "field", "name": "ttd_token"},
                    {"type": "field", "name": "mp_token"},
                    {"type": "field", "name": "ttd_base_url"},
                    {"type": "field", "name": "mp_base_url"},
                ]},
                {"type": "group", "label": "高级", "children": [
                    {"type": "field", "name": "target_provider"},
                    {"type": "field", "name": "max_points"},
                    {"type": "field", "name": "sources_override"},
                    {"type": "field", "name": "re0_max_points"},
                    {"type": "field", "name": "re0_gate_enabled"},
                ]},
            ]},
        ],
    },
    "inputs": [
        {"name": "action", "label": "这次要做什么", "type": "select", "default": "reconcile",
         "options": [{"label": "只对账：看看缺哪些集（什么都不改）", "value": "reconcile"},
                     {"label": "补搜缺集：建缺失的订阅，再逐集搜资源", "value": "backfill"},
                     {"label": "检查到期的订阅：只查轮到检查时间的", "value": "run_due"},
                     {"label": "Re0 解锁：按缺集判断转存 Re0 频道新帖", "value": "re0_gate"}],
         "help": "只对账：什么都不改。补搜缺集：新建缺失的订阅、逐集搜资源（搜完不自动转存）。检查到期：只查到了检查时间的订阅。Re0 解锁：只转存确实缺集的包。"},
        {"name": "tmdb_ids", "label": "只查这几部剧（可选）", "type": "textarea", "default": "",
         "placeholder": "每行一个编号，留空就是全部缺集的剧",
         "help": "每部剧在 TMDB 的唯一编号，不知道就留空（查全部缺集的剧）。只想查某几部时才填，填错编号那部会被跳过。"},
        {"name": "max_items", "label": "一次最多搜几集", "type": "number", "default": 20, "min": 1, "max": 100,
         "help": "每次最多搜多少集，超出部分只汇报、下次继续。这个数按「集」算，不是按「部」。新建订阅不受这个数限制。"},
        {"name": "dry_run", "label": "试运行：先只汇报，不真写", "type": "boolean", "default": True,
         "help": "打开时只看不写：不新建订阅、不调用搜索。正式跑之前先开着它核对一遍。对账本身就是只看不写，不受这个开关影响。"},
        {"name": "ttd_base_url", "label": "TgtoDrive 地址（一般不用改）", "type": "text", "default": "http://127.0.0.1:12366",
         "help": "插件和 TgtoDrive 装在同一台机器上，填本机地址。装好后不用动，改错会连不上。不要填 192.168 开头的局域网地址。"},
        {"name": "ttd_token", "label": "TgtoDrive 令牌（登录凭证）", "type": "password", "default": "",
         "help": "在 TgtoDrive 网页「实用工具 → OpenAPI」里创建，粘贴到这里。也可以不填，改用环境变量或数据目录里的 credentials.json。"},
        {"name": "mp_base_url", "label": "MoviePilot 地址（一般不用改）", "type": "text", "default": "http://127.0.0.1:3001",
         "help": "同上，填本机地址。装好后不用动，改错会连不上 MoviePilot。不要填 192.168 开头的局域网地址。"},
        {"name": "mp_token", "label": "MoviePilot 令牌（登录凭证）", "type": "password", "default": "",
         "help": "在 MoviePilot 设置里找到 API Token，粘贴到这里；也可以改用环境变量或 credentials.json。「检查到期的订阅」不需要它。"},
        {"name": "target_provider", "label": "新订阅存到哪个网盘", "type": "text", "default": "115",
         "help": "新建订阅转存到哪个网盘，填影视发现里已配好的名字。"},
        {"name": "max_points", "label": "单条资源最多花几分", "type": "number", "default": 10, "min": 0, "max": 10,
         "help": "单条资源最多花几分，超了跳过；每天总共 100 分，由后台熔断管。"},
        {"name": "sources_override", "label": "只从这几个来源搜（可选）", "type": "text", "default": "",
         "placeholder": "留空就是全部来源；只想限定时填，比如：115,123,guangya",
         "help": "留空按影视发现配好的来源搜；限定时填来源名，用英文逗号隔开。"},
        {"name": "re0_max_points", "label": "Re0 单条最多花几分", "type": "number", "default": 4, "min": 0, "max": 4,
         "help": "Re0 解锁单条最多花几分，超了跳过（与 Re0 频道阈值一致）。"},
        {"name": "re0_gate_enabled", "label": "Re0 解锁 gate 开关", "type": "boolean", "default": True,
         "help": "关掉后 Re0 解锁定时计划空跑，不处理新帖。"},
    ],
}

# ---- 常量 ----
TIMEOUT = 20          # 单次 HTTP 超时（秒）
MAX_RETRIES = 3       # 连接失败/超时的重试次数
RETRY_BACKOFF = [2, 5, 10]  # 重试间隔（秒），覆盖 TTD 03:30 短暂重启
DEFAULT_POINTS = 10
# HDHive 每日实际花费上限（与外部 hdhive-daily-cap.py 的熔断一致；只作显示，不改它）
DAILY_POINTS_CAP = 100

# ---- Re0 解锁 gate（v1.0.9）----
RE0_CHANNEL = "oneonefivewpfx"
RE0_CHANNEL_URL = "https://telegram.me/s/" + RE0_CHANNEL
RE0_STATE_FILE = "re0_gate_state.json"
RE0_MAX_PAGES = 3          # 一轮最多向前翻 3 页找新帖
RE0_DEFAULT_MAX_POINTS = 4  # 单条 Re0 资源积分上限（与影视发现 Re0 频道阈值一致）
RE0_TARGET_PROVIDER = "115"
# 转存落点与 T1 实测一致：115 的 01 目录（不要用 Re0 频道默认的 02 目录）


# ---- HTTP 小工具（只用标准库） ----
def _http(method, url, token=None, token_style="bearer", body=None,
          timeout=TIMEOUT, retries=MAX_RETRIES):
    """返回 (status, parsed_json_or_text, is_session_503)。

    is_session_503 表示 TTD 的 503 session_persistence_failed：
    对 POST 来说结果未知，调用方不得盲目重试。
    """
    data = None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        if token_style == "bearer":
            headers["Authorization"] = "Bearer " + token
        elif token_style == "x-api-key":
            headers["X-API-KEY"] = token
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    last_exc = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, _parse_json(raw), False
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace") if hasattr(e, "read") else ""
            parsed = _parse_json(raw)
            is_503 = (e.code == 503 and "session_persistence_failed" in raw)
            # 503 会话持久化失败：POST 不重试；GET 可重试一次看是否恢复
            if is_503 and method == "POST":
                return e.code, parsed, True
            if e.code in (502, 503, 504) and attempt < retries:
                time.sleep(RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)])
                continue
            return e.code, parsed, is_503
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_exc = e
            if attempt < retries:
                time.sleep(RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)])
                continue
            raise RuntimeError("请求 %s %s 失败（已重试 %d 次）：%s"
                               % (method, url, retries, e))
    raise RuntimeError("请求 %s %s 失败：%s" % (method, url, last_exc))


def _parse_json(raw):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {"_raw": raw[:500]}


def _as_list(payload):
    """把各式响应体归一成列表。"""
    if payload is None:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("data", "items", "results", "subscriptions", "candidates", "list"):
            if isinstance(payload.get(key), list):
                return payload[key]
        if payload.get("success") is False:
            return []
    return []


def _as_int(value, default=None):
    try:
        if value is None or value == "":
            return default
        return int(value)
    except (ValueError, TypeError):
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default


# ---- 令牌解析（绝不记入日志/返回值） ----
def _resolve_token(params_value, env_name, cred_file, cred_key):
    if params_value:
        return str(params_value).strip()
    env_value = os.environ.get(env_name, "").strip()
    if env_value:
        return env_value
    try:
        if cred_file and cred_file.exists():
            creds = json.loads(cred_file.read_text(encoding="utf-8"))
            if isinstance(creds, dict) and creds.get(cred_key):
                return str(creds[cred_key]).strip()
    except (ValueError, OSError):
        pass
    return ""


def _resolve_base(params_value, env_name, default):
    if params_value:
        return str(params_value).strip().rstrip("/")
    return os.environ.get(env_name, default).strip().rstrip("/") or default


# ---- MP 订阅缺集计算 ----
def _parse_note(note):
    """note 是已入库集号数组；兼容 list / 逗号字符串 / None。"""
    if note is None:
        return set()
    if isinstance(note, (list, tuple, set)):
        out = set()
        for item in note:
            num = _as_int(item)
            if num is not None:
                out.add(num)
        return out
    if isinstance(note, str):
        out = set()
        for part in note.replace("，", ",").split(","):
            num = _as_int(part.strip())
            if num is not None:
                out.add(num)
        return out
    if isinstance(note, dict):
        out = set()
        for value in note.values():
            num = _as_int(value)
            if num is not None:
                out.add(num)
        return out
    return set()


def _mp_missing(sub):
    """返回 (is_tv, missing_episodes, season, reason)。

    只处理 R 状态（订阅中）的剧集；电影无集号概念，跳过。
    """
    state = str(sub.get("state", "")).strip()
    if state != "R":
        return False, [], 1, "状态不是 R（当前 %s），跳过" % (state or "未知")
    media_type = str(sub.get("type", "")).strip()
    total = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
    if total <= 0 or media_type in ("电影", "movie", "Movie"):
        return False, [], 1, "电影或无总集数，缺集概念不适用"
    start = _as_int(sub.get("start_episode", sub.get("start")), 1) or 1
    season = _as_int(sub.get("season"), 1) or 1
    have = _parse_note(sub.get("note"))
    missing = sorted(set(range(start, total + 1)) - have)
    return True, missing, season, ""


def _missing_for(sub):
    """不分状态算某部剧的缺集（供未纳入监控清单用；_mp_missing 只认 R）。"""
    total = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
    if total <= 0:
        return None
    start = _as_int(sub.get("start_episode", sub.get("start")), 1) or 1
    have = _parse_note(sub.get("note"))
    return sorted(set(range(start, total + 1)) - have)


def _classify_not_monitored(sub, tmdb_id, reason):
    """未纳入监控的 MP 订阅：非 R 状态或电影（v1.0.7）。

    只收进单独的 not_monitored 列表用于汇报，backfill 仍只处理 R 剧，
    不动转存逻辑。返回 dict（含缺集数与建议），无 TMDB 身份的调方不传。
    """
    state = str(sub.get("state", "")).strip()
    media_type = str(sub.get("type", "")).strip()
    title = str(sub.get("name", "") or "").strip() or ("TMDB %d" % tmdb_id)
    is_movie = media_type in ("电影", "movie", "Movie")
    if is_movie:
        # 电影先报电影原因（_mp_missing 对 S 电影会先报状态原因，信息不准）。
        reason = "电影，没有缺集概念"
    missing = None
    if not is_movie:
        missing = _missing_for(sub)
    if is_movie:
        suggestion = "不建订阅，缺资源走一次性搜索"
    elif state == "S" and missing:
        suggestion = "对账会建停用订阅，恢复后自动启用"
    elif state == "S":
        suggestion = "已暂停，无缺集"
    elif state == "P":
        suggestion = "待定，改进行中后自动联动"
    else:
        suggestion = "暂不处理"
    state_text = {"R": "进行中", "S": "已暂停",
                  "P": "待定"}.get(state, state or "未知")
    return {
        "title": title,
        "tmdb_id": tmdb_id,
        "mp_id": sub.get("id"),
        "state": state or "未知",
        "state_text": state_text,
        "media_type": "电影" if is_movie else "电视剧",
        "missing_eps": len(missing) if missing is not None else None,
        "reason": reason,
        "suggestion": suggestion,
    }


# ---- 检查到期订阅（run-due） ----
def _parse_iso(value):
    """解析 ISO 8601 时间为 UTC 时间戳；解析失败返回 None。"""
    if not value:
        return None
    try:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        from datetime import datetime
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            from datetime import timezone
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except (ValueError, TypeError):
        return None


def _write_ledger(data_dir, result, posters=None):
    """落盘本次运行台账（不含任何令牌）；失败只记 notes。

    落盘前先拼入今日实花积分与今日洗版汇总（显示用附加段），
    再拼入一句话摘要与 ui（显示用附加段）。
    """
    _attach_daily_extras(result, data_dir)
    _attach_ui(result, data_dir, posters)
    try:
        ledger = dict(result)
        ledger["run_at_local"] = time.strftime("%Y-%m-%d %H:%M:%S")
        (data_dir / "last-run.json").write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as e:
        result.setdefault("notes", []).append("台账写入失败（不影响本次结果）：%s" % e)


def _toolbox_root(data_dir):
    """从插件 data_dir 向上找到 /app/db/toolbox（台账与整理库所在目录）。

    data_dir 正常为 .../toolbox/plugins/mp-ttd-link-toolbox/data；
    向上逐级找含 hdhive-daily-ledger.json 的目录，最多 4 级，找不到返回 None。
    """
    cur = Path(data_dir)
    for _ in range(5):
        if (cur / "hdhive-daily-ledger.json").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def _read_hdhive_ledger(data_dir):
    """读今日 HDHive 积分台账（全网唯一记录实际花费的地方）。

    返回：{available, date, total, limit, enforced, notified,
           paid: [{time, title, transferred_count, points}], paid_total}。
    台账只保留当日（date 字段）；跨日或文件缺失时 available=False 并说明原因，
    调用方不得把 paid_total/估算值当成实花。
    """
    result = {"available": False, "date": "", "total": 0, "limit": DAILY_POINTS_CAP,
              "enforced": False, "notified": False, "paid": [], "paid_total": 0}
    root = _toolbox_root(data_dir)
    if root is None:
        result["reason"] = "找不到台账文件（向上 4 级未见 hdhive-daily-ledger.json）"
        return result
    try:
        raw = json.loads((root / "hdhive-daily-ledger.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        result["reason"] = "台账文件读取失败：%s" % e
        return result
    if not isinstance(raw, dict):
        result["reason"] = "台账文件格式异常"
        return result
    today = time.strftime("%Y-%m-%d")
    if str(raw.get("date") or "") != today:
        result["date"] = str(raw.get("date") or "")
        result["reason"] = "台账日期不是今天（%s），今日暂无花费记录" % (raw.get("date") or "未知")
        return result
    result["available"] = True
    result["date"] = today
    result["total"] = _as_int(raw.get("total"), 0) or 0
    result["enforced"] = bool(raw.get("enforced"))
    result["notified"] = bool(raw.get("notified"))
    paid = []
    for tr in raw.get("transfers") or []:
        if not isinstance(tr, dict):
            continue
        pts = _as_int(tr.get("points"), 0) or 0
        if pts > 0:
            paid.append({"time": str(tr.get("time") or ""),
                         "title": str(tr.get("title") or ""),
                         "transferred_count": _as_int(tr.get("transferred_count"), 0) or 0,
                         "points": pts})
    result["paid"] = paid
    result["paid_total"] = sum(p["points"] for p in paid)
    return result


def _read_wash_today(data_dir):
    """读今日洗版（replace）汇总：直读整理库 organize_history.db（只读）。

    TTD 整理历史接口不返回 replace 记录（2026-12-05 实测），只有同容器直读
    才能拿到。返回 {available, total, by_title: [{title, count}],
    latest: [{title, season, episode, time}]}。
    """
    result = {"available": False, "total": 0, "by_title": [], "latest": []}
    root = _toolbox_root(data_dir)
    if root is None:
        result["reason"] = "找不到 /app/db/toolbox（台账缺失），无法定位整理库"
        return result
    # 整理库在 toolbox 的同级目录（/app/db/organize/organize_history.db），
    # 不是 toolbox 子目录；两个位置都试，先找同级。
    candidates = [root.parent / "organize" / "organize_history.db",
                  root / "organize" / "organize_history.db"]
    db_path = next((p for p in candidates if p.exists()), None)
    if db_path is None:
        result["reason"] = "整理库文件不存在：%s" % candidates[0]
        return result
    try:
        import sqlite3
        con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
        try:
            today = time.strftime("%Y-%m-%d")
            rows = con.execute(
                "SELECT title, COUNT(*) FROM organize_history_records "
                "WHERE status='replace' AND date(event_time)=? "
                "GROUP BY title ORDER BY COUNT(*) DESC", (today,)).fetchall()
            result["total"] = sum(n for _t, n in rows)
            result["by_title"] = [{"title": t, "count": n} for t, n in rows]
            latest = con.execute(
                "SELECT title, season_num, episode_num, event_time "
                "FROM organize_history_records "
                "WHERE status='replace' AND date(event_time)=? "
                "ORDER BY event_time DESC LIMIT 5", (today,)).fetchall()
            result["latest"] = [{"title": t, "season": s, "episode": e, "time": tm}
                                for t, s, e, tm in latest]
            result["available"] = True
        finally:
            con.close()
    except Exception as e:  # noqa: BLE001 - 显示用附加段，读失败只记原因
        result["reason"] = "整理库读取失败：%s" % e
    return result


def _read_recent_transfers(data_dir):
    """读最近转存记录：直读 media_discovery.db（只读），取最新 8 条 transferred。

    每条含：剧名、集范围（S01E01-E169）、转存时间（MM-DD HH:MM）、来源、
    积分（0 分 = 已解锁；未知 = 积分未知）、状态。来源口径：这些记录来自
    TTD 媒体订阅搜索转存，source=hdhive 即 Re0 站搜索；115 频道监控的转存
    没有按集记录，不在此列（与 MpTtdLink 1.3.4 的最近转存卡同一口径）。
    读不到只返回 reason，调用方照实展示，不编数。
    """
    result = {"available": False, "rows": []}
    root = _toolbox_root(data_dir)
    if root is None:
        result["reason"] = "找不到 /app/db/toolbox（台账缺失），无法定位订阅库"
        return result
    candidates = [root.parent / "media_discovery.db",
                  root / "media_discovery.db"]
    db_path = next((p for p in candidates if p.exists()), None)
    if db_path is None:
        result["reason"] = "订阅库文件不存在：%s" % candidates[0]
        return result
    try:
        import sqlite3
        con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
        try:
            rows = con.execute(
                "SELECT title, transferred_at, candidate_json "
                "FROM media_subscription_items "
                "WHERE status='transferred' AND transferred_at IS NOT NULL "
                "ORDER BY transferred_at DESC LIMIT 8").fetchall()
            for title, tat, cj in rows:
                try:
                    cand = json.loads(cj) if cj else {}
                except (ValueError, TypeError):
                    cand = {}
                if not isinstance(cand, dict):
                    cand = {}
                ep = cand.get("episode") or {}
                if isinstance(ep, str):
                    try:
                        ep = json.loads(ep)
                    except (ValueError, TypeError):
                        ep = {}
                if not isinstance(ep, dict):
                    ep = {}
                season = _as_int(ep.get("season_num"), 1) or 1
                start = _as_int(ep.get("episode_num"))
                end = _as_int(ep.get("end_episode_num"), start)
                if start is None:
                    eps_text = "整包"
                elif end is not None and end > start:
                    eps_text = "S%02dE%02d-E%02d" % (season, start, end)
                else:
                    eps_text = "S%02dE%02d" % (season, start)
                ts = _parse_iso(tat)
                at = (time.strftime("%m-%d %H:%M", time.localtime(ts))
                      if ts else str(tat or ""))
                src = str(cand.get("source") or "").strip().lower()
                label = {"hdhive": "Re0", "re0": "Re0"}.get(src, src)
                source = "订阅（%s）" % label if label else "订阅"
                if not cand.get("points_known", True):
                    points_text = "未知"
                elif cand.get("is_unlocked"):
                    points_text = "0 分（已解锁）"
                else:
                    points_text = "%d 分" % (_as_int(cand.get("unlock_points"), 0) or 0)
                result["rows"].append({
                    "title": str(title or ""), "eps": eps_text, "at": at,
                    "source": source, "points": points_text, "status": "已转存",
                })
            result["available"] = True
        finally:
            con.close()
    except Exception as e:  # noqa: BLE001 - 显示用附加段，读失败只记原因
        result["reason"] = "订阅库读取失败：%s" % e
    return result


def _attach_daily_extras(result, data_dir):
    """把“今日实际花费 + 今日洗版汇总”拼进运行结果（显示用，不改任何逻辑）。

    失败不抛异常：读不到就记 reason，让用户看到“不可读”而不是编一个数。
    """
    try:
        ledger = _read_hdhive_ledger(data_dir)
    except Exception as e:  # noqa: BLE001
        ledger = {"available": False, "reason": "台账读取异常：%s" % e}
    try:
        wash = _read_wash_today(data_dir)
    except Exception as e:  # noqa: BLE001
        wash = {"available": False, "reason": "洗版汇总读取异常：%s" % e}
    result["hdhive_today"] = ledger
    result["wash_today"] = wash
    try:
        result["recent_transfers"] = _read_recent_transfers(data_dir)
    except Exception as e:  # noqa: BLE001
        result["recent_transfers"] = {"available": False,
                                      "reason": "最近转存读取异常：%s" % e}
    notes = result.setdefault("notes", [])
    if ledger.get("available"):
        notes.append("HDHive 今日实际花费 %d/%d 分（%d 笔付费转存，共 %d 分；"
                     "其余转存已解锁，0 分）%s"
                     % (ledger["total"], ledger["limit"], len(ledger["paid"]),
                        ledger["paid_total"],
                        "；已触发熔断" if ledger.get("enforced") else "；未触发熔断"))
    else:
        notes.append("HDHive 今日实际花费不可读：%s" % ledger.get("reason", "未知原因"))
    if wash.get("available"):
        top = "、".join("%s %d 条" % (b["title"], b["count"])
                        for b in wash["by_title"][:5])
        notes.append("今日洗版（replace）共 %d 条%s"
                     % (wash["total"], "：" + top if top else ""))
    else:
        notes.append("今日洗版汇总不可读：%s" % wash.get("reason", "未知原因"))


# ---- 显示：结果 ui / 摘要（只读渲染，不改任何业务逻辑） ----
# 视觉借鉴 Quark TTD（只借视觉语言，不借业务逻辑）：
# 大数字统计卡、状态 pill（badge tone）、进度条、海报墙（2:3，有海报上图、
# 无海报首字兜底）、折叠说明改用分组 + 小字。
# 协议上限：组件 ≤200、嵌套 ≤8 层、结果 ≤1 MiB（见 _attach_ui 的兜底）。
_UI_MAX_COMPONENTS = 200
_UI_MAX_DEPTH = 8
_UI_MAX_POSTERS = 8
_UI_MAX_TABLE_ROWS = 200

# TTD 订阅状态英文枚举 → 人话 + pill 颜色
_TTD_SUB_STATUS = {
    "existing": ("已有订阅", "success"),
    "missing": ("还没订阅", "warning"),
    "planned": ("计划新建", "warning"),
    "created": ("已新建", "success"),
    "failed": ("新建失败", "danger"),
    "unknown_503": ("结果未知", "danger"),
}


def _missing_text(missing):
    """缺集号列表 → 人话：从第 1 集起连续缺只写总数，否则写明是哪几段。"""
    try:
        nums = sorted({int(x) for x in (missing or [])})
    except (ValueError, TypeError):
        return "缺 %d 集" % len(missing or [])
    if not nums:
        return "不缺"
    ranges = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
        else:
            ranges.append((start, prev))
            start = prev = n
    ranges.append((start, prev))
    if len(ranges) == 1 and ranges[0][0] == 1:
        return "缺 %d 集" % len(nums)
    parts = [("第 %d 集" % a) if a == b else ("第 %d–%d 集" % (a, b))
             for a, b in ranges[:3]]
    if len(ranges) > 3:
        parts.append("等")
    return "缺 %d 集（%s）" % (len(nums), "、".join(parts))


def _cron_text(cron):
    """cron 表达式 → 人话；认不出的原样展示，不猜。"""
    parts = (cron or "").strip().split()
    if len(parts) == 5:
        minute, hour, dom, month, dow = parts
        if dom == "*" and month == "*" and dow == "*":
            if minute.startswith("*/") and hour == "*":
                return "每 %s 分钟" % minute[2:]
            if hour == "*":
                mins = minute.split(",")
                if len(mins) > 1:
                    return "每小时 %s 分" % "、".join(mins)
                return "每小时的第 %s 分钟" % minute
            if minute.isdigit() and hour.isdigit():
                return "每天 %s:%s" % (hour, minute.zfill(2))
    return "按 %s（北京时间）" % (cron or "未设置")


def _fmt_trigger(plan):
    """计划上次触发时间 →「2026-12-05 21:00」；读不到就直说。"""
    ts = plan.get("last_triggered_at")
    if ts:
        try:
            return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(ts)))
        except (ValueError, TypeError):
            pass
    raw = str(plan.get("last_trigger_minute") or "")
    if len(raw) == 12 and raw.isdigit():
        return "%s-%s-%s %s:%s" % (raw[0:4], raw[4:6], raw[6:8], raw[8:10], raw[10:12])
    return "还没跑过"


def _read_schedules(data_dir):
    """读定时计划（data_dir 上两级 .schedules.json），只读显示用。

    返回 (plans, reason)：plans 每项只含显示要用的字段（名字、多久跑一次、
    开关、每次做什么、上次跑、上次结果）；绝不读、不返回任何令牌值。
    读不到时 plans=[] 并给原因，调用方照实展示。
    """
    path = Path(data_dir).parent.parent / ".schedules.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [], "定时计划文件读不到：%s" % e
    items = raw.get("schedules") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return [], "定时计划文件格式不对"
    plans = []
    for p in items:
        if not isinstance(p, dict):
            continue
        if str(p.get("plugin_id") or "") != "mp-ttd-link-toolbox":
            continue
        params = p.get("params") or {}
        action = str(params.get("action") or "")
        dry = bool(params.get("dry_run", True))
        if action == "run_due":
            action_text = "到期检查" + ("（试运行）" if dry else "（正式）")
        elif action == "backfill":
            action_text = "补搜缺集" + ("（试运行）" if dry else "（正式）")
        else:
            action_text = "只对账"
        status = str(p.get("last_status") or p.get("last_job_status") or "")
        status_text = {"success": "成功", "failed": "失败", "error": "失败",
                       "queued": "排队中", "running": "运行中",
                       "cancelled": "已取消", "timeout": "超时",
                       "interrupted": "已中断"}.get(status, status or "未知")
        plans.append({
            "name": str(p.get("name") or "未命名计划"),
            "cron_text": _cron_text(str(p.get("cron") or "")),
            "enabled": bool(p.get("enabled")),
            "action_text": action_text,
            "last_run_text": _fmt_trigger(p),
            "last_status_text": status_text,
            "last_error": str(p.get("last_error") or ""),
        })
    return plans, ""


def _poster_maps(ttd_subs):
    """TTD 媒体订阅记录 → 海报地址映射（只取非空的完整 https/http 地址）。

    2026-12-06 复查：TTD 的 poster_url 字段 17 条仍全空，服务端不填海报。
    海报改走 MP 订阅的 poster 字段（TMDB CDN 完整地址，21 条全有），
    见 run() 里 _mp_poster_maps 的合并；这里仍保留 TTD 来源作兜底，
    以后服务端填了海报地址就自动上图——不引入任何 TMDB API Key 依赖。
    """
    by_tmdb, by_sub = {}, {}
    for item in ttd_subs or []:
        if not isinstance(item, dict):
            continue
        url = str(item.get("poster_url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        tid = _as_int(item.get("tmdb_id"))
        if tid is not None:
            by_tmdb[tid] = url
        sid = item.get("id")
        if sid is not None:
            by_sub[str(sid)] = url
    return {"tmdb": by_tmdb, "sub": by_sub}


def _mp_poster_maps(mp_subs):
    """MP 订阅列表 → 海报地址映射（按 TMDB ID）。

    2026-12-06 实查：MP 订阅的 poster 字段是 TMDB CDN 完整 https 地址
    （https://image.tmdb.org/t/p/w500/xxx.jpg），21 条全有；TTD 那边
    poster_url 全空，所以海报墙用 MP 的 poster 作主来源。
    v1.0.10：w500 换 w342 省流量（与 MpTtdLink 快照同一规则）；相对路径补全 CDN 前缀。
    """
    by_tmdb = {}
    for sub in mp_subs or []:
        if not isinstance(sub, dict):
            continue
        raw = str(sub.get("poster") or "").strip()
        if not raw:
            continue
        if raw.startswith("http"):
            url = raw.replace("/t/p/w500/", "/t/p/w342/")
        elif raw.startswith("/"):
            url = "https://image.tmdb.org/t/p/w342" + raw
        else:
            continue
        tid = _as_int(sub.get("tmdbid") or sub.get("tmdb_id"))
        if tid is None and str(sub.get("media_source") or "") == "themoviedb":
            tid = _as_int(sub.get("media_id"))
        if tid is not None:
            by_tmdb[tid] = url
    return by_tmdb


def _count_components(node, depth=1):
    """统计 ui 树的组件数与最大嵌套深度（协议上限检查用）。"""
    if isinstance(node, list):
        total, maxd = 0, depth
        for child in node:
            c, d = _count_components(child, depth)
            total += c
            maxd = max(maxd, d)
        return total, maxd
    if isinstance(node, dict):
        total, maxd = 1, depth
        for child in node.get("children", []) or []:
            c, d = _count_components(child, depth + 1)
            total += c
            maxd = max(maxd, d)
        return total, maxd
    return 0, depth


def _build_summary(result):
    """一句话结论：本次干了什么 + 今日两个关键数 + 异常提醒。"""
    action = str(result.get("action") or "")
    dry_run = bool(result.get("dry_run"))
    ledger = result.get("hdhive_today") or {}
    wash = result.get("wash_today") or {}
    points = ""
    if ledger.get("available"):
        points = "；今日已花 %d/%d 分" % (_as_int(ledger.get("total"), 0) or 0,
                                        _as_int(ledger.get("limit"), 100) or 100)
    wash_s = ""
    if wash.get("available"):
        wash_s = "，今日洗版 %d 条" % (_as_int(wash.get("total"), 0) or 0)
    if action == "run_due":
        base = "到期检查完成：%d 个订阅里 %d 个到期，检查了 %d 条，转存 %d 条%s%s。" % (
            _as_int(result.get("ttd_subscriptions_total"), 0) or 0,
            _as_int(result.get("due_count"), 0) or 0,
            _as_int(result.get("checked_count"), 0) or 0,
            _as_int(result.get("transferred_total"), 0) or 0,
            points, wash_s)
    else:
        verb = "对账完成" if action == "reconcile" else "补搜完成"
        if dry_run and action == "backfill":
            verb = "补搜试运行完成"
        base = "%s：MoviePilot 在追 %d 部剧，其中 %d 部缺 %d 集；TTD 已有 %d 个订阅%s%s。" % (
            verb,
            _as_int(result.get("mp_tv_active"), 0) or 0,
            _as_int(result.get("mp_with_missing"), 0) or 0,
            _as_int(result.get("missing_episodes_total"), 0) or 0,
            _as_int(result.get("ttd_subscriptions_existing"), 0) or 0,
            points, wash_s)
        created = _as_int(result.get("ttd_subscriptions_created"), 0) or 0
        planned = _as_int(result.get("ttd_subscriptions_planned"), 0) or 0
        if created:
            base += "新建了 %d 个订阅。" % created
        elif planned:
            base += "计划新建 %d 个订阅。" % planned
        # v1.0.8：未纳入监控 / 已有停用态订阅的明细在下方“未纳入监控”分组里，
        # 不再塞进一句话摘要，避免摘要绕行三行；“试运行只汇报”由下方黄色
        # 提示条说，不在摘要里重复。
    fails = len(result.get("failures") or [])
    unk = len(result.get("unknown_503") or [])
    if fails or unk:
        base += "注意：%s%s，需要去 TTD 网页核对。" % (
            ("有 %d 项失败" % fails) if fails else "",
            ("、" if fails and unk else "")
            + ("有 %d 项结果未知" % unk if unk else ""))
    return base


def _stat_cards(result):
    """今日关键数字：4 张大数字卡（Quark TTD 数字卡的近似做法）。"""
    ledger = result.get("hdhive_today") or {}
    wash = result.get("wash_today") or {}
    if ledger.get("available"):
        points_big = "%d/%d 分" % (_as_int(ledger.get("total"), 0) or 0,
                                  _as_int(ledger.get("limit"), 100) or 100)
        points_small = "今日已花 / 每天上限"
    else:
        points_big = "读不到"
        points_small = "今日花费不可读"
    if wash.get("available"):
        wash_big = "%d 条" % (_as_int(wash.get("total"), 0) or 0)
        wash_small = "今日洗版（旧资源被更好的替换）"
    else:
        wash_big = "读不到"
        wash_small = "今日洗版不可读"
    if str(result.get("action") or "") == "run_due":
        cards = [
            ("到期订阅", "%d 条" % (_as_int(result.get("due_count"), 0) or 0),
             "共 %d 个订阅" % (_as_int(result.get("ttd_subscriptions_total"), 0) or 0)),
            ("已检查", "%d 条" % (_as_int(result.get("checked_count"), 0) or 0),
             "候选资源 %d 个" % (_as_int(result.get("resource_total"), 0) or 0)),
            ("已转存", "%d 条" % (_as_int(result.get("transferred_total"), 0) or 0),
             "由 TTD 订阅检查流程转存"),
            ("今日积分", points_big, points_small),
        ]
    else:
        # v1.0.7：“在追的剧”卡口径补一句未纳入监控数，避免 0 计划被误读为全齐。
        nm_count = len(result.get("not_monitored") or [])
        cards = [
            ("缺集", "%d 集" % (_as_int(result.get("missing_episodes_total"), 0) or 0),
             "%d 部剧缺集" % (_as_int(result.get("mp_with_missing"), 0) or 0)),
            ("在追的剧", "%d 部" % (_as_int(result.get("mp_tv_active"), 0) or 0),
             "MoviePilot 里正在追的剧（仅 R 状态剧集）"
             + (f"；另有 {nm_count} 条未纳入监控" if nm_count else "")),
            ("今日积分", points_big, points_small),
            ("今日洗版", wash_big, wash_small),
        ]
    out = []
    for label, big, small in cards:
        out.append({"type": "card", "label": label, "children": [
            {"type": "text", "text": big, "style": {"size": "large"}},
            {"type": "text", "text": small,
             "style": {"tone": "muted", "size": "small"}},
        ]})
    return out


def _poster_card(detail, poster_url):
    """缺集海报墙的一张卡：有海报上图，无海报首字占位（Quark TTD 兜底做法）。"""
    title = str(detail.get("title") or "")
    missing = detail.get("missing") or []
    status, tone = _TTD_SUB_STATUS.get(
        str(detail.get("ttd_subscription") or ""), ("未知", "muted"))
    children = []
    if poster_url:
        children.append({"type": "image", "src": poster_url, "alt": title})
    else:
        # 无海报时只放一个首字（通讯录式占位），不写“暂无海报”，
        # 免得看着像图片加载失败。
        children.append({"type": "text", "text": title[:1] or "？",
                         "style": {"size": "large", "tone": "muted",
                                   "align": "center"}})
    children.append({"type": "text", "text": title, "style": {"align": "center"}})
    children.append({"type": "badge", "text": "缺 %d 集" % len(missing),
                     "style": {"tone": "warning", "align": "center"}})
    children.append({"type": "text", "text": "第 %s 季 · %s"
                     % (detail.get("season") or 1, status),
                     "style": {"tone": "muted", "size": "small",
                               "align": "center"}})
    # v1.0.10：海报卡加下次检查（无图占位卡同样有，信息密度与有图卡一致）。
    children.append({"type": "text", "text": "下次检查 %s"
                     % (detail.get("next_check") or "—"),
                     "style": {"tone": "muted", "size": "small",
                               "align": "center"}})
    return {"type": "card", "children": children}


def _build_ui(result, data_dir, posters=None):
    """按逻辑分组拼结果 ui：结论 → 关键数字 → 缺集/到期 → 积分 → 洗版 → 计划。"""
    posters = posters or {"tmdb": {}, "sub": {}}
    action = str(result.get("action") or "")
    dry_run = bool(result.get("dry_run"))
    comps = []
    # 1. 一句话结论
    comps.append({"type": "heading", "text": _build_summary(result),
                  "style": {"size": "large"}})
    failures = result.get("failures") or []
    unknown = result.get("unknown_503") or []
    if failures:
        comps.append({"type": "alert",
                      "text": "有 %d 项失败：%s" % (len(failures), str(failures[0])[:120]),
                      "style": {"tone": "danger"}})
    if unknown:
        comps.append({"type": "alert",
                      "text": "有 %d 项结果未知（TTD 返回 503）：请到 TTD 网页核对后再决定是否补跑。%s"
                              % (len(unknown), str(unknown[0])[:120]),
                      "style": {"tone": "warning"}})
    if dry_run and action in ("backfill", "run_due"):
        comps.append({"type": "alert",
                      "text": "试运行：只汇报、没真写；确认无误后关掉「试运行」再跑一次。",
                      "style": {"tone": "warning"}})
    comps.append({"type": "divider"})
    # 2. 今日关键数字
    comps.append({"type": "heading", "text": "今日关键数字"})
    comps.append({"type": "grid", "columns": 4,
                  "children": _stat_cards(result)})
    comps.append({"type": "divider"})
    # 3a. 缺集对账（reconcile / backfill）
    if action in ("reconcile", "backfill"):
        comps.append({"type": "heading", "text": "缺集对账"})
        details = [d for d in result.get("details") or [] if isinstance(d, dict)]
        if not details:
            comps.append({"type": "text", "text": "没有缺集的剧，全部都追上了。"})
        else:
            top = sorted(details, key=lambda d: len(d.get("missing") or []),
                         reverse=True)[:_UI_MAX_POSTERS]
            wall = [_poster_card(d, posters["tmdb"].get(_as_int(d.get("tmdb_id"))))
                    for d in top]
            comps.append({"type": "grid", "columns": 4, "children": wall})
            # v1.0.10：剧集详情——缺得最多的 3 部各一张详情卡（海报墙是入口，
            # 详情卡是展开：缺集清单 + 订阅状态 + 下次检查 + 搜索摘要）。
            # ui 协议没有折叠组件（2026-12-05 调研已确认），详情卡默认展开；
            # 其余剧的缺集清单见下方明细表。
            detail_cards = []
            for d in top[:3]:
                status, tone = _TTD_SUB_STATUS.get(
                    str(d.get("ttd_subscription") or ""), ("未知", "muted"))
                # v1.0.12：详情卡顶部加海报图（与海报墙同款 image；
                # 海报源走现成的 posters["tmdb"] 映射，无图时首字占位，
                # 不写“暂无海报”）。详情卡不再是纯文字。
                d_title = str(d.get("title") or "")
                d_poster = posters["tmdb"].get(_as_int(d.get("tmdb_id")))
                if d_poster:
                    d_children = [{"type": "image", "src": d_poster,
                                   "alt": d_title}]
                else:
                    d_children = [{"type": "text", "text": d_title[:1] or "？",
                                   "style": {"size": "large", "tone": "muted",
                                             "align": "center"}}]
                d_children += [
                    {"type": "text", "text": d_title,
                     "style": {"size": "large"}},
                    {"type": "badge", "text": "缺 %d 集" % len(d.get("missing") or []),
                     "style": {"tone": "warning"}},
                    {"type": "badge", "text": status, "style": {"tone": tone}},
                    {"type": "text", "text": _missing_text(d.get("missing") or [])},
                    {"type": "text", "text": "第 %s 季 · 下次检查 %s"
                     % (d.get("season") or 1, d.get("next_check") or "—"),
                     "style": {"tone": "muted", "size": "small"}},
                ]
                searches = [s for s in d.get("searches") or [] if isinstance(s, dict)]
                if searches:
                    ok = sum(1 for s in searches if s.get("status") == "ok")
                    planned = sum(1 for s in searches if s.get("status") == "planned")
                    total_c = sum(_as_int(s.get("candidates"), 0) or 0 for s in searches)
                    d_children.append({"type": "text",
                                       "text": "搜索：%d 集已搜（候选 %d 个）%s"
                                               % (ok, total_c,
                                                  "、%d 集待搜" % planned if planned else ""),
                                       "style": {"tone": "muted", "size": "small"}})
                detail_cards.append({"type": "card", "children": d_children})
            comps.append({"type": "group", "label": "剧集详情（缺得最多的 3 部）",
                          "children": detail_cards})
            rows = []
            for d in details[:_UI_MAX_TABLE_ROWS]:
                status, _tone = _TTD_SUB_STATUS.get(
                    str(d.get("ttd_subscription") or ""), ("未知", "muted"))
                rows.append([str(d.get("title") or ""),
                             "第 %s 季" % (d.get("season") or 1),
                             _missing_text(d.get("missing") or []),
                             status])
            comps.append({"type": "table",
                          "label": "缺集明细（共 %d 部）" % len(details),
                          "headers": ["剧名", "季", "缺哪些集", "TTD 订阅"],
                          "rows": rows})
            if action == "reconcile":
                comps.append({"type": "text",
                              "text": "对账只看不写：没建订阅、没搜资源。",
                              "style": {"tone": "muted", "size": "small"}})
        # v1.0.7：未纳入监控分组（非 R / 电影），点开展开清单；只汇报、不新建。
        nm = [e for e in result.get("not_monitored") or [] if isinstance(e, dict)]
        ld = [e for e in result.get("linked_disabled") or [] if isinstance(e, dict)]
        if action in ("reconcile", "backfill"):
            comps.append({"type": "heading", "text": "未纳入监控"})
            if ld:
                comps.append({"type": "text",
                              "text": "已有停用态订阅 %d 条（不检查，恢复 R 后自动启用）：%s"
                                      % (len(ld), "、".join(
                                          "《%s》" % e.get("title") for e in ld))})
            if not nm and not ld:
                comps.append({"type": "text",
                              "text": "全部 MP 订阅均已纳入监控，无未联动项。"})
            else:
                rows = []
                for e in nm:
                    miss = e.get("missing_eps")
                    rows.append([str(e.get("title") or ""),
                                 str(e.get("state_text") or e.get("state") or ""),
                                 str(e.get("media_type") or ""),
                                 ("缺 %d 集" % miss) if miss else
                                 ("—" if e.get("media_type") == "电影" else "无缺集"),
                                 str(e.get("reason") or ""),
                                 str(e.get("suggestion") or "")])
                comps.append({"type": "table",
                              "label": "未纳入监控（共 %d 条，只汇报、不新建）" % len(nm),
                              "headers": ["订阅", "状态", "类型", "缺集", "原因", "建议"],
                              "rows": rows})
    # 3b. 到期检查（run_due）
    if action == "run_due":
        comps.append({"type": "heading", "text": "到期检查"})
        due = result.get("due") or []
        runs = result.get("runs") or []
        if not due and not runs:
            comps.append({"type": "text",
                          "text": "这次没有到期的订阅，不用检查。这是正常的——说明订阅都在按时检查，没有拖过时间。"})
        else:
            rows = []
            for r in runs:
                rows.append([str(r.get("title") or ""),
                             "成功" if r.get("success") else "失败",
                             "%d 个候选" % (_as_int(r.get("resource_count"), 0) or 0),
                             "转存 %d 条" % (_as_int(r.get("transferred_count"), 0) or 0)])
            if rows:
                comps.append({"type": "table",
                              "label": "本次检查（共 %d 条）" % len(rows),
                              "headers": ["订阅", "结果", "候选资源", "转存"],
                              "rows": rows})
            checked_ids = {str(r.get("subscription_id")) for r in runs}
            pending = [d for d in due
                       if str(d.get("subscription_id")) not in checked_ids]
            if pending:
                comps.append({"type": "alert",
                              "text": "以下 %d 条已到期但这次没出现在检查结果里，请到 TTD 网页核对：%s"
                                      % (len(pending), "、".join(
                                          str(d.get("title") or "")
                                          for d in pending[:5])),
                              "style": {"tone": "warning"}})
    # 3c. 最近转存（v1.0.10；reconcile/backfill/run_due 三个动作共用）
    comps.append({"type": "heading", "text": "最近转存"})
    recent = result.get("recent_transfers") or {}
    if recent.get("available") and recent.get("rows"):
        rows = [[str(r.get("title") or ""), str(r.get("eps") or ""),
                 str(r.get("at") or ""), str(r.get("source") or ""),
                 str(r.get("points") or ""), str(r.get("status") or "")]
                for r in recent["rows"]]
        comps.append({"type": "table", "label": "最近转存（最新 %d 条）" % len(rows),
                      "headers": ["剧名", "集", "时间", "来源", "积分", "状态"],
                      "rows": rows})
        comps.append({"type": "text",
                      "text": "口径：只含媒体订阅搜索转存的记录；115 频道监控的转存没有按集记录，"
                              "不在此列；积分 0 分表示该资源已解锁。",
                      "style": {"tone": "muted", "size": "small"}})
    elif recent.get("available"):
        comps.append({"type": "text", "text": "暂无转存记录。"})
    else:
        comps.append({"type": "text",
                      "text": "最近转存读不到：%s" % (recent.get("reason") or "未知原因")})
    # 4. 今日积分
    comps.append({"type": "heading", "text": "今日积分（HDHive）"})
    ledger = result.get("hdhive_today") or {}
    if ledger.get("available"):
        total = _as_int(ledger.get("total"), 0) or 0
        limit = _as_int(ledger.get("limit"), DAILY_POINTS_CAP) or DAILY_POINTS_CAP
        comps.append({"type": "progress",
                      "label": "今日已花 %d / %d 分" % (total, limit),
                      "value": min(total, limit), "max": limit})
        if total == 0:
            # 0% 时原生进度条只有空轨道、几乎看不见（核心样式问题，见报告），
            # 先用一行小字说明 0 分是真实状态、不是没加载出来。
            comps.append({"type": "text",
                          "text": "今日还没花积分，进度条为空是正常的。",
                          "style": {"tone": "muted", "size": "small"}})
        comps.append({"type": "text",
                      "text": "HDHive 是解锁付费资源要花的积分。单条资源最多花 10 分，超过就跳过；每天总共最多花 100 分，超了会熔断停掉。"})
        paid = ledger.get("paid") or []
        if paid:
            rows = [[str(p.get("time") or ""), str(p.get("title") or ""),
                     "转存 %d 条" % (_as_int(p.get("transferred_count"), 0) or 0),
                     "%d 分" % (_as_int(p.get("points"), 0) or 0)]
                    for p in paid]
            comps.append({"type": "table",
                          "label": "今日花积分的转存（共 %d 笔）" % len(paid),
                          "headers": ["时间", "剧名", "转存", "花了几分"],
                          "rows": rows})
        if ledger.get("enforced"):
            comps.append({"type": "alert",
                          "text": "今日已触发熔断：花超 100 分后自动停掉了付费转存，明天自动恢复。",
                          "style": {"tone": "danger"}})
    else:
        comps.append({"type": "text",
                      "text": "今日花费读不到：%s" % (ledger.get("reason") or "未知原因")})
    # 5. 今日洗版
    comps.append({"type": "heading", "text": "今日洗版"})
    wash = result.get("wash_today") or {}
    if wash.get("available"):
        total = _as_int(wash.get("total"), 0) or 0
        comps.append({"type": "text",
                      "text": "今天共有 %d 条旧资源被更好的新资源替换了（这叫「洗版」：画质更好就换掉旧的）。"
                              % total})
        by_title = wash.get("by_title") or []
        if by_title:
            rows = [[str(b.get("title") or ""),
                     "%d 条" % (_as_int(b.get("count"), 0) or 0)]
                    for b in by_title[:10]]
            comps.append({"type": "table", "label": "洗版最多的剧",
                          "headers": ["剧名", "换了几条"], "rows": rows})
        latest = wash.get("latest") or []
        if latest:
            first = latest[0]
            comps.append({"type": "text",
                          "text": "最近一条：%s 第 %s 季第 %s 集（%s）。"
                                  % (first.get("title"), first.get("season"),
                                     first.get("episode"), first.get("time")),
                          "style": {"tone": "muted", "size": "small"}})
    else:
        comps.append({"type": "text",
                      "text": "今日洗版读不到：%s" % (wash.get("reason") or "未知原因")})
    # 6. 定时计划状态
    comps.append({"type": "heading", "text": "定时计划状态"})
    plans, reason = _read_schedules(data_dir)
    if plans:
        rows = []
        for p in plans:
            rows.append([p["name"], p["cron_text"],
                         "开着" if p["enabled"] else "停了",
                         p["action_text"], p["last_run_text"],
                         p["last_status_text"]
                         + ("：%s" % p["last_error"][:80] if p["last_error"] else "")])
        comps.append({"type": "table", "label": "定时计划（共 %d 个）" % len(plans),
                      "headers": ["计划", "多久跑一次", "开关", "每次做什么",
                                  "上次跑", "上次结果"],
                      "rows": rows})
        comps.append({"type": "text",
                      "text": "定时计划各用各的参数，改表单不会影响计划；两个计划错开 15 分钟，免得撞车。",
                      "style": {"tone": "muted", "size": "small"}})
    else:
        comps.append({"type": "text",
                      "text": "定时计划读不到：%s。请到 TTD 网页「我的插件 → 定时执行」里查看。"
                              % reason})
    # 7. 下一步指引
    comps.append({"type": "divider"})
    comps.append({"type": "markdown", "text":
                  "下一步去哪：\n"
                  "- 候选资源在 TTD 网页的订阅里确认后转存，本插件不自动转存。\n"
                  "- 失败或「结果未知」的项，去 TTD 网页核对后再决定是否补跑。\n"
                  "- 想看上一条运行结果，在插件窗口的「任务记录」里切换。"})
    return comps


def _attach_ui(result, data_dir, posters=None):
    """给运行结果加一句话摘要与 ui（显示用；任何异常都不影响主结果）。"""
    try:
        result["summary"] = _build_summary(result)
        components = _build_ui(result, data_dir, posters)
        count, depth = _count_components(components)
        ui = {"layout": "stack", "components": components}
        total_size = len(json.dumps(
            dict(result, ui=ui), ensure_ascii=False).encode("utf-8"))
        if (count > _UI_MAX_COMPONENTS or depth > _UI_MAX_DEPTH
                or total_size > 900 * 1024):
            # 超协议上限时退回最小 ui：只留结论，不丢主结果
            result["ui"] = {"layout": "stack", "components": [
                {"type": "heading", "text": result["summary"]},
                {"type": "text",
                 "text": "详细图表因为内容太多没展开，原始数据在下面 JSON 里。"},
            ]}
        else:
            result["ui"] = ui
    except Exception as e:  # noqa: BLE001 - 显示层失败不影响主结果
        print("[ui] 生成结果展示失败（不影响本次结果）：%s" % e)
        try:
            result["summary"] = _build_summary(result)
        except Exception:
            pass


def _run_due(ttd_base, ttd_token, dry_run, data_dir):
    """触发一次全部已到期媒体订阅的检查。

    dry_run=True 时只 GET 订阅列表并汇报哪些已到期，不调用 run-due。
    返回结果字典（不含令牌），调用方负责落盘台账。
    """
    result = {
        "action": "run_due",
        "dry_run": dry_run,
        "ttd_subscriptions_total": 0,
        "due_count": 0,
        "due": [],
        "checked_count": 0,
        "transferred_total": 0,
        "resource_total": 0,
        "runs": [],
        "failures": [],
        "unknown_503": [],
        "notes": [],
    }
    posters = {"tmdb": {}, "sub": {}}  # 拉到 TTD 订阅列表后才有海报地址
    print("[run-due] 拉取 TTD 媒体订阅列表：%s" % ttd_base)
    status, payload, _ = _http("GET", ttd_base + "/api/media/subscriptions",
                               token=ttd_token, token_style="bearer")
    if status != 200:
        raise RuntimeError("拉取 TTD 媒体订阅失败，HTTP %s：%s"
                           % (status, str(payload)[:300]))
    subs = _as_list(payload)
    posters = _poster_maps(subs)
    result["ttd_subscriptions_total"] = len(subs)
    now = time.time()
    due = []
    for sub in subs:
        if not isinstance(sub, dict):
            continue
        if not sub.get("enabled", True):
            continue
        nxt = _parse_iso(sub.get("next_check_at"))
        if nxt is not None and nxt <= now:
            due.append({
                "subscription_id": sub.get("id"),
                "title": sub.get("title", ""),
                "last_checked_at": sub.get("last_checked_at"),
                "next_check_at": sub.get("next_check_at"),
                "status": sub.get("status", ""),
            })
    result["due_count"] = len(due)
    result["due"] = due
    print("[run-due] 媒体订阅 %d 条，其中已到期 %d 条"
          % (len(subs), len(due)))
    if dry_run:
        result["notes"].append(
            "试运行：以上 %d 条已到期订阅未实际检查；关闭 dry_run 后调用 "
            "run-due 才会真正检查。" % len(due))
        _write_ledger(data_dir, result, posters)
        return result
    if not due:
        result["notes"].append("当前无已到期订阅，无需调用 run-due。")
        _write_ledger(data_dir, result, posters)
        return result
    print("[run-due] 调用 run-due，检查 %d 条已到期订阅" % len(due))
    # run-due 全量检查耗时常以分钟计：超时放宽到 300 秒且不重试——
    # POST 不是幂等的兜底重试会在服务端重跑整批检查，造成重复运行记录。
    status, payload, is_503 = _http(
        "POST", ttd_base + "/api/media/subscriptions/run-due",
        token=ttd_token, token_style="bearer", body={},
        timeout=300, retries=0)
    if is_503:
        result["unknown_503"].append(
            "run-due 遇 503 session_persistence_failed，结果未知："
            "请到 TTD 网页媒体订阅运行记录核对是否已检查，确认未执行再补跑")
        _write_ledger(data_dir, result, posters)
        return result
    if status != 200:
        raise RuntimeError("调用 run-due 失败，HTTP %s：%s"
                           % (status, str(payload)[:300]))
    items = _as_list(payload)
    by_id = {d["subscription_id"]: d for d in due}
    for item in items:
        if not isinstance(item, dict):
            continue
        run = item.get("run") or {}
        entry = {
            "subscription_id": item.get("subscription_id"),
            "title": by_id.get(item.get("subscription_id"), {}).get("title", ""),
            "success": bool(item.get("success")),
            "run_id": run.get("id"),
            "trigger_type": run.get("trigger_type"),
            "status": run.get("status"),
            "resource_count": run.get("resource_count", 0),
            "selected_count": run.get("selected_count", 0),
            "transferred_count": run.get("transferred_count", 0),
            "started_at": run.get("started_at"),
            "finished_at": run.get("finished_at"),
            "message": run.get("message", ""),
        }
        result["runs"].append(entry)
        result["checked_count"] += 1
        result["resource_total"] += _as_int(run.get("resource_count"), 0) or 0
        result["transferred_total"] += _as_int(run.get("transferred_count"), 0) or 0
        if not item.get("success"):
            result["failures"].append(
                "订阅 %s 检查未成功：%s"
                % (entry["title"] or entry["subscription_id"],
                   str(run.get("message", ""))[:200]))
    checked_ids = {e["subscription_id"] for e in result["runs"]}
    for d in due:
        if d["subscription_id"] not in checked_ids:
            result["failures"].append(
                "已到期订阅《%s》未出现在 run-due 返回里，请到 TTD 网页核对"
                % d["title"])
    print("[run-due] 完成：检查 %d 条，候选资源 %d 个，转存 %d 条，失败 %d 项"
          % (result["checked_count"], result["resource_total"],
             result["transferred_total"], len(result["failures"])))
    _write_ledger(data_dir, result, posters)
    return result


# ---- Re0 解锁 gate（v1.0.9，后端逻辑；不碰 _build_ui/_build_summary/_stat_cards）----
def _re0_proxy():
    """TTD 的网页代理（ENV_WEB_PROXY）：容器直连 telegram.me 不通，
    须走该代理（与内置监控同一条路）。读不到时返回 None（调用方直连）。"""
    try:
        root = None
        for base in (Path("/app/db"), Path("/app")):
            if (base / "user.env").exists():
                root = base
                break
        if root is None:
            return None
        for line in (root / "user.env").read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("ENV_WEB_PROXY="):
                val = line.split("=", 1)[1].strip().strip("\"'")
                return val or None
    except OSError:
        return None
    return None


def _re0_load_state(data_dir):
    """读 gate 状态；文件缺失/损坏时返回空状态（游标随后播种）。"""
    path = Path(data_dir) / RE0_STATE_FILE
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            raw.setdefault("cursor", None)
            raw.setdefault("transferred_eps", {})
            raw.setdefault("transferred_slugs", {})
            raw.setdefault("spent_today", {"date": "", "points": 0})
            return raw
    except (OSError, ValueError):
        pass
    return {"cursor": None, "transferred_eps": {}, "transferred_slugs": {},
            "spent_today": {"date": "", "points": 0}}


def _re0_save_state(data_dir, state):
    """原子写 gate 状态（写临时文件后重命名）；失败只记日志，不抛异常。"""
    path = Path(data_dir) / RE0_STATE_FILE
    try:
        eps = state.get("transferred_eps") or {}
        if len(eps) > 5000:  # 封顶，丢最旧的
            for k in sorted(eps, key=lambda kk: str((eps[kk] or {}).get("at", "")))[:len(eps) - 5000]:
                eps.pop(k, None)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as e:
        print("[re0-gate] 状态写入失败：%s" % e)


def _re0_seed_cursor():
    """从内置监控的游标播种（T2 已验证关/开干净，游标值可信）。
    文件结构：{"cursors": {"monitor:115:oneonefivewpfx": "45753"}, "version": 1}。
    v1.0.11 修复：1.0.10 回退时丢了嵌套结构读取（只读顶层，恒为 None），
    导致首次运行走“当前最新帖”播种——新帖恰好到达时会跳过该帖。"""
    try:
        raw = json.loads(Path("/app/db/channel_cursors.json").read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        nested = raw.get("cursors")
        if isinstance(nested, dict):
            return _as_int(nested.get("monitor:115:oneonefivewpfx"))
        return _as_int(raw.get("monitor:115:oneonefivewpfx"))
    except (OSError, ValueError):
        return None


def _re0_fetch_page(before=None):
    """拉一页 Re0 频道公开页（走代理）。返回 HTML 文本；失败抛异常。"""
    url = RE0_CHANNEL_URL
    if before:
        url += "?before=%d" % int(before)
    proxy = _re0_proxy()
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    })
    with opener.open(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")


def _re0_clean_text(raw_html):
    """消息正文 HTML → 纯文本（<br> 换行、去标签、解实体）。"""
    text = re.sub(r"(?i)<br\s*/?>", "\n", raw_html or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _re0_parse_posts(html):
    """频道页 HTML → 新帖列表 [{msg_id, text, slug}]，按 msg_id 升序。
    一帖多个不同 slug 视为歧义，slug 置空（调用方跳过）。"""
    posts = []
    marks = [(m.start(), int(m.group(1)))
             for m in re.finditer(r'data-post="%s/(\d+)"' % RE0_CHANNEL, html or "")]
    for i, (pos, msg_id) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(html)
        chunk = html[pos:end]
        m = re.search(r"tgme_widget_message_text[^>]*>(.*?)</div>",
                      chunk, re.DOTALL)
        text = _re0_clean_text(m.group(1)) if m else ""
        slugs = set(re.findall(r"re0\.me/resource/115/([0-9a-f]{32})", chunk))
        posts.append({"msg_id": msg_id, "text": text,
                      "slug": slugs.pop() if len(slugs) == 1 else None,
                      "ambiguous_slugs": len(slugs) > 1})
    posts.sort(key=lambda p: p["msg_id"])
    return posts


_RE_RANGE_SE = re.compile(r"S\s*(\d+)\s*E\s*(\d+)\s*[-–—~～]\s*E?\s*(\d+)")
_RE_RANGE_E = re.compile(r"(?<![A-Za-z0-9])E\s*(\d+)\s*[-–—~～]\s*E?\s*(\d+)")
_RE_RANGE_CN = re.compile(r"第\s*(\d+)\s*[-–—~～]\s*第?\s*(\d+)\s*集")
_RE_SINGLE_SE = re.compile(r"S\s*(\d+)\s*E\s*(\d+)")
_RE_SINGLE_E = re.compile(r"(?<![A-Za-z0-9])E\s*(\d+)")
_RE_SINGLE_CN = re.compile(r"第\s*(\d+)\s*集")
_RE_FULL_SE = re.compile(r"S\s*(\d+)\s*全")
_RE_FIRST = re.compile(r"首更\s*(\d+)\s*集")
_RE_ALL_N = re.compile(r"全\s*(\d+)\s*集")
_RE_TMDB = re.compile(r"TMDB\s*[:：]?\s*(\d{4,8})")
_RE_TITLE = re.compile(r"\[剧集·115\]\s*(.+?)\s*\((\d{4})\)")


def _re0_parse_episodes(text):
    """TG 消息文本 → (ok, season, episodes) 或 (skip, reason)。
    最保守：多段不一致、解析不到集数都跳过，不猜。"""
    ranges = []  # (season|None, start, end)
    for m in _RE_RANGE_SE.finditer(text):
        s, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a <= b and b - a <= 400:
            ranges.append((s, a, b))
    for m in _RE_RANGE_E.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if a <= b and b - a <= 400:
            ranges.append((None, a, b))
    for m in _RE_RANGE_CN.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if a <= b and b - a <= 400:
            ranges.append((None, a, b))
    singles = []  # (season|None, ep)
    for m in _RE_SINGLE_SE.finditer(text):
        singles.append((int(m.group(1)), int(m.group(2))))
    for m in _RE_SINGLE_E.finditer(text):
        singles.append((None, int(m.group(1))))
    for m in _RE_SINGLE_CN.finditer(text):
        singles.append((None, int(m.group(1))))
    # 区间内的单集是同一信息的重复表述（如 E177-E203 与第 203 集），吸收掉；
    # 区间外的单集、多个不同区间 → 歧义，跳过。
    if ranges:
        uniq = sorted(set((a, b) for _, a, b in ranges))
        if len(uniq) > 1:
            return False, 0, [], "多段集数范围不一致，无法判定"
        season = next((s for s, _, _ in ranges if s is not None), None)
        start, end = uniq[0]
        for s, ep in singles:
            if not (start <= ep <= end):
                return False, 0, [], "单集 %d 不在范围 %d-%d 内，无法判定" % (ep, start, end)
            if s is not None and season is not None and s != season:
                return False, 0, [], "季数不一致，无法判定"
            if s is not None:
                season = s
        return True, (season or 1), list(range(start, end + 1)), ""
    full = _RE_FULL_SE.search(text)
    if full:
        return True, int(full.group(1)), [], "full"
    first = _RE_FIRST.search(text) or _RE_ALL_N.search(text)
    if first:
        n = int(first.group(1))
        if 1 <= n <= 400:
            return True, 1, list(range(1, n + 1)), ""
        return False, 0, [], "首更集数 %d 超范围" % n
    if singles:
        eps = sorted(set(ep for _, ep in singles))
        if len(eps) > 1:
            return False, 0, [], "多个不同单集，无法判定"
        seasons = set(s for s, _ in singles if s is not None)
        if len(seasons) > 1:
            return False, 0, [], "季数不一致，无法判定"
        return True, (seasons.pop() if seasons else 1), eps, ""
    return False, 0, [], "无集数信息"


def _re0_title_tmdb(text):
    """标题行 → (title, year, tmdb_id|None)。TMDB 是身份依据，标题只作显示。"""
    title, year, tmdb_id = "", None, None
    m = _RE_TITLE.search(text or "")
    if m:
        title = m.group(1).strip()
        year = _as_int(m.group(2))
    m = _RE_TMDB.search(text or "")
    if m:
        tmdb_id = _as_int(m.group(1))
    return title, year, tmdb_id


def _re0_mp_index(mp_subs):
    """MP 订阅列表 → {tmdb_id: {title, year, season, start, total, have}}，
    只收 R 状态剧集；另附标题归一化索引（无 TMDB 时兜底匹配用）。"""
    by_tmdb = {}
    by_title = {}
    for sub in mp_subs or []:
        if not isinstance(sub, dict):
            continue
        tmdb_id = _as_int(sub.get("tmdbid") or sub.get("tmdb_id"))
        if tmdb_id is None and str(sub.get("media_source") or "") == "themoviedb":
            tmdb_id = _as_int(sub.get("media_id"))
        if tmdb_id is None:
            continue
        is_tv, missing, season, _reason = _mp_missing(sub)
        if not is_tv:
            continue
        total = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
        start = _as_int(sub.get("start_episode", sub.get("start")), 1) or 1
        have = _parse_note(sub.get("note"))
        entry = {"title": str(sub.get("name", "") or "").strip(),
                 "year": _as_int(sub.get("year")),
                 "season": season, "start": start, "total": total,
                 "have": have}
        by_tmdb[tmdb_id] = entry
        norm = re.sub(r"[\s·・\-_()（）:：!！?？,，。/]+", "", entry["title"]).lower()
        if norm:
            by_title.setdefault(norm, []).append(tmdb_id)
    return by_tmdb, by_title


def _re0_ledger_check(mp_base, mp_token, checks):
    """批量调 MpTtdLink /ledger_check（只读），返回 {key: state}。
    HTTP 失败抛 RuntimeError（调用方停在本帖，下轮重试）；未知 state 保留。"""
    out = {}
    for i in range(0, len(checks), 200):
        batch = checks[i:i + 200]
        body = {"checks": [{"tmdb_id": c[0], "season": c[1], "episode": c[2]}
                           for c in batch]}
        status, payload, _ = _http("POST", mp_base + "/api/v1/plugin/MpTtdLink/ledger_check",
                                   token=mp_token, token_style="x-api-key", body=body)
        if status == 401:
            status, payload, _ = _http(
                "POST", mp_base + "/api/v1/plugin/MpTtdLink/ledger_check?token=" + mp_token,
                body=body)
        if status != 200 or not isinstance(payload, dict) or not payload.get("success"):
            raise RuntimeError("ledger_check 失败，HTTP %s：%s"
                               % (status, str(payload)[:200]))
        for r in payload.get("results") or []:
            if isinstance(r, dict):
                out["%s:%s:%s" % (r.get("tmdb_id"), r.get("season"), r.get("episode"))] = \
                    str(r.get("state") or "unknown")
    return out


def _re0_gate(ttd_base, ttd_token, mp_base, mp_token, dry_run, params, data_dir):
    """Re0 解锁 gate 一轮：拉频道新帖 → 逐帖判断链 → 缺集才转存。
    dry_run 时不转存、不推进游标、不记已转存。"""
    result = {
        "action": "re0_gate",
        "dry_run": dry_run,
        "gate_channel": RE0_CHANNEL,
        "gate_enabled": True,
        "gate_cursor_before": None,
        "gate_cursor_after": None,
        "gate_posts_seen": 0,
        "gate_posts_new": 0,
        "gate_transferred_packs": 0,
        "gate_eps_transferred": 0,
        "gate_points_spent": 0,
        "gate_decisions": [],
        "failures": [],
        "unknown_503": [],
        "notes": [],
    }
    max_points = _as_int(params.get("re0_max_points", RE0_DEFAULT_MAX_POINTS),
                         RE0_DEFAULT_MAX_POINTS)
    if max_points is None:
        max_points = RE0_DEFAULT_MAX_POINTS
    max_points = max(0, min(RE0_DEFAULT_MAX_POINTS, max_points))
    result["re0_max_points"] = max_points
    enabled = params.get("re0_gate_enabled", True)
    enabled = True if enabled is None else bool(enabled)
    if not enabled:
        result["gate_enabled"] = False
        result["notes"].append("Re0 解锁 gate 开关已关，本轮空跑，未处理新帖。")
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result

    state = _re0_load_state(data_dir)
    today = time.strftime("%Y-%m-%d")
    spent = state.get("spent_today") or {}
    if spent.get("date") != today:
        spent = {"date": today, "points": 0}
        state["spent_today"] = spent
    gate_spent = _as_int(spent.get("points"), 0) or 0
    cursor = _as_int(state.get("cursor"))
    result["gate_cursor_before"] = cursor

    # ① 游标播种（首次运行）：优先内置监控游标；没有则以当前最新帖为准，
    # 本轮不处理旧帖，只记游标。
    if cursor is None:
        seeded = _re0_seed_cursor()
        if seeded is not None:
            state["cursor"] = seeded
            state["seeded_from"] = "channel_cursors.json monitor:115:oneonefivewpfx"
            cursor = seeded
            result["notes"].append("gate 游标首次播种：%d（内置监控游标）" % seeded)
            print("[re0-gate] 游标播种：%d" % seeded)
        else:
            try:
                first = _re0_parse_posts(_re0_fetch_page())
            except Exception as e:
                result["failures"].append("游标播种失败（频道页拉不到）：%s" % e)
                _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
                return result
            if first:
                cursor = max(p["msg_id"] for p in first)
                state["cursor"] = cursor
                state["seeded_from"] = "channel_page_latest"
                result["notes"].append("内置游标读不到，gate 游标以当前最新帖 %d 播种，本轮不处理旧帖" % cursor)
            else:
                result["notes"].append("频道页无帖子，游标未播种，下轮重试。")
                _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
                return result
            if not dry_run:
                _re0_save_state(data_dir, state)
            result["gate_cursor_after"] = cursor
            _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
            return result

    # ② 拉频道页（最多 3 页，翻到游标即停），只取游标之后的新帖
    posts = []
    try:
        before = None
        for _page in range(RE0_MAX_PAGES):
            page_posts = _re0_parse_posts(_re0_fetch_page(before))
            if not page_posts:
                break
            posts.extend(page_posts)
            result["gate_posts_seen"] += len(page_posts)
            oldest = min(p["msg_id"] for p in page_posts)
            if oldest <= cursor:
                break
            before = oldest
    except Exception as e:
        result["failures"].append("拉取 Re0 频道页失败：%s" % e)
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result
    new_posts = sorted([p for p in posts if p["msg_id"] > cursor],
                       key=lambda p: p["msg_id"])
    result["gate_posts_new"] = len(new_posts)
    print("[re0-gate] 游标 %d，新帖 %d 条（本轮共拉 %d 条）"
          % (cursor, len(new_posts), result["gate_posts_seen"]))
    if not new_posts:
        state["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
        if not dry_run:
            _re0_save_state(data_dir, state)
        result["gate_cursor_after"] = cursor
        result["notes"].append("Re0 频道无新帖，游标 %d 不动。" % cursor)
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result

    # ③ 拉 MP 订阅（R 剧）：查缺要用的 note 与总集数、标题匹配
    status, payload, _ = _http("GET", mp_base + "/api/v1/subscribe/list",
                               token=mp_token, token_style="x-api-key")
    if status == 401:
        status, payload, _ = _http(
            "GET", mp_base + "/api/v1/subscribe/list?token=" + mp_token)
    if status != 200:
        result["failures"].append("拉取 MP 订阅失败，HTTP %s：%s"
                                  % (status, str(payload)[:200]))
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result
    mp_by_tmdb, mp_by_title = _re0_mp_index(_as_list(payload))

    # ④ 逐帖判断链（升序；读失败停在本帖、游标不越过它，下轮重试）
    decided_cursor = cursor
    transferred_eps = state.get("transferred_eps") or {}
    transferred_slugs = state.get("transferred_slugs") or {}
    ledger_today = _read_hdhive_ledger(data_dir)
    ledger_spent = (_as_int(ledger_today.get("total"), 0) or 0) if ledger_today.get("available") else 0
    for post in new_posts:
        msg_id = post["msg_id"]
        title, year, tmdb_id = _re0_title_tmdb(post["text"])

        def decide(decision, reason, points=0, eps=None):
            result["gate_decisions"].append({
                "msg_id": msg_id, "title": title, "tmdb_id": tmdb_id,
                "slug": (post.get("slug") or "")[:8],
                "decision": decision, "reason": reason,
                "points": points, "episodes": eps or []})

        if post.get("ambiguous_slugs"):
            decide("skip", "一帖多个不同 Re0 链接，无法判定")
            decided_cursor = msg_id
            continue
        if not post.get("slug"):
            decide("skip", "帖子无 Re0 直达链接")
            decided_cursor = msg_id
            continue
        if tmdb_id is None and title:
            norm = re.sub(r"[\s·・\-_()（）:：!！?？,，。/]+", "", title).lower()
            cands = mp_by_title.get(norm) or []
            if len(cands) == 1:
                tmdb_id = cands[0]
            else:
                decide("skip", "无 TMDB 编号且标题匹配不到唯一订阅")
                decided_cursor = msg_id
                continue
        if tmdb_id is None:
            decide("skip", "无 TMDB 编号、无标题，无法确定是哪部剧")
            decided_cursor = msg_id
            continue
        show = mp_by_tmdb.get(tmdb_id)
        if show is None:
            decide("skip", "MP 未订阅此剧（或非进行中），不处理")
            decided_cursor = msg_id
            continue
        ok, season, eps, flag = _re0_parse_episodes(post["text"])
        if not ok:
            decide("skip", "集数解析失败：%s" % flag)
            decided_cursor = msg_id
            continue
        if season != show["season"]:
            decide("skip", "帖子季 S%d 与订阅季 S%d 不一致" % (season, show["season"]))
            decided_cursor = msg_id
            continue
        if flag == "full":
            if not show["total"]:
                decide("skip", "全集合集但订阅无总集数，无法展开")
                decided_cursor = msg_id
                continue
            eps = list(range(show["start"], show["total"] + 1))
        if not eps:
            decide("skip", "解析出 0 集")
            decided_cursor = msg_id
            continue
        if len(eps) > 400:
            decide("skip", "包过大（%d 集），不处理" % len(eps))
            decided_cursor = msg_id
            continue

        # [1] 查积分成本：search 全量候选，按 slug 匹配本帖资源
        try:
            status, payload, _ = _http(
                "POST", ttd_base + "/api/media/resources/search",
                token=ttd_token, token_style="bearer",
                body={"title": show["title"], "tmdb_id": tmdb_id,
                      "media_type": "tv", "sources": ["re0"]})
        except Exception as e:
            result["failures"].append("帖 %d 搜索异常，中断本轮：%s" % (msg_id, e))
            break
        if status != 200:
            result["failures"].append("帖 %d 搜索失败 HTTP %s，中断本轮" % (msg_id, status))
            break
        item = None
        for cand in _as_list(payload):
            if isinstance(cand, dict) and str(cand.get("slug") or "") == post["slug"]:
                item = cand
                break
        if item is None:
            decide("skip", "search 未返回该链接，积分未知，不解锁")
            decided_cursor = msg_id
            continue
        if not item.get("points_known", True):
            decide("skip", "积分未知（points_known=false），不解锁")
            decided_cursor = msg_id
            continue
        unlock_points = _as_int(item.get("unlock_points"), 0) or 0
        is_unlocked = bool(item.get("is_unlocked"))
        if unlock_points > max_points:
            decide("skip", "单条 %d 分超上限 %d 分" % (unlock_points, max_points))
            decided_cursor = msg_id
            continue
        free = (unlock_points == 0 or is_unlocked)
        if free and post["slug"] in transferred_slugs:
            decide("skip", "免费包已转存过（同一 slug）")
            decided_cursor = msg_id
            continue

        # [3] 逐集查缺：账本（现查回退）+ MP note + gate 已转存记录
        missing = []
        if not free:
            try:
                states = _re0_ledger_check(
                    mp_base, mp_token,
                    [(tmdb_id, season, ep) for ep in eps])
            except Exception as e:
                result["failures"].append("帖 %d 查缺失败，中断本轮：%s" % (msg_id, e))
                break
            for ep in eps:
                key = "%d:%d:%d" % (tmdb_id, season, ep)
                if key in transferred_eps:
                    continue
                if ep in show["have"]:
                    continue
                if states.get(key) == "have":
                    continue
                if states.get(key) == "unknown":
                    continue  # 未知不得判缺
                missing.append(ep)
            if not missing:
                decide("skip", "已判断、无缺（%d 集均已有）" % len(eps))
                decided_cursor = msg_id
                continue
            # 日上限自查：熔断台账 + gate 当日已花 + 本次
            if ledger_spent + gate_spent + unlock_points > DAILY_POINTS_CAP:
                decide("skip", "日上限：今日已花 %d + 本次 %d 超 %d 分"
                       % (ledger_spent + gate_spent, unlock_points, DAILY_POINTS_CAP))
                decided_cursor = msg_id
                continue

        # [5] 整包转存（dry_run 只记计划）
        if dry_run:
            decide("plan", "试运行：%s（%d 集，%d 分）"
                   % ("免费转存" if free else "缺 %d 集，需解锁" % len(missing),
                      len(eps), unlock_points),
                   points=unlock_points, eps=(missing if not free else eps))
            decided_cursor = msg_id
            continue
        status, payload, is_503 = _http(
            "POST", ttd_base + "/api/media/resources/transfer",
            token=ttd_token, token_style="bearer",
            body={"source": "re0", "provider": RE0_TARGET_PROVIDER,
                  "slug": post["slug"], "enforce_points_limit": True,
                  "max_points": unlock_points},
            timeout=60, retries=0)
        if is_503:
            result["unknown_503"].append(
                "帖 %d 转存遇 503，结果未知：请到 TTD 网页核对是否已转存，"
                "确认未转存再由订阅引擎兜底（不重试，防重复扣费）" % msg_id)
            decide("unknown_503", "转存 503，结果未知")
            decided_cursor = msg_id
            continue
        if status != 200:
            result["failures"].append("帖 %d 转存失败，HTTP %s：%s"
                                      % (msg_id, status, str(payload)[:200]))
            decide("failed", "转存失败 HTTP %s" % status)
            decided_cursor = msg_id
            continue
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        for ep in eps:
            transferred_eps["%d:%d:%d" % (tmdb_id, season, ep)] = {
                "at": now_s, "slug": post["slug"], "points": unlock_points}
        transferred_slugs[post["slug"]] = now_s
        if not free:
            gate_spent += unlock_points
            spent["points"] = gate_spent
        result["gate_transferred_packs"] += 1
        result["gate_eps_transferred"] += len(eps)
        result["gate_points_spent"] += unlock_points
        decide("transferred", "已转存（%d 集，%d 分）" % (len(eps), unlock_points),
               points=unlock_points, eps=eps)
        decided_cursor = msg_id
        print("[re0-gate] 帖 %d《%s》已转存 %d 集，%d 分"
              % (msg_id, title or show["title"], len(eps), unlock_points))

    # ⑤ 落游标与状态（dry_run 不写）
    result["gate_cursor_after"] = decided_cursor
    if not dry_run:
        state["cursor"] = decided_cursor
        state["transferred_eps"] = transferred_eps
        state["transferred_slugs"] = transferred_slugs
        state["spent_today"] = spent
        state["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _re0_save_state(data_dir, state)
    else:
        result["notes"].append("试运行：未转存、未推进游标（%d→%d 只是计划）。"
                               % (cursor, decided_cursor))
    result["notes"].append(
        "Re0 gate：新帖 %d 条，转存 %d 包（%d 集，花 %d 分），"
        "跳过 %d 条，游标 %d→%d。"
        % (len(new_posts), result["gate_transferred_packs"],
           result["gate_eps_transferred"], result["gate_points_spent"],
           sum(1 for d in result["gate_decisions"] if d["decision"] == "skip"),
           cursor, decided_cursor))
    if ledger_today.get("available"):
        result["notes"].append(
            "日上限自查：熔断台账今日 %d 分 + gate 今日 %d 分，上限 %d 分。"
            % (ledger_spent, gate_spent, DAILY_POINTS_CAP))
    else:
        result["notes"].append(
            "日上限自查：熔断台账不可读（%s），本次只按 gate 自身 %d 分计；"
            "若台账恢复后合计超限，熔断会在订阅侧拦住。"
            % (ledger_today.get("reason", "未知"), gate_spent))
    _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
    return result


# ---- 主入口 ----
def run(params, context):
    data_dir = Path(context.get("data_dir", "."))
    cred_file = data_dir / "credentials.json"

    action = str(params.get("action", "reconcile") or "reconcile").strip()
    dry_run = bool(params.get("dry_run", True))
    max_items = _as_int(params.get("max_items", 20), 20) or 20
    max_items = max(1, min(100, max_items))
    max_points = _as_int(params.get("max_points", DEFAULT_POINTS), DEFAULT_POINTS)
    if max_points is None:
        max_points = DEFAULT_POINTS
    target_provider = str(params.get("target_provider", "115") or "115").strip()

    ttd_base = _resolve_base(params.get("ttd_base_url"), "TGTO_OPENAPI_BASE_URL",
                             "http://127.0.0.1:12366")
    mp_base = _resolve_base(params.get("mp_base_url"), "MP_BASE_URL",
                            "http://127.0.0.1:3001")
    ttd_token = _resolve_token(params.get("ttd_token"), "TGTO_OPENAPI_TOKEN",
                               cred_file, "ttd_token")
    mp_token = _resolve_token(params.get("mp_token"), "MP_API_TOKEN",
                              cred_file, "mp_token")

    sources_override = []
    raw_sources = str(params.get("sources_override", "") or "").strip()
    if raw_sources:
        sources_override = [s.strip() for s in raw_sources.replace("，", ",").split(",")
                            if s.strip()]

    tmdb_filter = set()
    raw_ids = str(params.get("tmdb_ids", "") or "").strip()
    if raw_ids:
        for part in raw_ids.replace("，", ",").replace(";", ",").split():
            for piece in part.split(","):
                num = _as_int(piece.strip())
                if num is not None:
                    tmdb_filter.add(num)

    result = {
        "action": action,
        "dry_run": dry_run,
        "max_points": max_points,
        "sources_policy": ("指定来源：%s" % ",".join(sources_override)
                           if sources_override else "不传 sources，使用影视发现已配置的资源源"),
        "mp_subscriptions_total": 0,
        "mp_tv_active": 0,
        "mp_with_missing": 0,
        "missing_episodes_total": 0,
        # v1.0.7：未纳入监控清单（非 R / 电影），只汇报、不新建、不转存。
        "not_monitored": [],
        # v1.0.7b：非 R 但已有停用态 TTD 订阅的（如完美世界），单独记，不算未纳入。
        "linked_disabled": [],
        "ttd_subscriptions_existing": 0,
        "ttd_subscriptions_created": 0,
        "ttd_subscriptions_planned": 0,
        "searches_done": 0,
        "searches_planned": 0,
        "candidates_found": 0,
        "details": [],
        "failures": [],
        "unknown_503": [],
        "notes": [],
    }
    posters = {"tmdb": {}, "sub": {}}  # 步骤③拉到 TTD 订阅后才有海报地址

    if not ttd_token:
        raise ValueError("缺少 TgtoDrive OpenAPI Token：请在表单填写，或设环境变量 "
                         "TGTO_OPENAPI_TOKEN，或写入 data_dir/credentials.json")
    # 检查到期订阅：不需要 MP 令牌，直接走 run-due 分支
    if action == "run_due":
        return _run_due(ttd_base, ttd_token, dry_run, data_dir)
    if not mp_token:
        raise ValueError("缺少 MoviePilot API Token：请在表单填写，或设环境变量 "
                         "MP_API_TOKEN，或写入 data_dir/credentials.json")

    # Re0 解锁 gate：需要 MP 令牌（按集查账本）与 TTD 令牌（搜索/转存）
    if action == "re0_gate":
        return _re0_gate(ttd_base, ttd_token, mp_base, mp_token,
                         dry_run, params, data_dir)

    # ① 拉 MP 订阅列表
    print("[1/4] 拉取 MP 订阅列表：%s" % mp_base)
    status, payload, _ = _http("GET", mp_base + "/api/v1/subscribe/list",
                               token=mp_token, token_style="x-api-key")
    if status == 401:
        # MP 兼容 ?token= 查询参数方式，再试一次
        print("X-API-KEY 被拒（401），改用 ?token= 再试一次")
        status, payload, _ = _http(
            "GET", mp_base + "/api/v1/subscribe/list?token=" + mp_token)
    if status != 200:
        raise RuntimeError("拉取 MP 订阅失败，HTTP %s：%s"
                           % (status, str(payload)[:300]))
    mp_subs = _as_list(payload)
    result["mp_subscriptions_total"] = len(mp_subs)
    print("MP 订阅共 %d 条" % len(mp_subs))

    # ② 算缺集
    work = []  # 每项：{title, tmdb_id, year, season, missing, mp_id}
    for sub in mp_subs:
        if not isinstance(sub, dict):
            continue
        # TMDB 身份：MP 列表接口里 tmdbid 常为 None，真正身份在
        # media_source==themoviedb 时的 media_id（与 MpTtdLink 一致）。
        # 2026-12-04 实测：只读 tmdbid 会把 22 条订阅全跳过。
        tmdb_id = _as_int(sub.get("tmdbid") or sub.get("tmdb_id"))
        if tmdb_id is None and str(sub.get("media_source") or "") == "themoviedb":
            tmdb_id = _as_int(sub.get("media_id"))
        if tmdb_id is None:
            continue
        if tmdb_filter and tmdb_id not in tmdb_filter:
            continue
        is_tv, missing, season, reason = _mp_missing(sub)
        if not is_tv:
            # v1.0.7：非 R / 电影不再静默丢弃，收进未纳入监控清单单独汇报。
            result["not_monitored"].append(_classify_not_monitored(sub, tmdb_id, reason))
            continue
        result["mp_tv_active"] += 1
        title = str(sub.get("name", "") or "").strip() or ("TMDB %d" % tmdb_id)
        if missing:
            result["mp_with_missing"] += 1
            result["missing_episodes_total"] += len(missing)
            work.append({
                "title": title,
                "tmdb_id": tmdb_id,
                "year": _as_int(sub.get("year")),
                "season": season,
                "missing": missing,
                "mp_id": sub.get("id"),
            })
    print("[2/4] R 状态剧集 %d 部，其中缺集 %d 部，共缺 %d 集"
          % (result["mp_tv_active"], result["mp_with_missing"],
             result["missing_episodes_total"]))

    # ③ 拉 TTD 媒体订阅，比对缺失
    print("[3/4] 拉取 TTD 媒体订阅列表：%s" % ttd_base)
    status, payload, _ = _http("GET", ttd_base + "/api/media/subscriptions",
                               token=ttd_token, token_style="bearer")
    if status != 200:
        raise RuntimeError("拉取 TTD 媒体订阅失败，HTTP %s：%s"
                           % (status, str(payload)[:300]))
    ttd_subs = _as_list(payload)
    existing_tmdb = set()
    for item in ttd_subs:
        if isinstance(item, dict):
            tid = _as_int(item.get("tmdb_id"))
            if tid is not None:
                existing_tmdb.add(tid)
    result["ttd_subscriptions_existing"] = len(existing_tmdb)
    posters = _poster_maps(ttd_subs)
    # v1.0.8：TTD poster_url 全空，海报用 MP 订阅的 poster 字段补齐。
    for _tid, _url in _mp_poster_maps(mp_subs).items():
        posters["tmdb"].setdefault(_tid, _url)
    # v1.0.10：每部剧的下次检查（TTD 订阅 next_check_at → HH:MM），海报卡与详情卡共用。
    next_check_by_tmdb = {}
    for item in ttd_subs:
        if not isinstance(item, dict):
            continue
        tid = _as_int(item.get("tmdb_id"))
        ts = _parse_iso(item.get("next_check_at"))
        if tid is not None and ts:
            next_check_by_tmdb[tid] = time.strftime("%H:%M", time.localtime(ts))
    print("TTD 已有媒体订阅 %d 条（按 TMDB ID 去重）" % len(existing_tmdb))
    # v1.0.7b：未纳入监控清单按 TTD 实际订阅再分一次——已有停用态订阅的
    # （如完美世界，插件启动对账已建停用订阅）不再算“未纳入监控”，
    # 单独记 linked_disabled，避免“TTD 已有 17 个”与“未纳入 5 条”自相矛盾。
    if result.get("not_monitored"):
        _linked_disabled = []
        _still_out = []
        for _e in result["not_monitored"]:
            if _e.get("tmdb_id") in existing_tmdb:
                _e["reason"] = "已有停用态订阅，恢复后自动启用"
                _e["suggestion"] = "无需操作"
                _linked_disabled.append(_e)
            else:
                _still_out.append(_e)
        result["not_monitored"] = _still_out
        result["linked_disabled"] = _linked_disabled

    # ④ 逐部处理：建缺失订阅（backfill 才执行），再搜索缺集
    searches_used = 0
    for item in work:
        tmdb_id = item["tmdb_id"]
        detail = {
            "title": item["title"],
            "tmdb_id": tmdb_id,
            "season": item["season"],
            "missing": item["missing"],
            "ttd_subscription": "existing" if tmdb_id in existing_tmdb else "missing",
            "searches": [],
            # v1.0.10：下次检查，海报卡与详情卡共用；TTD 订阅里没有则为空。
            "next_check": next_check_by_tmdb.get(tmdb_id) or "",
        }
        need_create = tmdb_id not in existing_tmdb
        if need_create and action == "backfill":
            if dry_run:
                detail["ttd_subscription"] = "planned"
                result["ttd_subscriptions_planned"] += 1
                print("试运行：计划为《%s》(TMDB %d) 新建 TTD 订阅"
                      % (item["title"], tmdb_id))
            else:
                body = {
                    "tmdb_id": tmdb_id,
                    "media_type": "tv",
                    "entity_type": "tv",
                    "source": "tmdb",
                    "external_id": str(tmdb_id),
                    "title": item["title"],
                    "target_provider": target_provider,
                    "interval_minutes": 360,
                    "enabled": True,
                    "rules": [{"target_provider": target_provider,
                               "max_points": max_points,
                               "enabled": True}],
                }
                status, payload, is_503 = _http(
                    "POST", ttd_base + "/api/media/subscriptions",
                    token=ttd_token, token_style="bearer", body=body)
                if is_503:
                    detail["ttd_subscription"] = "unknown_503"
                    result["unknown_503"].append(
                        "《%s》(TMDB %d) 创建订阅遇 503 session_persistence_failed，"
                        "结果未知：请先到 TTD 网页核对是否已创建，确认未创建再补跑"
                        % (item["title"], tmdb_id))
                    print("警告：创建订阅 503，结果未知：%s" % item["title"])
                elif status in (200, 201):
                    detail["ttd_subscription"] = "created"
                    result["ttd_subscriptions_created"] += 1
                    existing_tmdb.add(tmdb_id)
                    print("已为《%s》(TMDB %d) 创建 TTD 订阅"
                          % (item["title"], tmdb_id))
                else:
                    detail["ttd_subscription"] = "failed"
                    result["failures"].append(
                        "《%s》(TMDB %d) 创建订阅失败，HTTP %s：%s"
                        % (item["title"], tmdb_id, status, str(payload)[:200]))
                    print("创建订阅失败：%s HTTP %s" % (item["title"], status))
        elif need_create:
            # reconcile 动作：只汇报，不创建
            result["ttd_subscriptions_planned"] += 1

        # 搜索缺集（仅 backfill；reconcile 只汇报）
        if action == "backfill":
            for ep in item["missing"]:
                if searches_used >= max_items:
                    detail.setdefault("truncated", True)
                    result["notes"].append(
                        "《%s》仍有未搜索的缺集（已达批量上限 %d），下次运行继续"
                        % (item["title"], max_items))
                    break
                search_body = {
                    "title": item["title"],
                    "tmdb_id": tmdb_id,
                    "media_type": "tv",
                    "season": item["season"],
                    "episode": ep,
                    "preferences": {"max_points": max_points},
                }
                if item["year"]:
                    search_body["year"] = item["year"]
                if sources_override:
                    search_body["sources"] = sources_override
                if dry_run:
                    detail["searches"].append(
                        {"episode": ep, "status": "planned", "candidates": None})
                    result["searches_planned"] += 1
                    searches_used += 1
                    continue
                status, payload, is_503 = _http(
                    "POST", ttd_base + "/api/media/resources/search",
                    token=ttd_token, token_style="bearer", body=search_body)
                searches_used += 1
                if is_503:
                    detail["searches"].append(
                        {"episode": ep, "status": "unknown_503", "candidates": None})
                    result["unknown_503"].append(
                        "《%s》S%02dE%02d 搜索遇 503 session_persistence_failed，"
                        "结果未知，下次运行会重试"
                        % (item["title"], item["season"], ep))
                    continue
                if status != 200:
                    detail["searches"].append(
                        {"episode": ep, "status": "failed_http_%s" % status,
                         "candidates": None})
                    result["failures"].append(
                        "《%s》S%02dE%02d 搜索失败，HTTP %s：%s"
                        % (item["title"], item["season"], ep, status,
                           str(payload)[:200]))
                    continue
                cands = _as_list(payload)
                result["searches_done"] += 1
                result["candidates_found"] += len(cands)
                detail["searches"].append(
                    {"episode": ep, "status": "ok", "candidates": len(cands)})
                print("《%s》S%02dE%02d 搜索完成，候选 %d 个"
                      % (item["title"], item["season"], ep, len(cands)))
        result["details"].append(detail)

    if action == "reconcile":
        result["notes"].append(
            "对账模式：未创建任何订阅、未调用任何搜索；"
            "切到「批量补搜」才会建订阅并搜索（dry_run 开启时仍只汇报）。")
    if dry_run and action == "backfill":
        result["notes"].append(
            "试运行：以上创建与搜索均为计划，未实际执行；"
            "确认无误后关闭 dry_run 再跑一次。")
    result["notes"].append(
        "资源源策略：%s；HDHive 积分上限 %d，超阈值跳过。"
        % (result["sources_policy"], max_points))
    result["notes"].append(
        "本插件不自动转存；候选资源请在 TTD 网页订阅候选里确认后转存，"
        "或等 TTD 订阅按 interval 检查自动处理。")

    # v1.0.7：未纳入监控按缺集倒序排；口径说明进 notes，避免“计划新建 0 条”
    # 被误读为“全部已覆盖”。
    result["not_monitored"].sort(
        key=lambda e: (-(e.get("missing_eps") or 0), e.get("title") or ""))
    if result["not_monitored"]:
        _nm = result["not_monitored"]
        _paused = sum(1 for e in _nm if e.get("state") == "S")
        _pending = sum(1 for e in _nm if e.get("state") == "P")
        _movies = sum(1 for e in _nm if e.get("media_type") == "电影")
        result["notes"].append(
            "另有 %d 条未纳入监控（已暂停 %d、待定 %d、电影 %d），只汇报、不新建：%s"
            % (len(_nm), _paused, _pending, _movies,
               "；".join("《%s》%s" % (e.get("title"), e.get("reason")) for e in _nm)))
    else:
        if not result.get("linked_disabled"):
            result["notes"].append("全部 MP 订阅均已纳入监控，无未联动项。")
    if result.get("linked_disabled"):
        result["notes"].append(
            "已有停用态 TTD 订阅 %d 条（不检查，恢复 R 后自动启用）：%s"
            % (len(result["linked_disabled"]),
               "；".join("《%s》" % e.get("title") for e in result["linked_disabled"])))

    # 落盘本次运行台账（不含任何令牌）；落盘前先拼入今日实花与洗版汇总，
    # 再拼入一句话摘要与 ui（显示用附加段）
    _attach_daily_extras(result, data_dir)
    _attach_ui(result, data_dir, posters)
    try:
        ledger = dict(result)
        ledger["run_at_local"] = time.strftime("%Y-%m-%d %H:%M:%S")
        (data_dir / "last-run.json").write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as e:
        result["notes"].append("台账写入失败（不影响本次结果）：%s" % e)

    print("[4/4] 完成：缺集 %d 集，TTD 新建 %d / 计划 %d，搜索 %d 次，候选 %d 个，"
          "失败 %d 项，未知 503 共 %d 项"
          % (result["missing_episodes_total"],
             result["ttd_subscriptions_created"],
             result["ttd_subscriptions_planned"],
             result["searches_done"], result["candidates_found"],
             len(result["failures"]), len(result["unknown_503"])))
    return result
