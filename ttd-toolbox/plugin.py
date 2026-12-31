# -*- coding: utf-8 -*-
"""
ttd-toolbox（MP-TTD联动工具箱）——与 MoviePilot 侧 MpTtdLink 插件（MP-TTD联动）成对的 TgtoDrive 侧插件（兜底 / 批量侧）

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

「Re0 解锁 gate（解锁门控）」（action=re0_gate，v1.0.9 新增）：
  内置 Re0 监控关闭后，gate（解锁门控）自己拉 Re0 频道公开页（telegram.me/s/
  oneonefivewpfx，走 TTD 的 ENV_WEB_PROXY）并维护自己的游标
  （data_dir/re0_gate_state.json）。判断顺序（哥哥定稿）：①拉新帖提取链接
  ②认剧（未订阅不认，P/R/S 都认）③查积分是否免费 ④免费/0 分直接转存
  （不看状态/已有/下载转存中，同链接也转）⑤付费仅没资源+没下载+没转存中
  +最先到才解锁（P 不付费）⑥付费上限（单条/每日/积压）⑦转存记账整理。
  单条上限跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名，REO 为原名拼写；
  读不到兜底 10 分、单条钳制最高 10 分）；每日总上限 100 分。
  dry_run 时不转存、不推进游标、不记已转存。转存 503/失败时游标照常
  推进、不重试（缺集由订阅引擎兜底）；搜索/查缺等读失败时停在本帖，
  下轮重试。
  v2.3.9（2026-12-19）：Re0 频道监控只走本 gate（TTD 内置
  ENV_115_HDHIVE_TGMONITOR_SWITCH 保持关，内置无查缺、会与 gate
  双跑重复扣分）；新增积压保护，一轮新帖超 20 条时本轮付费解锁
  封顶 20 分，超出跳过付费、免费照常。
  v2.3.10（2026-12-19）：新增内置开关看门狗，gate 每轮顺带检查
  ENV_115_HDHIVE_TGMONITOR_SWITCH，发现被打开自动改回 0（改前
  备份 user.env）并通知哥哥，同一事件只通知一次。
  v2.3.11（2026-12-19）：gate 判断顺序按哥哥定稿——拉新帖提取链接
  → 认剧（片名/TMDB ID/季集，认不出无法记账跳过）→ 查积分是否免费
  → 免费直接转存（认剧须已订阅 P/R/S 都认；不看状态、不看其他来源有没有，
  同链接也转）→ 付费才匹配订阅（只拦未订阅，R/P/S 都放行；P 下载中
  不解锁、R/S 查缺）→ 付费上限（单条 10/每日 100/积压轮 20）→
  解锁转存按 TMDB+季集记账。
  v2.3.12（2026-12-19）：哥哥补充——免费同链接也转（去掉免费同链接
  去重跳过，记账不拦截）；付费唯一情况：该集既没有已有资源、又没有
  在下载或转存中、且本帖是最先到达（未被其他链接抢先记账），四条件
  同时满足才解锁，任一不满足不付费。
  v2.3.13（2026-12-19）：哥哥批准最新流程——认剧未订阅不认、
  P/R/S 都认；免费直接转不看状态/已有/下载转存中、同链接也转；
  付费仅没资源+没下载+没转存中+最先到才解锁，P 不付费。
  v2.3.14（2026-12-19）：配置页黄色提示框重排为分组编号说明
  （配置同步/定时计划/Re0 阈值/执行时限/Re0 监控），新增不限时
  执行说明（默认不用勾选）。
  v2.3.15（2026-12-19）：使用说明默认折叠（页签内，默认显示常用页），
  执行时限说明移至不限时勾选框下方；文案成对全称 ttd-toolbox
  （MP-TTD联动工具箱）与 MpTtdLink 插件（MP-TTD联动）。
  v2.3.16（2026-12-19）：今日已花积分口径修复——除订阅台账与 gate
  台账外，再与 TTD 解锁日志（hdhive_unlock 分享详情+解锁成功）对账，
  内置监控等其他路径的实际扣分计入今日已花与每日 100 分上限判断，
  显示拆分订阅/Re0 监控/其他解锁。
  v2.3.17（2026-12-19，哥哥批准）：用户可见表述优化——名称空格统一、
  gate（解锁门控）首提加注、REO 原名注明、判断顺序编号分行；页签顺序
  常用/高级/令牌与地址/使用说明；常用下拉只留补搜缺集（默认）/同步配置/
  Re0 解锁，只对账/检查到期/自检两项挪高级页（高级动作下拉，默认不执行，
  选了覆盖常用页）；定时计划独立参数直达各动作不受下拉影响（服务端按
  当前定义校验选项取值，故高级下拉保留定时用到的 action 取值）；
  max_points 明确为补搜新建订阅上限、与 Re0 阈值区分。
  v2.3.18（2026-12-19，哥哥批准全面检查批）：版本元数据四处同步
  （plugin.json / metadata 内层 manifest / metadata 外层 / 卡片显示
  同为本版，部署后结构验证）；README 写清 target_provider 只读
  MP 同步派生、max_points 本地可改不随 MP 同步、与 MP 单项积分
  上限及 REO 阈值三者互不影响。功能口径不变。
  v2.3.19（2026-12-19，哥哥批准红项修复）：最先仅成功转存记账+7天
  过期；积压逐页拉到游标不跳帖；每帖增量落盘、付费先记待确认账；
  免费传0分且实扣计入；付费查下载/转存队列、账本缺失不放行；
  单条钳制10分；同步不可达不崩、原子写、dry_run不写；看门狗备份
  限份600并验热读；日上限台账不可读时付费fail-closed、免费照转。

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

import contextlib
from datetime import datetime, timedelta, timezone
try:
    import fcntl
except ImportError:
    fcntl = None
import html as _html
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PLUGIN_MANIFEST = {
    "schema_version": 1,
    "id": "mp-ttd-link-toolbox",
    "name": "MP-TTD联动工具箱",
    "version": "2.4.20",
    "description": "与 MpTtdLink 成对的 TTD 端工具箱：补搜缺集、Re0 解锁门控、栖影对账、115 分享 STRM 台账与日报。",
    "author": "TheOne-668",
    "timeout": 900,
    "ui": {
        "layout": "stack",
        "width": "wide",
        "components": [
            {"type": "text", "text": "执行时限：默认 900 秒足够；「不限时执行」默认不用勾选，仅任务预计超过 15 分钟才考虑勾选，勾选后任务卡住将无超时保护。", "style": {"tone": "muted", "size": "small"}},
            {"type": "tabs", "children": [
                {"type": "group", "label": "常用", "children": [
                    {"type": "grid", "columns": 2, "children": [
                        {"type": "field", "name": "action_common"},
                        {"type": "field", "name": "max_items"},
                        {"type": "field", "name": "tmdb_ids"},
                    ]},
                ]},
                {"type": "group", "label": "高级", "children": [
                    {"type": "grid", "columns": 2, "children": [
                        {"type": "field", "name": "action"},
                        {"type": "field", "name": "target_provider"},
                        {"type": "field", "name": "max_points"},
                        {"type": "field", "name": "sources_override"},
                        {"type": "field", "name": "re0_gate_enabled"},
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
                {"type": "group", "label": "使用说明", "children": [
                    {"type": "alert", "text": "ttd-toolbox（MP-TTD联动工具箱）与 MoviePilot 侧 MpTtdLink 插件（MP-TTD联动）成对使用。\n1. 配置同步：未同步/未配置时请到 MoviePilot 的 MpTtdLink 插件（MP-TTD联动）配置页填写，配置将自动同步到此处；本页地址/令牌只读展示、修改无效。已同步时运行「同步配置」可看同步时间与连通状态；同步失效请回 MP 侧检查 MpTtdLink 插件（MP-TTD联动）配置与同步开关。\n2. 执行动作：常用页默认选「补搜缺集」，手动点运行即补搜；「同步配置」只看同步状态；「Re0 解锁」手动跑一轮 gate（解锁门控）。TTD 订阅已切为纯搜索发现池（默认停用自动转存），只对账/检查到期/自检在高级页「高级动作」里，默认不执行。\n3. 定时计划：每条计划用各自独立参数直达对应动作，修改本页表单不影响定时任务，计划不用改。\n4. 积分上限分两个：高级页「补搜新建订阅单条最高积分」只管补搜建订阅；Re0 解锁阈值跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名，REO 为原名拼写，最高 10 分），每日总上限由 MP 统一预算实时门控。\n5. Re0 监控说明：Re0 频道由本插件 gate（解锁门控）独占监控，请不要打开 TTD 内置 Re0 监控开关（ENV_115_HDHIVE_TGMONITOR_SWITCH）。若内置开关被打开，插件看门狗会在 gate 每轮运行时自动关回并通知。\n6. gate（解锁门控）判断顺序（v2.4.1 接入 MP 统一认领账本）：\n　① 拉新帖提取链接\n　② 认剧（未订阅不认；暂停(S) 同时阻断免费与付费转存）\n　③ 判免费/付费：积分未知默认按 0 分/免费尝试，并强制服务端 max_points=0 硬顶防误扣（可在 MP 侧关闭）\n　④ 免费/0 分经 MP 统一认领账本防重后直接转存\n　⑤ 付费仅在追(R)+没资源+没下载+没转存中+最先到才解锁（待定(P)/暂停(S) 不付费）\n　⑥ 统一预算与单条上限（单条 ≤10 / 每日统一预算 / 积压保护）\n　⑦ 转存确认实扣记账与整理\n7. 115 分享 STRM 批次台账（v2.4.2）：高级动作「分享台账」或每 10 分钟定时计划运行；触发前快照源目录清单与 115 原始返回（脱敏、不存分享码），每批对账扫描/生成/整理，异常备注分享影视库是否已有 STRM 版，只有 115 原始提示明确违规才标违规；每日合并报告，违规且库里没有与差额对不平即时报警，台账保留 90 天。", "style": {"tone": "warning"}},
                ]},
            ]},
        ],
    },
    "inputs": [
        {"name": "action_common", "label": "执行动作", "type": "select", "default": "backfill",
         "options": [{"label": "补搜缺集：建缺失订阅再逐集搜索（默认）", "value": "backfill"},
                     {"label": "同步配置：从 MP 拉取（只读展示状态）", "value": "sync_config"},
                     {"label": "Re0 解锁：手动跑一轮 gate（解锁门控）", "value": "re0_gate"}],
         "help": "默认选「补搜缺集」，手动点运行即补搜（仅建订阅和搜候选，不自动扣分转存）。「同步配置」只看同步时间与连通状态；「Re0 解锁」手动跑一轮 gate（解锁门控）。只对账/检查到期/自检两项在高级页。定时计划各自独立参数，不受本页选择影响、不用改。"},
        {"name": "action", "label": "高级动作（默认不执行）", "type": "select", "default": "",
         "options": [{"label": "不执行高级动作：用常用页选择（默认）", "value": ""},
                     {"label": "只对账：看看缺哪些集（什么都不改）", "value": "reconcile"},
                     {"label": "检查到期的订阅：只查轮到检查的", "value": "run_due"},
                     {"label": "自检：检查并修复 TTD 详情深链补丁", "value": "deeplink_guard"},
                     {"label": "自检：检查插件四处副本是否一致", "value": "sync_guard"},
                     {"label": "Re0 解锁（定时计划用；手动请用常用页）", "value": "re0_gate"},
                     {"label": "分享台账：115 分享 STRM 批次统计（定时计划用）", "value": "share_ledger"}],
         "help": "默认不执行，用常用页的动作。选了高级动作会覆盖常用页选择，用完请改回「不执行」。定时计划用独立参数直达只对账/检查到期/Re0 解锁/深链自检/分享台账，不受本下拉影响、计划不用改。分享台账建议建每 10 分钟计划（action=share_ledger），自动快照清单、识别批次、日报与报警。"},
        {"name": "max_items", "label": "一次最多搜几集", "type": "number", "default": 20, "min": 1, "max": 500,
         "help": "默认 20。按集计算单轮上限（1–500），超出部分留待下次继续。真实约束是整轮 900 秒超时。"},
        {"name": "tmdb_ids", "label": "只查这几部剧（可选）", "type": "text", "default": "",
         "placeholder": "例如：281233（多个用逗号分隔，留空查全部）",
         "help": "默认留空查全部。填入 TMDB 编号（支持英文/中文逗号分隔），只查这几部剧。"},
        {"name": "ttd_base_url", "label": "TgtoDrive 地址（只读·MP 同步）", "type": "text", "default": "http://127.0.0.1:12366",
         "disabled": True, "help": "由 MP 的 MpTtdLink 插件（MP-TTD联动）配置同步派生，此处只显示不能修改。"},
        {"name": "ttd_token", "label": "TgtoDrive 令牌（只读·MP 同步）", "type": "password", "default": "",
         "readonly": True, "help": "在 MP 的 MpTtdLink 插件（MP-TTD联动）配置页填写；此处默认掩码，点眼睛可查看同步令牌，不能修改。"},
        {"name": "mp_base_url", "label": "MoviePilot 地址（只读·MP 同步）", "type": "text", "default": "http://127.0.0.1:3001",
         "disabled": True, "help": "由 MP 同步派生，此处只显示不能修改。"},
        {"name": "mp_token", "label": "MoviePilot 令牌（只读·私有凭据）", "type": "password", "default": "",
         "readonly": True, "help": "默认掩码，点眼睛可查看；此处不能修改，由同步/私有凭据维护。"},
        {"name": "target_provider", "label": "新订阅目标网盘（只读·MP 同步）", "type": "text", "default": "115",
         "disabled": True, "help": "默认 115。由 MP 资源类型多选派生（目前只走 115，123/光鸭接口保留），此处只显示不能修改。"},
        {"name": "max_points", "label": "补搜新建订阅单条最高积分（默认 10）", "type": "number", "default": 10, "min": 0, "max": 10,
         "help": "只用于补搜时新建订阅与搜索提示（0–10 分，默认 10），不是 Re0 解锁阈值。Re0 阈值跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名），改这里不影响 Re0。每日总上限 100 分。"},
        {"name": "sources_override", "label": "限定资源源（只读·MP 同步）", "type": "text", "default": "",
         "placeholder": "留空按系统设置；如：115,123,guangya", "disabled": True,
         "help": "默认留空。与 MP 资源类型统一口径同步，留空=TTD 影视发现默认源，此处只显示不能修改。"},
        {"name": "re0_gate_enabled", "label": "启用 Re0 解锁 gate（解锁门控，默认开）", "type": "boolean", "default": True,
         "help": "默认开。Re0 频道由 gate（解锁门控）独占监控并接入 MP 统一认领账本：暂停(S)同时阻断免费与付费，免费/0 分（含积分未知默认按 0 分尝试并强制 max_points=0 硬顶）防重直转，付费仅确实缺集才解锁（跟随 MP 统一每日预算）。请不要打开 TTD 内置 Re0 监控开关，打开后会被看门狗自动关回。"},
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
RE0_MAX_PAGES = 100        # 积压逐页拉到游标，不跳帖（软上限防无限翻页）
# v2.3.9 积压保护（2026-12-19 哥哥批准门控方案）：一轮新帖超过
# RE0_BACKLOG_POSTS 条视为积压补处理（正常每 5 分钟只有几条），
# 本轮付费解锁合计封顶 RE0_BACKLOG_PAID_CAP 分，超出部分跳过付费
# （游标照常推进，旧帖不再回头）；免费包不受影响，照常转存。
RE0_BACKLOG_POSTS = 20
RE0_BACKLOG_PAID_CAP = 20


def _re0_backlog_paid_cap(new_posts_count):
    """积压轮次的付费封顶（分）；非积压轮次返回 None（只受日上限管）。"""
    try:
        n = int(new_posts_count)
    except (TypeError, ValueError):
        return None
    return RE0_BACKLOG_PAID_CAP if n > RE0_BACKLOG_POSTS else None
RE0_DEFAULT_MAX_POINTS = 10  # 仅作兜底：TTD 侧「REO 频道积分阈值」读不到时用，正常每轮实时读 TTD 设置
RE0_TARGET_PROVIDER = "115"
# 转存落点与 T1 实测一致：115 的 01 目录（不要用 Re0 频道默认的 02 目录）


# ---- 脱敏与文件锁小工具（v2.3.21 Phase 1）----
_SENSITIVE_QUERY_KEYS = frozenset({
    "token", "api_key", "apikey", "passkey", "authkey",
    "secret", "password", "key", "access_token", "sign",
})


def _redact_url(url):
    """脱敏 URL 查询参数中的敏感凭据（token/api_key/passkey 等），防止进入异常日志与台账。"""
    raw = str(url or "")
    if not raw or "?" not in raw:
        return raw
    try:
        parts = urllib.parse.urlsplit(raw)
        if not parts.query:
            return raw
        qsl = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        redacted = [
            (k, "***" if k.lower() in _SENSITIVE_QUERY_KEYS else v)
            for k, v in qsl
        ]
        new_query = urllib.parse.urlencode(redacted)
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))
    except Exception:
        return re.sub(r"((?:token|api_key|apikey|passkey|authkey|secret|password)=)[^&\s]+", r"\1***", raw, flags=re.I)


def _redact_text(text):
    """脱敏文本中残留的敏感查询参数。"""
    raw = str(text or "")
    return re.sub(r"((?:token|api_key|apikey|passkey|authkey|secret|password)=)[^&\s'\"\\)]+", r"\1***", raw, flags=re.I)


@contextlib.contextmanager
def _file_lock(lock_path):
    """基于 fcntl.flock 的跨进程互斥文件锁（无 fcntl 平台降级为空操作）。"""
    if fcntl is None:
        yield
        return
    p = Path(lock_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(p), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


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
    safe_url = _redact_url(url)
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
                               % (method, safe_url, retries, _redact_text(e)))
    raise RuntimeError("请求 %s %s 失败：%s" % (method, safe_url, _redact_text(last_exc)))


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


def _atomic_write_json(path, obj, mode=None):
    """唯一原子写 JSON（v2.3.21 Phase 1）：唯一临时文件 + 创建即设权限 + fsync + os.replace。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(".%s.%d.%s.tmp" % (p.name, os.getpid(), secrets.token_hex(4)))
    perm = mode if mode is not None else 0o600
    payload = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, perm)
    try:
        try:
            os.write(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        if mode is not None:
            try:
                os.chmod(tmp, mode)
            except OSError:
                pass
        os.replace(tmp, p)
        if mode is not None:
            try:
                os.chmod(p, mode)
            except OSError:
                pass
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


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


def _write_guard_ledger(data_dir, result):
    """自检动作（deeplink_guard/sync_guard）分动作台账：只写
    last-run-<action>.json + run_at_local，不拼每日积分/ui 附加段
    （自检每小时跑，不该为写台账去拉余额），也不覆盖 last-run.json。
    写失败只记 notes，不影响自检结果。"""
    try:
        ledger = dict(result)
        ledger["run_at_local"] = time.strftime("%Y-%m-%d %H:%M:%S")
        act = re.sub(r"[^A-Za-z0-9_.-]+", "_",
                     str(result.get("action") or "").strip())
        if act:
            _atomic_write_json(Path(data_dir) / ("last-run-%s.json" % act),
                               ledger)
    except OSError as e:
        result.setdefault("notes", []).append(
            "自检台账写入失败（不影响本次结果）：%s" % e)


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


RE0_UNLOCK_LOG_PATHS = ("/app/db/log/log.log",)


def _parse_re0_unlock_log(lines, today):
    """解析 TTD 解锁日志当日实际扣分（纯函数，供测试）。

    hdhive_unlock 每解锁一条先打「分享详情: 积分=N, 解锁状态=未解锁/已解锁」，
    成功后打「解锁成功」或「获取成功（免费资源）」。只有未解锁且随后成功的
    才计 N 分；已解锁/免费为 0；失败不计。gate、内置监控、订阅、手动等
    所有经 TTD 解锁的路径都走这条日志，是当日实际扣分的对账来源。
    返回 (total_points, records[{time, points}])。
    """
    total = 0
    records = []
    pending = None  # (time, points, already_unlocked)
    detail_re = re.compile(
        r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}):\d{2}.*hdhive_unlock.*"
        r"分享详情: 积分=(\d+), 解锁状态=(未解锁|已解锁)")
    for line in lines:
        m = detail_re.search(line)
        if m:
            if m.group(1) == today:
                pending = (m.group(2), int(m.group(3)), m.group(4) == "已解锁")
            else:
                pending = None
            continue
        if pending is None or "hdhive_unlock" not in line:
            continue
        if "解锁成功" in line or "获取成功" in line:
            at, pts, already = pending
            if not already and pts > 0:
                total += pts
                records.append({"time": at, "points": pts})
            pending = None
        elif "解锁失败" in line or "获取失败" in line:
            pending = None
    return total, records


def _read_re0_unlock_log_today(today=None):
    """读 TTD 解锁日志当日实际扣分合计；读不到返回 (None, [])。"""
    today = today or time.strftime("%Y-%m-%d")
    for path in RE0_UNLOCK_LOG_PATHS:
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                lines = [ln for ln in f if ln.startswith(today)]
        except OSError:
            continue
        return _parse_re0_unlock_log(lines, today)
    return None, []


def _read_hdhive_ledger(data_dir):
    """读今日 HDHive 积分台账，并合并 Re0 解锁 gate 当日实花。

    返回：{available, date, total, sub_total, gate_total, limit, enforced, notified,
           paid: [{time, title, transferred_count, points, source}], paid_total}。
    若熔断台账已由 hdhive-daily-cap.py 写入 gate_points，则对 gate_points 与实时
    re0_gate_state 取 max（避免重复累计或 30 分钟内滞后）。
    """
    result = {"available": False, "date": "", "total": 0, "sub_total": 0, "gate_total": 0,
              "other_total": 0, "log_total": None,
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
        # 台账不是今天也不能报 0：gate 台账 + 解锁日志仍是当日实花；
        # v2.3.21（Phase 1）：若解锁日志也不可读（log_total is None），必须 fail-closed（available=False）。
        log_total, log_recs = _read_re0_unlock_log_today(today)
        result["date"] = today
        result["gate_total"] = gate_pts_live
        result["log_total"] = log_total
        if log_total is None:
            result["available"] = False
            result["total"] = gate_pts_live
            result["reason"] = "订阅台账日期不是今天（%s）且解锁日志不可读，fail-closed" % (
                raw.get("date") or "未知")
            return result
        result["other_total"] = max(0, log_total - gate_pts_live)
        result["total"] = gate_pts_live + result["other_total"]
        result["available"] = True
        result["paid"] = gate_recs_live + [
            {"time": r["time"], "title": "其他解锁（内置监控等）",
             "transferred_count": 1, "points": r["points"],
             "source": "其他解锁"}
            for r in log_recs[:max(0, len(log_recs) - len(gate_recs_live))]]
        result["paid_total"] = sum(p["points"] for p in result["paid"])
        result["reason"] = "订阅台账日期不是今天（%s），按 gate 台账+解锁日志计" % (
            raw.get("date") or "未知")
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
    # 与 TTD 解锁日志对账：内置监控/手动等其他路径的实际扣分不在
    # 订阅台账与 gate 台账里，差额计入 other_total，今日已花按真实实花。
    log_total, log_recs = _read_re0_unlock_log_today(today)
    other_total = max(0, (log_total or 0) - sub_total - gate_total)
    if other_total > 0:
        # 明细按时间补差额笔数（日志记录多于已记账笔数时取尾部差额）
        known_n = len(paid)
        extra = log_recs[known_n:] if len(log_recs) > known_n else []
        extra_pts = sum(r["points"] for r in extra)
        for r in extra:
            paid.append({"time": r["time"], "title": "其他解锁（内置监控等）",
                         "transferred_count": 1, "points": r["points"],
                         "source": "其他解锁"})
        if extra_pts < other_total:
            paid.append({"time": "", "title": "其他解锁差额（日志对账）",
                         "transferred_count": 1,
                         "points": other_total - extra_pts,
                         "source": "其他解锁"})
    result["sub_total"] = sub_total
    result["gate_total"] = gate_total
    result["other_total"] = other_total
    result["log_total"] = log_total
    result["total"] = sub_total + gate_total + other_total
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
                site = ("栖影" if "hdhaven" in src else
                        {"hdhive": "Re0", "re0": "Re0",
                         "guanying": "观影",
                         "seedhub": "SeedHub"}.get(src, src))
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



def _ttd_token_from_creds(data_dir):
    try:
        cred_file = Path(data_dir) / "credentials.json"
        if cred_file.exists():
            loaded = json.loads(cred_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                return str(loaded.get("ttd_token") or "")
    except Exception:
        pass
    return ""


def _re0_user_points(data_dir=None):
    """Re0 余额现查（v2.4.20，哥哥定分数增减第一时间同步）：
    先 GET /api/re0/status 触发本体刷新，失败才回退 user_info.json 快照。"""
    out = {"available": False, "points": None, "fetched_at": ""}
    token = _ttd_token_from_creds(data_dir) if data_dir else ""
    if token:
        try:
            status, payload, _ = _http(
                "GET", "http://127.0.0.1:12366/api/re0/status",
                token=token, timeout=10, retries=0)
            user = payload.get("user") if isinstance(payload, dict) else None
            if not isinstance(user, dict) and isinstance(payload, dict) \
                    and isinstance(payload.get("data"), dict):
                user = payload["data"].get("user") or payload["data"]
            pts = _as_int((user or {}).get("points")) if isinstance(user, dict) else None
            if status == 200 and pts is not None:
                out.update({"available": True, "points": pts,
                            "fetched_at": time.strftime("%m-%d %H:%M")})
                return out
        except Exception:
            pass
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


def _hdhaven_unlock_events(data_dir, limit=50):
    """栖影解锁事件回传 MpTtdLink 手动台账（v2.4.16）。

    栖影解锁不进 TTD 日志，MpTtdLink 此前只能把手动转存认成
    机器人/手动链接（2026-12-27 免费磁力+付费5分两笔实证）。
    主源栖影 v1.1.6 unlock_events.json（带片名/TMDB/积分，含免费）；
    存量兜底 unlocked.json（slug/at/points）+ spent.json 补积分，
    让升级前两笔也能回填。只回最近 limit 条、近 7 天。"""
    out = []
    try:
        root = _toolbox_root(data_dir)
        if root is None:
            return out
        base = root / "plugins" / "ttd-hdhaven-668" / "data"
        seen = set()
        ev_file = base / "unlock_events.json"
        if ev_file.exists():
            state = json.loads(ev_file.read_text(encoding="utf-8"))
            for e in (state.get("events") or []) \
                    if isinstance(state, dict) else []:
                if not isinstance(e, dict) or not e.get("slug"):
                    continue
                key = (str(e["slug"]), int(e.get("at") or 0))
                seen.add(key)
                out.append({"slug": str(e["slug"]),
                            "at": int(e.get("at") or 0),
                            "points": max(0, _as_int(e.get("points"), 0) or 0),
                            "title": str(e.get("title") or ""),
                            "tmdb_id": e.get("tmdb_id"),
                            "kind": str(e.get("kind") or ""),
                            "season": e.get("season"),
                            "episode": e.get("episode"),
                            "trigger": str(e.get("trigger") or "")})
        # 存量兜底：unlocked.json 无片名/TMDB，靠时间匹配
        spent_pts = {}
        sp_file = base / "spent.json"
        if sp_file.exists():
            state = json.loads(sp_file.read_text(encoding="utf-8"))
            for e in (state.get("entries") or []) \
                    if isinstance(state, dict) else []:
                if isinstance(e, dict) and e.get("slug"):
                    spent_pts[str(e["slug"])] = max(
                        0, _as_int(e.get("points"), 0) or 0)
        un_file = base / "unlocked.json"
        if un_file.exists():
            cache = json.loads(un_file.read_text(encoding="utf-8"))
            for slug, hit in (cache.items()
                              if isinstance(cache, dict) else []):
                if not isinstance(hit, dict):
                    continue
                at = int(hit.get("at") or 0)
                if (str(slug), at) in seen:
                    continue
                # unlock_events 已覆盖的 slug 不再用存量重复报
                if any(s == str(slug) for s, _a in seen):
                    continue
                pts = hit.get("points")
                if pts is None:
                    pts = spent_pts.get(str(slug), 0)
                out.append({"slug": str(slug), "at": at,
                            "points": max(0, _as_int(pts, 0) or 0),
                            "title": "", "tmdb_id": None, "kind": "",
                            "trigger": ""})
    except Exception:
        return out
    cutoff = int(time.time()) - 7 * 86400
    out = [e for e in out if e["at"] >= cutoff]
    out.sort(key=lambda e: e["at"])
    return out[-limit:]


def _hdhaven_status(data_dir):
    """栖影余额/限额 + 今日已花（2.4.14 栖影融合对账）。

    余额走 TTD GET /api/media/resources/plugins（凭据文件令牌，
    同容器 127.0.0.1）；今日已花直读 media_discovery.db 今日
    transferred 且 source 含 hdhaven 的候选 unlock_points，
    按 slug 去重（同链接只计一次）。读不到如实 available=False，
    不编造。转发识别限额（单次 10/每日 100）随接口 limits 返回。
    """
    out = {"available": False, "points": None, "today_total": None,
           "limit": 100, "forward_max_points": None,
           "forward_daily_points": None, "reason": "",
           # v2.4.21 栖影签到透传：TTD 本体账号接口白名单只给
           # authorized/balance/checked_in/level/username，签到获分与
           # 连续天数被剥；工具箱与栖影插件同容器，直读 checkin.json
           # 回传 MP 显示（非今日记录不冒充今日）。
           "checked_in_today": None, "today_earned_points": None,
           "signin_days_total": None, "checkin_date": None}
    # 今日已花（栖影插件解锁台账 spent.json，v2.4.15）：手动/自动
    # 解锁实扣都落这里，是最全口径；订阅库候选价只作交叉对账取 max。
    # 此前只数订阅 transferred 候选，手动解锁恒漏、MP 显示 0。
    try:
        _root0 = _toolbox_root(data_dir)
        if _root0 is not None:
            _sp = _root0 / "plugins" / "ttd-hdhaven-668" / "data" / "spent.json"
            if _sp.exists():
                _state = json.loads(_sp.read_text(encoding="utf-8"))
                _today = time.strftime("%Y-%m-%d")
                _tot = 0
                for _e in (_state.get("entries") or []) \
                        if isinstance(_state, dict) else []:
                    if isinstance(_e, dict) and _e.get("date") == _today:
                        _tot += max(0, _as_int(_e.get("points"), 0) or 0)
                out["today_total"] = _tot
    except Exception as e:  # noqa: BLE001
        out["reason"] = "栖影解锁台账读取失败：%s" % e
    # 签到获分/连续天数（栖影插件 checkin.json 直读，v2.4.21）
    try:
        _root1 = _toolbox_root(data_dir)
        if _root1 is not None:
            _ck = _root1 / "plugins" / "ttd-hdhaven-668" / "data" / "checkin.json"
            if _ck.exists():
                _cs = json.loads(_ck.read_text(encoding="utf-8"))
                if isinstance(_cs, dict):
                    _cst = timezone(timedelta(hours=8))
                    _today_cst = datetime.now(_cst).strftime("%Y-%m-%d")
                    _cdate = str(_cs.get("last_checkin_date")
                                 or _cs.get("last_date") or "")
                    out["checkin_date"] = _cdate or None
                    if _cdate == _today_cst:
                        out["checked_in_today"] = True
                        if _cs.get("earned") is not None:
                            out["today_earned_points"] = _as_int(
                                _cs.get("earned"))
                        if _cs.get("streak") is not None:
                            out["signin_days_total"] = _as_int(
                                _cs.get("streak"))
    except Exception as e:  # noqa: BLE001
        out["reason"] = out["reason"] or "栖影签到记录读取失败：%s" % e
    # 今日已花（订阅库直读）
    try:
        root = _toolbox_root(data_dir)
        if root is not None:
            db_path = next((q for q in (root.parent / "media_discovery.db",
                                        root / "media_discovery.db")
                            if q.exists()), None)
            if db_path is not None:
                # transferred_at 是 UTC ISO，今日窗口按北京时间换算，
                # 不能拿本地日期串 LIKE（凌晨到上午整段漏计）。
                _cst = timezone(timedelta(hours=8))
                _day0 = datetime.now(_cst).replace(
                    hour=0, minute=0, second=0, microsecond=0)
                _utc0 = (_day0 - timedelta(hours=8)).strftime(
                    "%Y-%m-%dT%H:%M:%S")
                _utc1 = (_day0 + timedelta(hours=16)).strftime(
                    "%Y-%m-%dT%H:%M:%S")
                seen = set()
                total = 0
                con = sqlite3.connect("file:%s?mode=ro" % db_path,
                                      uri=True, timeout=10)
                try:
                    rows = con.execute(
                        "SELECT candidate_json FROM media_subscription_items "
                        "WHERE status='transferred' "
                        "AND transferred_at >= ? AND transferred_at < ?",
                        (_utc0, _utc1)).fetchall()
                finally:
                    con.close()
                for (cj,) in rows:
                    try:
                        cand = json.loads(cj) if cj else {}
                    except (ValueError, TypeError):
                        continue
                    if not isinstance(cand, dict):
                        continue
                    if "hdhaven" not in str(cand.get("source") or "").lower():
                        continue
                    key = str(cand.get("slug") or cand.get("item_key") or "")
                    if key and key in seen:
                        continue
                    if key:
                        seen.add(key)
                    if not cand.get("is_unlocked"):
                        total += _as_int(cand.get("unlock_points"), 0) or 0
                out["today_total"] = max(total, out["today_total"] or 0)
    except Exception as e:  # noqa: BLE001
        out["reason"] = "栖影今日已花读取失败：%s" % e
    # 余额（接口）
    try:
        creds = {}
        cred_file = Path(data_dir) / "credentials.json"
        if cred_file.exists():
            loaded = json.loads(cred_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                creds = loaded
        token = str(creds.get("ttd_token") or "")
        if not token:
            out["reason"] = out["reason"] or "缺少 TTD 令牌，栖影余额不可读"
            return out
        try:
            _http("POST",
                  "http://127.0.0.1:12366/api/media/plugins/"
                  "ttd-hdhaven-668/hdhaven/oauth/account",
                  token=token, body={"action": "status"}, timeout=10, retries=0)
        except Exception:
            pass
        status, payload, _ = _http(
            "GET", "http://127.0.0.1:12366/api/media/resources/plugins",
            token=token, timeout=8, retries=1)
        items = payload.get("data") if isinstance(payload, dict) else payload
        if isinstance(items, dict):
            items = items.get("sources") or items.get("items") or []
        for item in items or []:
            if not isinstance(item, dict):
                continue
            if "hdhaven" not in str(item.get("key") or item.get("id")
                                    or "").lower():
                continue
            account = item.get("account") or {}
            out["points"] = _as_int(account.get("balance"))
            limits = item.get("limits") or {}
            out["forward_max_points"] = _as_int(limits.get("max_points"))
            out["forward_daily_points"] = _as_int(limits.get("daily_points"))
            out["available"] = out["points"] is not None
            return out
        out["reason"] = out["reason"] or "未找到栖影资源源（HTTP %s）" % status
    except Exception as e:  # noqa: BLE001
        out["reason"] = out["reason"] or "栖影余额读取失败：%s" % e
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
        bal = _re0_user_points(data_dir)
    except Exception as e:  # noqa: BLE001
        bal = {"available": False, "points": None, "reason": "读取异常：%s" % e}
    result["hdhive_today"] = ledger
    result["wash_today"] = wash
    result["re0_balance"] = bal
    try:
        haven = _hdhaven_status(data_dir)
    except Exception as e:  # noqa: BLE001
        haven = {"available": False, "points": None, "today_total": None,
                 "limit": 100, "reason": "读取异常：%s" % e}
    result["hdhaven_today"] = haven
    try:
        result["recent_transfers"] = _read_recent_transfers(data_dir)
    except Exception as e:  # noqa: BLE001
        result["recent_transfers"] = {"available": False,
                                      "reason": "最近转存读取异常：%s" % e}
    notes = result.setdefault("notes", [])
    if ledger.get("available"):
        notes.append("HDHive 今日实际花费 %d/%d 分（订阅 %d 分 + Re0 监控 %d 分 + 其他解锁 %d 分，共 %d 笔付费）%s"
                     % (ledger["total"], ledger["limit"],
                        ledger.get("sub_total", 0), ledger.get("gate_total", 0),
                        ledger.get("other_total", 0),
                        len(ledger["paid"]),
                        "；已触发熔断" if ledger.get("enforced") else "；未触发熔断"))
    else:
        notes.append("HDHive 今日实际花费不可读：%s" % ledger.get("reason", "未知原因"))
    if haven.get("today_total") is not None or haven.get("available"):
        notes.append(
            "栖影今日实际花费 %s/%d 分（与 Re0 分开记账），余额 %s 分"
            "（转发识别单次 %s/每日 %s）" % (
                haven.get("today_total")
                if haven.get("today_total") is not None else "不可读",
                haven.get("limit") or 100,
                haven.get("points")
                if haven.get("points") is not None else "不可读",
                haven.get("forward_max_points") or 10,
                haven.get("forward_daily_points") or 100))
    else:
        notes.append("栖影今日花费/余额不可读：%s"
                     % (haven.get("reason") or "未知原因"))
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
        elif action == "share_ledger":
            action_text = "分享台账" + ("（试运行）" if dry else "（正式）")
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
            base = "Re0 解锁 gate（解锁门控）开关已关，本轮空跑%s%s。" % (points, bal_s)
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
    elif action == "share_ledger":
        base = "分享台账完成：今日 %d 批，异常 %d，违规且库里没有 %d，源目录快照 %s 个文件%s。" % (
            _as_int(result.get("batches_today"), 0) or 0,
            _as_int(result.get("anomalies_today"), 0) or 0,
            _as_int(result.get("red_today"), 0) or 0,
            result.get("snapshot_files") if result.get("snapshot_files") is not None else "未知",
            points)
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
        other_t = _as_int(ledger.get("other_total"), 0) or 0
        points_small = "订阅 %d 分 + Re0 监控 %d 分 + 其他解锁 %d 分" % (
            sub_t, gate_t, other_t)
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
    haven = result.get("hdhaven_today") or {}
    if haven.get("available") or haven.get("today_total") is not None:
        _h_today = haven.get("today_total")
        _h_limit = _as_int(haven.get("limit"), 100) or 100
        cards.append((
            "栖影积分",
            "%s/%d 分" % (_h_today if _h_today is not None else "—",
                           _h_limit),
            "余额 %s 分 · 与 Re0 分开记账" % (
                haven.get("points")
                if haven.get("points") is not None else "不可读"),
            "warning" if (_h_today or 0) >= int(_h_limit * 0.8)
            else "primary", None))
    else:
        cards.append(("栖影积分", "读不到",
                      haven.get("reason") or "栖影余额/今日花费不可读",
                      "muted", None))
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
                             "text": "Re0 解锁 gate（解锁门控）开关已关闭，本轮未拉取频道新帖。",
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
                             "text": "规则：暂停(S)同时阻断免费与付费；积分未知且未解锁一律拦截；免费/0 分经统一认领账本防重转存；付费仅在追(R)确实缺集才解锁，不为洗版花积分；"
                                     "单条上限 %d 分（跟随 TTD 设置「REO 频道积分阈值」，最高 10 分），由 MP 统一预算（每日 %d 分）实时门控。"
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
                         "label": "今日合并已花 %d / %d 分（订阅 %d + Re0 监控 %d + 其他解锁 %d）"
                                  % (total, limit,
                                     _as_int(ledger.get("sub_total"), 0) or 0,
                                     _as_int(ledger.get("gate_total"), 0) or 0,
                                     _as_int(ledger.get("other_total"), 0) or 0),
                         "value": min(total, limit), "max": limit})
        if total == 0:
            children.append({"type": "text",
                             "text": "今日暂未花积分，进度条为空轨属于正常状态。",
                             "style": {"tone": "muted", "size": "small"}})
        children.append({"type": "text",
                         "text": "规则：Re0 单条积分上限跟随 TTD「REO 频道积分阈值」（最高 10 分），洗版严禁扣积分；每日总上限由 MP 统一预算实时门控（默认 100 分）。",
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
                     "text": "本页与 MoviePilot 侧「MpTtdLink 插件（MP-TTD联动）」（v2.5.74+ 统一认领账本）口径对齐："
                             "缺集以 Emby 实查与统一账本为准；TTD 订阅仅作纯搜索发现池（停用自动转存）；"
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
                         "text": "今日已花 %d / %d 分（订阅 %d + Re0 监控 %d + 其他解锁 %d）。"
                                 % (_as_int(ledger.get("total"), 0) or 0,
                                    _as_int(ledger.get("limit"), DAILY_POINTS_CAP) or DAILY_POINTS_CAP,
                                    _as_int(ledger.get("sub_total"), 0) or 0,
                                    _as_int(ledger.get("gate_total"), 0) or 0,
                                    _as_int(ledger.get("other_total"), 0) or 0)})
    children.append({"type": "text",
                     "text": "口径：单笔花费以 TTD 转存接口返回的 data.points 为准"
                             "（已解锁 / 重复分享链接为 0），返回缺失时才回退到本地预估；"
                             "整包只记一次，绝不按集累加。与 MP 侧 MpTtdLink 统一预算账本完全一致。",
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
                         "text": "口径：已合并「主动补缺（MP 网关派单）」与「Re0 门控转存」记录（限展示最新 8 条）；0 分表示已解锁或免费。",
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
                     "- **Re0 解锁 gate（解锁门控）**：每 5 分钟检查频道新帖，暂停(S)同时阻断免费与付费，免费/0 分经统一认领账本防重转存，付费仅在追(R)确实缺集才解锁（单条上限跟随 TTD「REO 频道积分阈值」），并推送汇总通知。\n"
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


def _split_telegram_text(text, limit=3800):
    """P0-9 TG 4096 分段：按行切分不超 limit；单行超长硬切；
    blockquote 折叠标签跨段时闭合/重开，不打坏 HTML。"""
    text = str(text or "")
    if len(text) <= limit:
        return [text] if text else []
    chunks = []
    cur = ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(line[:limit])
            line = line[limit:]
        cand = (cur + "\n" + line) if cur else line
        if len(cand) > limit and cur:
            chunks.append(cur)
            cur = line
        else:
            cur = cand
    if cur:
        chunks.append(cur)
    out = []
    for chunk in chunks:
        opens = chunk.count("<blockquote expandable>")
        closes = chunk.count("</blockquote>")
        if opens > closes:
            chunk = chunk + "</blockquote>" * (opens - closes)
        elif closes > opens:
            chunk = "<blockquote expandable>" * (closes - opens) + chunk
        out.append(chunk)
    return out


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
    # v2.4.13：含 <blockquote expandable> 的消息走 HTML 模式实现 TG 折叠引用；
    # 全文先转义再还原折叠标签，文件名里的 <>& 不会打坏解析。
    # P0-9 超长分段逐段发，任一段失败整体报失败进 pending
    # 补发（已发段可能重复，优于超长拒发永久堵死）。
    for chunk in _split_telegram_text(text):
        payload = {"text": chunk}
        if "<blockquote expandable>" in chunk:
            payload = {"text": _html.escape(chunk)
                       .replace("&lt;blockquote expandable&gt;",
                                "<blockquote expandable>")
                       .replace("&lt;/blockquote&gt;", "</blockquote>"),
                       "parse_mode": "HTML"}
        chunk_ok = 0
        for chat_id in chats:
            data = urllib.parse.urlencode(
                dict(payload, chat_id=chat_id)).encode("utf-8")
            req = urllib.request.Request(url, data=data, method="POST")
            try:
                with opener.open(req, timeout=20) as resp:
                    body = _parse_json(
                        resp.read().decode("utf-8", "replace"))
                    if isinstance(body, dict) and body.get("ok"):
                        chunk_ok += 1
                    else:
                        errors.append("API 返回非 ok")
            except Exception as e:  # noqa: BLE001
                safe_err = re.sub(r"bot[0-9A-Za-z:_-]+", "bot***", str(e))
                errors.append(safe_err[:120])
        if chunk_ok > 0:
            ok_count += 1
        else:
            return False, "；".join(errors) or "发送失败"
    if ok_count > 0:
        return True, ""
    return False, "；".join(errors) or "发送失败"


# ---- 内置 Re0 监控开关看门狗（v2.3.10，2026-12-19 哥哥批准）----
# TTD 内置监控无查缺/去重，与 gate 双跑会重复扣分；gate 每轮顺带
# 检查开关，发现被打开自动改回 0 并通知哥哥，同一事件只通知一次。
RE0_BUILTIN_SWITCH_KEY = "ENV_115_HDHIVE_TGMONITOR_SWITCH"
RE0_WATCHDOG_STATE_KEY = "builtin_switch_watchdog"


def _user_env_path():
    for base in (Path("/app/db"), Path("/app")):
        p = base / "user.env"
        if p.exists():
            return p
    return None


def _read_builtin_switch(env_path):
    """读内置开关值（多行重复时以最后一行为准）；读不到返回 None。"""
    try:
        value = None
        for line in Path(env_path).read_text(
                encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            if k.strip() == RE0_BUILTIN_SWITCH_KEY:
                value = v.strip().strip("\"'")
        return value
    except OSError:
        return None


def _switch_is_on(value):
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def _disable_builtin_switch(env_path, now_str=None):
    """把内置开关改回 0：改前备份、只动该键行、原子写、回读验证。
    返回 (ok, err, backup_name)。其他配置行原样保留。"""
    env_path = Path(env_path)
    stamp = (now_str or time.strftime("%Y-%m-%d %H:%M:%S"))
    stamp = re.sub(r"[^0-9]", "", stamp)[:14]
    backup = env_path.with_name(
        env_path.name + ".bak.watchdog-" + stamp)
    try:
        raw = env_path.read_bytes()
        if not backup.exists():
            backup.write_bytes(raw)
            try: os.chmod(backup,0o600)
            except OSError: pass
        _baks=sorted(env_path.parent.glob(env_path.name+".bak.watchdog-*"),key=lambda x:x.stat().st_mtime,reverse=True)
        for _old in _baks[5:]:
            try: _old.unlink()
            except OSError: pass
        text = raw.decode("utf-8", "ignore")
        lines = text.splitlines()
        changed = False
        for i, line in enumerate(lines):
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k = s.split("=", 1)[0].strip()
            if k == RE0_BUILTIN_SWITCH_KEY:
                lines[i] = RE0_BUILTIN_SWITCH_KEY + "=0"
                changed = True
        if not changed:
            lines.append(RE0_BUILTIN_SWITCH_KEY + "=0")
        out = "\n".join(lines) + "\n"
        tmp = env_path.with_name(env_path.name + ".watchdog.tmp")
        tmp.write_text(out, encoding="utf-8")
        try:
            os.chmod(tmp, env_path.stat().st_mode & 0o777)
        except OSError:
            pass
        os.replace(tmp, env_path)
    except OSError as e:
        return False, str(e)[:200], backup.name
    if _switch_is_on(_read_builtin_switch(env_path)):
        return False, "回读验证失败：开关仍为打开状态", backup.name
    return True, "", backup.name


def _builtin_switch_watchdog(state, dry_run=False, env_path=None,
                             notify_fn=None, now_str=None):
    """看门狗一轮。state 为 gate 状态 dict（就地更新防抖记录，调用方落盘）。
    返回结果 dict；绝不抛异常。dry_run 时只报告、不改文件、不通知。"""
    now_str = now_str or time.strftime("%Y-%m-%d %H:%M:%S")
    notify_fn = notify_fn or _re0_send_telegram
    result = {"checked_at": now_str, "switch": None, "action": "none",
              "notified": False, "error": ""}
    wd = state.setdefault(RE0_WATCHDOG_STATE_KEY, {})
    try:
        # 先补发上一轮没发出去的通知
        pending = wd.get("pending_notify") or ""
        if pending and not dry_run:
            ok, _err = notify_fn(pending)
            if ok:
                wd["pending_notify"] = ""
                result["notified"] = True
                print("[re0-watchdog] 补发上一轮通知成功")
        path = Path(env_path) if env_path else _user_env_path()
        if path is None:
            result["action"] = "no_env_file"
            return result
        value = _read_builtin_switch(path)
        result["switch"] = value
        if not _switch_is_on(value):
            # 开关正常关闭：清防抖标记，下次被打开重新通知
            if wd.get("alerted_fingerprint"):
                wd["alerted_fingerprint"] = ""
            return result
        try:
            fingerprint = "%s:%s" % (int(path.stat().st_mtime), value)
        except OSError:
            fingerprint = "unknown:%s" % value
        if dry_run:
            result["action"] = "would_disable"
            print("[re0-watchdog] dry_run：内置开关为打开状态，未改动")
            return result
        ok, err, backup_name = _disable_builtin_switch(path, now_str)
        if ok:
            result["action"] = "disabled"
            result["backup"] = backup_name
            print("[re0-watchdog] 发现内置 Re0 监控开关被打开，"
                  "已自动关闭（备份 %s）" % backup_name)
            text = ("⚠️ TTD 内置 Re0 监控开关被打开，已自动关闭\n"
                    "时间：%s\n"
                    "开关：%s 已改回 0（改前备份 %s）\n"
                    "说明：已回读确认开关为0（TTD热读以其日志为准，gate停跑则无人看守）；内置监控无查缺去重、与 gate 双跑会重复扣分；"
                    "Re0 频道仍由工具箱 gate 监控入库，不受影响。"
                    % (now_str, RE0_BUILTIN_SWITCH_KEY, backup_name))
        else:
            result["action"] = "disable_failed"
            result["error"] = err
            print("[re0-watchdog] 自动关闭内置开关失败：%s" % err)
            if wd.get("alerted_fingerprint") == fingerprint:
                return result  # 同一事件已告警，不刷屏
            text = ("🚨 TTD 内置 Re0 监控开关被打开，自动关闭失败\n"
                    "时间：%s\n"
                    "原因：%s\n"
                    "请手动在 TTD 界面关闭内置 Re0 监控；在此之前它与 "
                    "gate 双跑，可能重复扣分。" % (now_str, err))
        wd["alerted_fingerprint"] = fingerprint
        wd["last_action"] = result["action"]
        wd["last_action_at"] = now_str
        sent, send_err = notify_fn(text)
        result["notified"] = bool(sent)
        if not sent:
            wd["pending_notify"] = text
            print("[re0-watchdog] 通知发送失败，下轮补发：%s" % send_err)
        return result
    except Exception as e:  # noqa: BLE001 - 看门狗绝不阻断 gate 主链
        result["action"] = "error"
        result["error"] = str(e)[:200]
        print("[re0-watchdog] 检查异常（不影响 gate）：%s" % result["error"])
        return result


def _points_line(label, round_points, today_total, cap, balance_info):
    bal_pts = balance_info.get("points") if isinstance(balance_info, dict) else None
    bal_str = ("%d 分" % bal_pts) if bal_pts is not None else "未知"
    fetched_at = (balance_info or {}).get("fetched_at") or ""
    bal_suffix = ("（快照 %s）" % fetched_at) if fetched_at else ""
    return ("积分 %s：本次 %d 分 / 今日 %d/%d 分 / 余额 %s%s"
            % (label, round_points, today_total, cap, bal_str, bal_suffix))


def _re0_format_notify(transferred_packs, round_points, today_total, balance_info,
                       unknown_count=0, cap_skipped_count=0,
                       hdhaven_packs=None, hdhaven_round_points=0,
                       hdhaven_today_total=0, hdhaven_balance_info=None,
                       hdhaven_cap=100):
    """积分监控解锁转存汇总（v2.4.17 哥哥批准版式）。

    Re0 与栖影频道监控解锁合并一份：标题统一、来源频道监控、
    积分两行都显（没动静写 0）、明细每包标来源。栖影今日上限
    读 TTD 栖影限额（MP 联动同步，实读 100 分），不写死 200。
    """
    hdhaven_packs = hdhaven_packs or []
    bal_k = balance_info.get("points") if isinstance(balance_info, dict) else None
    triple = "%d/%d/%s" % (round_points, today_total,
                           bal_k if bal_k is not None else "未知")
    lines = [
        "📡 积分监控解锁转存汇总",
        "来源：频道监控",
        _points_line("Re0", round_points, today_total,
                     DAILY_POINTS_CAP, balance_info),
        _points_line("栖影", hdhaven_round_points, hdhaven_today_total,
                     hdhaven_cap or 100, hdhaven_balance_info or {}),
        "明细（共 %d 包）："
        % (len(transferred_packs) + len(hdhaven_packs)),
    ]
    for p in transferred_packs:
        cost_label = "0 分/已解锁" if p.get("free") else ("%d 分" % (p.get("points") or 0))
        lines.append("· [Re0] 《%s》S%02d %s（%d 集，%s，帖 #%s）" % (
            p.get("title") or "未知剧集",
            p.get("season") or 1,
            p.get("eps_text") or "",
            p.get("eps_count") or 0,
            cost_label,
            p.get("msg_id") or "",
        ))
    for p in hdhaven_packs:
        cost_label = ("0 分/免费" if not (p.get("points") or 0)
                      else "%d 分" % (p.get("points") or 0))
        lines.append("· [栖影] 《%s》（%s）" % (
            p.get("title") or "栖影资源", cost_label))
    extras = []
    if unknown_count:
        extras.append("%d 帖遇 503/请求异常结果未知（请到 TTD 网页核对）" % unknown_count)
    if cap_skipped_count:
        extras.append("%d 帖因触及今日 %d 分上限跳过" % (cap_skipped_count, DAILY_POINTS_CAP))
    if extras:
        lines.append("提醒：" + "；".join(extras))
    return "\n".join(lines), triple


def _hdhaven_monitor_pending(data_dir, state):
    """栖影频道监控解锁待汇总事件（v2.4.17）。

    只认 trigger=channel_monitor（栖影 handle_message 标记后
    resolve 落盘）；手动/TTD搜索解锁不进监控汇总，避免与整合
    通知重复。游标存 gate state，首次播种为当前时刻不回溯。
    返回 (packs, round_points, new_cursor)。
    """
    cursor = _as_int(state.get("hdhaven_summary_cursor"))
    if cursor is None:
        state["hdhaven_summary_cursor"] = int(time.time())
        return [], 0, state["hdhaven_summary_cursor"]
    packs = []
    new_cursor = cursor
    # P0-9 秒级游标同秒不漏：at==cursor 且未在 seen 里的
    # 事件仍收；seen 只记游标秒已汇总的 slug@at。
    seen = set(state.get("hdhaven_summary_seen") or [])
    for e in _hdhaven_unlock_events(data_dir, limit=200):
        at = int(e.get("at") or 0)
        if at < cursor:
            continue
        if str(e.get("trigger") or "") != "channel_monitor":
            continue
        key = "%s@%d" % (e.get("slug") or "", at)
        if at == cursor and key in seen:
            continue
        packs.append({"title": e.get("title") or "栖影资源",
                      "points": max(0, _as_int(e.get("points"), 0) or 0),
                      "slug": e.get("slug") or "", "at": at,
                      "key": key})
        new_cursor = max(new_cursor, at)
    return packs, sum(p["points"] for p in packs), new_cursor


def _send_merged_summary(data_dir, state, result, re0_packs,
                         re0_round_points, re0_today_total,
                         unknown_count=0, cap_skipped_count=0):
    """发合并汇总一份（Re0+栖影）；任一有动静才发。

    P0-9：有 pending 时本轮新包合并进同一份一起发/一起
    存 pending，不再只补发 pending 吞掉本轮新包；栖影
    游标+同秒 seen 只在成功后推进。绝不抛异常影响主链。
    """
    try:
        pending = state.get("pending_summary") or {}
        haven_packs, haven_round, haven_cursor = \
            _hdhaven_monitor_pending(data_dir, state)
        # pending 已含游标前的栖影包：只取 pending 游标之后
        # 的新栖影包合并，避免重复汇总。
        if pending.get("text"):
            _pc = int(pending.get("cursor") or 0)
            _pkeys = set(pending.get("keys") or [])
            haven_packs = [pk for pk in haven_packs
                           if int(pk.get("at") or 0) > _pc
                           or pk.get("key") not in _pkeys]
            haven_round = sum(pk["points"] for pk in haven_packs)
            haven_cursor = max([_pc] + [int(pk.get("at") or 0)
                                        for pk in haven_packs])
        if not pending.get("text") and not re0_packs \
                and not haven_packs:
            result["gate_notify"] = {"attempted": False,
                                     "sent": False, "triple": "",
                                     "reason": ""}
            return False
        msg_text = ""
        triple = pending.get("triple") or ""
        if re0_packs or haven_packs or not pending.get("text"):
            haven = _hdhaven_status(data_dir)
            haven_today = haven.get("today_total")
            if haven_today is None:
                haven_today = haven_round
            haven_cap = (haven.get("forward_daily_points")
                         or haven.get("limit") or 100)
            msg_text, triple = _re0_format_notify(
                re0_packs, re0_round_points, re0_today_total,
                _re0_user_points(data_dir),
                unknown_count=unknown_count,
                cap_skipped_count=cap_skipped_count,
                hdhaven_packs=haven_packs,
                hdhaven_round_points=haven_round,
                hdhaven_today_total=int(haven_today or 0),
                hdhaven_balance_info={"points": haven.get("points")},
                hdhaven_cap=int(haven_cap or 100))
        if pending.get("text") and msg_text:
            msg_text = pending["text"] + chr(10)*2 + msg_text
        elif pending.get("text"):
            msg_text = pending["text"]
        _keys = list(pending.get("keys") or []) + [
            pk["key"] for pk in haven_packs if pk.get("key")]
        sent_ok, err_reason = _re0_send_telegram(msg_text)
        result["gate_notify"] = {"attempted": True, "sent": sent_ok,
                                 "triple": triple, "reason": err_reason}
        if sent_ok:
            state["hdhaven_summary_cursor"] = haven_cursor
            state["hdhaven_summary_seen"] = [
                k for k in _keys
                if k.rsplit("@", 1)[-1] == str(haven_cursor)]
            state["pending_summary"] = {}
            result["notes"].append(
                "已发积分监控解锁转存汇总（Re0 %d 包/栖影 %d 包，"
                "积分三元组 %s）。"
                % (len(re0_packs), len(haven_packs), triple))
            print("[re0-gate] 合并汇总通知发送成功（%s）" % triple)
        else:
            state["pending_summary"] = {
                "text": msg_text, "cursor": haven_cursor,
                "triple": triple, "keys": _keys}
            result["notes"].append(
                "积分监控汇总通知发送失败，下轮补发（不影响转存）：%s"
                % err_reason)
            print("[re0-gate] 合并汇总通知发送失败，下轮补发：%s"
                  % err_reason)
        return sent_ok
    except Exception as e:  # noqa: BLE001 - 通知绝不影响主链
        safe_e = re.sub(r"bot[0-9A-Za-z:_-]+", "bot***", str(e))[:120]
        result["gate_notify"] = {"attempted": True, "sent": False,
                                 "triple": "", "reason": safe_e}
        result["notes"].append("积分监控汇总通知异常（不影响转存）：%s"
                               % safe_e)
        return False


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
    收 R（进行中）/P（待定）/S（已暂停）状态剧集作元数据（v2.3.10：P 状态免费帖此前被漏检，
    哥哥定口径免费不受订阅状态限制、拉到就转存，付费仍查缺去重）；
    订阅关口只拦未订阅，R/P/S 都放行；免费直接转，付费 P 不解锁、R/S 查缺。支持同剧多季订阅共存。"""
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
        state = str(sub.get("state", "")).strip()
        if state not in ("R", "P", "S"):
            continue
        media_type = str(sub.get("type", "")).strip()
        total = _as_int(sub.get("total_episode", sub.get("total")), 0) or 0
        is_movie = media_type in ("电影", "movie", "Movie")
        if not is_movie and total <= 0:
            continue
        # 2.6.21 P2-2：电影订阅以 season=0/eps=[1] 入索引，Re0 电影帖可认剧。
        season = 0 if is_movie else (_as_int(sub.get("season"), 1) or 1)
        start = 1 if is_movie else (_as_int(sub.get("start_episode", sub.get("start")), 1) or 1)
        have = _parse_note(sub.get("note"))
        entry = {"id": _as_int(sub.get("id")),
                 "media_type": "movie" if is_movie else "tv",
                 "title": str(sub.get("name", "") or "").strip(),
                 "year": _as_int(sub.get("year")), "state": state,
                 "season": season, "start": start,
                 "total": 1 if is_movie else total,
                 "have": have}
        by_tmdb_season[(tmdb_id, season)] = entry
        seasons = by_tmdb_seasons.setdefault(tmdb_id, [])
        if season not in seasons:
            seasons.append(season)
        norm = re.sub(r"[\s·・\-_()（）:：!！?？,，。/]+", "", entry["title"]).lower()
        if norm and tmdb_id not in (by_title.get(norm) or []):
            by_title.setdefault(norm, []).append(tmdb_id)
    return by_tmdb_season, by_tmdb_seasons, by_title


def _re0_should_transfer(free, missing_eps):
    """转存判定（v2.3.11 哥哥定稿流程）：认剧后先查积分，免费 0 分
    直接转存，不看订阅 P/R/S 状态、不看其他来源有没有；
    付费才查缺，有缺集才转存。"""
    if free:
        return True
    return bool(missing_eps)


def _re0_paid_episode_eligible(has_resource, downloading, transferring,
                               first_arrival):
    """付费唯一情况（v2.3.12 哥哥定）：既没有已有资源、又没有在下载
    或转存中、且本帖最先到达，四条件同时满足才可付费解锁。"""
    return (not has_resource and not downloading and not transferring
            and bool(first_arrival))


def _re0_paid_state_decision(state):
    """付费订阅状态判定（v2.3.21 Phase 1 规则 #10）：返回 (放行查缺, 跳过原因)。
    未订阅、待定（P）、暂停（S）一律不付费解锁，仅运行中（R）允许查缺与解锁。"""
    if state is None:
        return False, "付费包 MP 未订阅此剧/季不一致，不解锁"
    if state == "P":
        return False, "付费包订阅待定/下载中（P），不解锁防重复扣分"
    if state == "S":
        return False, "付费包订阅已暂停（S），不解锁不转存"
    if state != "R":
        return False, "付费包订阅状态 %s 未知，不解锁" % state
    return True, ""


def _re0_mp_plugin_post(mp_base, mp_token, endpoint, body, timeout=15):
    """调用 MpTtdLink 插件 POST 接口（x-api-key + 401 ?token= 回退）。"""
    url = mp_base.rstrip("/") + "/api/v1/plugin/MpTtdLink/" + endpoint.lstrip("/")
    status, payload, is_503 = _http(
        "POST", url, token=mp_token, token_style="x-api-key",
        body=body, timeout=timeout, retries=1)
    if status == 401 and mp_token:
        status, payload, is_503 = _http(
            "POST", url + "?token=" + urllib.parse.quote(str(mp_token)),
            body=body, timeout=timeout, retries=0)
    return status, payload, is_503


def _re0_v2_claim(mp_base, mp_token, *, sid, tmdb_id, season, eps, slug, title,
                  free, points, points_known, is_unlocked, media_type="tv"):
    """v2.4.0（Phase 2B）：向 MpTtdLink /claim 申请跨渠道原子认领与积分预留。
    返回 (status_tag, payload)：
    - ('claimed', data)     认领成功，携带 claim_id/claim_ids
    - ('conflict', data)    已被其他通道占用/暂停/冷却/超预算，应跳过
    - ('unsupported', None) 旧版 MpTtdLink 无 /claim 路由（404/405），回退兼容模式
    - ('error', msg)        网络或服务端异常（付费须 fail-closed）
    """
    body = {
        "sid": sid, "media_type": media_type or "tv", "tmdb_id": tmdb_id,
        "season": season, "episodes": list(eps or []),
        "purpose": "gapfill", "owner": "re0_gate", "source": "re0",
        # 渠道看触发行为：Re0 频道帖推来=频道监控（详情 Re0），
        # 不是 TTD 主动搜索。
        "origin_channel": "channel_monitor",
        "trigger_type": "channel_monitor",
        "trigger_detail": "频道新帖命中",
        "slug": slug, "title": title, "free": bool(free),
        "points": 0 if free else int(points or 0),
        "points_known": bool(points_known), "is_unlocked": bool(is_unlocked),
    }
    try:
        st, pay, _ = _re0_mp_plugin_post(mp_base, mp_token, "claim", body, timeout=15)
    except Exception as e:
        return "error", str(e)
    if st in (404, 405):
        return "unsupported", None
    if st != 200 or not isinstance(pay, dict):
        return "error", "HTTP %s" % st
    if "ok" not in pay:
        return "unsupported", None
    if pay.get("ok"):
        return "claimed", pay
    return "conflict", pay


def _re0_v2_claim_confirm(mp_base, mp_token, claim_ids, points_actual=0, unknown_503=False):
    """v2.4.0（Phase 2B）：向 MpTtdLink /claim_confirm 上报实扣积分或 503 占位（容错不阻断）。"""
    if not claim_ids:
        return
    try:
        _re0_mp_plugin_post(mp_base, mp_token, "claim_confirm", {
            "claim_id": claim_ids[0], "claim_ids": list(claim_ids),
            "points_actual": int(points_actual or 0),
            "unknown_503": bool(unknown_503), "owner": "re0_gate",
        }, timeout=10)
    except Exception as e:
        _log_debug("re0_gate claim_confirm 失败（不影响转存结果）: %s" % e)


def _re0_v2_claim_release(mp_base, mp_token, claim_ids, reason="转存明确失败"):
    """v2.4.0（Phase 2B）：仅在明确转存失败时调用 /claim_release 释放锁与退回预算（503 严禁调用）。"""
    if not claim_ids:
        return
    try:
        _re0_mp_plugin_post(mp_base, mp_token, "claim_release", {
            "claim_id": claim_ids[0], "claim_ids": list(claim_ids),
            "owner": "re0_gate", "reason": str(reason or "转存失败"),
        }, timeout=10)
    except Exception as e:
        _log_debug("re0_gate claim_release 失败: %s" % e)


def _re0_candidate_quality_text(item, post_text=""):
    """候选质量文本（v2.4.11）：标题/规格/标签拼给 MP 侧按选片
    维度与已有版比较，工具箱不自创比较口径。"""
    item = item if isinstance(item, dict) else {}
    parts = [str(item.get(k) or "") for k in (
        "title", "source_title", "quality", "resolution",
        "resource_specification", "resource_effect")]
    tags = item.get("technical_tags") or item.get("resource_spec_tags") or []
    if isinstance(tags, list):
        parts.extend(str(t) for t in tags)
    text = " ".join(x for x in parts if x).strip()
    return text or str(post_text or "")[:300]


def _re0_free_guard_decision(eps, detail, have_note, transferred_keys,
                             tmdb_id, season):
    """免费认领已有同集守卫（v2.4.11 沧元图 E109 实证，哥哥批准）：
    整包全部集数已有（账本 have / 订阅 note / 已转存记账）且
    候选未被证明优于已有版（not_better 非 False）→ 跳过整包，
    不转存不认领；有明确缺集 → 放行转存，认领只记缺集；
    状态未知且非全部已有 → 放行（不凭未知拦截免费新集）。
    返回 (skip, missing_eps, reason)。"""
    have, missing, unknown, proven_better = [], [], [], []
    for ep in eps or []:
        key = "%d:%d:%d" % (tmdb_id, season, ep)
        row = (detail or {}).get(key) or {}
        state = str(row.get("state") or "unknown")
        if ep in (have_note or set()) or key in (transferred_keys or set()) \
                or state == "have":
            have.append(ep)
            if row.get("not_better") is False:
                proven_better.append(ep)
        elif state == "missing":
            missing.append(ep)
        else:
            unknown.append(ep)
    if missing:
        return False, missing, "免费包含缺集 %s，放行转存" % missing[:10]
    if eps and len(have) == len(eps) and not proven_better:
        return True, [], ("免费包 %d 集全部已有且候选不优于已有版，"
                          "跳过不转存" % len(eps))
    if eps and len(have) == len(eps) and proven_better:
        return False, [], "免费包候选优于已有版（洗版），放行"
    return False, missing, "免费包已有状态未全确认，放行"


def _re0_ledger_check_detail(mp_base, mp_token, checks,
                             candidate_quality="", candidate_size=None):
    """批量调 MpTtdLink /ledger_check（只读），返回 {key: 结果行}
    （含 existing_quality/not_better，v2.4.11）。HTTP 失败抛
    RuntimeError。"""
    out = {}
    for i in range(0, len(checks), 200):
        batch = checks[i:i + 200]
        body = {"checks": [{"tmdb_id": c[0], "season": c[1], "episode": c[2],
                            "candidate_quality": candidate_quality,
                            "candidate_size": candidate_size}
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
                out["%s:%s:%s" % (r.get("tmdb_id"), r.get("season"), r.get("episode"))] = r
    return out


def _re0_ledger_check(mp_base, mp_token, checks):
    """兼容旧调用：只返回 {key: state}。"""
    detail = _re0_ledger_check_detail(mp_base, mp_token, checks)
    return {k: str((v or {}).get("state") or "unknown")
            for k, v in detail.items()}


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



def _parse_iso_ts(value):
    """2.6.21 P0-1：旧 pending_paid 记录只有 at 字符串时解析为时间戳；
    解析失败返回 None，由调用方按新记录标 at_ts，不抛 NameError。"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            from datetime import datetime, timezone
            return datetime.strptime(text, fmt).replace(
                tzinfo=timezone.utc).timestamp()
        except Exception:
            continue
    return None


def _prune_pending_paid(pending_paid, now=None, ttl=86400):
    """v2.3.21（Phase 1）：清理超过 24h TTL 的 pending_paid 残留，防止永久锁集。"""
    now = now or time.time()
    out = {}
    for k, v in (pending_paid or {}).items():
        if not isinstance(v, dict):
            continue
        ts = v.get("at_ts")
        if ts is None:
            ts = _parse_iso_ts(v.get("at"))
        if ts is None:
            v = dict(v)
            v["at_ts"] = now
            out[k] = v
        elif now - float(ts) <= ttl:
            out[k] = v
    return out


def _prune_first_seen(first_seen, now=None):
    now=now or time.time(); out={}
    for k,v in (first_seen or {}).items():
        if not isinstance(v,dict): continue
        at=v.get("at_ts")
        if at is None:
            # 旧记录无时间戳：保留但标时间，7天后过期
            v=dict(v); v["at_ts"]=now; out[k]=v
        elif now-float(at) <= 7*86400:
            out[k]=v
    return out

def _re0_clamp_threshold(v):
    v=_as_int(v,RE0_DEFAULT_MAX_POINTS)
    if v is None or v<0: return RE0_DEFAULT_MAX_POINTS
    return min(v,10)

def _re0_active_eps(ttd_base, ttd_token, mp_base, mp_token, title, target_season=None):
    """查下载中/转存中集数（v2.3.21 Phase 1）：拆分 dl_known/tr_known 独立判定并校验季号。
    任一侧查询失败返回对应侧 None，由上层对付费解锁 fail-closed。"""
    downloading = set()
    transferring = set()
    tr_known = False
    dl_known = False
    try:
        st, pay, _ = _http("GET", ttd_base + "/api/transfer-history?source=115%E7%BD%91%E7%9B%98",
                           token=ttd_token, token_style="bearer", timeout=15, retries=0)
        if st == 200:
            tr_known = True
            for r in _as_list(pay):
                if isinstance(r, dict) and title and title in str(r.get("title") or r.get("name") or ""):
                    ok, ep_season, eps, flag = _re0_parse_episodes(
                        str(r.get("title") or "") + " " + str(r.get("episode") or ""))
                    if target_season is not None and ep_season is not None and ep_season != target_season:
                        continue
                    transferring.update(eps or [])
    except Exception:
        pass
    for path in ("/api/v1/download/list", "/api/v1/download/"):
        try:
            st, pay, _ = _mp_get(mp_base, mp_token, path)
            if st == 200:
                dl_known = True
                for r in _as_list(pay):
                    if isinstance(r, dict) and title and title in str(r.get("title") or r.get("name") or ""):
                        prog = r.get("progress")
                        if prog is None or float(prog) < 100:
                            ok, ep_season, eps, flag = _re0_parse_episodes(
                                str(r.get("title") or "") + " " + str(r.get("episodes") or ""))
                            if target_season is not None and ep_season is not None and ep_season != target_season:
                                continue
                            downloading.update(eps or [])
                break
        except Exception:
            continue
    return (downloading if dl_known else None, transferring if tr_known else None)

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
        result["notes"].append("未能读取 TTD 侧「REO 频道积分阈值」（TTD 设置项原名），本轮回退兜底值 %d 分。" % max_points)
    else:
        max_points = _re0_clamp_threshold(_ttd_thr)
        result["re0_threshold_source"] = "env"
    result["re0_max_points"] = max_points
    # v2.3.10 内置开关看门狗（插件内部逻辑，非外部 cron/巡检）：
    # gate 每轮运行先检查 TTD 内置 Re0 监控开关，被打开自动关回并通知。
    state = _re0_load_state(data_dir)
    watchdog = _builtin_switch_watchdog(state, dry_run=dry_run)
    result["builtin_switch_watchdog"] = watchdog
    if watchdog.get("action") == "disabled":
        result["notes"].append(
            "看门狗：发现 TTD 内置 Re0 监控开关被打开，已自动关闭并通知"
            "（备份 %s），gate 监控不受影响。" % (watchdog.get("backup") or "—"))
    elif watchdog.get("action") == "disable_failed":
        result["notes"].append(
            "看门狗：内置 Re0 监控开关被打开但自动关闭失败：%s"
            % (watchdog.get("error") or "未知原因"))
        result["failures"].append(
            "内置 Re0 监控开关自动关闭失败：%s" % (watchdog.get("error") or "未知原因"))
    if not dry_run:
        _re0_save_state(data_dir, state)
    enabled = params.get("re0_gate_enabled", True)
    enabled = True if enabled is None else bool(enabled)
    if not enabled:
        result["gate_enabled"] = False
        result["notes"].append("Re0 解锁 gate 开关已关，本轮空跑，未处理新帖。")
        _write_ledger(data_dir, result, {"tmdb": {}, "sub": {}})
        return result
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
        result["gate_cursor_after"] = cursor
        result["notes"].append("Re0 频道无新帖，游标 %d 不动。" % cursor)
        if not dry_run:
            # v2.4.17：Re0 没动静但栖影频道监控有解锁，也要发合并
            # 汇总一份（积分两行都显，Re0 本次写 0）。
            _ledger0 = _read_hdhive_ledger(data_dir)
            _today0 = gate_spent
            if _ledger0.get("available"):
                _today0 += ((_as_int(_ledger0.get("sub_total"), 0) or 0)
                            + (_as_int(_ledger0.get("other_total"), 0) or 0))
            _send_merged_summary(data_dir, state, result, [], 0, _today0)
            _re0_save_state(data_dir, state)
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
    # v2.3.12 最先到达记账：每集记首个到达帖的 slug，后到链接不付费。
    # 旧状态无此表时以已转存记账播种（已转存即已被抢先）。
    first_seen_eps = _prune_first_seen(state.get("first_seen_eps") if isinstance(state.get("first_seen_eps"),dict) else {})
    pending_paid = _prune_pending_paid(state.get("pending_paid") if isinstance(state.get("pending_paid"),dict) else {})
    spent.setdefault("records", [])
    ledger_today = _read_hdhive_ledger(data_dir)
    sub_spent = (_as_int(ledger_today.get("sub_total"), 0) or 0) if ledger_today.get("available") else 0
    # v2.3.16：内置监控等其他路径实际扣分（解锁日志对账差额）计入日上限
    other_spent = (_as_int(ledger_today.get("other_total"), 0) or 0) if ledger_today.get("available") else 0
    round_transferred_packs = []
    cap_skipped_count = 0
    # v2.3.9 积压保护：新帖过多视为积压补处理，本轮付费封顶
    backlog_cap = _re0_backlog_paid_cap(len(new_posts))
    round_paid_spent = 0
    if backlog_cap is not None:
        result["notes"].append(
            "积压保护：本轮新帖 %d 条超 %d 条，本轮付费解锁封顶 %d 分，"
            "超出跳过付费（免费照常）。"
            % (len(new_posts), RE0_BACKLOG_POSTS, backlog_cap))
        print("[re0-gate] 积压保护触发：新帖 %d 条，本轮付费封顶 %d 分"
              % (len(new_posts), backlog_cap))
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
        if tmdb_id is None:
            # 定稿流程第 2 步认剧：无 TMDB 编号且标题未唯一匹配订阅，
            # 认不出剧无法按 TMDB+季集记账，免费/付费都跳过。
            decide("skip", "认不出剧（无 TMDB 编号、标题未唯一匹配订阅），无法记账")
            decided_cursor = msg_id
            continue
        ok, season, eps, flag = _re0_parse_episodes(post["text"])
        if not ok:
            # 2.6.21 P2-2：无集数信息且订阅里有同 TMDB 电影时按电影处理。
            _movie_show = mp_by_tmdb_season.get((tmdb_id, 0)) if tmdb_id else None
            if _movie_show is not None and flag == "无集数信息":
                ok, season, eps, flag = True, 0, [1], "movie"
            else:
                decide("skip", "集数解析失败：%s" % flag)
                decided_cursor = msg_id
                continue
        sub_seasons = mp_by_tmdb_seasons.get(tmdb_id) if tmdb_id else None
        show = mp_by_tmdb_season.get((tmdb_id, season)) if tmdb_id else None
        # 定稿第 2 步认剧：未订阅不认；v2.3.21（Phase 1 规则 #10）：暂停（S）态订阅同时阻断免费与付费转存。
        if show is None:
            decide("skip", "未订阅此剧/季不一致，不认")
            decided_cursor = msg_id
            continue
        if str(show.get("state") or "").upper() == "S":
            decide("skip", "订阅已暂停（S），免费与付费均不转存")
            decided_cursor = msg_id
            continue
        if flag == "full" and show and show["total"]:
            eps = list(range(show["start"], show["total"] + 1))
        if flag != "full" and not eps:
            decide("skip", "解析出 0 集")
            decided_cursor = msg_id
            continue
        if len(eps) > 400:
            decide("skip", "包过大（%d 集），不处理" % len(eps))
            decided_cursor = msg_id
            continue
        # 最先到达记账（付费四条件之一）：本帖集数首次出现才记，
        # 后到帖同集 first_arrival=False，不付费（免费不受影响）。
        _first_eps = set()
        for ep in eps:
            _k = "%d:%d:%d" % (tmdb_id, season, ep)
            _seen = first_seen_eps.get(_k) or {}
            if _k not in first_seen_eps or _seen.get("slug") == post["slug"]:
                _first_eps.add(ep)

        # [1] 认剧（片名/TMDB/季集）后先查积分定免费/付费（v2.3.11 定稿）。
        # 免费 0 分直接转存，不看订阅 R/P/S/未订阅状态、不看其他来源
        # 有没有（同链接也转）；付费才匹配订阅与逐集查缺。
        search_title = (show or {}).get("title") or title
        try:
            status, payload, _ = _http(
                "POST", ttd_base + "/api/media/resources/search",
                token=ttd_token, token_style="bearer",
                body={"title": search_title, "tmdb_id": tmdb_id,
                      "media_type": (show or {}).get("media_type") or "tv",
                      "sources": ["re0"]})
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
        unlock_points = _as_int(item.get("unlock_points"), 0) or 0
        is_unlocked = bool(item.get("is_unlocked"))
        points_known = bool(item.get("points_known", True))
        unknown_as_free = bool(params.get("re0_unknown_points_as_free", True))
        # v2.4.1（Phase 2C 通用策略）：积分未知默认按 0 分/免费尝试，并强制服务端
        # enforce_points_limit=True, max_points=0 硬顶拦截，零误扣风险；
        # 若用户在 MP 侧关闭 re0_unknown_points_as_free，则回退严格跳过。
        if not is_unlocked and not points_known:
            if not unknown_as_free:
                decide("skip", "积分未知（points_known=false）且已关闭按免费尝试，不放行")
                decided_cursor = msg_id
                continue
            free = True
            actual_cost = 0
        else:
            free = (unlock_points == 0 or is_unlocked)
            actual_cost = 0 if free else unlock_points
        # v2.3.12：免费同链接也转，反正免费；记账照记但不拦截。
        if not free:
            # 付费才匹配订阅（定稿流程第 5 步）：关口只拦未订阅，
            # R/P/S 都放行；P 下载中不解锁，R/S 查缺。
            _state = (show or {}).get("state") if (sub_seasons and show) else None
            _ok_state, _state_reason = _re0_paid_state_decision(_state)
            if not _ok_state:
                decide("skip", _state_reason)
                decided_cursor = msg_id
                continue
            if flag == "full" and not eps:
                decide("skip", "全集合集但订阅无总集数，无法展开")
                decided_cursor = msg_id
                continue
            if actual_cost > max_points:
                decide("skip", "单条 %d 分超上限 %d 分" % (actual_cost, max_points))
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
            _dl_eps, _tr_eps = _re0_active_eps(
                ttd_base, ttd_token, mp_base, mp_token, show["title"] or title, target_season=season)
            if not ledger_today.get("available"):
                decide("skip","日上限台账不可读，付费 fail-closed 不解锁（免费照转）")
                decided_cursor=msg_id; continue
            for ep in eps:
                key = "%d:%d:%d" % (tmdb_id, season, ep)
                # 付费唯一情况四条件：无已有资源（note/账本 have）、
                # 无下载中（P 状态已在上方拦）、无转存中（gate 已转存
                # 记账/今日已整理/账本 transferred 归 have）、本帖最先
                # 到达（未被其他链接抢先记账）。任一不满足不付费。
                _has = ep in show["have"] or states.get(key) == "have"
                _transferring = key in transferred_eps or ep in org_eps or (_tr_eps is not None and ep in _tr_eps) or key in pending_paid
                _downloading = (_dl_eps is not None and ep in _dl_eps)
                _first = ep in _first_eps
                if (show or {}).get("media_type") != "movie" and (
                        key not in states or states.get(key) not in ("have","missing")):
                    continue  # 账本缺失/未知不得判缺，付费不放行（电影以 note+队列判定）
                if _dl_eps is None or _tr_eps is None:
                    continue  # 下载或转存任一队列查不到，付费 fail-closed 不放行
                if _re0_paid_episode_eligible(
                        _has, _downloading, _transferring, _first):
                    missing.append(ep)
            if not _re0_should_transfer(free, missing):
                decide("skip", "付费四条件不满足（已有/下载转存中/非最先），不解锁")
                decided_cursor = msg_id
                continue
            # 日上限自查：订阅台账 + gate 当日已花 + 本次实际花费
            if sub_spent + gate_spent + other_spent + actual_cost > DAILY_POINTS_CAP:
                cap_skipped_count += 1
                decide("skip", "日上限：今日已花 %d + 本次 %d 超 %d 分"
                       % (sub_spent + gate_spent + other_spent, actual_cost, DAILY_POINTS_CAP))
                decided_cursor = msg_id
                continue
            # v2.3.9 积压保护：积压轮次本轮付费封顶，超出跳过付费
            if (backlog_cap is not None
                    and round_paid_spent + actual_cost > backlog_cap):
                cap_skipped_count += 1
                decide("skip", "积压保护：本轮已付费 %d + 本次 %d 超封顶 %d 分，跳过付费"
                       % (round_paid_spent, actual_cost, backlog_cap))
                decided_cursor = msg_id
                continue

        # [4.5] 免费已有同集守卫（v2.4.11 哥哥批准，沧元图
        # E109 实证）：免费整包全部已有且不优于已有版时跳过，
        # 不转存、不建 claim；有缺集才转，claim 只记缺集。
        free_missing = None
        if free:
            try:
                _detail = _re0_ledger_check_detail(
                    mp_base, mp_token,
                    [(tmdb_id, season, ep) for ep in eps],
                    candidate_quality=_re0_candidate_quality_text(
                        item, post.get("text")),
                    candidate_size=item.get("size"))
                _skip_free, free_missing, _free_reason = \
                    _re0_free_guard_decision(
                        eps, _detail, show.get("have") or set(),
                        set(transferred_eps.keys()), tmdb_id, season)
            except Exception as e:
                _skip_free, free_missing = False, None
                result["notes"].append(
                    "帖 %d 免费已有守卫查账本失败，本轮放行：%s"
                    % (msg_id, e))
            if _skip_free:
                decide("skip", _free_reason, eps=eps)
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
        # v2.4.0（Phase 2B）：无论免费或付费，转存前先经 MP 统一认领账本原子认领（防跨渠道重复下载/转存/扣分）。
        v2_claim_ids = []
        _cl_tag, _cl_data = _re0_v2_claim(
            mp_base, mp_token,
            sid=(show or {}).get("id"), tmdb_id=tmdb_id, season=season,
            eps=(missing if not free else (free_missing or eps)), slug=post["slug"],
            title=title or (show or {}).get("title") or "",
            free=free, points=actual_cost,
            points_known=item.get("points_known", True),
            is_unlocked=is_unlocked,
            media_type=(show or {}).get("media_type") or "tv",
        )
        if _cl_tag == "conflict":
            decide("skip", "统一认领账本拦截：%s" % ((_cl_data or {}).get("message") or "已被其他通道认领"))
            decided_cursor = msg_id
            continue
        if _cl_tag == "error" and not free:
            decide("skip", "统一认领接口不可用，付费 fail-closed 不解锁（%s）" % str(_cl_data)[:80])
            decided_cursor = msg_id
            continue
        if _cl_tag == "claimed" and isinstance(_cl_data, dict):
            v2_claim_ids = list(_cl_data.get("claim_ids") or ([_cl_data["claim_id"]] if _cl_data.get("claim_id") else []))

        # v1.0.13：转存请求本身抛异常（连接中断/超时）时结果未知——可能已转存，
        # 按 503 同等处理：不记已转存、不重试、游标推进，下轮不再碰该帖。
        if not free:
            _now_ts = time.time()
            for ep in eps:
                pending_paid["%d:%d:%d" % (tmdb_id, season, ep)] = {
                    "slug": post["slug"], "points": actual_cost,
                    "at": time.strftime("%Y-%m-%d %H:%M:%S"), "at_ts": _now_ts,
                }
            # v2.3.21（Phase 1）：使用 decided_cursor 而非初始 cursor，防止游标倒退。
            state.update({"cursor": decided_cursor, "transferred_eps": transferred_eps,
                          "transferred_slugs": transferred_slugs, "first_seen_eps": first_seen_eps,
                          "pending_paid": pending_paid, "spent_today": spent})
            _re0_save_state(data_dir, state)
        try:
            status, payload, is_503 = _http(
                "POST", ttd_base + "/api/media/resources/transfer",
                token=ttd_token, token_style="bearer",
                body={"source": "re0", "provider": RE0_TARGET_PROVIDER,
                      "slug": post["slug"], "enforce_points_limit": True,
                      "max_points": 0 if free else unlock_points},
                timeout=60, retries=0)
        except Exception as e:
            # 严禁释放认领，标记 UNKNOWN_503 占位防重复扣分
            _re0_v2_claim_confirm(mp_base, mp_token, v2_claim_ids, points_actual=0, unknown_503=True)
            result["unknown_503"].append(
                "帖 %d 转存请求异常（%s），结果未知：可能已转存，请到 TTD 网页"
                "核对是否已转存，确认未转存再由订阅引擎兜底（不重试，防重复扣费）"
                % (msg_id, e))
            decide("unknown_503", "转存请求异常，结果未知")
            decided_cursor = msg_id
            continue
        if is_503:
            _re0_v2_claim_confirm(mp_base, mp_token, v2_claim_ids, points_actual=0, unknown_503=True)
            result["unknown_503"].append(
                "帖 %d 转存遇 503，结果未知：请到 TTD 网页核对是否已转存，"
                "确认未转存再由订阅引擎兜底（不重试，防重复扣费）" % msg_id)
            decide("unknown_503", "转存 503，结果未知")
            decided_cursor = msg_id
            continue
        if status != 200 or (isinstance(payload, dict) and payload.get("success") is False):
            # v2.3.21（Phase 1）+ v2.4.0（Phase 2B）：明确转存失败清理 pending_paid 并释放统一认领与退回预算。
            _re0_v2_claim_release(mp_base, mp_token, v2_claim_ids, reason="转存失败 HTTP %s" % status)
            if not free and tmdb_id is not None:
                for ep in eps:
                    pending_paid.pop("%d:%d:%d" % (tmdb_id, season, ep), None)
                state.update({"cursor": msg_id, "transferred_eps": transferred_eps,
                              "transferred_slugs": transferred_slugs, "first_seen_eps": first_seen_eps,
                              "pending_paid": pending_paid, "spent_today": spent})
                _re0_save_state(data_dir, state)
            result["failures"].append("帖 %d 转存失败，HTTP %s：%s"
                                      % (msg_id, status, str(payload)[:200]))
            decide("failed", "转存失败 HTTP %s" % status)
            decided_cursor = msg_id
            continue
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        show_title = title or (show or {}).get("title") or "未知剧集"
        eps_text = _missing_text(eps).replace("缺 ", "") if eps else "全集"
        if tmdb_id is not None:
            for ep in eps:
                transferred_eps["%d:%d:%d" % (tmdb_id, season, ep)] = {
                    "at": now_s, "slug": post["slug"], "points": actual_cost}
        transferred_slugs[post["slug"]] = now_s
        for ep in eps:
            _k="%d:%d:%d"%(tmdb_id,season,ep)
            first_seen_eps[_k]={"slug":post["slug"],"msg_id":msg_id,"at_ts":time.time()}
            pending_paid.pop(_k,None)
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
        _re0_v2_claim_confirm(mp_base, mp_token, v2_claim_ids, points_actual=actual_cost, unknown_503=False)
        if actual_cost>0:
            gate_spent += actual_cost
            spent["points"] = gate_spent
            round_paid_spent += actual_cost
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
        state.update({"cursor":decided_cursor,"transferred_eps":transferred_eps,"transferred_slugs":transferred_slugs,"first_seen_eps":first_seen_eps,"pending_paid":pending_paid,"spent_today":spent})
        _re0_save_state(data_dir,state)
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
        state["first_seen_eps"] = first_seen_eps
        state["pending_paid"] = pending_paid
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
            "日上限自查：订阅台账今日 %d 分 + gate 今日 %d 分 + 其他解锁 %d 分（共 %d 分），上限 %d 分。"
            % (sub_spent, gate_spent, other_spent,
               sub_spent + gate_spent + other_spent, DAILY_POINTS_CAP))
    else:
        result["notes"].append(
            "日上限自查：熔断台账不可读（%s），本次只按 gate 自身 %d 分计；"
            "若台账恢复后合计超限，熔断会在订阅侧拦住。"
            % (ledger_today.get("reason", "未知"), gate_spent))

    # v2.4.17 合并汇总：Re0/栖影任一频道监控有解锁就发一份，
    # 积分两行都显没动静写 0；发送失败下轮补发，不影响主链。
    if not dry_run:
        _send_merged_summary(
            data_dir, state, result, round_transferred_packs,
            result["gate_points_spent"],
            sub_spent + gate_spent + other_spent,
            unknown_count=len(result.get("unknown_503") or []),
            cap_skipped_count=cap_skipped_count)
        _re0_save_state(data_dir, state)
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


# ---- 115 分享 STRM 批次台账（v2.4.2，哥哥批准）----
# 背景：TTD 本体闭源，自建分享扫描/生成 STRM/清理源都在本体内部，
# 115 违规文件在生成 STRM 前被挡、进不了整理历史、日志无 115 原始返回。
# 本台账在工具箱侧补齐：①定时快照源目录清单（含 115 原始返回的脱敏版）
# ②解析 TTD 日志识别每次分享批次（定时/重启/手动）③整理结果回填同一批次
# ④异常逐条备注分享影视库是否已有 STRM 版 ⑤每日合并报告 + 红项/差额报警
# ⑥保留 90 天。边界：快照是分享前的清单，手动触发若在快照间隔内完成、
# 或 115 原始返回没有明确违规提示，只能标未解释，绝不猜违规。
# 隐私：115 Cookie 只经 TTD OpenAPI 在内存中使用，不落盘不进日志；
# 原始返回落库前去掉 pickcode/uid 等凭据类字段；不保存分享码/提取码。
SHARE_LEDGER_DB = "share_ledger.sqlite3"
SHARE_LEDGER_RETENTION_DAYS = 90
SHARE_LEDGER_SNAPSHOT_STALE_SEC = 3600
SHARE_LEDGER_FINALIZE_TIMEOUT_SEC = 6 * 3600
SHARE_LEDGER_VIOLATION_KEYWORDS = ("违规", "侵权", "版权投诉", "涉嫌违规", "违反相关规定")
_SHARE_LEDGER_RAW_DROP = frozenset({"pc", "pick_code", "pickcode", "fuuid", "uid", "fl"})


def _sl_ts(text):
    """'YYYY-MM-DD HH:MM:SS' -> epoch 秒（本地时区）；解析失败返回 None。"""
    try:
        return time.mktime(time.strptime(str(text)[:19], "%Y-%m-%d %H:%M:%S"))
    except (ValueError, TypeError, OverflowError):
        return None


def _sl_fmt(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) if ts else ""


def _sl_sanitize_raw(item):
    """115 原始返回脱敏：去掉 pickcode/uid 等凭据类字段，其余原样保留。"""
    out = {}
    if isinstance(item, dict):
        for k, v in item.items():
            if str(k).lower() in _SHARE_LEDGER_RAW_DROP:
                continue
            out[str(k)] = v if isinstance(v, (str, int, float, bool)) or v is None else str(v)[:500]
    return out


def _sl_violation_evidence(raw):
    """只有 115 原始提示明确写违规/侵权才返回证据文本；其余一律空（不猜）。"""
    if not isinstance(raw, dict):
        return ""
    for key in ("check_msg", "error", "msg", "message", "e"):
        val = raw.get(key)
        if isinstance(val, str) and val.strip():
            for kw in SHARE_LEDGER_VIOLATION_KEYWORDS:
                if kw in val:
                    return val.strip()[:300]
    return ""


def _sl_norm_title(text):
    s = str(text or "").lower()
    return re.sub(r"[\s\-_·.。:：,，、/\\|()（）\[\]{}'\"“”‘’]+", "", s)


def _sl_parse_identity(rel_path, name):
    """从相对路径/文件名解析 TMDB/年份/季集/片名（解析不到就留空，不猜）。"""
    rel = str(rel_path or "")
    nm = str(name or "")
    tmdb = None
    m = re.search(r"\{tmdb[-=](\d+)\}", rel) or re.search(r"\{tmdb[-=](\d+)\}", nm)
    if m:
        tmdb = _as_int(m.group(1))
    season = episode = None
    m = re.search(r"[Ss](\d{1,2})[Ee](\d{1,4})", nm) or re.search(r"[Ss](\d{1,2})[Ee](\d{1,4})", rel)
    if m:
        season, episode = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"第\s*(\d{1,4})\s*集", nm)
        if m:
            episode = int(m.group(1))
            ms = re.search(r"[Ss]eason\s*(\d{1,2})", rel, re.I)
            season = int(ms.group(1)) if ms else 1
    year = None
    m = re.search(r"\((19\d{2}|20\d{2})\)", rel) or re.search(r"[.\s(](19\d{2}|20\d{2})[.\s)]", nm)
    if m:
        year = int(m.group(1))
    title = ""
    parts = [p for p in rel.split("/") if p]
    for part in reversed(parts[:-1]):
        if re.fullmatch(r"[Ss]eason\s*\d+", part) or re.fullmatch(r"\d{4}", part):
            continue
        title = re.sub(r"\s*\{tmdb[-=]\d+\}\s*$", "", part)
        title = re.sub(r"\s*\((?:19|20)\d{2}\)\s*$", "", title).strip()
        break
    if not title:
        stem = re.sub(r"\.[A-Za-z0-9]{2,5}$", "", nm)
        stem = re.split(r"[.\s](?:19|20)\d{2}[.\s]|[.\s][Ss]\d{1,2}[Ee]\d+", stem)[0]
        title = stem.strip(".-_")
    return {"tmdb_id": tmdb, "year": year, "season": season,
            "episode": episode, "title": title}


def _sl_kind(name, media_exts, subs_exts):
    ext = str(name or "").rsplit(".", 1)[-1].lower() if "." in str(name or "") else ""
    if ext in media_exts:
        return "video"
    if ext in subs_exts:
        return "subtitle"
    return "other"


_SL_LOG_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})(?:\.\d+)? - (\S+) - (\w+) - (.*)$")


def _sl_dt(ts):
    from datetime import datetime
    try:
        return datetime.strptime(str(ts), "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return datetime.min


def _sl_parse_log_lines(lines):
    """解析 [115自建分享STRM] 日志行 -> 批次列表（纯函数，供测试）。

    触发分类（看行为不看日志措辞）：logger=server 为手动（网页触发）；
    每日 03:30 固定批为定时；TTD 启动标记后 180 秒内开始的批次为重启
    （重启后立即扫描，日志仍写「定时扫描结果」不作数）；无启动证据且
    带「定时扫描结果/异常」为定时器到期；其余标 unknown，不猜。
    """
    batches = []
    cur = None
    last_startup = None

    def _close(status=None):
        nonlocal cur
        if cur is None:
            return
        if status:
            cur["status"] = status
        if cur["status"] == "running":
            cur["status"] = "interrupted"
        cur["batch_id"] = "%s-%s-%s" % (
            cur["started_at"].replace("-", "").replace(":", "").replace(" ", "-"),
            cur["logger"], cur.get("scan_files") if cur.get("scan_files") is not None
            else (cur.get("first_level") or 0))
        batches.append(cur)
        cur = None

    def _start(ts, logger, first_level=None):
        nonlocal cur
        if cur is not None:
            _close()
        if logger == "server":
            trigger = "manual"
        elif ts[11:16] == "03:30":
            trigger = "scheduled"
        elif last_startup is not None and 0 <= (
                _sl_dt(ts) - _sl_dt(last_startup)).total_seconds() <= 180:
            trigger = "restart"
        else:
            trigger = "unknown"
        cur = {
            "batch_id": "", "started_at": ts, "finished_at": "",
            "logger": logger,
            "trigger": trigger,
            "status": "running", "first_level": first_level,
            "folder_id": "", "root_name": "", "scan_client": "",
            "scan_files": None, "unique_files": None,
            "transfer_errors": None, "retries": None,
            "video_generated": None, "subtitle_generated": None,
            "skipped_video": None, "skipped_subtitle": None,
            "cleaned_first_level": None, "delete_requests": None,
            "log_result": "", "error": "", "conflict_detail": [],
            "raw_lines": [],
        }

    for line in lines:
        m = _SL_LOG_RE.match(line.strip())
        if not m:
            continue
        ts = "%s %s" % (m.group(1), m.group(2))
        logger, msg = m.group(3), m.group(5)
        if "115分享STRM格式迁移" in msg and "启动检查" in msg:
            last_startup = ts
            continue
        if "115自建分享STRM" not in line:
            continue
        mm = re.search(r"已记录监控文件夹第一层项目\s*(\d+)\s*个", msg)
        if mm:
            _start(ts, logger, int(mm.group(1)))
            cur["raw_lines"].append(line.strip()[:400])
            continue
        mm = re.search(r"开始全量扫描：监控文件夹ID=(\d+)，原始目录名='([^']*)'，扫描端=(\S+)", msg)
        if mm:
            if cur is None:
                _start(ts, logger)
            cur["folder_id"], cur["root_name"], cur["scan_client"] = mm.groups()
            cur["raw_lines"].append(line.strip()[:400])
            continue
        if cur is None:
            continue
        cur["raw_lines"] = (cur["raw_lines"] + [line.strip()[:400]])[-40:]
        mm = re.search(r"全量扫描读取完成：.*文件记录数=(\d+).*传输错误数=(\d+)，重试数=(\d+)", msg)
        if mm:
            cur["scan_files"] = int(mm.group(1))
            cur["transfer_errors"] = int(mm.group(2))
            cur["retries"] = int(mm.group(3))
            continue
        mm = re.search(r"全量扫描校验通过：.*唯一文件数=(\d+)", msg)
        if mm:
            cur["unique_files"] = int(mm.group(1))
            continue
        if "全量扫描冲突" in msg or "本地路径冲突" in msg or "冲突文件详情" in msg:
            cur["status"] = "conflict"
            cur["conflict_detail"].append(msg[:400])
            continue
        mm = re.search(
            r"完成：视频\s*(\d+)，字幕\s*(\d+)，跳过视频\s*(\d+)，跳过字幕\s*(\d+)，"
            r"已清理本轮第一层项目\s*(\d+)\s*个，删除请求\s*(\d+)\s*次", msg)
        if mm:
            (cur["video_generated"], cur["subtitle_generated"],
             cur["skipped_video"], cur["skipped_subtitle"],
             cur["cleaned_first_level"], cur["delete_requests"]) = (
                int(x) for x in mm.groups())
            cur["finished_at"] = ts
            if cur["status"] == "running":
                cur["status"] = "completed"
            continue
        mm = re.search(r"定时扫描结果：(\S+)", msg)
        if mm:
            cur["log_result"] = mm.group(1)
            if cur["trigger"] == "unknown":
                cur["trigger"] = "scheduled"
            if not cur["finished_at"]:
                cur["finished_at"] = ts
            _close()
            continue
        mm = re.search(r"定时扫描异常[:：]\s*(.+)$", msg)
        if mm:
            cur["error"] = mm.group(1).strip()[:300]
            if cur["trigger"] == "unknown":
                cur["trigger"] = "scheduled"
            cur["finished_at"] = ts
            _close("conflict" if cur["status"] == "conflict" else "failed")
            continue
        if "等待" in msg and "下一次扫描" in msg:
            if not cur["finished_at"]:
                cur["finished_at"] = ts
            if cur.get("first_level") == 0 and cur.get("scan_files") is None:
                _close("empty")
            elif cur["status"] == "completed":
                _close("completed")
            elif cur["status"] in ("conflict", "failed"):
                _close(cur["status"])
            else:
                _close("interrupted")
            continue
    if cur is not None:
        _close()
    return batches


def _sl_db(data_dir):
    path = Path(data_dir) / SHARE_LEDGER_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=15)
    con.row_factory = sqlite3.Row
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS sl_meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS sl_batches (
            batch_id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT,
            trigger TEXT, logger TEXT, status TEXT, first_level INTEGER,
            folder_id TEXT, root_name TEXT, scan_files INTEGER,
            unique_files INTEGER, video_generated INTEGER,
            subtitle_generated INTEGER, skipped_video INTEGER,
            skipped_subtitle INTEGER, cleaned_first_level INTEGER,
            delete_requests INTEGER, log_result TEXT, error TEXT,
            snapshot_at TEXT, snapshot_files INTEGER, snapshot_confidence TEXT,
            organize_total INTEGER, organize_counts TEXT,
            anomaly_count INTEGER, red_count INTEGER, diffs TEXT,
            finalized INTEGER DEFAULT 0, reconciled_at TEXT,
            alarm_sent TEXT, reported_at TEXT, raw_log TEXT);
        CREATE TABLE IF NOT EXISTS sl_items (
            batch_id TEXT, fid TEXT, rel_path TEXT, name TEXT, size INTEGER,
            sha1 TEXT, kind TEXT, tmdb_id INTEGER, title TEXT, year INTEGER,
            season INTEGER, episode INTEGER, raw_json TEXT,
            violation INTEGER DEFAULT 0, violation_evidence TEXT,
            outcome TEXT, organize_status TEXT, organize_message TEXT,
            library_has INTEGER, library_match TEXT, library_confidence TEXT,
            PRIMARY KEY (batch_id, fid, rel_path));
        CREATE TABLE IF NOT EXISTS sl_snapshot_items (
            fid TEXT, rel_path TEXT, name TEXT, size INTEGER, sha1 TEXT,
            kind TEXT, tmdb_id INTEGER, title TEXT, year INTEGER,
            season INTEGER, episode INTEGER, raw_json TEXT,
            violation INTEGER DEFAULT 0, violation_evidence TEXT,
            PRIMARY KEY (fid, rel_path));
        CREATE TABLE IF NOT EXISTS sl_reports (
            report_date TEXT PRIMARY KEY, sent_at TEXT, batch_ids TEXT);
        CREATE TABLE IF NOT EXISTS sl_dup_cleanups (
            id INTEGER PRIMARY KEY AUTOINCREMENT, cleaned_at TEXT,
            rel_path TEXT, name TEXT, size INTEGER, sha1 TEXT,
            keep_fid TEXT, deleted_fid TEXT, status TEXT, error TEXT);
        """)
    con.commit()
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return con


def _sl_meta_get(con, key, default=""):
    row = con.execute("SELECT value FROM sl_meta WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def _sl_meta_set(con, key, value):
    con.execute("INSERT INTO sl_meta(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)))


def _sl_115_cookie(ttd_base, ttd_token):
    """经 TTD OpenAPI 取 115 Cookie（只在内存用，绝不落盘/进日志）。"""
    status, payload, _ = _http("POST", ttd_base.rstrip("/") + "/api/115/openapi-cookie",
                               token=ttd_token, body={}, retries=1)
    cookie = ""
    if isinstance(payload, dict):
        cookie = str(payload.get("cookie") or "")
    if status != 200 or not cookie:
        raise RuntimeError("115 Cookie 不可用（HTTP %s）" % status)
    return cookie


def _sl_115_list(cookie, cid):
    """列 115 目录一层（分页拉全）。返回原始 items 列表。"""
    items = []
    offset = 0
    while True:
        q = urllib.parse.urlencode({
            "aid": 1, "cid": cid, "o": "user_ptime", "asc": 0,
            "offset": offset, "show_dir": 1, "limit": 500,
            "natsort": 1, "format": "json"})
        req = urllib.request.Request(
            "https://webapi.115.com/files?" + q,
            headers={"Cookie": cookie, "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        if not isinstance(data, dict) or not data.get("state"):
            err = str((data or {}).get("error") or "未知错误")[:160]
            raise RuntimeError("115 目录读取失败：%s" % _redact_text(err))
        page = data.get("data") or []
        items.extend(page)
        total = _as_int(data.get("count"), len(items)) or len(items)
        offset += len(page)
        if not page or offset >= total:
            return items


def _sl_is_dir(item):
    return str(item.get("fc")) == "0" or (not item.get("fid") and bool(item.get("cid")))


def _sl_snapshot_items(cookie, folder_id, media_exts, subs_exts, top_items=None):
    """递归快照源目录全部文件清单（含脱敏原始返回）。"""
    out = []
    queue = [(str(folder_id), "", top_items)]
    seen_dirs = 0
    while queue:
        cid, prefix, prefetched = queue.pop(0)
        seen_dirs += 1
        if seen_dirs > 600:
            raise RuntimeError("源目录子目录过多（>600），快照中止防失控")
        items = prefetched if prefetched is not None else _sl_115_list(cookie, cid)
        for it in items:
            if not isinstance(it, dict):
                continue
            name = str(it.get("n") or it.get("name") or "")
            rel = (prefix + "/" + name) if prefix else name
            if _sl_is_dir(it):
                if it.get("cid"):
                    queue.append((str(it["cid"]), rel, None))
                continue
            raw = _sl_sanitize_raw(it)
            ident = _sl_parse_identity(rel, name)
            evidence = _sl_violation_evidence(raw)
            out.append({
                "fid": str(it.get("fid") or ""), "rel_path": rel, "name": name,
                "size": _as_int(it.get("s"), 0) or 0,
                "sha1": str(it.get("sha") or ""),
                "kind": _sl_kind(name, media_exts, subs_exts),
                "tmdb_id": ident["tmdb_id"], "title": ident["title"],
                "year": ident["year"], "season": ident["season"],
                "episode": ident["episode"],
                "raw_json": json.dumps(raw, ensure_ascii=False),
                "violation": 1 if evidence else 0,
                "violation_evidence": evidence,
            })
            if len(out) > 30000:
                raise RuntimeError("源目录文件过多（>30000），快照中止防失控")
    return out


def _sl_find_duplicates(items):
    """同目录同名（rel_path 相同）+同大小+同 SHA1 三同才算重复组。

    哥哥定（2026-12-24）：CD2 上传 115 偶发同目录建两个同名文件，
    三同直接删多余份保留一份；同名但大小/SHA1 不同不适用、绝不删。
    sha1 为空或 size<=0 证据不足不判。保留 fid 最小的一份（正常名），
    其余为待删。纯函数供测试。
    """
    groups = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        rel = str(it.get("rel_path") or "")
        fid = str(it.get("fid") or "")
        size = _as_int(it.get("size"), 0) or 0
        sha1 = str(it.get("sha1") or "").strip().upper()
        if not rel or not fid or size <= 0 or not sha1:
            continue
        groups.setdefault((rel, size, sha1), []).append(it)
    out = []
    for (rel, size, sha1), lst in sorted(groups.items()):
        fids = sorted({str(x.get("fid")) for x in lst},
                      key=lambda f: (0, int(f)) if f.isdigit() else (1, f))
        if len(fids) < 2:
            continue
        out.append({"rel_path": rel, "name": str(lst[0].get("name") or ""),
                    "size": size, "sha1": sha1, "keep_fid": fids[0],
                    "delete_fids": fids[1:]})
    return out


def _sl_find_true_conflicts(items):
    """同 rel_path 多份但非三同（异大小/异SHA1/证据缺失）=真冲突，隔离不删。

    v2.4.10 哥哥定：真冲突只隔离标🟡、其余继续，不抛 Traceback 整批。
    纯函数供测试。返回 [{rel_path,name,fids,variants}]。
    """
    groups = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        rel = str(it.get("rel_path") or "")
        fid = str(it.get("fid") or "")
        if not rel or not fid:
            continue
        groups.setdefault(rel, []).append(it)
    out = []
    for rel, lst in sorted(groups.items()):
        fids = sorted({str(x.get("fid")) for x in lst})
        if len(fids) < 2:
            continue
        variants = {((_as_int(x.get("size"), 0) or 0),
                     str(x.get("sha1") or "").strip().upper()) for x in lst}
        # 全部三同且证据齐 -> 走自动清理，不算真冲突
        if len(variants) == 1:
            size, sha1 = next(iter(variants))
            if size > 0 and sha1:
                continue
        out.append({"rel_path": rel,
                    "name": str(lst[0].get("name") or ""),
                    "fids": fids,
                    "variants": sorted(variants)})
    return out


def _sl_conflict_isolation(items):
    """冲突隔离分流（纯函数）：三同->自动删组；真冲突->隔离清单；不抛错。"""
    return {"auto_delete": _sl_find_duplicates(items),
            "isolated": _sl_find_true_conflicts(items)}


def _sl_clean_error(text):
    """日报/报警不展示 RuntimeError/Traceback 原文，翻成人话。"""
    t = str(text or "")
    if "本地路径冲突" in t or "重复 FID" in t or "全量扫描" in t:
        return "扫描冲突（同名文件冲突，已隔离处理）"
    t = re.sub(r"RuntimeError[:：]?\s*", "", t)
    t = t.split("Traceback")[0].strip()
    return t[:200]


def _sl_115_delete(cookie, fid):
    """经 115 webapi 把文件移入回收站删除。失败抛错，绝不静默。"""
    data = urllib.parse.urlencode({"fid[0]": str(fid)}).encode()
    req = urllib.request.Request(
        "https://webapi.115.com/rb/delete", data=data,
        headers={"Cookie": cookie, "User-Agent": "Mozilla/5.0",
                 "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        payload = json.loads(resp.read().decode("utf-8", "replace"))
    if not isinstance(payload, dict) or not payload.get("state"):
        err = str((payload or {}).get("error") or "未知错误")[:160]
        raise RuntimeError("115 删除失败：%s" % _redact_text(err))
    return True


def _sl_dup_cleanup_line(rec):
    name = str(rec.get("name") or rec.get("rel_path") or "")
    if rec.get("status") == "deleted":
        return "🧹 重复清理：%s｜同名同大小同SHA1，删多余份保留正常名" % name
    return "⚠️ 重复清理失败：%s｜%s" % (name, str(rec.get("error") or "")[:120])


def _sl_cleanup_duplicates(cookie, items, con, now_ts, delete_fn=None):
    """对三同重复组逐个删除多余份，记台账。返回 (records, remaining)。

    items 必须是本轮刚从 115 拉的新鲜清单（删前校验即三同分组本身）；
    单个删除失败只记失败不连带、不重试乱删，下一轮重新拉清单复核
    三同仍成立才再尝试。每轮上限 50 组防失控。
    """
    delete_fn = delete_fn or _sl_115_delete
    records = []
    deleted_fids = set()
    for grp in _sl_find_duplicates(items)[:50]:
        for fid in grp["delete_fids"]:
            rec = {"cleaned_at": _sl_fmt(now_ts), "rel_path": grp["rel_path"],
                   "name": grp["name"], "size": grp["size"],
                   "sha1": grp["sha1"], "keep_fid": grp["keep_fid"],
                   "deleted_fid": fid, "status": "deleted", "error": ""}
            try:
                delete_fn(cookie, fid)
                deleted_fids.add(fid)
            except Exception as e:
                rec["status"] = "failed"
                rec["error"] = _redact_text(e)[:300]
            records.append(rec)
            if con is not None:
                con.execute(
                    "INSERT INTO sl_dup_cleanups (cleaned_at,rel_path,name,"
                    "size,sha1,keep_fid,deleted_fid,status,error) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (rec["cleaned_at"], rec["rel_path"], rec["name"],
                     rec["size"], rec["sha1"], rec["keep_fid"],
                     rec["deleted_fid"], rec["status"], rec["error"]))
    if con is not None and records:
        con.commit()
    remaining = [i for i in (items or [])
                 if str(i.get("fid") or "") not in deleted_fids]
    return records, remaining


def _sl_top_signature(top_items):
    parts = []
    for it in top_items or []:
        if isinstance(it, dict):
            parts.append("%s:%s:%s" % (it.get("cid") or it.get("fid") or "",
                                       it.get("tu") or "", it.get("count") or ""))
    return "|".join(sorted(parts))


def _sl_organize_records(data_dir, start_ts, end_ts):
    """读整理历史中分享整理记录（只读），窗口 [start, end]。"""
    root = _toolbox_root(data_dir)
    candidates = []
    if root is not None:
        candidates += [root.parent / "organize" / "organize_history.db",
                       root / "organize" / "organize_history.db"]
    candidates.append(Path("/app/db/organize/organize_history.db"))
    db_path = next((p for p in candidates if p.exists()), None)
    if db_path is None:
        return None, "整理库不存在"
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
        try:
            rows = con.execute(
                "SELECT id,status,event_time,file_name,title,year,season_num,"
                "episode_num,tmdb_id,message,error_message "
                "FROM organize_history_records "
                "WHERE source='115网盘分享' AND event_time>=? AND event_time<=? "
                "ORDER BY id", (_sl_fmt(start_ts), _sl_fmt(end_ts))).fetchall()
        finally:
            con.close()
    except Exception as e:
        return None, "整理库读取失败：%s" % e
    keys = ("id", "status", "event_time", "file_name", "title", "year",
            "season_num", "episode_num", "tmdb_id", "message", "error_message")
    return [dict(zip(keys, r)) for r in rows], ""


def _sl_library_index(data_dir):
    """分享影视库 STRM 索引：只看文件名/路径，不读 STRM 内容（不碰分享码）。"""
    roots = []
    env_root = os.environ.get("SHARE_LEDGER_LIBRARY_DIR", "").strip()
    if env_root:
        roots.append(Path(env_root))
    roots.append(Path("/app/strm/115网盘/分享影视库"))
    root = _toolbox_root(data_dir)
    if root is not None:
        roots.append(root.parent.parent / "strm" / "115网盘" / "分享影视库")
    lib_root = next((p for p in roots if p.is_dir()), None)
    index = {"available": False, "root": "", "count": 0,
             "tmdb_ep": set(), "tmdb_any": set(),
             "title_ep": set(), "title_any": set()}
    if lib_root is None:
        return index
    count = 0
    for dirpath, _dirs, files in os.walk(lib_root):
        for fn in files:
            if not fn.lower().endswith(".strm"):
                continue
            count += 1
            rel = os.path.relpath(os.path.join(dirpath, fn), lib_root)
            ident = _sl_parse_identity(rel, fn)
            if ident["tmdb_id"]:
                index["tmdb_any"].add(ident["tmdb_id"])
                if ident["episode"] is not None:
                    index["tmdb_ep"].add(
                        (ident["tmdb_id"], ident["season"], ident["episode"]))
            tkey = (_sl_norm_title(ident["title"]), ident["year"])
            if tkey[0]:
                index["title_any"].add(tkey)
                if ident["episode"] is not None:
                    index["title_ep"].add(
                        tkey + (ident["season"], ident["episode"]))
    index.update({"available": True, "root": str(lib_root), "count": count})
    return index


def _sl_library_check(item, index):
    """异常条目库里是否已有 STRM 版：TMDB+季集高置信，片名年份集数低置信。"""
    if not index.get("available"):
        return None, "分享影视库不可读，未能核对", "unknown"
    tmdb = item.get("tmdb_id")
    season, episode = item.get("season"), item.get("episode")
    if tmdb:
        if episode is not None:
            if (tmdb, season, episode) in index["tmdb_ep"]:
                return 1, "TMDB %s S%sE%s 已有 STRM" % (tmdb, season, episode), "high"
            return 0, "TMDB %s S%sE%s 库里没有" % (tmdb, season, episode), "high"
        if tmdb in index["tmdb_any"]:
            return 1, "TMDB %s 已有 STRM" % tmdb, "high"
        return 0, "TMDB %s 库里没有" % tmdb, "high"
    tkey = (_sl_norm_title(item.get("title")), item.get("year"))
    if tkey[0]:
        if episode is not None:
            if tkey + (season, episode) in index["title_ep"]:
                return 1, "片名+年份+集数匹配已有 STRM（低置信）", "low"
            return 0, "片名+年份+集数未匹配（低置信）", "low"
        if tkey in index["title_any"]:
            return 1, "片名+年份匹配已有 STRM（低置信）", "low"
        return 0, "片名+年份未匹配（低置信）", "low"
    return None, "无 TMDB 且片名解析失败，未能核对", "unknown"


def _sl_stem(name):
    return _sl_norm_title(re.sub(r"\.[A-Za-z0-9]{2,5}$", "", str(name or "")))


_SL_TERMINAL_STATUS = ("success", "replace", "deleted", "skipped", "ignored")


def _sl_final_records(records):
    """v2.4.13：整理记录按文件去重取终局。

    同一文件重试产生的中间 failed/error 不算整理终局：有终局
    （success/replace/deleted/skipped/ignored）时只取最新一条终局，
    中间失败计为重试；无终局时只取最新一条（真失败仍计入差额）。
    返回 (终局记录列表, 重试次数, 重试文件数)。
    """
    groups = {}
    order = []
    for r in records or []:
        name = str(r.get("file_name") or "").strip().lower()
        if name:
            key = ("name", name)
        elif r.get("tmdb_id"):
            key = ("ep", str(r["tmdb_id"]), r.get("season_num"),
                   r.get("episode_num"))
        else:
            key = ("id", r.get("id"))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(r)
    finals, retry_count, retry_files = [], 0, 0
    for key in order:
        rows = sorted(groups[key],
                      key=lambda r: (str(r.get("event_time") or ""),
                                     r.get("id") or 0))
        terminal = [r for r in rows
                    if r.get("status") in _SL_TERMINAL_STATUS]
        if terminal:
            finals.append(terminal[-1])
            retries = [r for r in rows
                       if r.get("status") not in _SL_TERMINAL_STATUS]
            if retries:
                retry_count += len(retries)
                retry_files += 1
        else:
            finals.append(rows[-1])
            if len(rows) > 1:
                retry_count += len(rows) - 1
                retry_files += 1
    return finals, retry_count, retry_files

def _sl_reconcile(batch, items, organize_records, library_index, now_ts):
    """批次对账（纯函数）：差额方程 + 逐条结果 + 异常/红项。"""
    generated = (batch.get("video_generated") or 0) + (batch.get("subtitle_generated") or 0)
    skipped = (batch.get("skipped_video") or 0) + (batch.get("skipped_subtitle") or 0)
    scan = batch.get("scan_files")
    records, retry_count, retry_files = _sl_final_records(organize_records)
    counts = {}
    for r in records:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    if retry_count:
        counts["_retry"] = retry_count
        counts["_retry_files"] = retry_files
    diffs = []
    anomaly_expected = None
    if scan is not None and batch.get("status") == "completed":
        anomaly_expected = scan - generated - skipped
        if anomaly_expected < 0:
            diffs.append("扫描 %d < 生成 %d + 跳过 %d，差额 %d 对不平"
                         % (scan, generated, skipped, anomaly_expected))
    # v2.4.8：快照只认批次开始前的。批次完成/源清理后的空快照被错配
    # （如 03:30 批 03:33 快照=0）不产生差额；低置信快照同样不报差额，
    # 无触发前清单按未解释口径，不猜、不报红。
    _snap_ts = _sl_ts(batch.get("snapshot_at"))
    _start_ts = _sl_ts(batch.get("started_at"))
    _snap_ok = (_snap_ts is not None and _start_ts is not None
                and _snap_ts <= _start_ts
                and batch.get("snapshot_confidence") != "低置信")
    if _snap_ok and batch.get("snapshot_files") is not None \
            and scan is not None and batch["snapshot_files"] != scan:
        diffs.append("快照清单 %d ≠ 扫描文件数 %d（快照与触发之间有增删）"
                     % (batch["snapshot_files"], scan))
    by_stem = {}
    for r in records:
        by_stem.setdefault(_sl_stem(r.get("file_name")), []).append(r)
    by_ep = {}
    for r in records:
        if r.get("tmdb_id"):
            by_ep.setdefault((str(r["tmdb_id"]), r.get("season_num"),
                              r.get("episode_num")), []).append(r)
    used = set()
    anomalies = []
    item_updates = []
    for it in items:
        rec = None
        for cand in by_stem.get(_sl_stem(it.get("name")), []):
            if cand["id"] not in used:
                rec = cand
                break
        if rec is None and it.get("tmdb_id"):
            cands = [c for c in by_ep.get(
                (str(it["tmdb_id"]), it.get("season"), it.get("episode")), [])
                if c["id"] not in used]
            if len(cands) == 1:
                rec = cands[0]
        upd = dict(it)
        if rec is not None:
            used.add(rec["id"])
            upd["outcome"] = "organized"
            upd["organize_status"] = rec["status"]
            upd["organize_message"] = str(
                rec.get("message") or rec.get("error_message") or "")[:300]
            if not upd.get("tmdb_id") and rec.get("tmdb_id"):
                upd["tmdb_id"] = _as_int(rec["tmdb_id"])
        elif batch.get("status") == "completed" \
                and it.get("kind") in ("video", "subtitle"):
            upd["outcome"] = "anomaly_missing"
            upd["organize_status"] = ""
            upd["organize_message"] = "源已随本批清理（逐个记名于本台账）"
            has, match, conf = _sl_library_check(upd, library_index)
            upd["library_has"] = has
            upd["library_match"] = match
            upd["library_confidence"] = conf
            anomalies.append(upd)
        else:
            upd["outcome"] = "unknown"
            upd["organize_status"] = ""
            upd["organize_message"] = ""
        item_updates.append(upd)
    if items and batch.get("status") == "completed" \
            and anomaly_expected is not None \
            and len(anomalies) != max(anomaly_expected, 0):
        diffs.append("异常条目 %d ≠ 扫描差额 %d（清单匹配可能不全）"
                     % (len(anomalies), anomaly_expected))
    finished_ts = _sl_ts(batch.get("finished_at")) \
        or _sl_ts(batch.get("started_at")) or now_ts
    finalized = False
    if batch.get("status") in ("empty", "conflict", "failed", "interrupted"):
        finalized = True
    elif batch.get("status") == "completed":
        if generated == 0 or len(records) >= generated \
                or now_ts - finished_ts >= SHARE_LEDGER_FINALIZE_TIMEOUT_SEC:
            finalized = True
        if finalized and len(records) != generated:
            diffs.append("整理记录 %d ≠ 生成 STRM %d，差额 %d 对不平"
                         % (len(records), generated, len(records) - generated))
    red = [a for a in anomalies
           if a.get("violation") and a.get("library_has") == 0]
    deleted_records = [
        {"file_name": r.get("file_name") or "",
         "season_num": r.get("season_num"), "episode_num": r.get("episode_num"),
         "message": str(r.get("message") or r.get("error_message") or "")[:300]}
        for r in records if r.get("status") in ("deleted", "skipped")]
    return {
        "generated": generated, "skipped": skipped,
        "anomaly_expected": anomaly_expected,
        "organize_total": len(records), "organize_counts": counts,
        "retry_count": retry_count, "retry_files": retry_files,
        "anomalies": anomalies, "item_updates": item_updates,
        "diffs": diffs, "finalized": finalized, "red_count": len(red),
        "deleted_records": deleted_records,
    }


_SL_TRIGGER_TEXT = {"manual": "手动", "scheduled": "定时",
                    "restart": "重启", "unknown": "未知",
                    "scheduled_or_restart": "未知"}
_SL_STATUS_TEXT = {"completed": "完成", "empty": "空批", "conflict": "冲突中止",
                   "failed": "失败", "interrupted": "中断", "running": "进行中"}


_SL_ORGANIZE_TEXT = {"success": "新入库", "replace": "洗版入库",
                     "deleted": "跳过入库（删新）", "skipped": "跳过入库（删新）", "ignored": "忽略",
                     "failed": "失败", "error": "失败"}


def _sl_organize_text(counts):
    counts = counts or {}
    parts = ["新入库%d" % counts.get("success", 0),
             "洗版入库%d" % counts.get("replace", 0),
             "跳过入库（删新）%d" % counts.get("deleted", 0)]
    for k in sorted(counts):
        if k.startswith("_"):
            continue
        if k not in ("success", "replace", "deleted") and counts[k]:
            parts.append("%s%d" % (_SL_ORGANIZE_TEXT.get(k, "其他"), counts[k]))
    return " ".join(parts)


def _sl_gap_text(batch, detail):
    """扫描与生成差额构成：跳过 + 非视频/字幕（或未解释），对平才标注。"""
    scan = batch.get("scan_files")
    if scan is None or batch.get("status") != "completed":
        return ""
    gen = (batch.get("video_generated") or 0) + (batch.get("subtitle_generated") or 0)
    gap = scan - gen
    if gap <= 0:
        return ""
    skipped = (batch.get("skipped_video") or 0) + (batch.get("skipped_subtitle") or 0)
    anomaly = len((detail or {}).get("anomalies") or [])
    other = gap - skipped - anomaly
    bits = []
    if skipped:
        bits.append("跳过%d" % skipped)
    if anomaly:
        bits.append("异常%d" % anomaly)
    if other > 0:
        bits.append("非视频/字幕%d" % other)
    if not bits:
        bits.append("未解释%d" % gap)
    return "未生成%d（%s）" % (gap, "·".join(bits))


def _sl_batch_line(batch, detail):
    started = str(batch.get("started_at") or "")
    head = "%s%s触发" % (started[11:16],
                         _SL_TRIGGER_TEXT.get(batch.get("trigger"), ""))
    if batch.get("status") == "empty":
        return head + "｜源目录为空，无文件"
    gen = (batch.get("video_generated") or 0) + (batch.get("subtitle_generated") or 0)
    parts = []
    if batch.get("scan_files") is not None:
        parts.append("扫描%d生成%d" % (batch["scan_files"], gen))
    gap = _sl_gap_text(batch, detail)
    if gap:
        parts.append(gap)
    counts = (detail or {}).get("organize_counts") or {}
    if counts or batch.get("status") == "completed":
        parts.append(_sl_organize_text(counts))
    _retry = (detail or {}).get("retry_count") or counts.get("_retry") or 0
    if _retry:
        _rf = (detail or {}).get("retry_files") or counts.get("_retry_files") or 0
        parts.append("重试%d次（%d个文件）后恢复" % (_retry, _rf))
    if batch.get("status") not in ("completed", "empty"):
        parts.append(_SL_STATUS_TEXT.get(batch.get("status"),
                                         batch.get("status") or "?"))
    if batch.get("error"):
        parts.append("错误 %s" % _sl_clean_error(batch["error"]))
    return head + "｜" + "｜".join(parts)


def _sl_anomaly_line(a):
    name = a.get("rel_path") or a.get("name") or "?"
    if a.get("violation") and a.get("library_has") == 0:
        line = "🔴 %s｜违规且库里没有，需决定补实体库" % name
    elif a.get("violation"):
        line = "🟡 %s｜违规，库里已有，不用立即处理" % name
    else:
        line = "🟡 %s｜未解释异常，不用立即处理" % name
    if a.get("violation_evidence"):
        line += "｜115原始提示：%s" % a["violation_evidence"]
    if a.get("library_match"):
        line += "｜%s" % a["library_match"]
    return line


def _sl_deleted_line(rec):
    """删新明细一行：片名(+年份/季集)｜原因。解析不到片名就用文件名。"""
    name = str(rec.get("file_name") or "?")
    ident = _sl_parse_identity("", name)
    title = ident.get("title") or name
    if any("\u4e00" <= ch <= "\u9fff" for ch in title) and "." in title:
        title = title.split(".")[0]
    label = title
    if ident.get("year"):
        label += " (%d)" % ident["year"]
    season = rec.get("season_num") or ident.get("season")
    episode = rec.get("episode_num") or ident.get("episode")
    if episode is not None:
        label += " S%02dE%02d" % (season or 1, episode)
    reason = str(rec.get("message") or "").strip() or "原因未记录"
    return "跳过入库（删新）：%s｜%s" % (label, reason[:200])


def _sl_deleted_lines(detail, cap=20):
    recs = (detail or {}).get("deleted_records") or []
    lines = [_sl_deleted_line(r) for r in recs[:cap]]
    if len(recs) > cap:
        lines.append("…跳过入库（删新）共%d条，其余见台账" % len(recs))
    return lines


def _sl_render_daily_report(report_date, entries, pending, dup_cleanups=None,
                            true_conflicts=None):
    """v2.4.10 样张定稿：一眼结论最前、需你定单列、异常编号醒目、
    正常折叠、明细后置；全绿只发结论四数。"""
    entries = entries or []
    pending = pending or []
    dup_cleanups = dup_cleanups or []
    true_conflicts = true_conflicts or []
    total_scan = sum(b.get("scan_files") or 0 for b, _ in entries)
    total_gen = sum((b.get("video_generated") or 0)
                    + (b.get("subtitle_generated") or 0) for b, _ in entries)
    anomalies = [a for _, d in entries if d
                 for a in (d.get("anomalies") or [])]
    total_anomaly = len(anomalies)
    total_red = sum((d or {}).get("red_count") or 0 for _, d in entries)
    total_violation = sum(1 for a in anomalies if a.get("violation"))
    all_diffs = [x for _, d in entries if d for x in (d.get("diffs") or [])]
    conflict_batches = [b for b, _ in entries
                        if b.get("status") == "conflict"]
    bad_batches = [b for b, _ in entries
                   if b.get("status") not in ("completed", "empty")]
    dup_failed = [r for r in dup_cleanups if r.get("status") != "deleted"]
    dup_ok = [r for r in dup_cleanups if r.get("status") == "deleted"]
    total_deleted = sum(((d or {}).get("organize_counts") or {}).get(
        "deleted", 0) for _, d in entries)
    if total_red:
        icon, verdict = "🔴", "需决定补实体库"
    elif (total_anomaly or all_diffs or pending or dup_failed
          or bad_batches or true_conflicts):
        icon, verdict = "🟡", "有异常待观察"
        if conflict_batches and not total_violation:
            verdict = "无违规，%d批冲突已隔离" % len(conflict_batches)
    else:
        icon, verdict = "🟢", "全部正常"
    lines = ["%s 115分享STRM日报·%s·%s" % (icon, str(report_date)[5:], verdict),
             "━━━━━━━━━━━━",
             "一眼结论：扫描%d · 生成%d · 异常%d · 违规%d"
             % (total_scan, total_gen, total_anomaly, total_violation)]
    if total_red:
        need = "违规且库里没有%d条，需决定补实体库" % total_red
    elif true_conflicts:
        need = "真冲突隔离%d处（同名异大小/SHA1，未删），请确认保留哪份" % len(true_conflicts)
    elif dup_failed:
        need = "重复清理失败%d条，下轮自动重试" % len(dup_failed)
    else:
        need = "无"
    lines.append("需你定：%s" % need)
    if icon == "🟢" and not dup_ok and not total_deleted:
        if not entries:
            lines.append("今日无分享批次（源目录未触发或 TTD 未运行，请留意）。")
        return "\n".join(lines)
    # ⚠️ 注意：异常编号醒目（红项最前）
    notes = []
    reds = [a for a in anomalies
            if a.get("violation") and a.get("library_has") == 0]
    yellows = [a for a in anomalies if a not in reds]
    notes += [_sl_anomaly_line(a) for a in reds[:50]]
    if len(reds) > 50:
        notes.append("…违规待补共%d条，其余见台账" % len(reds))
    for b in bad_batches:
        started = str(b.get("started_at") or "")
        label = _SL_STATUS_TEXT.get(b.get("status"), b.get("status") or "?")
        detail = ""
        cd = b.get("conflict_detail") or []
        if cd:
            detail = "：" + _sl_clean_error(cd[0])[:120]
        elif b.get("error"):
            detail = "：" + _sl_clean_error(b["error"])[:120]
        notes.append("%s %s%s" % (started[11:16], label, detail))
    for c in true_conflicts[:20]:
        notes.append("真冲突隔离：%s（%d份同名异大小/SHA1，未删，其余继续）"
                     % (c.get("rel_path") or c.get("name") or "?", len(c.get("fids") or [])))
    notes += ["差额对不平：%s" % diff for diff in all_diffs]
    notes += [_sl_anomaly_line(a) for a in yellows[:20]]
    if len(yellows) > 20:
        notes.append("…其他异常共%d条，其余见台账" % len(yellows))
    notes += [_sl_dup_cleanup_line(r) for r in dup_failed]
    notes += ["未定稿（整理未收尾，下期补报）：%s" % _sl_batch_line(b, None)
              for b in pending]
    if notes:
        lines.append("")
        lines.append("⚠️ 注意（%d）" % len(notes))
        lines += ["%d. %s" % (i + 1, n) for i, n in enumerate(notes)]
    # ✅ 正常折叠
    normal = []
    if total_deleted:
        normal.append("跳过入库（删新）%d条：保留旧版删新，明细见下" % total_deleted)
    if dup_ok:
        normal.append("重复清理%d条：三同删多余份保留正常名" % len(dup_ok))
    _retry_total = sum(((d or {}).get("retry_count")
                        or ((d or {}).get("organize_counts") or {}).get("_retry")
                        or 0) for _, d in entries)
    if _retry_total:
        _retry_files = sum(((d or {}).get("retry_files")
                            or ((d or {}).get("organize_counts") or {}).get(
                                "_retry_files") or 0) for _, d in entries)
        normal.append("整理重试%d次（%d个文件）后全部处置，不算失败"
                      % (_retry_total, _retry_files))
    if not all_diffs:
        normal.append("台账对账：差额0，红灯%d" % total_red)
    no_snap = sum(1 for b, _ in entries if not b.get("snapshot_confidence"))
    if no_snap:
        normal.append("其中%d批无触发前清单，异常只能标未解释、不猜违规" % no_snap)
    if normal:
        lines.append("")
        lines.append("✅ 正常（折叠）")
        lines += ["· " + n for n in normal]
    # 📋 明细后置
    detail = [_sl_batch_line(batch, d) for batch, d in entries]
    deleted_lines = []
    for _b, d in entries:
        deleted_lines += _sl_deleted_lines(d)
    detail += deleted_lines[:21]
    detail += [_sl_dup_cleanup_line(r) for r in dup_ok[:21]]
    if detail:
        lines.append("")
        lines.append("📋 明细（后置，点开折叠）")
        lines.append("<blockquote expandable>")
        lines += detail
        lines.append("</blockquote>")
    lines.append("")
    lines.append("口径：扫描含全部文件，生成只计视频/字幕 STRM；"
                 "只有115原始提示明确违规才标违规，台账保留90天。")
    return "\n".join(lines)


def _sl_render_alarm(batch, detail):
    # v2.4.8：标题按红项分级，不再写死🔴。仅违规且库里没有才需决定
    # 补实体库；仅差额/黄灯异常🟡；无异常🟢（与日报定稿一致）。
    started = str(batch.get("started_at") or "")
    detail = detail or {}
    if detail.get("red_count"):
        icon, verdict = "🔴", "需决定补实体库"
    elif detail.get("anomalies") or detail.get("diffs") \
            or batch.get("status") not in ("completed", "empty"):
        icon, verdict = "🟡", "有异常待观察"
    else:
        icon, verdict = "🟢", "全部正常"
    lines = ["%s 115分享STRM报警·%s %s·%s"
             % (icon, started[5:10], started[11:16], verdict),
             "一眼结论：%s" % verdict,
             "需你定：%s" % ("补实体库" if detail.get("red_count") else "无"),
             _sl_batch_line(batch, detail)]
    for diff in detail.get("diffs") or []:
        lines.append("🟡 差额对不平：%s" % diff)
    for a in (detail.get("anomalies") or [])[:50]:
        if a.get("violation") or detail.get("diffs"):
            lines.append(_sl_anomaly_line(a))
    _deleted = _sl_deleted_lines(detail)
    if _deleted:
        lines.append("📋 明细（点开折叠）")
        lines.append("<blockquote expandable>")
        lines += _deleted
        lines.append("</blockquote>")
    return "\n".join(lines)


def _sl_read_log_lines(data_dir):
    roots = [Path("/app/db/log")]
    root = _toolbox_root(data_dir)
    if root is not None:
        roots.append(root.parent / "log")
    log_root = next((p for p in roots if p.is_dir()), None)
    if log_root is None:
        return [], "TTD 日志目录不存在"
    files = [log_root / "log.log"]
    for i in range(1, 5):
        day = time.strftime("%Y-%m-%d", time.localtime(time.time() - i * 86400))
        files.append(log_root / ("log.log." + day))
    lines = []
    for f in reversed(files):
        if not f.exists():
            continue
        try:
            with open(f, encoding="utf-8", errors="ignore") as fh:
                lines.extend(ln.rstrip("\n") for ln in fh
                             if "115自建分享STRM" in ln
                             or ("115分享STRM格式迁移" in ln
                                 and "启动检查" in ln))
        except OSError:
            continue
    return lines, ""


def _share_ledger(ttd_base, ttd_token, dry_run, data_dir, params=None):
    """115 分享 STRM 批次台账一轮：快照清单 -> 识别批次 -> 对账 -> 报告/报警。"""
    params = params or {}
    now_ts = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now_ts))
    result = {"action": "share_ledger", "dry_run": dry_run, "notes": [],
              "failures": [], "batches_today": 0, "anomalies_today": 0,
              "red_today": 0, "snapshot_files": None, "reports_sent": [],
              "alarms_sent": 0}
    env_map = _read_user_env_map()
    folder_id = str(env_map.get(
        "ENV_115_SHARE_STRM_SELF_TRANSFER_FOLDER_ID") or "").strip()
    enabled = str(env_map.get("ENV_115_SHARE_STRM_SELF_ENABLE") or "").strip() \
        in ("1", "true", "True")
    media_exts = {x.strip().lower() for x in str(
        env_map.get("ENV_115_SHARE_STRM_SELF_MEDIA_EXTS")
        or "mp4,mkv,avi,mov,ts,iso").split(",") if x.strip()}
    subs_exts = {x.strip().lower() for x in str(
        env_map.get("ENV_115_SHARE_STRM_SELF_SUBS_EXTS")
        or "ass,srt,ssa,sub,vtt").split(",") if x.strip()}
    if not enabled or not folder_id:
        result["notes"].append("115 自建分享 STRM 未启用或未配置源目录，台账本轮跳过。")
        return result
    log_lines, log_err = _sl_read_log_lines(data_dir)
    parsed = _sl_parse_log_lines(log_lines)
    if log_err:
        result["failures"].append(log_err)
    if dry_run:
        try:
            cookie = _sl_115_cookie(ttd_base, ttd_token)
            top = _sl_115_list(cookie, folder_id)
            items = _sl_snapshot_items(cookie, folder_id, media_exts, subs_exts, top)
            result["snapshot_files"] = len(items)
            result["notes"].append(
                "试运行：源目录当前清单 %d 个文件（未落库）。" % len(items))
            _dups = _sl_find_duplicates(items)
            _true_c = _sl_find_true_conflicts(items)
            if _true_c:
                result["notes"].append(
                    "试运行：真冲突隔离 %d 处（同名异大小/SHA1，未删）：%s"
                    % (len(_true_c), "；".join(c["name"] for c in _true_c[:10])))
            if _dups:
                result["notes"].append(
                    "试运行：检出三同重复 %d 组（同名同大小同SHA1，"
                    "正式运行自动删多余份）：%s"
                    % (len(_dups), "；".join(d["name"] for d in _dups[:10])))
        except Exception as e:
            result["failures"].append("试运行快照失败：%s" % _redact_text(e))
        result["notes"].append(
            "试运行：日志识别批次 %d 批（未落库、未发报告）。" % len(parsed))
        for b in parsed[-5:]:
            result["notes"].append(_sl_batch_line(b, None))
        return result
    con = _sl_db(data_dir)
    try:
        installed_at = _sl_meta_get(con, "installed_at")
        if not installed_at:
            installed_at = _sl_fmt(now_ts)
            _sl_meta_set(con, "installed_at", installed_at)
            con.commit()
        cutoff = _sl_fmt(now_ts - SHARE_LEDGER_RETENTION_DAYS * 86400)
        old_ids = [r[0] for r in con.execute(
            "SELECT batch_id FROM sl_batches WHERE started_at<?", (cutoff,))]
        for bid in old_ids:
            con.execute("DELETE FROM sl_items WHERE batch_id=?", (bid,))
        con.execute("DELETE FROM sl_batches WHERE started_at<?", (cutoff,))
        con.execute("DELETE FROM sl_reports WHERE report_date<?", (cutoff[:10],))
        con.execute("DELETE FROM sl_dup_cleanups WHERE cleaned_at<?", (cutoff,))
        con.commit()
        snapshot_at = _sl_meta_get(con, "snapshot_at")
        snapshot_age = now_ts - (_sl_ts(snapshot_at) or 0)
        _dup_cookie = None
        _fresh_items = None
        try:
            cookie = _sl_115_cookie(ttd_base, ttd_token)
            _dup_cookie = cookie
            top = _sl_115_list(cookie, folder_id)
            signature = _sl_top_signature(top)
            if signature != _sl_meta_get(con, "snapshot_signature") \
                    or snapshot_age >= SHARE_LEDGER_SNAPSHOT_STALE_SEC \
                    or _sl_meta_get(con, "snapshot_folder_id") != folder_id:
                items = _sl_snapshot_items(
                    cookie, folder_id, media_exts, subs_exts, top)
                _fresh_items = items
                con.execute("DELETE FROM sl_snapshot_items")
                con.executemany(
                    "INSERT OR REPLACE INTO sl_snapshot_items "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(i["fid"], i["rel_path"], i["name"], i["size"], i["sha1"],
                      i["kind"], i["tmdb_id"], i["title"], i["year"],
                      i["season"], i["episode"], i["raw_json"],
                      i["violation"], i["violation_evidence"]) for i in items])
                _sl_meta_set(con, "snapshot_at", _sl_fmt(now_ts))
                _sl_meta_set(con, "snapshot_signature", signature)
                _sl_meta_set(con, "snapshot_folder_id", folder_id)
                _sl_meta_set(con, "snapshot_count", len(items))
                con.commit()
                result["snapshot_files"] = len(items)
                result["notes"].append(
                    "已快照源目录清单 %d 个文件（含 115 原始返回脱敏版）。" % len(items))
            else:
                result["snapshot_files"] = _as_int(
                    _sl_meta_get(con, "snapshot_count"), 0)
                result["notes"].append(
                    "源目录清单未变化，沿用 %s 的快照（%s 个文件）。"
                    % (snapshot_at, result["snapshot_files"]))
        except Exception as e:
            result["failures"].append(
                "源目录快照失败（批次仍按日志/整理对账）：%s" % _redact_text(e))
        # v2.4.9 三同重复自动清理（哥哥定）：只在分享源目录清单内判，
        # 同 rel_path+同大小+同 SHA1 才删多余份。清单未刷新时先看存量
        # 快照有无重复组，有才重新拉新鲜清单复核后删，绝不凭旧快照删。
        try:
            _dup_items = _fresh_items
            if _dup_items is None and _dup_cookie:
                _stored = [dict(r) for r in con.execute(
                    "SELECT fid,rel_path,name,size,sha1 FROM sl_snapshot_items")]
                # v2.4.10 冲突隔离：存量有三同/真冲突，或日志有冲突批，
                # 都强制拉新鲜清单分流（三同自动删、真冲突隔离标黄），
                # 不等下一轮、不抛 Traceback 整批。
                _has_conflict_batch = any(
                    b.get("status") == "conflict" for b in parsed)
                if (_sl_find_duplicates(_stored)
                        or _sl_find_true_conflicts(_stored)
                        or _has_conflict_batch):
                    _dup_items = _sl_snapshot_items(
                        _dup_cookie, folder_id, media_exts, subs_exts)
            if _dup_items is not None:
                for _c in _sl_find_true_conflicts(_dup_items)[:20]:
                    result["notes"].append(
                        "🟡 真冲突隔离：%s（%d份同名异大小/SHA1，未删，其余继续）"
                        % (_c["rel_path"], len(_c["fids"])))
            if _dup_items is not None and _dup_cookie:
                _records, _remaining = _sl_cleanup_duplicates(
                    _dup_cookie, _dup_items, con, now_ts)
                for _rec in _records:
                    result["notes"].append(_sl_dup_cleanup_line(_rec))
                    if _rec["status"] != "deleted":
                        result["failures"].append(
                            "重复清理失败（%s）：%s"
                            % (_rec["name"], _rec["error"]))
                _deleted = [r["deleted_fid"] for r in _records
                            if r["status"] == "deleted"]
                if _deleted:
                    for _fid in _deleted:
                        con.execute(
                            "DELETE FROM sl_snapshot_items WHERE fid=?",
                            (_fid,))
                    _sl_meta_set(con, "snapshot_count", len(_remaining))
                    con.commit()
                    result["snapshot_files"] = len(_remaining)
        except Exception as e:
            result["failures"].append(
                "重复清理检查失败（未删任何文件）：%s" % _redact_text(e))
        for b in parsed:
            con.execute(
                "INSERT INTO sl_batches (batch_id,started_at,finished_at,trigger,"
                "logger,status,first_level,folder_id,root_name,scan_files,"
                "unique_files,video_generated,subtitle_generated,skipped_video,"
                "skipped_subtitle,cleaned_first_level,delete_requests,log_result,"
                "error,raw_log) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(batch_id) DO UPDATE SET "
                "finished_at=excluded.finished_at,trigger=excluded.trigger,"
                "status=excluded.status,scan_files=excluded.scan_files,"
                "unique_files=excluded.unique_files,"
                "video_generated=excluded.video_generated,"
                "subtitle_generated=excluded.subtitle_generated,"
                "skipped_video=excluded.skipped_video,"
                "skipped_subtitle=excluded.skipped_subtitle,"
                "cleaned_first_level=excluded.cleaned_first_level,"
                "delete_requests=excluded.delete_requests,"
                "log_result=excluded.log_result,error=excluded.error,"
                "raw_log=excluded.raw_log",
                (b["batch_id"], b["started_at"], b["finished_at"], b["trigger"],
                 b["logger"], b["status"], b["first_level"], b["folder_id"],
                 b["root_name"], b["scan_files"], b["unique_files"],
                 b["video_generated"], b["subtitle_generated"],
                 b["skipped_video"], b["skipped_subtitle"],
                 b["cleaned_first_level"], b["delete_requests"],
                 b["log_result"], b["error"],
                 json.dumps({"lines": b["raw_lines"],
                             "conflict_detail": b["conflict_detail"]},
                            ensure_ascii=False)))
        con.commit()
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM sl_batches ORDER BY started_at")]
        # v2.4.8 存量纠正：批次开始后才取的快照是错配（如完成清理后的
        # 空快照），未发日报的批次清掉配对与明细，按无触发前清单重对账；
        # 已发日报的历史批次不动。
        for batch in rows:
            _s_ts = _sl_ts(batch.get("snapshot_at"))
            _b_ts = _sl_ts(batch.get("started_at"))
            if _s_ts and _b_ts and _s_ts > _b_ts \
                    and not batch.get("reported_at"):
                con.execute("DELETE FROM sl_items WHERE batch_id=?",
                            (batch["batch_id"],))
                con.execute(
                    "UPDATE sl_batches SET snapshot_at=NULL,"
                    "snapshot_files=NULL,snapshot_confidence=NULL "
                    "WHERE batch_id=?", (batch["batch_id"],))
                batch["snapshot_at"] = None
                batch["snapshot_files"] = None
                batch["snapshot_confidence"] = None
        con.commit()
        snap_at = _sl_meta_get(con, "snapshot_at")
        snap_ts = _sl_ts(snap_at) or 0
        snap_count = _as_int(_sl_meta_get(con, "snapshot_count"), None)
        for idx, batch in enumerate(rows):
            if batch.get("snapshot_at") or not snap_ts:
                continue
            start_ts = _sl_ts(batch["started_at"]) or 0
            prev_finish = _sl_ts(rows[idx - 1]["finished_at"]) if idx > 0 else 0
            if prev_finish and snap_ts <= prev_finish:
                continue
            if snap_ts <= start_ts:  # v2.4.8 只认批次开始前的快照
                age = start_ts - snap_ts
                if batch.get("scan_files") is not None \
                        and snap_count == batch["scan_files"]:
                    conf = "高置信" if age <= 1800 else "中置信"
                elif batch.get("scan_files") is None:
                    conf = "中置信"
                else:
                    conf = "低置信"
                con.execute(
                    "INSERT OR IGNORE INTO sl_items (batch_id,fid,rel_path,name,"
                    "size,sha1,kind,tmdb_id,title,year,season,episode,raw_json,"
                    "violation,violation_evidence) SELECT ?,fid,rel_path,name,"
                    "size,sha1,kind,tmdb_id,title,year,season,episode,raw_json,"
                    "violation,violation_evidence FROM sl_snapshot_items",
                    (batch["batch_id"],))
                con.execute(
                    "UPDATE sl_batches SET snapshot_at=?,snapshot_files=?,"
                    "snapshot_confidence=? WHERE batch_id=?",
                    (snap_at, snap_count, conf, batch["batch_id"]))
                batch["snapshot_at"] = snap_at
                batch["snapshot_files"] = snap_count
                batch["snapshot_confidence"] = conf
        con.commit()
        library_index = None
        details = {}
        for idx, batch in enumerate(rows):
            if batch.get("finalized") and batch.get("reported_at"):
                continue
            start_ts = _sl_ts(batch["started_at"]) or now_ts
            finish_ts = _sl_ts(batch["finished_at"]) or start_ts
            # 整理窗口到下一非空批次为止：空批不截断上一批的整理回填
            next_start = None
            for later in rows[idx + 1:]:
                if later.get("status") != "empty":
                    next_start = _sl_ts(later["started_at"])
                    break
            win_end = min(next_start or (finish_ts + 12 * 3600),
                          finish_ts + 12 * 3600)
            if batch.get("status") == "completed":
                records, org_err = _sl_organize_records(
                    data_dir, finish_ts - 300, win_end)
                if records is None:
                    result["failures"].append(org_err)
                    records = []
            else:
                records = []
            items = [dict(r) for r in con.execute(
                "SELECT * FROM sl_items WHERE batch_id=?", (batch["batch_id"],))]
            detail = _sl_reconcile(batch, items, records,
                                   {"available": False}, now_ts)
            if detail["anomalies"]:
                if library_index is None:
                    library_index = _sl_library_index(data_dir)
                detail = _sl_reconcile(batch, items, records, library_index, now_ts)
            details[batch["batch_id"]] = detail
            for upd in detail["item_updates"]:
                con.execute(
                    "UPDATE sl_items SET outcome=?,organize_status=?,"
                    "organize_message=?,tmdb_id=?,library_has=?,library_match=?,"
                    "library_confidence=? WHERE batch_id=? AND fid=? AND rel_path=?",
                    (upd.get("outcome"), upd.get("organize_status"),
                     upd.get("organize_message"), upd.get("tmdb_id"),
                     upd.get("library_has"), upd.get("library_match"),
                     upd.get("library_confidence"), batch["batch_id"],
                     upd.get("fid"), upd.get("rel_path")))
            con.execute(
                "UPDATE sl_batches SET organize_total=?,organize_counts=?,"
                "anomaly_count=?,red_count=?,diffs=?,finalized=?,reconciled_at=? "
                "WHERE batch_id=?",
                (detail["organize_total"],
                 json.dumps(detail["organize_counts"], ensure_ascii=False),
                 len(detail["anomalies"]), detail["red_count"],
                 json.dumps(detail["diffs"], ensure_ascii=False),
                 1 if detail["finalized"] else 0, _sl_fmt(now_ts),
                 batch["batch_id"]))
            batch["finalized"] = 1 if detail["finalized"] else 0
            batch["anomaly_count"] = len(detail["anomalies"])
            batch["red_count"] = detail["red_count"]
        con.commit()
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM sl_batches ORDER BY started_at")]
        today_rows = [b for b in rows if str(b["started_at"])[:10] == today]
        result["batches_today"] = len(today_rows)
        result["anomalies_today"] = sum(
            b.get("anomaly_count") or 0 for b in today_rows)
        result["red_today"] = sum(b.get("red_count") or 0 for b in today_rows)

        def _detail_for(batch):
            if batch["batch_id"] in details:
                return details[batch["batch_id"]]
            items = [dict(r) for r in con.execute(
                "SELECT * FROM sl_items WHERE batch_id=? "
                "AND outcome='anomaly_missing'", (batch["batch_id"],))]
            deleted_records = []
            _rc = _rf = 0
            if batch.get("status") == "completed":
                _fin = _sl_ts(batch.get("finished_at")) \
                    or _sl_ts(batch.get("started_at")) or now_ts
                _next = None
                _seen = False
                for _later in rows:
                    if _later["batch_id"] == batch["batch_id"]:
                        _seen = True
                        continue
                    if _seen and _later.get("status") != "empty":
                        _next = _sl_ts(_later.get("started_at"))
                        break
                _win_end = min(_next or (_fin + 12 * 3600), _fin + 12 * 3600)
                _recs, _err = _sl_organize_records(
                    data_dir, _fin - 300, _win_end)
                _finals, _rc, _rf = _sl_final_records(_recs or [])
                deleted_records = [
                    {"file_name": r.get("file_name") or "",
                     "season_num": r.get("season_num"),
                     "episode_num": r.get("episode_num"),
                     "message": str(r.get("message")
                                    or r.get("error_message") or "")[:300]}
                    for r in _finals
                    if r.get("status") in ("deleted", "skipped")]
            _counts = json.loads(batch.get("organize_counts") or "{}")
            return {"anomalies": items, "deleted_records": deleted_records,
                    "red_count": batch.get("red_count") or 0,
                    "diffs": json.loads(batch.get("diffs") or "[]"),
                    "retry_count": _counts.get("_retry") or _rc,
                    "retry_files": _counts.get("_retry_files") or _rf,
                    "organize_counts": _counts}

        last_fail = _as_int(_sl_meta_get(con, "tg_last_fail_ts"), 0) or 0
        tg_throttled = 0 < now_ts - last_fail < 3600
        for batch in rows:
            if not batch.get("finalized") or batch.get("alarm_sent"):
                continue
            if str(batch["started_at"])[:10] < today:
                con.execute(
                    "UPDATE sl_batches SET alarm_sent='historical' "
                    "WHERE batch_id=?", (batch["batch_id"],))
                continue
            detail = _detail_for(batch)
            if not (detail.get("red_count") or detail.get("diffs")):
                continue
            if tg_throttled:
                result["notes"].append(
                    "报警待发（Telegram 上次发送失败，1 小时内不重试轰炸）。")
                continue
            ok, err = _re0_send_telegram(_sl_render_alarm(batch, detail))
            if ok:
                con.execute(
                    "UPDATE sl_batches SET alarm_sent=? WHERE batch_id=?",
                    (_sl_fmt(now_ts), batch["batch_id"]))
                result["alarms_sent"] += 1
            else:
                _sl_meta_set(con, "tg_last_fail_ts", int(now_ts))
                tg_throttled = True
                result["failures"].append("批次报警发送失败：%s" % err)
        con.commit()
        now_min = time.localtime(now_ts).tm_hour * 60 \
            + time.localtime(now_ts).tm_min
        report_dates = []
        unreported_dates = sorted({
            str(b["started_at"])[:10] for b in rows
            if not b.get("reported_at")
            and str(b["started_at"])[:10] >= installed_at[:10]})
        for d in unreported_dates:
            if d < today or (d == today and now_min >= 23 * 60 + 50):
                report_dates.append(d)
        if not report_dates and now_min >= 23 * 60 + 50 \
                and today >= installed_at[:10] \
                and not con.execute(
                    "SELECT 1 FROM sl_reports WHERE report_date=?",
                    (today,)).fetchone():
            report_dates.append(today)
        for report_date in report_dates:
            day_rows = [b for b in rows
                        if str(b["started_at"])[:10] == report_date
                        and not b.get("reported_at")]
            entries = [(b, _detail_for(b)) for b in day_rows if b.get("finalized")]
            pending = [b for b in day_rows if not b.get("finalized")]
            if con.execute("SELECT 1 FROM sl_reports WHERE report_date=?",
                           (report_date,)).fetchone() and not entries:
                continue
            if tg_throttled:
                result["notes"].append(
                    "%s 日报待发（Telegram 发送失败节流中）。" % report_date)
                continue
            _dup_recs = [dict(r) for r in con.execute(
                "SELECT * FROM sl_dup_cleanups WHERE substr(cleaned_at,1,10)=? "
                "ORDER BY id", (report_date,))]
            ok, err = _re0_send_telegram(
                _sl_render_daily_report(report_date, entries, pending,
                                        dup_cleanups=_dup_recs))
            if ok:
                for b, _d in entries:
                    con.execute(
                        "UPDATE sl_batches SET reported_at=? WHERE batch_id=?",
                        (_sl_fmt(now_ts), b["batch_id"]))
                con.execute(
                    "INSERT INTO sl_reports(report_date,sent_at,batch_ids) "
                    "VALUES(?,?,?) ON CONFLICT(report_date) DO UPDATE SET "
                    "sent_at=excluded.sent_at,batch_ids=excluded.batch_ids",
                    (report_date, _sl_fmt(now_ts),
                     json.dumps([b["batch_id"] for b, _ in entries])))
                result["reports_sent"].append(report_date)
            else:
                _sl_meta_set(con, "tg_last_fail_ts", int(now_ts))
                tg_throttled = True
                result["failures"].append("%s 日报发送失败：%s" % (report_date, err))
        con.commit()
        for b in today_rows[-5:]:
            result["notes"].append(_sl_batch_line(b, _detail_for(b)))
        result["notes"].append(
            "台账：今日 %d 批，异常 %d，违规且库里没有 %d；保留 %d 天。"
            % (result["batches_today"], result["anomalies_today"],
               result["red_today"], SHARE_LEDGER_RETENTION_DAYS))
        try:
            _atomic_write_json(Path(data_dir) / "last-run-share_ledger.json",
                               dict(result, run_at_local=_sl_fmt(now_ts)))
        except OSError:
            pass
        return result
    finally:
        con.close()


def _sl_failure_category(row):
    """分享 STRM 真失败分类（哥哥定）：只认违规/失效/未解释/未识别/
    提取失败/整理失败；删新留旧（保留现有版本删除新文件）、洗版替换、
    清理性删除、成功、忽略都不算失败。返回 (category, is_red)，
    非真失败返回 ("", False)。违规且库里没有 STRM 版标红。"""
    msg = " ".join(str(row.get(k) or "") for k in
                   ("organize_message", "violation_evidence"))
    status = str(row.get("organize_status") or "").strip().lower()
    outcome = str(row.get("outcome") or "").strip().lower()
    if any(k in msg for k in ("保留现有版本", "删除新文件")):
        return "", False  # 删新留旧不算失败
    if status in ("success", "replace", "ignored"):
        return "", False
    if status == "deleted":
        return "", False  # 清理性删除/删新留旧均不算失败
    library_has = row.get("library_has")
    if row.get("violation"):
        return "违规", library_has == 0
    if status == "unrecognized" or "未识别" in msg:
        return "未识别", False
    if any(k in msg for k in ("提取失败", "媒体信息提取", "extract")):
        return "提取失败", False
    if any(k in msg for k in ("失效", "已过期", "不存在", "分享已取消")):
        return "失效", False
    if outcome == "anomaly_missing":
        return "未解释", False
    if status in ("failed", "error") or "fail" in status or "err" in status:
        return "整理失败", False
    return "", False


def _sl_failure_report(data_dir, limit=200):
    """读 share_ledger 台账生成真失败列表（只读，供同步回传 MP 显示）。
    台账不存在/读失败返回 None（不编造空列表冒充无失败）。"""
    db_path = Path(data_dir) / SHARE_LEDGER_DB
    if not db_path.exists():
        return None
    con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            "SELECT i.*, b.started_at AS batch_at, b.trigger AS batch_trigger "
            "FROM sl_items i LEFT JOIN sl_batches b ON b.batch_id=i.batch_id "
            "ORDER BY b.started_at DESC, i.rel_path").fetchall()
        batches = con.execute(
            "SELECT started_at,status,scan_files,video_generated,"
            "anomaly_count,red_count FROM sl_batches "
            "ORDER BY started_at DESC LIMIT 1").fetchone()
    finally:
        con.close()
    items = []
    for r in rows:
        d = dict(r)
        cat, red = _sl_failure_category(d)
        if not cat:
            continue
        items.append({
            "category": cat, "red": bool(red),
            "title": d.get("title") or "", "name": d.get("name") or "",
            "rel_path": d.get("rel_path") or "",
            "season": d.get("season"), "episode": d.get("episode"),
            "tmdb_id": d.get("tmdb_id"), "year": d.get("year"),
            "batch_at": d.get("batch_at") or "",
            "message": str(d.get("organize_message")
                           or d.get("violation_evidence") or "")[:300],
            "library_has": d.get("library_has"),
            "library_match": d.get("library_match") or "",
        })
        if len(items) >= limit:
            break
    return {"at": _sl_fmt(time.time()), "total": len(items),
            "red": sum(1 for i in items if i["red"]), "items": items,
            "last_batch": dict(batches) if batches else None}


# ---- 2.3.6 配置同步：MP 为唯一配置源，本工具箱只读拉取 ----
def _sync_config_from_mp(mp_base, mp_token, data_dir, dry_run=False):
    """从 MpTtdLink 拉取同步配置：地址只读展示，令牌只存私有凭据文件
    （600，不回显、不进日志/结果）。失败写 sync_state 并返回错误，
    调用方必须把失败放进结果告警，不静默。"""
    state_file = data_dir / "sync_state.json"
    cred_file = data_dir / "credentials.json"
    def _save_state(state):
        if dry_run: return
        try: _atomic_write_json(state_file,state)
        except OSError: pass
    if not mp_token:
        state = {"status": "error", "error": "缺少 MoviePilot 令牌，无法拉取同步配置",
                 "at": int(time.time())}
        _save_state(state)
        print("⚠️ 配置同步失败：%s" % state["error"])
        return state
    try:
        # 2.3.20：同步时回传三方对账今日已花，MP 今日消耗同口径显示
        _report = None
        try:
            _led = _read_hdhive_ledger(data_dir)
            if _led.get("available"):
                _report = {"date": _led.get("date"), "total": _led.get("total", 0),
                           "sub_total": _led.get("sub_total", 0),
                           "gate_total": _led.get("gate_total", 0),
                           "other_total": _led.get("other_total", 0)}
                try:
                    _haven = _hdhaven_status(data_dir)
                    if _haven.get("today_total") is not None:
                        _report["hdhaven_total"] = int(_haven["today_total"])
                except Exception:
                    pass
                # v2.4.16 栖影解锁事件回传（手动台账认来源/积分）
                try:
                    _evs = _hdhaven_unlock_events(data_dir)
                    if _evs:
                        _report["hdhaven_unlock_events"] = _evs
                except Exception:
                    pass
        except Exception:
            _report = None
        # v2.4.21 栖影签到回传（获分/连续天数，本体接口剥字段）
        _chk_report = None
        try:
            _haven2 = _hdhaven_status(data_dir)
            if _haven2.get("checkin_date"):
                _chk_report = {
                    "date": _haven2.get("checkin_date"),
                    "checked_in_today": _haven2.get("checked_in_today"),
                    "today_earned_points":
                        _haven2.get("today_earned_points"),
                    "signin_days_total":
                        _haven2.get("signin_days_total"),
                }
        except Exception:
            _chk_report = None
        # 2.4.3 分享 STRM 失败台账回传 MP 快捷配置显示（真失败 only）
        try:
            _sl_report = _sl_failure_report(data_dir)
        except Exception:
            _sl_report = None
        status, payload, _ = _http(
            "POST", mp_base + "/api/v1/plugin/MpTtdLink/toolbox_config",
            token=mp_token, token_style="x-api-key", body={"today_spent_report": _report,
                           "hdhaven_checkin_report": _chk_report,
                           "share_ledger_report": _sl_report},
            timeout=15, retries=1)
    except Exception as exc:
        state={"status":"error","error":"MP不可达，同步跳过：%s"%str(exc)[:160],"at":int(time.time())}
        _save_state(state); return state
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
    else:
        creds.pop("ttd_token",None)
    creds["mp_token"]=mp_token
    try:
        if not dry_run: _atomic_write_json(cred_file,creds,0o600)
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
        # 2.4.14 配置同步补齐：MP 积分开关/限额只读同步进 params，
        # Re0 gate 真正吃到 MP 的 re0_unknown_points_as_free
        # （此前从未下发，MP 关了工具箱也不生效）。
        _points_cfg = data.get("points_config") or {}
        if isinstance(_points_cfg, dict) and _points_cfg:
            for _k in ("re0_unknown_points_as_free", "max_sel_points",
                       "daily_points_cap", "hdhaven_daily_points_cap"):
                if _k in _points_cfg:
                    _params[_k] = _points_cfg[_k]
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
        if not dry_run: _atomic_write_json(_settings_file,_settings,0o600)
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
             "points_config": data.get("points_config") or {},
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
    # v2.3.17：常用页 action_common（默认补搜）+ 高级页 action（默认空=不执行，
    # 选了覆盖常用页）。定时计划独立参数只传 action 直达各动作，不受下拉影响。
    _adv_action = str(params.get("action") or "").strip()
    _common_action = str(params.get("action_common") or "").strip()
    action = _adv_action or _common_action or "backfill"
    if action in ("deeplink_guard", "sync_guard"):
        # v2.4.7 补：自检动作也要落 last-run-<action>.json。此前提前 return
        # 不写台账，last-run-deeplink_guard.json 停在 2026-12-09 旧版
        # fallthrough 的残留，监控误判自检停跑（实际每小时计划一直在跑）。
        # 只写分动作台账，不覆盖 last-run.json（那是主动作的快照）。
        result = _deeplink_guard() if action == "deeplink_guard" else _sync_guard()
        _write_guard_ledger(data_dir, result)
        return result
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
    _sync_state = _sync_config_from_mp(mp_base, mp_token, data_dir, dry_run=dry_run)
    if _sync_state.get("status") == "ok":
        if _sync_state.get("ttd_base_url"):
            ttd_base = str(_sync_state["ttd_base_url"]).rstrip("/")
        if _sync_state.get("mp_base_url"):
            mp_base = str(_sync_state["mp_base_url"]).rstrip("/")
        ttd_token = _resolve_token(None, "TGTO_OPENAPI_TOKEN",
                                   cred_file, "ttd_token") or ttd_token
        # 2.4.14：MP 积分开关同步值注入 params（gate 读 params），
        # MP 为唯一配置源，计划/表单里的旧值不覆盖同步值。
        _pcfg = _sync_state.get("points_config") or {}
        if isinstance(_pcfg, dict):
            for _k in ("re0_unknown_points_as_free", "max_sel_points",
                       "daily_points_cap", "hdhaven_daily_points_cap"):
                if _k in _pcfg:
                    params[_k] = _pcfg[_k]
        # 资源类型实际生效：目标网盘与限定资源源按 MP 同步值，不只显示。
        if _sync_state.get("target_provider"):
            target_provider = str(_sync_state["target_provider"]).strip() or target_provider
    if action == "sync_config":
        if _sync_state.get("status") == "ok":
            _notes = ["✅ 已同步：地址置灰只显示，令牌默认掩码、点眼睛可查看（只读），"
                      "同步时间 %s，连通状态正常。" % _sync_state.get("sync_at", "")]
        else:
            _notes = ["⚠️ 同步失效：%s。请到 MoviePilot 的 MpTtdLink 插件（MP-TTD联动）配置页"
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
    # 检查到期订阅：不需要 MP 令牌，直接走 run-due 分支（加跨进程互斥锁）
    if action == "run_due":
        with _file_lock(data_dir / ".run_due.lock"):
            return _run_due(ttd_base, ttd_token, dry_run, data_dir)
    # 115 分享 STRM 批次台账：只需 TTD 令牌 + 本地日志/整理库，不需要 MP 令牌
    if action == "share_ledger":
        with _file_lock(data_dir / ".share_ledger.lock"):
            return _share_ledger(ttd_base, ttd_token, dry_run, data_dir, params)
    if not mp_token:
        raise ValueError("缺少 MoviePilot API Token：请在表单填写，或设环境变量 "
                         "MP_API_TOKEN，或写入 data_dir/credentials.json")

    # Re0 解锁 gate：需要 MP 令牌（按集查账本）与 TTD 令牌（搜索/转存）（加跨进程互斥锁）
    if action == "re0_gate":
        with _file_lock(data_dir / ".re0_gate.lock"):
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
