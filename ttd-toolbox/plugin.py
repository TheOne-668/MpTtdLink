# -*- coding: utf-8 -*-
"""
MP <-> TgtoDrive 联动工具箱插件（兜底 / 批量侧）

作用：对账 MP 订阅的缺集情况，与 TgtoDrive 媒体订阅比对，
缺失的在 TTD 创建订阅，并对缺集调用 TTD 资源搜索找候选。
本插件只做「对账 + 建订阅 + 搜索候选」，不自动转存；
转存仍由 TTD 订阅检查流程或人工在 TTD 网页确认后执行。

运行环境：插件以独立子进程运行在 TgtoDrive 容器内（host 网络），
因此默认用 http://127.0.0.1:12366 访问 TTD、http://127.0.0.1:3001 访问 MP。
注意：同机部署请用 127.0.0.1，不要把地址改成局域网 IP；
MP 容器内访问宿主机服务时可用 host.docker.internal（视部署而定）。

「检查到期订阅」（action=run_due，2026-12-05 新增）：
  TTD 本身没有内置的媒体订阅定时调度器（5 分钟主循环不覆盖订阅检查，
  2026-12-04 建联动以来 9 次运行全是 manual，4 条订阅一度过期 2.3–4.8 小时）。
  本动作调用 POST /api/media/subscriptions/run-due，一次检查全部已到期的
  订阅（服务端按各订阅 interval_minutes 与 next_check_at 判定，未到期的
  不动）。dry_run 仅供开发自测（参数直传），表单已撤下该开关；正常运行为真实执行。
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

import html as _html
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PLUGIN_MANIFEST = {
    "schema_version": 1,
    "id": "mp-ttd-link-toolbox",
    "name": "MP-TTD 联动工具箱",
    "version": "2.3.8",
    "description": "每天自动对账 MoviePilot 与 TgtoDrive 的追剧缺集：汇报缺哪些集、今日积分与洗版；对账/补搜不自动转存；Re0 解锁 gate 仅对确实缺集的包自动解锁转存并补发汇总通知。",
    "author": "TheOne-668",
    "timeout": 900,
    "ui": {
        "layout": "stack",
        "width": "wide",
        "components": [
            {"type": "alert", "text": "⚠️ 未同步/未配置时请到 MoviePilot 的 MpTtdLink 插件配置页填写，配置将自动同步到此处；本页地址/令牌只读展示、修改无效。已同步时运行「同步配置」可看同步时间与连通状态；同步失效请回 MP 侧检查 MpTtdLink 配置与同步开关。定时计划各自使用独立参数，修改表单不影响定时任务。Re0 解锁阈值自动跟随 TTD 侧「REO 频道积分阈值」，此处无需设置。", "style": {"tone": "warning"}},
            {"type": "tabs", "children": [
                {"type": "group", "label": "常用", "children": [
                    {"type": "grid", "columns": 2, "children": [
                        {"type": "field", "name": "action"},
                        {"type": "field", "name": "max_items"},
                        {"type": "field", "name": "tmdb_ids"},
                    ]},
                ]},
                {"type": "group", "label": "令牌与地址（只读·MP 同步）", "children": [
                    {"type": "grid", "columns": 2, "children": [
                        {"type": "field", "name": "ttd_token"},
                        {"type": "field", "name": "mp_token"},
                        {"type": "field", "name": "ttd_base_url"},
                        {"type": "field", "name": "mp_base_url"},
                    ]},
                ]},
                {"type": "group", "label": "高级", "children": [
                    {"type": "grid", "columns": 2, "children": [
                        {"type": "field", "name": "target_provider"},
                        {"type": "field", "name": "max_points"},
                        {"type": "field", "name": "sources_override"},
                        {"type": "field", "name": "re0_gate_enabled"},
                    ]},
                ]},
            ]},
        ],
    },
    "inputs": [
        {"name": "action", "label": "执行动作", "type": "select", "default": "reconcile",
         "options": [{"label": "只对账：看看缺哪些集（什么都不改）", "value": "reconcile"},
                     {"label": "补搜缺集：建缺失订阅再逐集搜索", "value": "backfill"},
                     {"label": "检查到期的订阅：只查轮到检查的", "value": "run_due"},
                     {"label": "Re0 解锁：按缺集转存 Re0 新帖", "value": "re0_gate"},
                     {"label": "自检：检查并修复 TTD 详情深链补丁", "value": "deeplink_guard"},
                     {"label": "自检：检查插件四处副本是否一致", "value": "sync_guard"},
                     {"label": "同步配置：从 MP 拉取（只读展示状态）", "value": "sync_config"}],
         "help": "对账不改任何数据；补搜仅建订阅和搜候选，不自动扣分转存。"},
        {"name": "max_items", "label": "一次最多搜几集", "type": "number", "default": 20, "min": 1, "max": 500,
         "help": "按集计算单轮上限（1–500），超出部分留待下次继续。真实约束是整轮 900 秒超时。"},
        {"name": "tmdb_ids", "label": "只查这几部剧（可选）", "type": "text", "default": "",
         "placeholder": "例如：281233（多个用逗号分隔，留空查全部）",
         "help": "填入 TMDB 编号（支持英文/中文逗号分隔），留空即查全部缺集剧目。"},
        {"name": "ttd_base_url", "label": "TgtoDrive 地址（只读·MP 同步）", "type": "text", "default": "http://127.0.0.1:12366",
         "disabled": True, "help": "由 MP 的 MpTtdLink 配置同步派生，此处只显示不能修改。"},
        {"name": "ttd_token", "label": "TgtoDrive 令牌（只读·MP 同步）", "type": "password", "default": "",
         "readonly": True, "help": "在 MP 的 MpTtdLink 配置页填写；此处默认掩码，点眼睛可查看同步令牌，不能修改。"},
        {"name": "mp_base_url", "label": "MoviePilot 地址（只读·MP 同步）", "type": "text", "default": "http://127.0.0.1:3001",
         "disabled": True, "help": "由 MP 同步派生，此处只显示不能修改。"},
        {"name": "mp_token", "label": "MoviePilot 令牌（只读·私有凭据）", "type": "password", "default": "",
         "readonly": True, "help": "默认掩码，点眼睛可查看；不能修改，轮换后更新私有凭据文件。"},
        {"name": "target_provider", "label": "新订阅目标网盘（只读·MP 同步）", "type": "text", "default": "115",
         "disabled": True, "help": "由 MP 资源类型多选派生（目前只走 115，123/光鸭接口保留），此处只显示不能修改。"},
        {"name": "max_points", "label": "单条最高积分", "type": "number", "default": 10, "min": 0, "max": 10,
         "help": "单条解锁上限（0–10 分），每日总上限 100 分。"},
        {"name": "sources_override", "label": "限定资源源（只读·MP 同步）", "type": "text", "default": "",
         "placeholder": "留空按系统设置；如：115,123,guangya", "disabled": True,
         "help": "与 MP 资源类型统一口径同步，留空=TTD 影视发现默认源，此处只显示不能修改。"},
        {"name": "re0_gate_enabled", "label": "启用 Re0 解锁 gate", "type": "boolean", "default": True,
         "help": "关闭后定时监控空跑，不拉取频道新帖。"},
    ],
}

# ---- 常量 ----
TIMEOUT = 20          # 单次 HTTP 超时（秒）
# v2.3.1：整轮 900 秒硬超时前的软预算。到点即停止搜索、正常收尾写账本，
# 避免跑到一半被框架掐断导致本轮结果全丢。
RUN_SOFT_BUDGET = 780
MAX_RETRIES = 3       # 连接失败/超时的重试次数
RETRY_BACKOFF = [2, 5, 10]  # 重试间隔（秒），覆盖 TTD 03:30 短暂重启
DEFAULT_POINTS = 10
# HDHive 每日实际花费上限（与外部 hdhive-daily-cap.py 的熔断一致；只作显示，不改它）
DAILY_POINTS_CAP = 100

# ---- Re0 解锁 gate（v1.0.9）----
RE0_CHANNEL = (os.environ.get("RE0_CHANNEL") or "oneonefivewpfx").strip() or "oneonefivewpfx"
RE0_CHANNEL_URL = "https://telegram.me/s/" + RE0_CHANNEL
RE0_STATE_FILE = "re0_gate_state.json"
RE0_MAX_PAGES = 3          # 一轮最多向前翻 3 页找新帖
RE0_DEFAULT_MAX_POINTS = 4  # 仅作兜底：TTD 侧「REO 频道积分阈值」读不到时用，正常每轮实时读 TTD 设置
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


def _mp_get(mp_base, mp_token, path, timeout=TIMEOUT, retries=MAX_RETRIES):
    """请求 MoviePilot GET 接口，自动处理 X-API-KEY 401 回退到 ?token= 查询参数。"""
    url = mp_base.rstrip("/") + path
    status, payload, is_503 = _http("GET", url, token=mp_token, token_style="x-api-key",
                                    timeout=timeout, retries=retries)
    if status == 401 and mp_token:
        sep = "&" if "?" in url else "?"
        status, payload, is_503 = _http(
            "GET", url + sep + "token=" + urllib.parse.quote(str(mp_token)),
            timeout=timeout, retries=retries)
    return status, payload, is_503


def _as_list(payload):
    """把各式响应体归一成列表。"""
    if payload is None:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if payload.get("success") is False:
            return []
        for key in ("data", "items", "results", "subscriptions", "candidates", "list"):
            if isinstance(payload.get(key), list):
                return payload[key]
        # v1.0.13：search 接口返回 {"data": {"items": [...]}}，data 是 dict
        # 不是 list，上面一轮拿不到；再拆一层。之前 gate 与 backfill 的
        # 搜索都因此拿到 []（候选永远 0 个），属于潜 bug，本次一并修掉。
        inner = payload.get("data")
        if isinstance(inner, dict):
            for key in ("items", "results", "candidates", "list"):
                if isinstance(inner.get(key), list):
                    return inner[key]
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


def _fetch_tmdb_aired_map(mp_base, mp_token, tmdb_id, season, ep_group="", cache=None):
    """查询 MP 的 TMDB 分集播出日期（失败或无日期时返回 known=False 安全回退）。"""
    if cache is None:
        cache = {}
    key = (int(tmdb_id), int(season), str(ep_group or ""))
    if key in cache:
        return cache[key]
    path = "/api/v1/tmdb/%d/%d" % (int(tmdb_id), int(season))
    if ep_group:
        path += "?episode_group=" + urllib.parse.quote(str(ep_group))
    try:
        status, payload, _ = _mp_get(mp_base, mp_token, path, timeout=15, retries=1)
        eps = _as_list(payload) if status == 200 else []
    except Exception:
        eps = []
    today = time.strftime("%Y-%m-%d")
    air_dates = {}
    dated_aired = []
    has_date = False
    for ep in eps:
        if not isinstance(ep, dict):
            continue
        en = _as_int(ep.get("episode_number"))
        if en is None:
            continue
        ad = str(ep.get("air_date") or "").strip()[:10]
        if len(ad) == 10 and ad[4] == "-":
            has_date = True
            air_dates[en] = ad
            if ad <= today:
                dated_aired.append(en)
    if not has_date:
        info = {"known": False, "air_dates": {}, "max_aired": 0, "today": today}
    else:
        info = {"known": True, "air_dates": air_dates,
                "max_aired": max(dated_aired, default=0), "today": today}
    cache[key] = info
    return info


def _aired_split(start, total, have, aired_info=None):
    """把 {start..total} 按已播/未播与 note 拆为 (missing_list, unaired_list)。"""
    known = bool(aired_info and aired_info.get("known"))
    air_dates = (aired_info or {}).get("air_dates") or {}
    max_aired = _as_int((aired_info or {}).get("max_aired"), 0) or 0
    today = str((aired_info or {}).get("today") or "")
    missing = []
    unaired = []
    for ep in range(start, total + 1):
        if ep in have:
            continue
        if not known:
            missing.append(ep)
            continue
        d = air_dates.get(ep, "")
        is_aired = (d <= today) if d else (max_aired > 0 and ep <= max_aired)
        if is_aired:
            missing.append(ep)
        else:
            unaired.append(ep)
    return missing, unaired


def _mp_missing(sub, aired_info=None):
    """返回 (is_tv, missing_episodes, season, reason)。

    只处理 R 状态（订阅中）的剧集；电影无集号概念，跳过。
    传入 aired_info 时仅统计已播缺集；未传时（如 re0_gate）按全范围检查。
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
    missing, _unaired = _aired_split(start, total, have, aired_info)
    return True, missing, season, ""


def _missing_for(sub, aired_info=None):
    """不分状态算某部剧的缺集（供未纳入监控清单用；_mp_missing 只认 R）。"""
    total = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
    if total <= 0:
        return None
    start = _as_int(sub.get("start_episode", sub.get("start")), 1) or 1
    have = _parse_note(sub.get("note"))
    missing, _unaired = _aired_split(start, total, have, aired_info)
    return missing


def _classify_not_monitored(sub, tmdb_id, reason, aired_info=None):
    """未纳入监控的 MP 订阅：非 R 状态或电影（v1.0.7）。"""
    state = str(sub.get("state", "")).strip()
    media_type = str(sub.get("type", "")).strip()
    title = str(sub.get("name", "") or "").strip() or ("TMDB %d" % tmdb_id)
    is_movie = media_type in ("电影", "movie", "Movie")
    if is_movie:
        reason = "电影，没有缺集概念"
    missing = None
    if not is_movie:
        missing = _missing_for(sub, aired_info)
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


def _atomic_write_json(path, data):
    """原子写 JSON 文件，失败抛 OSError。"""
    tmp = Path(path).with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _write_ledger(data_dir, result, posters=None):
    """落盘本次运行台账（不含任何令牌）；失败只记 notes。

    落盘前先拼入今日实花积分与今日洗版汇总（显示用附加段），
    再拼入一句话摘要与 ui（显示用附加段）。同时按 action 单独保存
    last-run-<action>.json，避免高频定时任务冲掉对账/补搜快照。
    """
    _attach_daily_extras(result, data_dir)
    _attach_ui(result, data_dir, posters)
    try:
        ledger = dict(result)
        ledger["run_at_local"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _atomic_write_json(Path(data_dir) / "last-run.json", ledger)
        act = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(result.get("action") or "").strip())
        if act:
            _atomic_write_json(Path(data_dir) / ("last-run-%s.json" % act), ledger)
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


def _read_re0_gate_spent_today(data_dir):
    """读取 Re0 解锁 gate 当日已花积分与明细（容错只读）。"""
    today = time.strftime("%Y-%m-%d")
    state = _re0_load_state(data_dir)
    spent = state.get("spent_today") or {}
    if str(spent.get("date") or "") != today:
        return 0, []
    pts = _as_int(spent.get("points"), 0) or 0
    recs = []
    for r in spent.get("records") or []:
        if not isinstance(r, dict):
            continue
        r_pts = _as_int(r.get("points"), 0) or 0
        if r_pts > 0:
            recs.append({
                "time": str(r.get("at") or ""),
                "title": str(r.get("title") or "Re0 监控"),
                "transferred_count": _as_int(r.get("eps_count"), 1) or 1,
                "points": r_pts,
                "source": "Re0 监控",
                "eps_text": str(r.get("eps_text") or ""),
            })
    return pts, recs


def _read_hdhive_ledger(data_dir):
    """读今日 HDHive 积分台账，并合并 Re0 解锁 gate 当日实花。

    返回：{available, date, total, sub_total, gate_total, limit, enforced, notified,
           paid: [{time, title, transferred_count, points, source}], paid_total}。
    若熔断台账已由 hdhive-daily-cap.py 写入 gate_points，则对 gate_points 与实时
    re0_gate_state 取 max（避免重复累计或 30 分钟内滞后）。
    """
    result = {"available": False, "date": "", "total": 0, "sub_total": 0, "gate_total": 0,
              "limit": DAILY_POINTS_CAP, "enforced": False, "notified": False,
              "paid": [], "paid_total": 0}
    gate_pts_live, gate_recs_live = _read_re0_gate_spent_today(data_dir)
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
    result["enforced"] = bool(raw.get("enforced"))
    result["notified"] = bool(raw.get("notified"))
    paid = []
    sub_total = 0
    for tr in raw.get("transfers") or []:
        if not isinstance(tr, dict):
            continue
        pts = _as_int(tr.get("points"), 0) or 0
        sub_total += pts
        if pts > 0:
            paid.append({"time": str(tr.get("time") or ""),
                         "title": str(tr.get("title") or ""),
                         "transferred_count": _as_int(tr.get("transferred_count"), 0) or 0,
                         "points": pts,
                         "source": "媒体订阅"})
    # 兼容新旧 hdhive-daily-ledger.json：新版带 sub_total/gate_points，旧版只有 total=订阅合计
    if "sub_total" in raw:
        sub_total = _as_int(raw.get("sub_total"), sub_total) or 0
    ledger_gate_pts = _as_int(raw.get("gate_points"), 0) or 0
    gate_total = max(ledger_gate_pts, gate_pts_live)
    gate_recs = gate_recs_live
    if not gate_recs and ledger_gate_pts > 0:
        for gr in raw.get("gate_records") or []:
            if isinstance(gr, dict) and (_as_int(gr.get("points"), 0) or 0) > 0:
                gate_recs.append({
                    "time": str(gr.get("at") or ""),
                    "title": str(gr.get("title") or "Re0 监控"),
                    "transferred_count": _as_int(gr.get("eps_count"), 1) or 1,
                    "points": _as_int(gr.get("points"), 0) or 0,
                    "source": "Re0 监控",
                    "eps_text": str(gr.get("eps_text") or ""),
                })
        if not gate_recs:
            gate_recs = [{"time": "", "title": "Re0 解锁 gate 累计",
                          "transferred_count": 1, "points": gate_total, "source": "Re0 监控"}]
    paid.extend(gate_recs)
    result["sub_total"] = sub_total
    result["gate_total"] = gate_total
    result["total"] = sub_total + gate_total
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
    """读最近转存记录：合并 media_discovery.db（主动订阅）与 re0_gate_state.json（监控订阅），取最新 8 条。"""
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
    combined = []
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
        try:
            rows = con.execute(
                "SELECT m.title, m.transferred_at, m.candidate_json, COALESCE(r.trigger_type, '') "
                "FROM media_subscription_items m "
                "LEFT JOIN media_subscription_runs r ON m.run_id = r.id "
                "WHERE m.status='transferred' AND m.transferred_at IS NOT NULL "
                "ORDER BY m.transferred_at DESC LIMIT 12").fetchall()
            for title, tat, cj, trig in rows:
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
                ts = _parse_iso(tat) or 0
                at = (time.strftime("%m-%d %H:%M", time.localtime(ts))
                      if ts else str(tat or ""))
                src = str(cand.get("source") or "").strip().lower()
                site = {"hdhive": "Re0", "re0": "Re0",
                        "guanying": "观影", "seedhub": "SeedHub"}.get(src, src)
                t_low = str(trig or "").strip().lower()
                if t_low == "scheduled":
                    prefix = "主动订阅·定时"
                elif t_low == "manual":
                    prefix = "主动订阅·手动"
                else:
                    prefix = "主动订阅"
                source = "%s（%s）" % (prefix, site) if site else prefix
                if not cand.get("points_known", True):
                    points_text = "未知"
                elif cand.get("is_unlocked"):
                    points_text = "0 分（已解锁）"
                else:
                    points_text = "%d 分" % (_as_int(cand.get("unlock_points"), 0) or 0)
                combined.append((ts, {
                    "title": str(title or ""), "eps": eps_text, "at": at,
                    "source": source, "points": points_text, "status": "已转存",
                }))
            result["available"] = True
        finally:
            con.close()
    except Exception as e:  # noqa: BLE001 - 显示用附加段，读失败只记原因
        result["reason"] = "订阅库读取失败：%s" % e
        return result

    # 合并 Re0 gate 监控订阅的最近转存记录（spent_today.records）
    try:
        gate_path = Path(data_dir) / RE0_STATE_FILE
        if gate_path.exists():
            st = json.loads(gate_path.read_text(encoding="utf-8"))
            spent = st.get("spent_today") or {}
            s_date = str(spent.get("date") or "")
            for rec in spent.get("records") or []:
                if not isinstance(rec, dict):
                    continue
                at_hm = str(rec.get("at") or "00:00")
                full_dt = ("%s %s:00" % (s_date, at_hm)) if (len(s_date) == 10 and len(at_hm) == 5) else ""
                try:
                    ts = time.mktime(time.strptime(full_dt, "%Y-%m-%d %H:%M:%S")) if full_dt else 0
                except ValueError:
                    ts = 0
                pts = _as_int(rec.get("points"), 0) or 0
                free = bool(rec.get("free"))
                ep_s = str(rec.get("eps_text") or "")
                s_num = _as_int(rec.get("season"), 1) or 1
                combined.append((ts, {
                    "title": str(rec.get("title") or ""),
                    "eps": ("S%02d%s" % (s_num, ep_s)) if ep_s else "整包",
                    "at": ("%s %s" % (s_date[5:], at_hm)) if len(s_date) == 10 else at_hm,
                    "source": "监控订阅（Re0 频道）",
                    "points": "0 分（已解锁/免费）" if (free or pts == 0) else ("%d 分" % pts),
                    "status": "已转存",
                }))
    except Exception:
        pass

    combined.sort(key=lambda item: item[0], reverse=True)
    result["rows"] = [r for _, r in combined[:8]]
    return result


def _re0_user_points():
    """读取 Re0 账户积分余额快照（/app/db/re0/user_info.json）。只读，失败返回不可读。"""
    out = {"available": False, "points": None, "fetched_at": ""}
    candidates = [Path("/app/db/re0/user_info.json"), Path("/app/re0/user_info.json")]
    p = next((c for c in candidates if c.exists()), None)
    if p is None:
        out["reason"] = "找不到 user_info.json"
        return out
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        user = raw.get("user") if isinstance(raw, dict) else None
        pts = _as_int((user or {}).get("points")) if isinstance(user, dict) else None
        if pts is None:
            out["reason"] = "user.points 缺失"
            return out
        ts = _parse_iso(raw.get("fetched_at"))
        fetched = time.strftime("%m-%d %H:%M", time.localtime(ts)) if ts else ""
        out["available"] = True
        out["points"] = pts
        out["fetched_at"] = fetched
    except (OSError, ValueError) as e:
        out["reason"] = "读取失败：%s" % e
    return out


def _attach_daily_extras(result, data_dir):
    """把“今日实际花费 + 今日洗版汇总 + Re0 余额快照”拼进运行结果（显示用，不改逻辑）。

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
    try:
        bal = _re0_user_points()
    except Exception as e:  # noqa: BLE001
        bal = {"available": False, "points": None, "reason": "读取异常：%s" % e}
    result["hdhive_today"] = ledger
    result["wash_today"] = wash
    result["re0_balance"] = bal
    try:
        result["recent_transfers"] = _read_recent_transfers(data_dir)
    except Exception as e:  # noqa: BLE001
        result["recent_transfers"] = {"available": False,
                                      "reason": "最近转存读取异常：%s" % e}
    notes = result.setdefault("notes", [])
    if ledger.get("available"):
        notes.append("HDHive 今日实际花费 %d/%d 分（订阅 %d 分 + Re0 监控 %d 分，共 %d 笔付费转存）%s"
                     % (ledger["total"], ledger["limit"],
                        ledger.get("sub_total", 0), ledger.get("gate_total", 0),
                        len(ledger["paid"]),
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
            m_step = re.match(r"^(\d+)(?:-\d+)?/(\d+)$", minute)
            if m_step and hour == "*":
                return "每 %s 分钟（第 %s 分起）" % (m_step.group(2), m_step.group(1).zfill(2))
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
        dry = bool(params.get("dry_run", False))
        if action == "run_due":
            action_text = "到期检查" + ("（试运行）" if dry else "（正式）")
        elif action == "backfill":
            action_text = "补搜缺集" + ("（试运行）" if dry else "（正式）")
        elif action == "re0_gate":
            action_text = "Re0 解锁" + ("（试运行）" if dry else "（正式）")
        else:
            action_text = "只对账"
        status = str(p.get("last_status") or p.get("last_job_status") or "")
        status_text = {"success": "成功", "failed": "失败", "error": "失败",
                       "skipped": "已跳过", "queued": "排队中", "running": "运行中",
                       "cancelled": "已取消", "timeout": "超时",
                       "interrupted": "已中断"}.get(status, status or "尚未执行")
        plans.append({
            "name": str(p.get("name") or "未命名计划"),
            "cron_text": _cron_text(str(p.get("cron") or "")),
            "enabled": bool(p.get("enabled")),
            "action_text": action_text,
            "last_run_text": _fmt_trigger(p),
            "last_status_raw": status,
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
    bal = result.get("re0_balance") or {}
    points = ""
    if ledger.get("available"):
        points = "；今日已花 %d/%d 分" % (_as_int(ledger.get("total"), 0) or 0,
                                        _as_int(ledger.get("limit"), 100) or 100)
    wash_s = ""
    if wash.get("available"):
        wash_s = "，今日洗版 %d 条" % (_as_int(wash.get("total"), 0) or 0)
    bal_s = ""
    if bal.get("available") and bal.get("points") is not None:
        bal_s = "，Re0 余额 %d 分" % (_as_int(bal.get("points"), 0) or 0)
    if action == "re0_gate":
        if not result.get("gate_enabled", True):
            base = "Re0 解锁 gate 开关已关，本轮空跑%s%s。" % (points, bal_s)
        else:
            cb = result.get("gate_cursor_before")
            ca = result.get("gate_cursor_after")
            cur_s = ("游标 %s→%s" % (cb, ca)) if (cb is not None and ca is not None and cb != ca) else ("游标 %s" % (ca if ca is not None else "未播种"))
            verb = "Re0 监控试运行完成" if dry_run else "Re0 监控完成"
            skipped = sum(1 for d in (result.get("gate_decisions") or [])
                          if isinstance(d, dict) and d.get("decision") == "skip")
            base = "%s：新帖 %d 条，转存 %d 包（%d 集，花 %d 分），跳过 %d 条，%s%s%s。" % (
                verb,
                _as_int(result.get("gate_posts_new"), 0) or 0,
                _as_int(result.get("gate_transferred_packs"), 0) or 0,
                _as_int(result.get("gate_eps_transferred"), 0) or 0,
                _as_int(result.get("gate_points_spent"), 0) or 0,
                skipped, cur_s, points, bal_s)
    elif action == "run_due":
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
        unaired_tot = _as_int(result.get("unaired_episodes_total"), 0) or 0
        unaired_s = ("（另有 %d 集未播已排除）" % unaired_tot) if unaired_tot else ""
        base = "%s：MoviePilot 在追 %d 部剧，其中 %d 部已播缺 %d 集%s；TTD 已有 %d 个订阅%s%s。" % (
            verb,
            _as_int(result.get("mp_tv_active"), 0) or 0,
            _as_int(result.get("mp_with_missing"), 0) or 0,
            _as_int(result.get("missing_episodes_total"), 0) or 0,
            unaired_s,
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
    """今日关键数字：4 张语义化大数字卡（统一展示今日合并积分与 Re0 余额快照）。"""
    ledger = result.get("hdhive_today") or {}
    wash = result.get("wash_today") or {}
    bal = result.get("re0_balance") or {}
    if ledger.get("available"):
        total_pts = _as_int(ledger.get("total"), 0) or 0
        limit_pts = _as_int(ledger.get("limit"), DAILY_POINTS_CAP) or DAILY_POINTS_CAP
        points_big = "%d/%d 分" % (total_pts, limit_pts)
        sub_t = _as_int(ledger.get("sub_total"), 0) or 0
        gate_t = _as_int(ledger.get("gate_total"), 0) or 0
        points_small = "订阅 %d 分 + Re0 监控 %d 分" % (sub_t, gate_t)
        if ledger.get("enforced") or total_pts >= limit_pts:
            points_tone = "danger"
        elif total_pts >= int(limit_pts * 0.8):
            points_tone = "warning"
        else:
            points_tone = "success"
    else:
        points_big = "读不到"
        points_small = "今日花费不可读"
        points_tone = "muted"

    if wash.get("available"):
        wash_big = "%d 条" % (_as_int(wash.get("total"), 0) or 0)
        wash_small = "今日洗版（旧资源被更好的替换）"
        wash_tone = "primary" if (_as_int(wash.get("total"), 0) or 0) > 0 else "default"
    else:
        wash_big = "读不到"
        wash_small = "今日洗版不可读"
        wash_tone = "muted"

    if bal.get("available") and bal.get("points") is not None:
        bal_big = "%d 分" % (_as_int(bal.get("points"), 0) or 0)
        bal_small = "账户快照（%s）" % (bal.get("fetched_at") or "时间未知")
        bal_tone = "primary"
    else:
        bal_big = "读不到"
        bal_small = bal.get("reason") or "Re0 余额不可读"
        bal_tone = "muted"

    action = str(result.get("action") or "")
    if action == "re0_gate":
        cb = result.get("gate_cursor_before")
        ca = result.get("gate_cursor_after")
        cur_txt = ("%s→%s" % (cb, ca)) if (cb is not None and ca is not None) else "未播种"
        new_cnt = _as_int(result.get("gate_posts_new"), 0) or 0
        packs_cnt = _as_int(result.get("gate_transferred_packs"), 0) or 0
        eps_cnt = _as_int(result.get("gate_eps_transferred"), 0) or 0
        spent_pts = _as_int(result.get("gate_points_spent"), 0) or 0
        cards = [
            ("本轮转存", "%d 包" % packs_cnt,
             "共 %d 集 · 本次花 %d 分" % (eps_cnt, spent_pts),
             "success" if packs_cnt > 0 else "primary", "soft"),
            ("本轮新帖", "%d 条" % new_cnt,
             "频道 %s · 游标 %s" % (result.get("gate_channel") or RE0_CHANNEL, cur_txt),
             "primary" if new_cnt > 0 else "muted", None),
            ("今日积分", points_big, points_small, points_tone, None),
            ("Re0 余额", bal_big, bal_small, bal_tone, None),
        ]
    elif action == "run_due":
        due_cnt = _as_int(result.get("due_count"), 0) or 0
        checked_cnt = _as_int(result.get("checked_count"), 0) or 0
        trans_cnt = _as_int(result.get("transferred_total"), 0) or 0
        cards = [
            ("到期检查", "%d / %d 条" % (checked_cnt, due_cnt),
             "共 %d 个订阅 · 候选 %d 个" % (
                 _as_int(result.get("ttd_subscriptions_total"), 0) or 0,
                 _as_int(result.get("resource_total"), 0) or 0),
             "primary" if due_cnt > 0 else "success", "soft"),
            ("本次转存", "%d 条" % trans_cnt,
             "由 TTD 订阅检查流程转存",
             "success" if trans_cnt > 0 else "muted", None),
            ("今日积分", points_big, points_small, points_tone, None),
            ("Re0 余额", bal_big, bal_small, bal_tone, None),
        ]
    else:
        miss_eps = _as_int(result.get("missing_episodes_total"), 0) or 0
        miss_shows = _as_int(result.get("mp_with_missing"), 0) or 0
        active_shows = _as_int(result.get("mp_tv_active"), 0) or 0
        unaired_tot = _as_int(result.get("unaired_episodes_total"), 0) or 0
        nm_count = len(result.get("not_monitored") or [])
        miss_tone = "danger" if miss_eps >= 100 else ("warning" if miss_eps > 0 else "success")
        sub_line = (
            ("%d 部缺集 · 在追 %d 部" % (miss_shows, active_shows))
            if miss_eps else ("在追 %d 部已播全齐" % active_shows)
        )
        if unaired_tot:
            sub_line += " · 待播 %d 集" % unaired_tot
        if nm_count:
            sub_line += "（另有 %d 条未纳入）" % nm_count
        cards = [
            ("已播缺集", "%d 集" % miss_eps, sub_line, miss_tone, "soft"),
            ("今日积分", points_big, points_small, points_tone, None),
            ("Re0 余额", bal_big, bal_small, bal_tone, None),
            ("今日洗版", wash_big, wash_small, wash_tone, None),
        ]
    out = []
    for label, big, small, tone, variant in cards:
        card_style = {}
        if variant:
            card_style["variant"] = variant
        if tone and tone != "default":
            card_style["tone"] = tone
        card = {
            "type": "card",
            "label": label,
            "children": [
                {"type": "text", "text": big,
                 "style": {"size": "large", "tone": tone or "default"}},
                {"type": "text", "text": small,
                 "style": {"tone": "muted", "size": "small"}},
            ],
        }
        if card_style:
            card["style"] = card_style
        out.append(card)
    return out


def _poster_card(detail, poster_url):
    """缺集海报墙的一张卡：有海报上图，无海报首字占位（只展示在追缺集剧目）。"""
    title = str(detail.get("title") or "")
    missing = detail.get("missing") or []
    status, _tone = _TTD_SUB_STATUS.get(
        str(detail.get("ttd_subscription") or ""), ("未知", "muted"))
    children = []
    if poster_url:
        children.append({"type": "image", "src": poster_url, "alt": title})
    else:
        children.append({"type": "text", "text": title[:1] or "？",
                         "style": {"size": "large", "tone": "muted",
                                   "align": "center"}})
    children.append({"type": "text", "text": title, "style": {"size": "large"}})
    children.append({"type": "badge",
                     "text": "缺 %d 集 · 第 %s 季 · %s" % (len(missing), detail.get("season") or 1, status),
                     "style": {"tone": "warning" if len(missing) < 20 else "danger",
                               "variant": "soft"}})
    children.append({"type": "text", "text": _missing_text(missing)})
    sub_parts = ["下次检查 %s" % (detail.get("next_check") or "—")]
    searches = [s for s in detail.get("searches") or [] if isinstance(s, dict)]
    if searches:
        ok = sum(1 for s in searches if s.get("status") == "ok")
        planned = sum(1 for s in searches if s.get("status") == "planned")
        total_c = sum(_as_int(s.get("candidates"), 0) or 0 for s in searches)
        s_txt = "已搜 %d 集（候选 %d）" % (ok, total_c)
        if planned:
            s_txt += " · 待搜 %d 集" % planned
        sub_parts.append(s_txt)
    children.append({"type": "text", "text": " · ".join(sub_parts),
                     "style": {"tone": "muted", "size": "small"}})
    return {"type": "card", "style": {"variant": "outline"}, "children": children}


def _build_tab_result(result, posters):
    """标签页 1：本次结果（统一海报墙 + 明细表 / Gate / 到期）。"""
    action = str(result.get("action") or "")
    children = []
    if action in ("reconcile", "backfill"):
        details = [d for d in result.get("details") or [] if isinstance(d, dict)]
        if not details:
            unaired_tot = _as_int(result.get("unaired_episodes_total"), 0) or 0
            children.append({"type": "alert",
                             "text": "当前在追剧集已播部分全部追齐%s，无缺集需要补搜。"
                                     % ("（另有 %d 集未播已排除）" % unaired_tot if unaired_tot else ""),
                             "style": {"tone": "success"}})
        else:
            top = sorted(details, key=lambda d: len(d.get("missing") or []),
                         reverse=True)[:_UI_MAX_POSTERS]
            wall = [_poster_card(d, posters["tmdb"].get(_as_int(d.get("tmdb_id"))))
                    for d in top]
            cols = min(max(len(wall), 1), 4)
            children.append({"type": "heading", "text": "在追已播缺集（%d 部）" % len(details)})
            children.append({"type": "grid", "columns": cols, "children": wall})

            rows = []
            for d in details[:_UI_MAX_TABLE_ROWS]:
                status, _tone = _TTD_SUB_STATUS.get(
                    str(d.get("ttd_subscription") or ""), ("未知", "muted"))
                rows.append([str(d.get("title") or ""),
                             "第 %s 季" % (d.get("season") or 1),
                             _missing_text(d.get("missing") or []),
                             status])
            children.append({"type": "table",
                             "label": "缺集明细（共 %d 部）" % len(details),
                             "headers": ["剧名", "季", "缺哪些集", "TTD 订阅"],
                             "rows": rows})
            if action == "reconcile":
                children.append({"type": "text",
                                 "text": "对账模式只看不写：未新建订阅、未触发资源搜索。",
                                 "style": {"tone": "muted", "size": "small"}})

        nm = [e for e in result.get("not_monitored") or [] if isinstance(e, dict)]
        ld = [e for e in result.get("linked_disabled") or [] if isinstance(e, dict)]
        children.append({"type": "divider"})
        children.append({"type": "heading", "text": "停用 / 未纳入监控清单"})
        if ld:
            children.append({"type": "alert",
                             "text": "停用态已关联 %d 条（不参与追更检查与海报展示，恢复 R 后自动启用）：%s"
                                     % (len(ld), "、".join(
                                         "《%s》" % e.get("title") for e in ld)),
                             "style": {"tone": "muted"}})
        if not nm and not ld:
            children.append({"type": "text",
                             "text": "全部 MP 订阅均已纳入监控，无停用或未联动项。",
                             "style": {"tone": "muted"}})
        elif nm:
            rows = []
            for e in nm[:_UI_MAX_TABLE_ROWS]:
                miss = e.get("missing_eps")
                rows.append([str(e.get("title") or ""),
                             str(e.get("state_text") or e.get("state") or ""),
                             str(e.get("media_type") or ""),
                             ("缺 %d 集" % miss) if miss else
                             ("—" if e.get("media_type") == "电影" else "无缺集"),
                             str(e.get("reason") or ""),
                             str(e.get("suggestion") or "")])
            children.append({"type": "table",
                             "label": "未纳入监控（共 %d 条，只汇报、不新建）" % len(nm),
                             "headers": ["订阅", "状态", "类型", "缺集", "原因", "建议"],
                             "rows": rows})

    elif action == "re0_gate":
        if not result.get("gate_enabled", True):
            children.append({"type": "alert",
                             "text": "Re0 解锁 gate 开关已关闭，本轮未拉取频道新帖。",
                             "style": {"tone": "warning"}})
        else:
            notify_info = result.get("gate_notify") or {}
            if notify_info.get("attempted"):
                if notify_info.get("sent"):
                    children.append({"type": "alert",
                                     "text": "已补发 Re0 监控汇总通知（积分三元组 %s）。"
                                             % (notify_info.get("triple") or "—"),
                                     "style": {"tone": "success"}})
                else:
                    children.append({"type": "alert",
                                     "text": "Re0 监控汇总通知未送达（不影响转存与游标）：%s"
                                             % (notify_info.get("reason") or "未知原因"),
                                     "style": {"tone": "warning"}})
            decisions = [d for d in (result.get("gate_decisions") or [])
                         if isinstance(d, dict)]
            if not decisions:
                children.append({"type": "alert",
                                 "text": "本轮没有需要处理的新帖，游标保持 %s。"
                                         % (result.get("gate_cursor_after")
                                            if result.get("gate_cursor_after") is not None else "—"),
                                 "style": {"tone": "muted"}})
            else:
                dec_map = {
                    "transferred": "已转存",
                    "plan": "试运行计划",
                    "skip": "跳过",
                    "failed": "失败",
                    "unknown_503": "结果未知(503)",
                }
                rows = []
                for d in decisions[:_UI_MAX_TABLE_ROWS]:
                    eps = d.get("episodes") or []
                    ep_s = _missing_text(eps).replace("缺 ", "") if eps else "—"
                    pts_v = _as_int(d.get("points"), 0) or 0
                    pts_s = ("%d 分" % pts_v) if pts_v else "0 分"
                    rows.append([
                        "#%s" % d.get("msg_id", ""),
                        str(d.get("title") or "未识别"),
                        ep_s,
                        pts_s,
                        dec_map.get(str(d.get("decision") or ""), str(d.get("decision") or "")),
                        str(d.get("reason") or ""),
                    ])
                children.append({"type": "table",
                                 "label": "本轮判断明细（共 %d 条）" % len(decisions),
                                 "headers": ["帖号", "剧名", "集数", "花费", "结论", "原因"],
                                 "rows": rows})
            children.append({"type": "text",
                             "text": "规则：Re0 仅在缺少该集时才解锁（不为洗版花积分）；"
                                     "单条上限 %d 分，与媒体订阅共享每日 %d 分上限。"
                                     % (_as_int(result.get("re0_max_points"), RE0_DEFAULT_MAX_POINTS)
                                        or RE0_DEFAULT_MAX_POINTS, DAILY_POINTS_CAP),
                             "style": {"tone": "muted", "size": "small"}})

    elif action == "run_due":
        due = result.get("due") or []
        runs = result.get("runs") or []
        if not due and not runs:
            children.append({"type": "alert",
                             "text": "本次没有到期的订阅，无需检查——说明各订阅都在按周期正常调度。",
                             "style": {"tone": "success"}})
        else:
            rows = []
            for r in runs[:_UI_MAX_TABLE_ROWS]:
                rows.append([str(r.get("title") or ""),
                             "成功" if r.get("success") else "失败",
                             "%d 个候选" % (_as_int(r.get("resource_count"), 0) or 0),
                             "转存 %d 条" % (_as_int(r.get("transferred_count"), 0) or 0)])
            if rows:
                children.append({"type": "table",
                                 "label": "本次检查（共 %d 条）" % len(rows),
                                 "headers": ["订阅", "结果", "候选资源", "转存"],
                                 "rows": rows})
            checked_ids = {str(r.get("subscription_id")) for r in runs}
            pending = [d for d in due
                       if str(d.get("subscription_id")) not in checked_ids]
            if pending:
                children.append({"type": "alert",
                                 "text": "以下 %d 条已到期但这次没出现在检查结果里，请到 TTD 网页核对：%s"
                                         % (len(pending), "、".join(
                                             str(d.get("title") or "")
                                             for d in pending[:5])),
                                 "style": {"tone": "warning"}})
    return children


def _build_tab_points_wash(result):
    """标签页 2：积分与洗版。"""
    children = []
    ledger = result.get("hdhive_today") or {}
    bal = result.get("re0_balance") or {}
    if bal.get("available") and bal.get("points") is not None:
        children.append({"type": "alert",
                         "text": "Re0 账户当前积分余额：%d 分（快照时间 %s）"
                                 % (_as_int(bal.get("points"), 0) or 0,
                                    bal.get("fetched_at") or "未知"),
                         "style": {"tone": "primary"}})
    else:
        children.append({"type": "alert",
                         "text": "Re0 账户积分余额暂不可读：%s" % (bal.get("reason") or "无快照"),
                         "style": {"tone": "muted"}})

    if ledger.get("available"):
        total = _as_int(ledger.get("total"), 0) or 0
        limit = _as_int(ledger.get("limit"), DAILY_POINTS_CAP) or DAILY_POINTS_CAP
        children.append({"type": "progress",
                         "label": "今日合并已花 %d / %d 分（订阅 %d + Re0 监控 %d）"
                                  % (total, limit,
                                     _as_int(ledger.get("sub_total"), 0) or 0,
                                     _as_int(ledger.get("gate_total"), 0) or 0),
                         "value": min(total, limit), "max": limit})
        if total == 0:
            children.append({"type": "text",
                             "text": "今日暂未花积分，进度条为空轨属于正常状态。",
                             "style": {"tone": "muted", "size": "small"}})
        children.append({"type": "text",
                         "text": "规则：HDHive 解锁积分单条上限 10 分（Re0 监控上限 4 分），超阈值自动跳过；每日总上限 100 分，触发后自动熔断次日恢复。",
                         "style": {"tone": "muted", "size": "small"}})
        paid = ledger.get("paid") or []
        if paid:
            rows = [[str(p.get("time") or ""),
                     str(p.get("source") or "媒体订阅"),
                     str(p.get("title") or ""),
                     ("%s（%d 集）" % (p.get("eps_text"), _as_int(p.get("transferred_count"), 0) or 0))
                     if p.get("eps_text")
                     else ("转存 %d 条" % (_as_int(p.get("transferred_count"), 0) or 0)),
                     "%d 分" % (_as_int(p.get("points"), 0) or 0)]
                    for p in paid[:_UI_MAX_TABLE_ROWS]]
            children.append({"type": "table",
                             "label": "今日花积分的转存（共 %d 笔）" % len(paid),
                             "headers": ["时间", "来源", "剧名", "转存", "花费"],
                             "rows": rows})
        else:
            children.append({"type": "text", "text": "今日暂无付费解锁明细。",
                             "style": {"tone": "muted"}})
        if ledger.get("enforced"):
            children.append({"type": "alert",
                             "text": "今日已触发熔断：花超 100 分后自动停掉付费转存，次日自动恢复。",
                             "style": {"tone": "danger"}})
    else:
        children.append({"type": "alert",
                         "text": "今日花费台账不可读：%s" % (ledger.get("reason") or "未知原因"),
                         "style": {"tone": "warning"}})

    children.append({"type": "divider"})
    children.append({"type": "heading", "text": "今日洗版明细"})
    wash = result.get("wash_today") or {}
    if wash.get("available"):
        w_total = _as_int(wash.get("total"), 0) or 0
        children.append({"type": "text",
                         "text": "今天共有 %d 条旧资源被更高画质新资源替换（洗版）。" % w_total})
        by_title = wash.get("by_title") or []
        if by_title:
            rows = [[str(b.get("title") or ""),
                     "%d 条" % (_as_int(b.get("count"), 0) or 0)]
                    for b in by_title[:15]]
            children.append({"type": "table", "label": "洗版最多的剧",
                             "headers": ["剧名", "替换数"], "rows": rows})
        latest = wash.get("latest") or []
        if latest:
            first = latest[0]
            children.append({"type": "text",
                             "text": "最近一条：%s 第 %s 季第 %s 集（%s）。"
                                     % (first.get("title"), first.get("season"),
                                        first.get("episode"), first.get("time")),
                             "style": {"tone": "muted", "size": "small"}})
    else:
        children.append({"type": "text",
                         "text": "今日洗版不可读：%s" % (wash.get("reason") or "未知原因"),
                         "style": {"tone": "muted"}})
    return children


def _build_tab_mp_bridge(result):
    """标签页 5：MP 联动对照（v2.2.2 新增，与 MoviePilot 侧联动插件口径对齐）。

    把 MP 侧「一键补全候选表」最关心的三件事在同一处讲清楚：
      1. MP 侧缺集口径（在追/缺集/待播）与 TTD 订阅覆盖；
      2. TTD 候选被跳过的真实原因（mp_pri_equal / mp_pri_worse 同文案），
         不再只说「无可用资源」，避免误以为 TTD 没有资源；
      3. 积分口径：以 TTD transfer 响应 data.points 实际扣点为准，
         与 MP 侧 plugin_version 2.2.75 记账口径一致。
    纯展示，不改任何判定与转存逻辑。"""
    children = []
    children.append({"type": "alert",
                     "text": "本页与 MoviePilot 侧「TTD 联动」插件（v2.2.75）口径对齐："
                             "缺集以 MP 分集账本为准；TTD 候选「跳过」不等于没资源，"
                             "多为 MP 已有同画质（mp_pri_equal）或更优画质（mp_pri_worse）；"
                             "积分以转存接口实际扣点为准。",
                     "style": {"tone": "primary"}})

    # 1. 缺集口径对照
    miss_eps = _as_int(result.get("missing_episodes_total"), 0) or 0
    miss_shows = _as_int(result.get("mp_with_missing"), 0) or 0
    active = _as_int(result.get("mp_tv_active"), 0) or 0
    unaired = _as_int(result.get("unaired_episodes_total"), 0) or 0
    ttd_exist = _as_int(result.get("ttd_subscriptions_existing"), 0) or 0
    rows = [
        ["MP 在追电视剧", "%d 部" % active],
        ["已播有缺集的剧", "%d 部" % miss_shows],
        ["已播缺集合计", "%d 集" % miss_eps],
        ["待播（已排除）", "%d 集" % unaired],
        ["TTD 已有订阅", "%d 个" % ttd_exist],
    ]
    children.append({"type": "table", "label": "缺集口径（MP 分集账本）",
                     "headers": ["指标", "数值"], "rows": rows})

    # 2. 跳过原因说明（与 MP 侧同文案）
    children.append({"type": "divider"})
    children.append({"type": "heading", "text": "为什么 TTD 候选显示「跳过」"})
    children.append({"type": "text",
                     "text": "MP 侧候选表会把 TTD 资源保留下来并写明原因，常见三类："
                             "mp_pri_equal（与 MP 已有同优先级，不值得重复转存）、"
                             "mp_pri_worse（TTD 画质不如 MP 已有）、"
                             "over_max_points_10（实花超单条 10 分上限）。"
                             "这些都表示「有资源但不划算」，不是「TTD 没资源」。",
                     "style": {"tone": "muted"}})
    decs = [d for d in (result.get("gate_decisions") or []) if isinstance(d, dict)]
    skip_reasons = {}
    for d in decs:
        if str(d.get("decision") or "") == "skip":
            r = str(d.get("reason") or "未说明")
            skip_reasons[r] = skip_reasons.get(r, 0) + 1
    if skip_reasons:
        srows = [[r, "%d 条" % n] for r, n in
                 sorted(skip_reasons.items(), key=lambda x: -x[1])[:15]]
        children.append({"type": "table", "label": "本轮 Re0 跳过原因分布",
                         "headers": ["原因", "条数"], "rows": srows})

    # 3. 积分口径
    children.append({"type": "divider"})
    children.append({"type": "heading", "text": "积分口径"})
    ledger = result.get("hdhive_today") or {}
    if ledger.get("available"):
        children.append({"type": "text",
                         "text": "今日已花 %d / %d 分（订阅 %d + Re0 监控 %d）。"
                                 % (_as_int(ledger.get("total"), 0) or 0,
                                    _as_int(ledger.get("limit"), DAILY_POINTS_CAP) or DAILY_POINTS_CAP,
                                    _as_int(ledger.get("sub_total"), 0) or 0,
                                    _as_int(ledger.get("gate_total"), 0) or 0)})
    children.append({"type": "text",
                     "text": "口径：单笔花费以 TTD 转存接口返回的 data.points 为准"
                             "（已解锁 / 重复分享链接为 0），返回缺失时才回退到本地预估；"
                             "整包只记一次，绝不按集累加。与 MP 侧 v2.2.75 记账完全一致。",
                     "style": {"tone": "muted", "size": "small"}})
    return children


def _build_tab_recent(result):
    """标签页 3：最近转存（精简 4 列，默认展示最新 8 条）。"""
    children = []
    recent = result.get("recent_transfers") or {}
    if recent.get("available") and recent.get("rows"):
        raw_rows = recent["rows"]
        rows = []
        for r in raw_rows[:8]:
            title = str(r.get("title") or "")
            eps = str(r.get("eps") or "").strip()
            src = str(r.get("source") or "").strip()
            pts = str(r.get("points") or "").strip()
            st_disp = str(r.get("status") or "")
            if st_disp == "已整理":
                st_disp = "已入库"
            rows.append([
                ("%s · %s" % (title, eps)) if eps else title,
                ("%s · %s" % (src, pts)) if (src and pts) else (src or pts or "—"),
                str(r.get("at") or ""),
                st_disp,
            ])
        total_n = len(raw_rows)
        label = ("最近转存（最新 %d / 共 %d 条）" % (len(rows), total_n)) if total_n > 8 else ("最近转存（最新 %d 条）" % len(rows))
        children.append({"type": "table", "label": label,
                         "headers": ["剧名 / 集", "来源与积分", "时间", "状态"],
                         "rows": rows})
        children.append({"type": "text",
                         "text": "口径：已合并「主动订阅·定时/手动（搜索转存）」与「监控订阅（Re0 频道）」记录（限展示最新 8 条）；0 分表示已解锁或免费。",
                         "style": {"tone": "muted", "size": "small"}})
    elif recent.get("available"):
        children.append({"type": "text", "text": "暂无转存记录。",
                         "style": {"tone": "muted"}})
    else:
        children.append({"type": "alert",
                         "text": "最近转存读不到：%s" % (recent.get("reason") or "未知原因"),
                         "style": {"tone": "warning"}})
    return children


def _build_tab_schedules(plans, reason):
    """标签页 4：定时计划与操作指引。"""
    children = []
    if plans:
        rows = []
        for p in plans:
            rows.append([p["name"], p["cron_text"],
                         "开着" if p["enabled"] else "停了",
                         p["action_text"], p["last_run_text"],
                         p["last_status_text"]
                         + ("：%s" % p["last_error"][:80] if p["last_error"] else "")])
        children.append({"type": "table", "label": "定时计划（共 %d 个）" % len(plans),
                         "headers": ["计划", "周期", "开关", "动作", "上次执行", "上次结果"],
                         "rows": rows})
        children.append({"type": "text",
                         "text": "定时计划各自使用独立参数，修改上方表单不会覆盖计划配置；各计划已错开执行时间。",
                         "style": {"tone": "muted", "size": "small"}})
    else:
        children.append({"type": "alert",
                         "text": "定时计划读不到：%s。请到 TTD 网页「我的插件 → 定时执行」里查看。" % reason,
                         "style": {"tone": "warning"}})
    children.append({"type": "divider"})
    children.append({"type": "markdown", "text":
                     "### 操作与核对指引\n"
                     "- **缺集与搜索候选**：在 TTD 网页媒体订阅中核对并转存，对账/补搜不自动扣积分。\n"
                     "- **Re0 解锁 gate**：每 5 分钟检查频道新帖，仅缺集且 ≤4 分时解锁并推送汇总通知。\n"
                     "- **失败或 503 未知**：先到 TTD 网页核对是否已转存，确认未转存再补跑以免重复扣分。"})
    return children


def _build_ui(result, data_dir, posters=None):
    """顶部结论卡（含异常定时计划前置提醒）+ 4 KPI 卡片 + 4 分页标签。"""
    posters = posters or {"tmdb": {}, "sub": {}}
    action = str(result.get("action") or "")
    dry_run = bool(result.get("dry_run"))
    failures = result.get("failures") or []
    unknown = result.get("unknown_503") or []
    ledger = result.get("hdhive_today") or {}

    plans, sched_reason = _read_schedules(data_dir)
    bad_plans = [
        p for p in plans
        if p.get("enabled") and (
            p.get("last_error")
            or p.get("last_status_raw") not in ("success", "queued", "running", "")
        )
    ]

    if failures or ledger.get("enforced") or bad_plans:
        hero_tone = "danger"
    elif unknown or dry_run or (_as_int(result.get("missing_episodes_total"), 0) or 0) > 0:
        hero_tone = "warning"
    else:
        hero_tone = "success"

    comps = [
        {"type": "alert", "text": _build_summary(result), "style": {"tone": hero_tone}},
    ]
    if bad_plans:
        bad_desc = "；".join(
            "%s（%s%s）" % (
                p["name"],
                p["last_status_text"],
                ("：" + p["last_error"][:60]) if p["last_error"] else "",
            )
            for p in bad_plans[:3]
        )
        comps.append({"type": "alert",
                      "text": "定时计划异常（%d 项）：%s" % (len(bad_plans), bad_desc),
                      "style": {"tone": "danger"}})
    if failures:
        comps.append({"type": "alert",
                      "text": "有 %d 项失败：%s" % (len(failures), str(failures[0])[:120]),
                      "style": {"tone": "danger"}})
    if unknown:
        comps.append({"type": "alert",
                      "text": "有 %d 项结果未知（TTD 返回 503）：请到 TTD 网页核对后再决定是否补跑。%s"
                              % (len(unknown), str(unknown[0])[:120]),
                      "style": {"tone": "warning"}})
    if dry_run and action in ("backfill", "run_due", "re0_gate"):
        comps.append({"type": "alert",
                      "text": "试运行：只汇报、没真写；确认无误后关闭「试运行」再执行。",
                      "style": {"tone": "warning"}})
    # v2.3.4：软预算提前结束要明确提示，否则用户会误以为「跑完了」。
    if result.get("soft_budget_hit"):
        comps.append({"type": "alert",
                      "text": "本轮因时间预算提前结束（已用约 %d 秒，已搜索 %s 集）："
                              "仍有缺集未搜索，留待下次运行继续。"
                              "账本已正常写入，不会丢状态；如需一次跑完，调小「一次最多搜几集」。"
                              % (int(result.get("soft_budget_sec") or RUN_SOFT_BUDGET),
                                 result.get("searches_done")),
                      "style": {"tone": "warning"}})

    comps.append({"type": "grid", "columns": 4, "children": _stat_cards(result)})
    comps.append({"type": "tabs", "children": [
        {"type": "group", "label": "本次结果", "children": _build_tab_result(result, posters)},
        {"type": "group", "label": "MP 联动对照", "children": _build_tab_mp_bridge(result)},
        {"type": "group", "label": "积分与洗版", "children": _build_tab_points_wash(result)},
        {"type": "group", "label": "最近转存", "children": _build_tab_recent(result)},
        {"type": "group", "label": "定时计划", "children": _build_tab_schedules(plans, sched_reason)},
    ]})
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


# ---- Re0 解锁 gate（v1.0.14：多季匹配、简介隔离、整理库防竞态、实花计费、通知方案 A）----
def _read_user_env_map():
    """读取 /app/db/user.env（fallback /app/user.env）的键值映射（仅进程内使用，绝不打印）。"""
    env_map = {}
    try:
        root = None
        for base in (Path("/app/db"), Path("/app")):
            if (base / "user.env").exists():
                root = base
                break
        if root is None:
            return env_map
        for line in (root / "user.env").read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip("\"'")
            if k:
                env_map[k] = v
    except OSError:
        return env_map
    return env_map


def _re0_proxy():
    """TTD 的网页代理（ENV_WEB_PROXY）：容器直连 telegram.me/api.telegram.org 不通，
    须走该代理（与内置监控同一条路）。读不到时返回 None（调用方直连）。"""
    val = (_read_user_env_map().get("ENV_WEB_PROXY") or "").strip()
    return val or None


def _re0_tg_config():
    """从 user.env 读取 Telegram Bot Token 与管理员 Chat ID（绝不输出到日志/返回值）。"""
    env_map = _read_user_env_map()
    token = (env_map.get("ENV_TG_BOT_TOKEN") or "").strip()
    raw_chats = (env_map.get("ENV_TG_ADMIN_USER_ID") or "").strip()
    chats = [c.strip() for c in re.split(r"[,;\s]+", raw_chats) if c.strip()]
    return token, chats


def _re0_send_telegram(text):
    """发送 Telegram 通知（复用 user.env 的 Bot 配置与 ENV_WEB_PROXY）。

    返回 (sent_ok: bool, err_reason: str)。绝不抛异常，绝不在错误信息中暴露 token。
    """
    token, chats = _re0_tg_config()
    if not token or not chats:
        return False, "user.env 缺少 ENV_TG_BOT_TOKEN 或 ENV_TG_ADMIN_USER_ID"
    proxy = _re0_proxy()
    handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy})] if proxy else []
    opener = urllib.request.build_opener(*handlers)
    url = "https://api.telegram.org/bot%s/sendMessage" % token
    ok_count = 0
    errors = []
    for chat_id in chats:
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        try:
            with opener.open(req, timeout=20) as resp:
                body = _parse_json(resp.read().decode("utf-8", "replace"))
                if isinstance(body, dict) and body.get("ok"):
                    ok_count += 1
                else:
                    errors.append("API 返回非 ok")
        except Exception as e:  # noqa: BLE001 - 通知失败绝不影响主流程
            safe_err = re.sub(r"bot[0-9A-Za-z:_-]+", "bot***", str(e))
            errors.append(safe_err[:120])
    if ok_count > 0:
        return True, ""
    return False, "；".join(errors) or "发送失败"


def _re0_format_notify(transferred_packs, round_points, today_total, balance_info,
                       unknown_count=0, cap_skipped_count=0):
    """按方案 A 拼接 Re0 监控解锁转存汇总通知（三要素齐全，标题与核心通知区分）。"""
    bal_pts = balance_info.get("points") if isinstance(balance_info, dict) else None
    bal_str = ("%d 分" % bal_pts) if bal_pts is not None else "未知"
    bal_k = str(bal_pts) if bal_pts is not None else "未知"
    triple = "%d/%d/%s" % (round_points, today_total, bal_k)
    fetched_at = (balance_info or {}).get("fetched_at") or ""
    bal_suffix = ("（快照 %s）" % fetched_at) if fetched_at else ""
    lines = [
        "📡 Re0 监控解锁转存汇总",
        "频道：Re0 频道 (%s)" % RE0_CHANNEL,
        "来源：监控（Re0 解锁 gate）",
        "积分：%s（本次 %d 分 / 今日 %d/%d 分 / 余额 %s%s）"
        % (triple, round_points, today_total, DAILY_POINTS_CAP, bal_str, bal_suffix),
        "明细（共 %d 包）：" % len(transferred_packs),
    ]
    for p in transferred_packs:
        cost_label = "0 分/已解锁" if p.get("free") else ("%d 分" % (p.get("points") or 0))
        lines.append("· 《%s》S%02d %s（%d 集，%s，帖 #%s）" % (
            p.get("title") or "未知剧集",
            p.get("season") or 1,
            p.get("eps_text") or "",
            p.get("eps_count") or 0,
            cost_label,
            p.get("msg_id") or "",
        ))
    extras = []
    if unknown_count:
        extras.append("%d 帖遇 503/请求异常结果未知（请到 TTD 网页核对）" % unknown_count)
    if cap_skipped_count:
        extras.append("%d 帖因触及今日 %d 分上限跳过" % (cap_skipped_count, DAILY_POINTS_CAP))
    if extras:
        lines.append("提醒：" + "；".join(extras))
    return "\n".join(lines), triple


def _re0_organized_today_eps(data_dir, tmdb_id, season):
    """只读查今日整理库已成功整理的集数，补全 Gate 2 刚整理完尚未入 Emby 的短期竞态。"""
    eps = set()
    root = _toolbox_root(data_dir)
    candidates = [
        (root.parent / "organize" / "organize_history.db") if root else Path("/app/db/organize/organize_history.db"),
        Path("/app/db/organize/organize_history.db"),
    ]
    db_path = next((c for c in candidates if c.exists()), None)
    if db_path is None:
        return eps
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
        try:
            today = time.strftime("%Y-%m-%d")
            rows = con.execute(
                "SELECT episode_num FROM organize_history_records "
                "WHERE tmdb_id=? AND season_num=? AND date(event_time)=? "
                "AND status IN ('success','replace') AND episode_num IS NOT NULL",
                (str(tmdb_id), int(season), today)).fetchall()
            for (ep_num,) in rows:
                n = _as_int(ep_num)
                if n is not None:
                    eps.add(n)
        finally:
            con.close()
    except Exception:  # noqa: BLE001 - 辅助防竞态，失败不阻断主链
        return set()
    return eps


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
        slugs = state.get("transferred_slugs") or {}
        if len(slugs) > 2000:  # 封顶，按时间保留最新 2000 条 slug 记录
            for k in sorted(slugs, key=lambda kk: str(slugs[kk] or ""))[:len(slugs) - 2000]:
                slugs.pop(k, None)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as e:
        print("[re0-gate] 状态写入失败：%s" % e)


def _re0_seed_cursor():
    """从内置监控的游标播种（T2 已验证关/开干净，游标值可信）。
    文件结构：{"cursors": {"monitor:115:<频道名>": "45753"}, "version": 1}。
    v1.0.11 修复：1.0.10 回退时丢了嵌套结构读取（只读顶层，恒为 None），
    导致首次运行走“当前最新帖”播种——新帖恰好到达时会跳过该帖。"""
    try:
        raw = json.loads(Path("/app/db/channel_cursors.json").read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        nested = raw.get("cursors")
        if isinstance(nested, dict):
            return _as_int(nested.get("monitor:115:" + RE0_CHANNEL))
        return _as_int(raw.get("monitor:115:" + RE0_CHANNEL))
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


def _re0_parse_episodes_core(text):
    """TG 消息文本 → (ok, season, episodes, flag) 或 (False, 0, [], reason)。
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


def _re0_parse_episodes(text):
    """优先从帖子头部（简介/分享/标签之前）解析集数，防止剧情简介正文误伤判断。"""
    raw = text or ""
    header = re.split(r"(?m)^(?:简介|剧情简介|分享|TMDB|标签)\s*[:：]", raw, maxsplit=1)[0]
    if header.strip():
        res = _re0_parse_episodes_core(header)
        if res[0] or res[3] != "无集数信息":
            return res
    return _re0_parse_episodes_core(raw)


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
    """MP 订阅列表 → ({(tmdb_id, season): entry}, {tmdb_id: [seasons]}, {norm_title: [tmdb_ids]})，
    只收 R 状态剧集；支持同剧多季订阅共存。"""
    by_tmdb_season = {}
    by_tmdb_seasons = {}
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
        by_tmdb_season[(tmdb_id, season)] = entry
        seasons = by_tmdb_seasons.setdefault(tmdb_id, [])
        if season not in seasons:
            seasons.append(season)
        norm = re.sub(r"[\s·・\-_()（）:：!！?？,，。/]+", "", entry["title"]).lower()
        if norm and tmdb_id not in (by_title.get(norm) or []):
            by_title.setdefault(norm, []).append(tmdb_id)
    return by_tmdb_season, by_tmdb_seasons, by_title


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


def _fetch_re0_threshold_from_ttd(ttd_base, ttd_token):
    """实时读取 TTD 侧「REO 频道积分阈值」（GET /api/env 的 HDHIVE_MAX_Points，P 大写）。

    v2.3.0：阈值改为 TTD 单源——工具箱不再持有自己的值，每轮 gate 运行时实时读 TTD 设置，
    TTD 侧改动后下一轮自动生效。读不到时返回 None，调用方回退 RE0_DEFAULT_MAX_POINTS 兜底。
    v2.4.16（2026-12-10，用户确认按 10 执行）：纠正读取来源——之前读 GET /api/media/settings
    的 max_points，那是影视发现订阅「新建订阅默认积分上限」，不是 REO 阈值（实际一直按 4
    在 gate，5–10 分的 Re0 资源会被跳过）；真正来源是 /api/env 里键为 HDHIVE_MAX_Points
    （P 大写）的环境变量（值如 "10"）。不要加全大写 HDHIVE_MAX_POINTS 键、不要用 PUT
    /api/media/settings 改默认值；那 11 个 max_points=4 的订阅规则是订阅自己的上限，与
    REO 阈值无关。
    """
    if not ttd_base or not ttd_token:
        return None
    try:
        status, body, _ = _http("GET", ttd_base.rstrip("/") + "/api/env",
                               token=ttd_token, timeout=15, retries=1)
        if status != 200 or not isinstance(body, dict):
            return None
        sections = body.get("sections")
        entries = []
        if isinstance(sections, dict):
            pools = list(sections.values())
        elif isinstance(sections, list):
            pools = sections
        else:
            pools = []
        for pool in pools:
            if isinstance(pool, list):
                entries.extend(pool)
            elif isinstance(pool, dict):
                entries.append(pool)
        val = None
        for entry in entries:
            if isinstance(entry, dict) and entry.get("key") == "HDHIVE_MAX_Points":
                val = _as_int(entry.get("value"), None)
                break
        if val is None or val < 0:
            return None
        return val
    except Exception as err:
        _log_debug("读取 TTD Re0 阈值失败（回退兜底值）：%s" % err)
        return None


def _log_debug(msg):
    try:
        import logging
        logging.getLogger(__name__).debug(msg)
    except Exception:
        pass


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
    # v2.3.0：阈值单一数据源 = TTD 侧「REO 频道积分阈值」（实时读，TTD 改了下一轮即生效）。
    # 工具箱表单不再提供该字段；读不到才回退 RE0_DEFAULT_MAX_POINTS 兜底。
    # v2.4.16：来源改为 GET /api/env 的 HDHIVE_MAX_Points（P 大写），不再读 media/settings。
    _ttd_thr = _fetch_re0_threshold_from_ttd(ttd_base, ttd_token)
    if _ttd_thr is None:
        max_points = RE0_DEFAULT_MAX_POINTS
        result["re0_threshold_source"] = "fallback_default"
        result["notes"].append("未能读取 TTD 侧「REO 频道积分阈值」，本轮回退兜底值 %d 分。" % max_points)
    else:
        max_points = _ttd_thr
        result["re0_threshold_source"] = "env"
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
            state["seeded_from"] = "channel_cursors.json monitor:115:" + RE0_CHANNEL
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
    # v1.0.13：MP 重启/连接中断时 _http 抛异常（不返回状态码），此处接住
    # 后记失败返回结果、不推进游标，下轮重试；不让整轮变 error 任务。
    try:
        status, payload, _ = _mp_get(mp_base, mp_token, "/api/v1/subscribe/list")
    except Exception as e:
        result["failures"].append("拉取 MP 订阅异常（MP 可能在重启），中断本轮：%s" % e)
        result["gate_cursor_after"] = cursor
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result
    if status != 200:
        result["failures"].append("拉取 MP 订阅失败，HTTP %s：%s"
                                  % (status, str(payload)[:200]))
        result["gate_cursor_after"] = cursor
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result
    mp_by_tmdb_season, mp_by_tmdb_seasons, mp_by_title = _re0_mp_index(_as_list(payload))

    # ④ 逐帖判断链（升序；读失败停在本帖、游标不越过它，下轮重试）
    decided_cursor = cursor
    transferred_eps = state.get("transferred_eps") or {}
    transferred_slugs = state.get("transferred_slugs") or {}
    spent.setdefault("records", [])
    ledger_today = _read_hdhive_ledger(data_dir)
    sub_spent = (_as_int(ledger_today.get("sub_total"), 0) or 0) if ledger_today.get("available") else 0
    round_transferred_packs = []
    cap_skipped_count = 0
    org_cache = {}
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
        sub_seasons = mp_by_tmdb_seasons.get(tmdb_id)
        if not sub_seasons:
            decide("skip", "MP 未订阅此剧（或非进行中），不处理")
            decided_cursor = msg_id
            continue
        ok, season, eps, flag = _re0_parse_episodes(post["text"])
        if not ok:
            decide("skip", "集数解析失败：%s" % flag)
            decided_cursor = msg_id
            continue
        show = mp_by_tmdb_season.get((tmdb_id, season))
        if show is None:
            sub_s_text = "、".join("S%d" % s for s in sorted(sub_seasons))
            decide("skip", "帖子季 S%d 与订阅季 %s 不一致" % (season, sub_s_text))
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
        # v2.4.21（2026-12-11，用户新口径：积分未知一律按免费/0 分）：
        # unlock_points 未标大于 0（未知/0/缺失）一律按免费走，不再因 points_known=false 跳过；
        # 只有明确标价 > 0 分且 points 未知时才跳过（价格不可信，不敢扣费）。
        # free 先算：已解锁（is_unlocked）直接按免费走，不受 points_known 影响。
        unlock_points = _as_int(item.get("unlock_points"), 0) or 0
        is_unlocked = bool(item.get("is_unlocked"))
        free = (unlock_points == 0 or is_unlocked)
        if not free and not item.get("points_known", True):
            decide("skip", "积分未知（points_known=false）且标价 %d 分，不解锁" % unlock_points)
            decided_cursor = msg_id
            continue
        actual_cost = 0 if free else unlock_points
        if not free and actual_cost > max_points:
            decide("skip", "单条 %d 分超上限 %d 分" % (actual_cost, max_points))
            decided_cursor = msg_id
            continue
        if free and post["slug"] in transferred_slugs:
            decide("skip", "免费包已转存过（同一 slug）")
            decided_cursor = msg_id
            continue

        # [3] 逐集查缺：账本（现查回退）+ MP note + gate 已转存记录 + 今日整理库防竞态
        missing = []
        if not free:
            try:
                states = _re0_ledger_check(
                    mp_base, mp_token,
                    [(tmdb_id, season, ep) for ep in eps])
            except Exception as e:
                result["failures"].append("帖 %d 查缺失败，中断本轮：%s" % (msg_id, e))
                break
            if (tmdb_id, season) not in org_cache:
                org_cache[(tmdb_id, season)] = _re0_organized_today_eps(data_dir, tmdb_id, season)
            org_eps = org_cache[(tmdb_id, season)]
            for ep in eps:
                key = "%d:%d:%d" % (tmdb_id, season, ep)
                if key in transferred_eps:
                    continue
                if ep in show["have"]:
                    continue
                if ep in org_eps:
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
            # 日上限自查：订阅台账 + gate 当日已花 + 本次实际花费
            if sub_spent + gate_spent + actual_cost > DAILY_POINTS_CAP:
                cap_skipped_count += 1
                decide("skip", "日上限：今日已花 %d + 本次 %d 超 %d 分"
                       % (sub_spent + gate_spent, actual_cost, DAILY_POINTS_CAP))
                decided_cursor = msg_id
                continue

        # [5] 整包转存（dry_run 只记计划）
        if dry_run:
            decide("plan", "试运行：%s（%d 集，%s）"
                   % ("免费转存" if free else "缺 %d 集，需解锁" % len(missing),
                      len(eps), "0 分（已解锁）" if (free and unlock_points > 0) else ("%d 分" % actual_cost)),
                   points=actual_cost, eps=(missing if not free else eps))
            decided_cursor = msg_id
            continue
        # v1.0.13：转存请求本身抛异常（连接中断/超时）时结果未知——可能已转存，
        # 按 503 同等处理：不记已转存、不重试、游标推进，下轮不再碰该帖。
        try:
            status, payload, is_503 = _http(
                "POST", ttd_base + "/api/media/resources/transfer",
                token=ttd_token, token_style="bearer",
                body={"source": "re0", "provider": RE0_TARGET_PROVIDER,
                      "slug": post["slug"], "enforce_points_limit": True,
                      "max_points": unlock_points},
                timeout=60, retries=0)
        except Exception as e:
            result["unknown_503"].append(
                "帖 %d 转存请求异常（%s），结果未知：可能已转存，请到 TTD 网页"
                "核对是否已转存，确认未转存再由订阅引擎兜底（不重试，防重复扣费）"
                % (msg_id, e))
            decide("unknown_503", "转存请求异常，结果未知")
            decided_cursor = msg_id
            continue
        if is_503:
            result["unknown_503"].append(
                "帖 %d 转存遇 503，结果未知：请到 TTD 网页核对是否已转存，"
                "确认未转存再由订阅引擎兜底（不重试，防重复扣费）" % msg_id)
            decide("unknown_503", "转存 503，结果未知")
            decided_cursor = msg_id
            continue
        if status != 200 or (isinstance(payload, dict) and payload.get("success") is False):
            result["failures"].append("帖 %d 转存失败，HTTP %s：%s"
                                      % (msg_id, status, str(payload)[:200]))
            decide("failed", "转存失败 HTTP %s" % status)
            decided_cursor = msg_id
            continue
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        show_title = title or show["title"]
        eps_text = _missing_text(eps).replace("缺 ", "")
        for ep in eps:
            transferred_eps["%d:%d:%d" % (tmdb_id, season, ep)] = {
                "at": now_s, "slug": post["slug"], "points": actual_cost}
        transferred_slugs[post["slug"]] = now_s
        # v2.3.3：记账改用 TTD 响应里的实际扣点，与 MP 侧
        # _transfer_actual_points 口径统一（修复前用的是解锁前预估值）。
        _body = payload.get("data") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else payload
        _real = None
        if isinstance(_body, dict):
            for _k in ("points", "actual_cost", "cost", "spent"):
                if _body.get(_k) is not None:
                    try:
                        _real = max(0, int(_body[_k]))
                        break
                    except (TypeError, ValueError):
                        continue
        real_cost = actual_cost if _real is None else _real
        if real_cost != actual_cost:
            result["notes"].append(
                "帖 %d 实际扣点 %d 分（预估 %d 分），账本按实际值记"
                % (msg_id, real_cost, actual_cost))
        actual_cost = real_cost
        if not free:
            gate_spent += actual_cost
            spent["points"] = gate_spent
        pack_rec = {
            "at": now_s[11:16],
            "msg_id": msg_id,
            "slug": post["slug"][:12],
            "title": show_title,
            "season": season,
            "eps_text": eps_text,
            "eps_count": len(eps),
            "points": actual_cost,
            "free": free,
        }
        spent_records = spent.get("records")
        if not isinstance(spent_records, list):
            spent_records = []
            spent["records"] = spent_records
        spent_records.append(pack_rec)
        if len(spent_records) > 100:
            spent["records"] = spent_records[-100:]
        round_transferred_packs.append(pack_rec)
        result["gate_transferred_packs"] += 1
        result["gate_eps_transferred"] += len(eps)
        result["gate_points_spent"] += actual_cost
        cost_desc = "0 分（已解锁）" if (is_unlocked and unlock_points > 0) else ("%d 分" % actual_cost)
        decide("transferred", "已转存（%d 集，%s）" % (len(eps), cost_desc),
               points=actual_cost, eps=eps)
        decided_cursor = msg_id
        bal_hint = ""
        if isinstance(payload, dict) and payload.get("points") is not None:
            bal_hint = "（接口返回积分=%s）" % payload.get("points")
        print("[re0-gate] 帖 %d《%s》已转存 %d 集，%s%s"
              % (msg_id, show_title, len(eps), cost_desc, bal_hint))

    # ⑤ 落游标与状态（dry_run 不写），再按方案 A 补发一轮汇总通知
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
            "日上限自查：订阅台账今日 %d 分 + gate 今日 %d 分（共 %d 分），上限 %d 分。"
            % (sub_spent, gate_spent, sub_spent + gate_spent, DAILY_POINTS_CAP))
    else:
        result["notes"].append(
            "日上限自查：熔断台账不可读（%s），本次只按 gate 自身 %d 分计；"
            "若台账恢复后合计超限，熔断会在订阅侧拦住。"
            % (ledger_today.get("reason", "未知"), gate_spent))

    # 通知方案 A：仅非试运行且本轮有真实转存成功时，每轮汇总补发一条增强通知；
    # 发送失败只记日志与 result，绝不影响转存结果、游标或任务状态。
    if not dry_run and round_transferred_packs:
        try:
            bal_info = _re0_user_points()
            today_total = sub_spent + gate_spent
            msg_text, triple = _re0_format_notify(
                round_transferred_packs,
                result["gate_points_spent"],
                today_total,
                bal_info,
                unknown_count=len(result.get("unknown_503") or []),
                cap_skipped_count=cap_skipped_count,
            )
            sent_ok, err_reason = _re0_send_telegram(msg_text)
            result["gate_notify"] = {
                "attempted": True,
                "sent": sent_ok,
                "triple": triple,
                "reason": err_reason,
            }
            if sent_ok:
                result["notes"].append("已补发 Re0 监控汇总通知（积分三元组 %s）。" % triple)
                print("[re0-gate] 通知发送成功（%s）" % triple)
            else:
                result["notes"].append("Re0 监控汇总通知发送失败（不影响转存）：%s" % err_reason)
                print("[re0-gate] 通知发送失败（不影响转存）：%s" % err_reason)
        except Exception as e:  # noqa: BLE001 - 绝对保护，绝不让通知异常影响主链
            safe_e = re.sub(r"bot[0-9A-Za-z:_-]+", "bot***", str(e))[:120]
            result["gate_notify"] = {"attempted": True, "sent": False, "triple": "", "reason": safe_e}
            result["notes"].append("Re0 监控通知异常（不影响转存）：%s" % safe_e)
    else:
        result["gate_notify"] = {"attempted": False, "sent": False, "triple": "", "reason": ""}

    _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
    return result


# ---- TTD 作品详情深链补丁守护（v2.3.2）----
# 背景：TTD 的作品详情页是内存态，没有 URL 深链；MP 侧要直达必须给
#       /app/static/media_discovery.js 打一个小补丁（MD_WORK_DEEPLINK_V1）。
#       该文件位于容器可写层：普通重启不丢，但重建容器（升级镜像 /
#       --force-recreate / NAS GUI 重建）会被覆盖回原始版本。
# 这里把补丁文本随插件保存（插件本身在 /app/db 持久卷上），定时自检，
# 缺失就自动重新应用，从而让深链在容器重建后也能自动恢复。
TTD_STATIC_JS = "/app/static/media_discovery.js"
DEEPLINK_MARK = "MD_WORK_DEEPLINK_V1"
DEEPLINK_ANCHOR = "    window.MediaDiscovery = {"
DEEPLINK_BLOCK = r'''
    // === MD_WORK_DEEPLINK_V1：作品详情外部深链 ===
    // 允许外部系统（如 MoviePilot 联动插件）用 URL 直接打开指定作品的详情页：
    //   /?md_work_id=<tmdb_id>&md_work_type=tv|movie&md_work_title=<标题>
    // 详情页本身是内存态（beginDetailView 不写 URL），这里在挂载完成后主动触发。
    function consumeInlineWorkDetailRequest() {
        let params;
        try {
            params = new URLSearchParams(window.location.search || '');
        } catch (e) {
            return;
        }
        const id = String(params.get('md_work_id') || '').trim();
        if (!id) return;
        const rawType = String(params.get('md_work_type') || 'tv').trim().toLowerCase();
        const type = rawType === 'movie' ? 'movie' : 'tv';
        const title = String(params.get('md_work_title') || '').trim();

        ['md_work_id', 'md_work_type', 'md_work_title'].forEach((key) => params.delete(key));
        try {
            const query = params.toString();
            const cleanUrl = `${window.location.pathname}${query ? `?${query}` : ''}${window.location.hash || ''}`;
            window.history.replaceState(window.history.state, document.title, cleanUrl);
        } catch (e) {
            // URL 清理失败不影响打开详情。
        }

        const item = {
            source: 'tmdb',
            tmdb_id: id,
            external_id: id,
            entity_type: type,
            media_type: type,
            title: title
        };

        let tries = 0;
        const timer = setInterval(() => {
            tries += 1;
            if (state.mounted && detailSection()) {
                clearInterval(timer);
                (async () => {
                    try { await activate('media-library-section'); } catch (e) { /* 忽略 */ }
                    try { await showDetails(item); } catch (e) { /* 忽略 */ }
                })();
            } else if (tries > 150) {
                clearInterval(timer);
            }
        }, 200);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', consumeInlineWorkDetailRequest, { once: true });
    } else {
        consumeInlineWorkDetailRequest();
    }

'''


def _sync_guard():
    """v2.3.3：检查工具箱插件四处副本是否一致。

    插件有 4 个必须同步的载体：
      1. 顶层 plugin.py / plugin.json（编辑源）
      2. metadata.json 的 manifest（TTD 界面读的版本号与表单）
      3. versions/<revision>/{plugin.py,plugin.json}（真正被执行的代码）
    本动作只报不改——自动同步代码有风险，交给人工确认。
    """
    import hashlib
    root = Path("/app/db/toolbox/plugins/mp-ttd-link-toolbox")
    result = {"action": "sync_guard", "status": "unknown", "drift": [], "notes": []}

    def _md5(p):
        try:
            return hashlib.md5(p.read_bytes()).hexdigest()
        except Exception as e:  # noqa: BLE001
            return "ERR:%s" % str(e)[:60]

    meta_p = root / "metadata.json"
    if not meta_p.exists():
        result["status"] = "missing_metadata"
        result["notes"].append("未找到 metadata.json")
        return result
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        result["status"] = "metadata_unreadable"
        result["notes"].append("metadata.json 解析失败：%s" % str(e)[:120])
        return result

    rev = str(meta.get("revision") or "")
    result["revision"] = rev
    manifest = meta.get("manifest") or {}
    result["manifest_version"] = manifest.get("version")

    # 1) metadata.manifest vs 顶层 plugin.json
    top_json = root / "plugin.json"
    if top_json.exists():
        try:
            top = json.loads(top_json.read_text(encoding="utf-8"))
            if str(top.get("version")) != str(manifest.get("version")):
                result["drift"].append(
                    "metadata.manifest.version=%s ≠ 顶层 plugin.json.version=%s"
                    % (manifest.get("version"), top.get("version")))
        except Exception as e:  # noqa: BLE001
            result["drift"].append("顶层 plugin.json 不可读：%s" % str(e)[:60])

    # 2) 顶层 vs versions 快照（真正执行的代码）
    if not rev:
        result["drift"].append("metadata.json 缺 revision，无法定位快照目录")
    else:
        snap = root / "versions" / rev
        if not snap.exists():
            result["drift"].append("快照目录不存在：%s" % snap)
        else:
            for name in ("plugin.py", "plugin.json"):
                a, b = root / name, snap / name
                if not a.exists() or not b.exists():
                    result["drift"].append("缺文件：%s（顶层=%s 快照=%s）"
                                           % (name, a.exists(), b.exists()))
                    continue
                ma, mb = _md5(a), _md5(b)
                if ma != mb:
                    result["drift"].append("%s 不一致：顶层 %s ≠ 快照 %s" % (name, ma[:12], mb[:12]))

    result["status"] = "ok" if not result["drift"] else "drift"
    if result["status"] == "ok":
        result["notes"].append("四处副本一致，无需处理。")
    else:
        result["notes"].append("检测到 %d 处不一致，请人工同步后重跑。" % len(result["drift"]))
    return result


def _deeplink_guard():
    """检查 TTD 详情深链补丁是否在位，缺失则自动重新应用。"""
    result = {
        "action": "deeplink_guard",
        "target": TTD_STATIC_JS,
        "status": "unknown",
        "patched": False,
        "notes": [],
    }
    p = Path(TTD_STATIC_JS)
    if not p.exists():
        result["status"] = "missing_file"
        result["notes"].append("未找到 %s，TTD 目录结构可能已变，未做处理。" % TTD_STATIC_JS)
        return result
    try:
        s = p.read_text(encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        result["status"] = "read_error"
        result["notes"].append("读取失败：%s" % str(e)[:120])
        return result

    if DEEPLINK_MARK in s:
        result["status"] = "ok"
        result["patched"] = True
        result["notes"].append("深链补丁已在位，无需处理。")
        return result

    _n = s.count(DEEPLINK_ANCHOR)
    if _n != 1:
        result["status"] = "anchor_missing"
        result["notes"].append("未找到唯一锚点（出现 %d 次），TTD 版本可能已变，补丁未应用。" % _n)
        return result

    try:
        bak = p.with_name(p.name + ".bak.autoguard")
        if not bak.exists():
            bak.write_text(s, encoding="utf-8")
        p.write_text(s.replace(DEEPLINK_ANCHOR, DEEPLINK_BLOCK + DEEPLINK_ANCHOR), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        result["status"] = "write_error"
        result["notes"].append("写入失败：%s" % str(e)[:120])
        return result

    result["status"] = "patched"
    result["patched"] = True
    result["notes"].append("检测到深链补丁缺失，已自动重新应用（原始文件已备份为 .bak.autoguard）。")
    return result




# ---- 2.3.8 工具箱表单只读/禁用补丁（哥哥定）----
# TTD 原生 makeField 不认 input.disabled/readonly：地址字段要置灰禁用、
# 令牌字段只读但眼睛可看。补丁幂等，TTD 升级覆盖后下次运行自动重打。
TOOLBOX_UI_JS = "/app/static/toolbox_plugins.js"
TOOLBOX_UI_MARK = "MP_TTD_READONLY_V1"

def _toolbox_ui_guard():
    p = Path(TOOLBOX_UI_JS)
    try:
        s = p.read_text(encoding="utf-8")
    except OSError:
        return False
    if TOOLBOX_UI_MARK in s:
        return True
    anchor = "        control.id = fieldId;\n"
    busy_anchor = "                field.control.disabled = value;\n"
    if s.count(anchor) != 1 or s.count(busy_anchor) != 1:
        return False
    s = s.replace(anchor, anchor +
                  "        // " + TOOLBOX_UI_MARK + ": disabled 置灰不可改；"
                  "readonly 只读但密码眼睛可看\n"
                  "        if (input.disabled) control.disabled = true;\n"
                  "        if (input.readonly) { control.readOnly = true; "
                  "control.style.opacity = '0.75'; }\n", 1)
    s = s.replace(busy_anchor,
                  "                field.control.disabled = value || !!field.schema.disabled;\n", 1)
    try:
        bak = p.with_name(p.name + ".bak.autoguard")
        if not bak.exists():
            bak.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
        p.write_text(s, encoding="utf-8")
    except OSError:
        return False
    return True

# ---- 2.3.6 配置同步：MP 为唯一配置源，本工具箱只读拉取 ----
def _sync_config_from_mp(mp_base, mp_token, data_dir):
    """从 MpTtdLink 拉取同步配置：地址只读展示，令牌只存私有凭据文件
    （600，不回显、不进日志/结果）。失败写 sync_state 并返回错误，
    调用方必须把失败放进结果告警，不静默。"""
    state_file = data_dir / "sync_state.json"
    cred_file = data_dir / "credentials.json"
    def _save_state(state):
        try:
            data_dir.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(state, ensure_ascii=False),
                                  encoding="utf-8")
        except OSError:
            pass
    if not mp_token:
        state = {"status": "error", "error": "缺少 MoviePilot 令牌，无法拉取同步配置",
                 "at": int(time.time())}
        _save_state(state)
        print("⚠️ 配置同步失败：%s" % state["error"])
        return state
    status, payload, _ = _http(
        "POST", mp_base + "/api/v1/plugin/MpTtdLink/toolbox_config",
        token=mp_token, token_style="x-api-key", body={},
        timeout=15, retries=1)
    data = payload.get("data") if isinstance(payload, dict) else None
    if status != 200 or not isinstance(data, dict) or not payload.get("success"):
        msg = ""
        if isinstance(payload, dict):
            msg = str(payload.get("message") or "")[:160]
        state = {"status": "error",
                 "error": "MP 同步接口失败 HTTP %s %s" % (status, msg),
                 "at": int(time.time())}
        _save_state(state)
        print("⚠️ 配置同步失败：%s" % state["error"])
        return state
    creds = {}
    try:
        if cred_file.exists():
            loaded = json.loads(cred_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                creds = loaded
    except (ValueError, OSError):
        creds = {}
    if data.get("ttd_token"):
        creds["ttd_token"] = str(data["ttd_token"])
    creds.setdefault("mp_token", mp_token)
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        cred_file.write_text(json.dumps(creds, ensure_ascii=False),
                             encoding="utf-8")
        os.chmod(cred_file, 0o600)
    except OSError as exc:
        state = {"status": "error", "error": "凭据文件写入失败：%s" % exc,
                 "at": int(time.time())}
        _save_state(state)
        print("⚠️ 配置同步失败：%s" % state["error"])
        return state
    # 2.3.8（哥哥定）：同步值写回表单 settings，令牌字段默认掩码、
    # 点眼睛可看同步令牌明文（仅已登录管理界面、点击才显示、日志不记）；
    # 地址字段 disabled 置灰只显示。settings 含令牌，权限 600。
    try:
        _settings_file = data_dir.parent / "settings.json"
        _settings = {}
        if _settings_file.exists():
            _loaded = json.loads(_settings_file.read_text(encoding="utf-8"))
            if isinstance(_loaded, dict):
                _settings = _loaded
        _params = _settings.get("params")
        if not isinstance(_params, dict):
            _params = {}
        _params.update({
            "ttd_token": creds.get("ttd_token") or "",
            "mp_token": creds.get("mp_token") or mp_token or "",
            "ttd_base_url": data.get("ttd_base_url") or "http://127.0.0.1:12366",
            "mp_base_url": data.get("mp_base_url") or "http://127.0.0.1:3001",
            "target_provider": data.get("target_provider") or "115",
            "sources_override": ",".join(
                str(x) for x in (data.get("sources_override") or [])),
        })
        _settings["params"] = _params
        _settings_file.write_text(
            json.dumps(_settings, ensure_ascii=False), encoding="utf-8")
        os.chmod(_settings_file, 0o600)
    except (OSError, ValueError) as exc:
        print("⚠️ 表单同步值写入失败：%s" % exc)
    state = {"status": "ok", "sync_at": data.get("sync_at") or "",
             "source": data.get("source") or "MpTtdLink",
             "source_version": data.get("version") or "",
             "ttd_base_url": data.get("ttd_base_url") or "",
             "mp_base_url": data.get("mp_base_url") or "",
             "ttd_token_configured": bool(data.get("ttd_token_configured")),
             "allowed_providers": data.get("allowed_providers") or [],
             "ttd_configured_providers": data.get("ttd_configured_providers") or [],
             "target_provider": data.get("target_provider") or "115",
             "sources_override": data.get("sources_override") or [],
             "at": int(time.time())}
    _save_state(state)
    print("配置同步成功：来源 MP MpTtdLink %s，同步时间 %s（令牌不回显）"
          % (state["source_version"], state["sync_at"]))
    return state


# ---- 主入口 ----
def run(params, context):
    data_dir = Path(context.get("data_dir", "."))
    cred_file = data_dir / "credentials.json"

    _toolbox_ui_guard()
    action = str(params.get("action", "reconcile") or "reconcile").strip()
    if action == "deeplink_guard":
        return _deeplink_guard()
    if action == "sync_guard":
        return _sync_guard()
    # v2.3.0：试运行已从表单撤下（开发自测用，参数直传才生效）。未显式传 dry_run 即真实执行。
    dry_run = bool(params.get("dry_run", False))
    max_items = _as_int(params.get("max_items", 20), 20) or 20
    # v2.3.1：钳制与表单上限一致（1–500）。真实约束不是条数而是整轮 900 秒超时，
    # 故另设 RUN_SOFT_BUDGET 时间护栏，条数放大后也不会把整轮跑爆。
    max_items = max(1, min(500, max_items))
    _deadline = time.time() + RUN_SOFT_BUDGET
    max_points = _as_int(params.get("max_points", DEFAULT_POINTS), DEFAULT_POINTS)
    if max_points is None:
        max_points = DEFAULT_POINTS
    target_provider = "115"  # 只读：同步成功后以 MP 派生值为准，参数忽略

    # 2.3.7：地址/令牌只读，表单与计划参数里的值一律忽略；
    # 地址用同机默认，令牌以 MP 同步写入的私有凭据为准。
    ttd_base = _resolve_base(None, "TGTO_OPENAPI_BASE_URL",
                             "http://127.0.0.1:12366")
    mp_base = _resolve_base(None, "MP_BASE_URL",
                            "http://127.0.0.1:3001")
    ttd_token = _resolve_token(None, "TGTO_OPENAPI_TOKEN",
                               cred_file, "ttd_token")
    mp_token = _resolve_token(None, "MP_API_TOKEN",
                              cred_file, "mp_token")
    _sync_state = _sync_config_from_mp(mp_base, mp_token, data_dir)
    if _sync_state.get("status") == "ok":
        if _sync_state.get("ttd_base_url"):
            ttd_base = str(_sync_state["ttd_base_url"]).rstrip("/")
        if _sync_state.get("mp_base_url"):
            mp_base = str(_sync_state["mp_base_url"]).rstrip("/")
        ttd_token = _resolve_token(None, "TGTO_OPENAPI_TOKEN",
                                   cred_file, "ttd_token") or ttd_token
        # 资源类型实际生效：目标网盘与限定资源源按 MP 同步值，不只显示。
        if _sync_state.get("target_provider"):
            target_provider = str(_sync_state["target_provider"]).strip() or target_provider
    if action == "sync_config":
        if _sync_state.get("status") == "ok":
            _notes = ["✅ 已同步：地址置灰只显示，令牌默认掩码、点眼睛可查看（只读），"
                      "同步时间 %s，连通状态正常。" % _sync_state.get("sync_at", "")]
        else:
            _notes = ["⚠️ 同步失效：%s。请到 MoviePilot 的 MpTtdLink 插件配置页"
                      "检查填写与同步开关，配置将自动同步到此处。"
                      % _sync_state.get("error", "未知错误")]
        return {"action": action, "config_sync": _sync_state, "notes": _notes}

    sources_override = []
    if _sync_state.get("status") == "ok":
        sources_override = [str(x).strip() for x in
                            (_sync_state.get("sources_override") or [])
                            if str(x).strip()]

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
        "unaired_episodes_total": 0,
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
        "config_sync": _sync_state,
    }
    posters = {"tmdb": {}, "sub": {}}  # 步骤③拉到 TTD 订阅后才有海报地址
    if _sync_state.get("status") != "ok":
        result["notes"].append(
            "⚠️ 配置同步失败：%s（继续用现有私有凭据，请到 MP 检查 MpTtdLink 配置）"
            % _sync_state.get("error", "未知错误"))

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
    status, payload, _ = _mp_get(mp_base, mp_token, "/api/v1/subscribe/list")
    if status != 200:
        raise RuntimeError("拉取 MP 订阅失败，HTTP %s：%s"
                           % (status, str(payload)[:300]))
    mp_subs = _as_list(payload)
    result["mp_subscriptions_total"] = len(mp_subs)
    print("MP 订阅共 %d 条" % len(mp_subs))

    # ② 算缺集（基于 MP TMDB 分集 air_date 排除未播出集数）
    tmdb_cache = {}
    work = []  # 每项：{title, tmdb_id, year, season, missing, unaired_count, mp_id}
    for sub in mp_subs:
        if not isinstance(sub, dict):
            continue
        # TMDB 身份：MP 列表接口里 tmdbid 常为 None，真正身份在
        # media_source==themoviedb 时的 media_id（与 MpTtdLink 一致）。
        tmdb_id = _as_int(sub.get("tmdbid") or sub.get("tmdb_id"))
        if tmdb_id is None and str(sub.get("media_source") or "") == "themoviedb":
            tmdb_id = _as_int(sub.get("media_id"))
        if tmdb_id is None:
            continue
        if tmdb_filter and tmdb_id not in tmdb_filter:
            continue
        media_type = str(sub.get("type", "")).strip()
        is_movie = media_type in ("电影", "movie", "Movie")
        season_q = _as_int(sub.get("season"), 1) or 1
        ep_group = str(sub.get("episode_group") or "").strip()
        aired_info = None
        if not is_movie and (_as_int(sub.get("total_episode", sub.get("total")), 0) or 0) > 0:
            aired_info = _fetch_tmdb_aired_map(
                mp_base, mp_token, tmdb_id, season_q, ep_group, tmdb_cache)
        is_tv, missing, season, reason = _mp_missing(sub, aired_info)
        if not is_tv:
            result["not_monitored"].append(_classify_not_monitored(sub, tmdb_id, reason, aired_info))
            continue
        result["mp_tv_active"] += 1
        total_n = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
        start_n = _as_int(sub.get("start_episode", sub.get("start")), 1) or 1
        have_n = _parse_note(sub.get("note"))
        _m_chk, unaired_list = _aired_split(start_n, total_n, have_n, aired_info)
        result["unaired_episodes_total"] += len(unaired_list)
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
                "unaired_count": len(unaired_list),
                "mp_id": sub.get("id"),
            })
    print("[2/4] R 状态剧集 %d 部，已播缺集 %d 部共 %d 集（未播 %d 集已排除）"
          % (result["mp_tv_active"], result["mp_with_missing"],
             result["missing_episodes_total"], result["unaired_episodes_total"]))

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
                if time.time() >= _deadline:
                    detail.setdefault("truncated", True)
                    # v2.3.3：软预算命中要可观测（前端/日志能区分「提前结束」与「正常跑完」）。
                    result["soft_budget_hit"] = True
                    result["soft_budget_sec"] = RUN_SOFT_BUDGET
                    result["searches_done"] = searches_used
                    result["notes"].append(
                        "《%s》仍有未搜索的缺集（本轮已用时约 %d 秒，触及整轮 900 秒超时的安全预算），下次运行继续"
                        % (item["title"], RUN_SOFT_BUDGET))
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
            "切到「批量补搜」才会建订阅并搜索。")
    if dry_run and action == "backfill":
        result["notes"].append(
            "试运行：以上创建与搜索均为计划，未实际执行；"
            "（试运行模式，仅开发自测用）")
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

    # 落盘本次运行台账（不含任何令牌）；同时写 last-run-<action>.json
    _write_ledger(data_dir, result, posters)

    print("[4/4] 完成：缺集 %d 集，TTD 新建 %d / 计划 %d，搜索 %d 次，候选 %d 个，"
          "失败 %d 项，未知 503 共 %d 项"
          % (result["missing_episodes_total"],
             result["ttd_subscriptions_created"],
             result["ttd_subscriptions_planned"],
             result["searches_done"], result["candidates_found"],
             len(result["failures"]), len(result["unknown_503"])))
    return result
