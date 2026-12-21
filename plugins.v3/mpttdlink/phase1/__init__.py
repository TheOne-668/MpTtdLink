# -*- coding: utf-8 -*-
"""
MpTtdLink —— MoviePilot 订阅联动 TgtoDrive（第 1 阶段）

MP 订阅新增 / 修改 / 删除时，后台线程同步到 TgtoDrive 媒体订阅：
- 新增：去重后创建 TTD 媒体订阅，并立即检查（主动搜索）
- 修改：状态 R/S 同步启用/停用；过滤条件变化时同步
- 删除：同步删除 TTD 订阅（DELETE 不可用时改 enabled=false）
- 完成：仅记日志
手动动作（插件页面 / API）：单条订阅补搜网盘、一键补全全部缺集、测试连接。
回写（v1.0.4）：TTD 已转存（A）且已整理入库（B）同时确认的集，按画质定档回写
MP episode_priority（分集洗版订阅），让 MP 不再为这些集发起 PT 洗版搜索；全集洗版订阅本次跳过。

注意（2026-12-04 实测）：
- MP 容器在 moviepilot_default 桥接网络，无法直连宿主机局域网 IP
  （192.168.31.107:12366 不通）与容器内回环（127.0.0.1:12366 不通）；
  唯一可达的是 Docker 网关地址 http://172.19.0.1:12366（实测 401，
  说明通且需鉴权）。默认地址即该网关地址；若用户填的地址连不上，
  会自动回退到网关地址再试一次。
- TTD 媒体订阅接口未公开，创建 / 搜索的字段名 2026-12-04 已带令牌实测确认：
  创建接受 tmdb_id/media_type/title/enabled/year（season 被忽略，订阅按整剧建）；
  搜索必填 title（缺了报 400 TITLE_REQUIRED），不传 sources 时默认用影视发现配置的源。
- Token 只存配置，不写代码、不打日志、不进通知。

回写（v1.0.4）与选片 gate（v1.1.0）：
- 选片评估器：对 TTD 候选逐集判断“值不值”+ 同集 tie-break；执行器只落在实际发生的
  搜索场景（默认关闭，开关 selection_driver 控制），不新增任何定时搜索/转存循环：
  (a) 订阅被动检查（TTD 引擎每 6 小时自动跑）无法拦截，只做事后审计（每轮回写后对
  引擎已转存的候选打分，浪费的记入决策日志）；(b) 新增订阅首轮：_link_added 里原先
  整剧盲跑 POST /run，开关开时改走选片驱动（按缺集逐集搜索→评估→只转存值得的候选），
  每个新订阅只做一次；(c) 用户手动触发：search_missing / search_all_missing 开关开时
  从“只搜索”扩展为“搜索→评估→只转存值得的候选”。不做定时的缺集检测补漏（用户明确
  用不着）；不改任何订阅的 interval_minutes，不停引擎自动检查；回写轮询保持原样。
- 手动审计端点 POST /audit_selection（只读评估全部候选，统计“若执行会花多少分”，
  供第一阶段验证用，不调转存、不花积分）。
- 打分依据（只此三样；不查真实分辨率、不引用 Quark TTD 洗版规则）：
  (1) MP 侧：本插件已有的 _quality_to_priority 映射（2160p 顶级→100、2160p WEB-DL→96、
  2160p 其它→94、1080p 顶级→94、1080p WEB-DL→91、1080p 其它→89、720p→86）与 MP 自身
  episode_priority / best_version 机制，以实测代码为准；**注意该映射只服务回写
  （episode_priority 定档），选片比较不用它，见下**；
  (2) TTD 侧：候选字段（resolution_rank、quality、dolby_vision、resource_effect、
  technical_tags、audio_encode、size）与 115 整理比较顺序（来源→动态范围→分辨率）——
  v1.1.2 起选片 gate 正式采用这个顺序（用户 2026-12-05 15:24 确认），即来源类型 →
  动态范围 → 分辨率 → 文件大小（大优先）；音频不比（Atmos/DDP 不再影响任何判断）；
  (3) 用户偏好（v1.1.2 新顺序）：来源类型档位 uhd_remux > remux > uhd_bluray > bluray >
  各平台 web_dl > web_rip > hdtv > dvd；动态范围档位 dovi_p7 > dovi_p5 > dovi_p8 >
  dovi > hdr10_plus > hdr_vivid > hdr10 > hdr > sdr；同前三维时文件大小大者优先，
  大小未知时该维记相等（绝不编造数值）。
显示重做（v1.1.6）：详情页改为快照驱动——回写轮询结束时与手动“刷新显示”时
在后台聚合五块数据写进 plugindata display_snapshot，get_page() 只渲染快照、
不调 HTTP。只做显示与交互，不改联动逻辑（不改选片、洗版判断、积分上限、回写逻辑）。
洗版 replace 记录 TTD 整理历史接口不返回（2026-12-05 实测：5 页 452 条记录 0 条
replace），MP 页只显示今日整理成功记录与回写确认，replace 明细见工具箱侧运行结果。
- 选片比较 key（_sel_key，与回写用的 _quality_to_priority 完全分开，互不影响）：
  (来源档位, 动态范围档位, 分辨率 rank, 按集平均大小字节数|None)；比较时大小维只在
  双方都能算出按集平均大小时才比（任一方未知记相等）。v1.1.3 起大小维改为按集平均
  （总大小 / 该候选覆盖的集数），整包候选不再凭总大小系统性胜出。MP 侧文件名/标题
  里没有大小信息，MP 已有那集的大小恒为未知，所以“同前三维 + 候选有大小”不会因此
  判候选更优；大小只在候选之间 tie-break 时起作用。
- 全景声（v1.1.2 已废止）：2026-12-05 的 DDP 规则（DDP-only 不触发付费、DDP 仅作免费加分）
  已随“音频不比”废止——Atmos/DDP 字样不再影响任何选片判断，只留在 flags dict 与日志
  里（不动日志格式）。杜比视界仍通过动态范围维体现（dovi 各档）。
- 大小字段（v1.1.2 实测）：TTD 候选 `candidate.size` 为字符串，如 "91.08GB"（2026-12-05
  只读 GET 探测，2/2 条有值）；解析见 _parse_size，无法解析/缺失记未知。v1.1.3 起大小
  维按集平均比（总大小 / 覆盖集数；集数从 episode 范围解析，单集为 1；任一方算不出
  时该维记相等，绝不编造数值）。v1.1.4 起单集合理性校验：单集按集平均超过 20GB 视为
  不可信、按未知处理（TTD share 链接的 size 是整个分享总大小，多集合集分享只对应
  单集时会远大于真实单集；阈值依据见 SINGLE_EP_MAX_PLAUSIBLE_BYTES 注释）。

账本与去重（v1.3.0，Phase 1，设计文档 §9/§17）：
- plugindata 新 key `emby_ledger`：一行一集（键 tmdb_id:season:episode，即去重键 K-A，
  键里不含画质/来源；来源只作审计字段另记一列，不参与“缺不缺”判断），同时就是
  “已转存一次”的按集去重记录（只按集记，不另记包记录 P-A）。
- 账本只记追更那个 Emby（默认服务器名 TheOne（New），Server Id 由建账时从 Emby 实例
  解析回填）；所有 Emby 查询显式走该服务器实例，绝不用默认多服务器合并口径。
- 初始建账：18 部 TV 订阅目标范围（start..total，start=0 按 1 起），方式 A（MP 的
  get_tv_episodes，显式 server）为主，方式 C（MP mediaserveritem）交叉校验；
  3 部电影订阅不进账本；历史转存的来源归属无法逐集确认时记 source=unknown，不猜。
- 增量：挂在 _writeback_loop（每 30 分钟）里顺带更新；新订阅建立时（_link_added）
  立即为该剧建账；每日一次轻量核对 + 全量对账每 7 天（可配）。
- 语义：账本说“有”即不缺（快速通道）；账本说“没有”或不确定时回退现查 Emby 确认
  （现查失败返回 (None, None) 时不得判缺）；“已转存、Emby 还没扫到”是正常中间态
  （transferred=true、in_emby=false），不判缺。仲裁：Emby > 账本 > 其他表。
- Re0 临时定义（§14 第 64 项待用户确认）：source=ttd_re0 当且仅当候选发现源是
  Re0/HDHive（candidate.source=hdhive 或 resource_url 含 re0.me）且已 transferred。
- 不截断：账本写全量保存，绝不学 processed_keys 只保留后 200 条的写法。
- dolby_atmos 字段已留空（现有数据源无 Atmos 结构化字段）；size 留空（Emby 分集
  响应无单集大小，TTD 候选 size 是整包大小，不可按集分摊编造）。
"""

import json
import re
import threading
import time
from datetime import datetime, timedelta
from functools import cmp_to_key
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import requests

try:
    from app.plugins import _PluginBase
except Exception:  # pragma: no cover - standalone 语法检查用
    class _PluginBase:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self._data: Dict[str, Any] = {}

        def get_data(self, key: str = None, default: Any = None, **_: Any) -> Any:
            return self._data.get(key, default)

        def save_data(self, key: str, value: Any, **_: Any) -> None:
            self._data[key] = value

        def update_config(self, config: Dict[str, Any], **_: Any) -> None:
            pass

        def post_message(self, *args: Any, **kwargs: Any) -> None:
            pass

try:
    from app.sdk.events import Event, eventmanager
except Exception:  # pragma: no cover - standalone 语法检查用
    class _EventManager:  # type: ignore[no-redef]
        @staticmethod
        def register(*_: Any, **__: Any):
            def decorator(fn):
                return fn

            return decorator

    eventmanager = _EventManager()  # type: ignore[assignment]

    class Event:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.event_data: Any = kwargs.get("event_data") or {}

try:
    from app.schemas import NotificationType
except Exception:  # pragma: no cover
    NotificationType = None

try:
    from app.schemas.types import EventType
except Exception:  # pragma: no cover
    EventType = None

try:
    from app.db.oper.subscribe import SubscribeOper
except Exception:  # pragma: no cover
    SubscribeOper = None

try:
    # Phase 1 账本：显式取指定 Emby 服务器实例 + 下拉选项取 MP 已配置 Emby 列表。
    from app.application.mediaserver import MediaServerHelper, get_mediaserver_configs
except Exception:  # pragma: no cover
    MediaServerHelper = None
    get_mediaserver_configs = None

try:
    from app.schemas.types import MediaSource
except Exception:  # pragma: no cover
    MediaSource = None

try:
    from app.sdk.logging import logger
except Exception:  # pragma: no cover
    import logging

    logger = logging.getLogger("MpTtdLink")


# MP 容器内实测可达的 TTD 地址（Docker 网关）；配置缺失时用它。
DEFAULT_TTD_BASE = "http://172.19.0.1:12366"
# 连接失败时依次尝试的地址（仅连接层失败才回退，HTTP 4xx/5xx 不回退）。
FALLBACK_BASES = ["http://172.19.0.1:12366", "http://127.0.0.1:12366"]

# TTD 媒体订阅的过滤同步字段（MP 侧字段名 -> 同步时一并带上的快照键）。
FILTER_FIELDS = ("filter", "include", "exclude", "quality", "resolution", "effect")

# 选片 gate 常量：单候选积分上限（与 TTD 订阅 preferences.max_points 一致，不改它）；
# 每日积分上限（与外部 hdhive-daily-cap.py 监控一致，不改它；执行器只做 MP 侧自查）。
MAX_SEL_POINTS = 10
DAILY_POINTS_CAP = 100

# Phase 1（2026-12-06）：Emby 账本 + 按集去重记录（设计文档 §9/§17）。
# 账本放 MpTtdLink 的 plugindata（MP Postgres），key 见 LEDGER_KEY；一行一集。
LEDGER_KEY = "emby_ledger"
LEDGER_VERSION = 1
# 默认认追更那个 Emby（服务器名；Server Id 由建账时从 Emby 实例解析回填，不写死）。
LEDGER_DEFAULT_SERVER = "TheOne（New）"
# 账本不确定时的回退策略取值：emby=回退现查 Emby（默认）、missing=按缺处理、present=按不缺处理。
LEDGER_FALLBACK_DEFAULT = "emby"
# 对账周期默认值：轻量核对每天 1 次（固定）+ 全量对账每 7 天（可配）。
LEDGER_FULL_DAYS_DEFAULT = 7
# 账本行来源枚举（审计字段，不参与“缺不缺”判断）。
# ttd_re0 用临时定义（§14 第 64 项待用户确认）：候选发现源是 Re0/HDHive 且已 transferred。
LEDGER_SOURCES = ("mp_download", "ttd_115", "ttd_re0", "share_strm", "manual", "unknown")

# 单集候选按集平均大小“需要判断”的触发线（v1.1.4 立、v1.1.5 改按情况判断）：
# TTD 的 size 对 share 链接是整个分享文件夹的总大小，不是单集文件大小；分享是
# 多集合集但候选只对应单集时，size 会远大于真实单集。实测（2026-12-05 只读调查，
# 16 订阅全部候选）：正常单集 ≤4.55GB（72 条，p50 1.42GB / p90 3.14GB /
# p99 4.55GB），5–10GB 仅 2 条（7.45/9.95GB，疑似真实大单集），10–62GB 为空，
# ≥62GB 的 15 条全是多集合集分享（62.64/94.23/141.35/149.04/158.65/176.25/
# 189.09/229.08/329.09/332/387.21/395.23/422.43/430.87/445.37GB）；多集包按集
# 平均最大 20.00GB。阈值 20GB 落在 10–62GB 的空档：高于最大正常单集 4.4 倍，
# 低于最小错标 3.1 倍。v1.1.5 起 20GB 只是“需要判断”的触发线，不是一刀切的红线：
# 单集按集平均超过该值时先看来源——蓝光原盘类（src_tier >= 5）大尺寸合理、保留；
# 其余来源不可信、按未知处理（大小维记相等），绝不编造数值。用户 2026-12-05 17:36
# 指出圆盘电视剧单集也会超过 20GB（一部 2160p 蓝光原盘单集 20–50GB 很正常）。
SINGLE_EP_MAX_PLAUSIBLE_BYTES = 20 * 1024 ** 3

# 整理入库确认只认真实媒体文件（不认 .strm 指针）。
MEDIA_EXTS = (".mkv", ".mp4", ".ts", ".m2ts", ".iso", ".avi", ".rmvb", ".mov", ".wmv", ".flv", ".webm")


def _ev_get(data: Any, key: str, default: Any = None) -> Any:
    """事件 payload 可能是 dict 也可能是 pydantic 对象，两种都取得到。"""
    if data is None:
        return default
    if isinstance(data, dict):
        return data.get(key, default)
    return getattr(data, key, default)


def _media_kind(subscribe: Any) -> str:
    """订阅类型归一化为 tv / movie / unknown（兼容中文枚举与英文值）。"""
    raw = getattr(subscribe, "type", None)
    value = getattr(raw, "value", raw)
    if isinstance(value, str):
        value = value.strip().lower()
    if value in ("电视剧", "tv", "series"):
        return "tv"
    if value in ("电影", "movie", "film"):
        return "movie"
    return "unknown"


class MpTtdLink(_PluginBase):
    # 插件名称
    plugin_name = "TTD 联动"
    # 插件描述
    plugin_desc = "MoviePilot 订阅联动 TgtoDrive：新增订阅自动建 TTD 媒体订阅并立即检查，删除/停用自动同步；支持手动补搜缺集；TTD 已入库的集自动回写 episode_priority；自选片 gate 审计（执行器默认关闭）。"
    # 插件图标
    plugin_icon = "mpttdlink.png"
    # 插件版本
    plugin_version = "1.3.1"
    # 插件作者
    plugin_author = "Hana-local"
    # 作者主页
    author_url = "https://github.com/Hana"
    # 插件配置项 ID 前缀
    plugin_config_prefix = "mpttdlink_"
    # 加载顺序
    plugin_order = 50
    # 可使用的用户级别
    auth_level = 2

    # 私有属性（注意：_notify_enabled 是开关，不要与下面的 _notify() 方法重名；
    # 曾因同名导致 init 后实例属性遮住方法，调用时报 'bool' object is not callable，
    # 且 _link_added 在发通知处中断、后面的立即检查也没跑，v1.0.3 修复）
    _enabled = False
    _notify_enabled = True
    _auto_run = True
    _writeback = True
    # 选片 gate：执行器默认关闭（第一阶段只审计）；审计默认开启（只记日志，不转存）。
    _selection_driver = False
    _selection_audit = True
    # Phase 1 账本与去重（配置项，见 get_form；保存即生效）。
    _emby_server = LEDGER_DEFAULT_SERVER
    _dedup_enabled = True
    _ledger_enabled = True
    _ledger_fallback = LEDGER_FALLBACK_DEFAULT
    _ledger_full_days = LEDGER_FULL_DAYS_DEFAULT
    _ttd_base = DEFAULT_TTD_BASE
    _ttd_token = ""

    # 运行期状态（不持久化）
    _inflight_lock = threading.Lock()
    _inflight: set = set()

    # 回写轮询状态（不持久化）；_confirm_lock 防止手动触发与轮询并发回写。
    _wb_stop: Optional[threading.Event] = None
    _wb_thread: Optional[threading.Thread] = None
    _confirm_lock = threading.Lock()
    # 显示快照锁：轮询聚合与手动刷新互斥，串行生成（只写 plugindata）。
    _snapshot_lock = threading.Lock()
    # 账本写锁：plugindata 是整值重写，账本写必须加锁（不复用 _confirm_lock，
    # 避免回写轮询与订阅事件/手动重建互相覆盖；绝不截断）。
    _ledger_lock = threading.Lock()
    # 回写轮询待更新的已转存集（_confirm_one 写入，_confirm_transferred 末尾消费）。
    _ledger_pending: Dict[int, Dict[str, Any]] = {}
    # 进程内自动建账只尝试一次（失败可手动触发重建，不在轮询里反复重试）。
    _ledger_built_checked = False

    def init_plugin(self, config: dict = None):
        if config:
            self._enabled = bool(config.get("enabled", False))
            self._notify_enabled = bool(config.get("notify", True))
            self._auto_run = bool(config.get("auto_run", True))
            self._writeback = bool(config.get("writeback", True))
            self._selection_driver = bool(config.get("selection_driver", False))
            self._selection_audit = bool(config.get("selection_audit", True))
            self._ttd_base = str(config.get("ttd_base") or DEFAULT_TTD_BASE).strip().rstrip("/")
            self._ttd_token = str(config.get("ttd_token") or "").strip()
            # Phase 1 账本与去重（保存即生效；非法值回退到默认值，不报错）。
            self._emby_server = str(config.get("emby_server") or LEDGER_DEFAULT_SERVER).strip() or LEDGER_DEFAULT_SERVER
            self._dedup_enabled = bool(config.get("dedup_enabled", True))
            self._ledger_enabled = bool(config.get("ledger_enabled", True))
            _fallback = str(config.get("ledger_fallback") or LEDGER_FALLBACK_DEFAULT).strip()
            self._ledger_fallback = _fallback if _fallback in ("emby", "missing", "present") else LEDGER_FALLBACK_DEFAULT
            self._ledger_full_days = self._ledger_parse_full_days(config.get("ledger_reconcile_interval"))
        if self._enabled and not self._ttd_token:
            logger.warning("MpTtdLink 已启用但未配置 TgtoDrive 访问令牌，联动暂不工作（请在插件配置中填写令牌）")
        # 回写轮询：启用 + 有令牌 + 开关开时启动；重初始化先停掉旧线程。
        old_stop = getattr(self, "_wb_stop", None)
        if old_stop is not None:
            old_stop.set()
        self._wb_stop = threading.Event()
        self._wb_thread = None
        if self._enabled and self._ttd_token and self._writeback:
            thread = threading.Thread(target=self._writeback_loop, name="mpttdlink-writeback", daemon=True)
            self._wb_thread = thread
            thread.start()
        # v1.2.2：启动全量对账（根因修复）。插件此前只有事件驱动，安装前就已存在
        # 的订阅永远收不到 SubscribeAdded，永久漏联动。启动后延迟 90 秒跑一次
        # 全量对账（幂等，复用 _ttd_find_subscription 去重），只在后台线程跑，
        # 绝不阻塞插件加载；每天一次轻量只读核对放在回写轮询里（见 _writeback_loop）。
        if self._enabled and self._ttd_token:
            threading.Thread(target=self._reconcile_startup_job, name="mpttdlink-reconcile", daemon=True).start()

    def get_state(self) -> bool:
        return self._enabled

    def stop_service(self):
        """停掉回写轮询线程；其余后台线程均为 daemon，随进程退出。"""
        stop = getattr(self, "_wb_stop", None)
        if stop is not None:
            stop.set()

    # ---------------- 插件页面与 API ----------------

    def get_form(self):
        """配置表单：只有 TTD 地址与访问令牌两个必填项（另有启用/通知/立即检查开关）。"""
        return [
            {
                "component": "VForm",
                "content": [
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "enabled", "label": "启用插件"},
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "notify", "label": "发送通知"},
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "auto_run", "label": "新建订阅后立即检查"},
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "writeback", "label": "回写 episode_priority"},
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 8},
                                "content": [
                                    {
                                        "component": "div",
                                        "text": "开启后每 30 分钟检查一次：TTD 已转存且已整理入库的集，按画质定档回写 MP episode_priority；只对分集洗版订阅生效，全集洗版订阅跳过。",
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "selection_audit", "label": "选片审计（每轮记录决策日志）"},
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "selection_driver", "label": "选片执行器（默认关闭）"},
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "div",
                                        "text": "审计只评估并记日志，不调转存接口、不花积分。执行器关闭时不执行任何选片转存（新增订阅仍走旧的整剧立即检查、手动补搜仍只搜索）；第二阶段实测完成前请保持关闭。执行器只在新增订阅首轮与用户手动触发时起作用，不新增定时搜索。",
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "ttd_base",
                                            "label": "TgtoDrive 地址",
                                            "placeholder": DEFAULT_TTD_BASE,
                                            "hint": "MP 容器内请填 Docker 网关地址（默认），局域网 IP 与 127.0.0.1 在容器内不通",
                                            "persistent-hint": True,
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VTextField",
                                        "props": {
                                            "model": "ttd_token",
                                            "label": "访问令牌（OpenAPI Bearer Token）",
                                            "type": "password",
                                            "placeholder": "在 TgtoDrive 网页创建 OpenAPI 令牌后粘贴",
                                            "hint": "令牌只存配置，不会出现在日志与通知中",
                                            "persistent-hint": True,
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 12},
                                "content": [
                                    {
                                        "component": "div",
                                        "text": "账本与去重（Phase 1）：Emby 账本是缺判断 Gate 0（Emby 里有没有）的快速通道，账本一行就是一集的“已转存一次”去重记录。以下改动保存即生效。",
                                    }
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSelect",
                                        "props": {
                                            "model": "emby_server",
                                            "label": "认哪个 Emby",
                                            "items": self._ledger_server_options(),
                                            "hint": "所有判断（缺判断 Gate 0、账本）改认该 Emby；选错会导致整套判断认错库。选项来自 MP 系统设置 → 媒体服务器；要选的 Emby 未在 MP 配置里时，需先在 MP 里添加。",
                                            "persistent-hint": True,
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "dedup_enabled", "label": "同一集只转存一次（去重）"},
                                    },
                                    {
                                        "component": "div",
                                        "text": "关 → 回到无集级去重状态，同一集多帖/多版本各自评估，可能重复花积分。",
                                    },
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 4},
                                "content": [
                                    {
                                        "component": "VSwitch",
                                        "props": {"model": "ledger_enabled", "label": "Emby 账本（快速通道）"},
                                    },
                                    {
                                        "component": "div",
                                        "text": "关 → 不查账本、每次现查 Emby（订阅开始时逐集现查更慢）；开 → 查账本快速通道。",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "component": "VRow",
                        "content": [
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VSelect",
                                        "props": {
                                            "model": "ledger_reconcile_interval",
                                            "label": "账本与 Emby 对账周期",
                                            "items": [
                                                {"title": "每天轻量 + 每 3 天全量", "value": "1/3"},
                                                {"title": "每天轻量 + 每 7 天全量（默认）", "value": "1/7"},
                                                {"title": "每天轻量 + 每 14 天全量", "value": "1/14"},
                                            ],
                                            "hint": "改 → 全量对账更勤（账本更准，Emby 读负担更大）或更疏（账本更可能过期）；轻量核对固定每天 1 次。",
                                            "persistent-hint": True,
                                        },
                                    }
                                ],
                            },
                            {
                                "component": "VCol",
                                "props": {"cols": 12, "md": 6},
                                "content": [
                                    {
                                        "component": "VSelect",
                                        "props": {
                                            "model": "ledger_fallback",
                                            "label": "账本不确定时回退策略",
                                            "items": [
                                                {"title": "回退现查 Emby（默认）", "value": "emby"},
                                                {"title": "按缺处理", "value": "missing"},
                                                {"title": "按不缺处理", "value": "present"},
                                            ],
                                            "hint": "账本说没有/不确定时：回退现查最稳；按缺处理可能花冤枉积分；按不缺处理可能漏集。",
                                            "persistent-hint": True,
                                        },
                                    }
                                ],
                            },
                        ],
                    },
                ],
            }
        ], {
            "enabled": False,
            "notify": True,
            "auto_run": True,
            "writeback": True,
            "selection_audit": True,
            "selection_driver": False,
            "ttd_base": DEFAULT_TTD_BASE,
            "ttd_token": "",
            "emby_server": LEDGER_DEFAULT_SERVER,
            "dedup_enabled": True,
            "ledger_enabled": True,
            "ledger_reconcile_interval": "1/%d" % LEDGER_FULL_DAYS_DEFAULT,
            "ledger_fallback": LEDGER_FALLBACK_DEFAULT,
        }

    def get_page(self):
        """详情页：渲染 display_snapshot 快照（八张卡片）。

        渲染器（PageRender.vue）只认组件字典顶层的 "text"（按钮/文字）与
        顶层的 "events": {"click": {"api", "method", "params"}}（点击调接口）；
        写在 props 里的 "text"/"点击处理" 不会显示、不会执行。
        本页用到的组件与 prop，全部取自同机其他生产插件在 get_page()
        里已在用的写法（VImg / VAvatar / VIcon / VDivider / VCardTitle /
        VSpacer / VRow / VCol / strong、VCard variant="outlined"、
        VTable fixed-header + comfortable、style/class 透传）；
        VProgressLinear 与 VExpansionPanels 在 get_page 字典里零先例，
        本页不用，改用文字版兜底。
        本方法不调 HTTP、不逐行读库，只读 plugindata；
        快照缺失时只显示状态行 + “快照生成中”提示，操作按钮照常可用。
        只改显示：不改联动逻辑、数据口径、按钮功能、策略与积分规则。
        """
        snap = self._load_data("display_snapshot", None)
        if not isinstance(snap, dict):
            snap = None
        last_status = self._load_data("last_status", "") or "暂无联动记录"
        last_test = self._load_data("last_test", None)
        if isinstance(last_test, dict) and last_test.get("message"):
            test_text = (
                f"上次测试连接：{'成功' if last_test.get('success') else '失败'}"
                f"（{last_test.get('time', '')}）：{last_test.get('message')}"
            )
        else:
            test_text = "上次测试连接：暂未测试（点下方“测试连接”）"

        def _div(text, cls=None, style=None):
            props = {}
            if cls:
                props["class"] = cls
            if style:
                props["style"] = style
            return {"component": "div", "props": props, "text": text}

        def _vtext(nodes):
            # v1.2.1：正文区显式占满卡片宽度。真实页里卡片内容曾只占左半、
            # 分隔线在约 55%~60% 处断开（疑似宿主把卡片内容按内容宽度收缩）；
            # 块布局下 width:100% 是空操作，flex 行布局下则强制占满整行。
            return {"component": "VCardText",
                    "props": {"style": "width: 100%;"},
                    "content": nodes}

        def _divider(cls=None):
            # v1.2.1：分隔线显式全宽（class 与 style 双保险，见 _vtext 注释）。
            props = {"class": "w-100", "style": "width: 100%;"}
            if cls:
                props["class"] = "w-100 " + cls
            return {"component": "VDivider", "props": props}

        def _chip(text, color=None):
            props = {"size": "small", "variant": "tonal"}
            if color:
                props["color"] = color
            return {"component": "VChip", "props": props, "text": text}

        def _card(title, content, icon=None, hint=None):
            title_nodes = []
            if icon:
                title_nodes.append({"component": "VIcon",
                                    "props": {"size": "small", "class": "mr-2",
                                              "style": "color: rgb(var(--v-theme-primary));"},
                                    "text": icon})
            title_nodes.append({"component": "span",
                                "props": {"class": "text-h6 font-weight-medium"},
                                "text": title})
            if hint:
                title_nodes.append({"component": "VSpacer"})
                title_nodes.append(_chip(hint))
            return {"component": "VCard",
                    "props": {"class": "mb-4 rounded-xl"},
                    "content": [
                        {"component": "VCardTitle",
                         "props": {"class": "d-flex align-center py-3",
                                   "style": "width: 100%;"},
                         "content": title_nodes},
                        _divider(),
                    ] + content}

        def _btn(text, color, api, params, variant="text"):
            item = {
                "component": "VBtn",
                "props": {"variant": variant, "size": "small", "class": "mx-1"},
                "text": text,
                "events": {"click": {"api": api, "method": "post", "params": params}},
            }
            if color:
                item["props"]["color"] = color
            return item

        def _big_btn(text, color, api, params, variant="tonal", disabled=False):
            # v1.2.1：操作按钮用 flex-grow-1 占满按钮行（窄屏换行后每行也占满）。
            item = {
                "component": "VBtn",
                "props": {"variant": variant, "class": "flex-grow-1"},
                "text": text,
            }
            if not disabled:
                item["events"] = {"click": {"api": api, "method": "post", "params": params}}
            else:
                # v1.2.1：一键补全缺集是明确的禁用态——灰色、不可点。
                # disabled prop 负责置灰；去掉 events 是兜底：即使渲染器
                # 不认 disabled，也点不出任何动作（未启用状态不变）。
                item["props"]["disabled"] = True
            if color:
                item["props"]["color"] = color
            return item

        # v1.2.2：P 是“待定”（MP checks.py），此前误写“已完成”。
        state_map = {"R": "进行中", "S": "已停用", "P": "待定", "N": "未开始"}
        cards = []

        # ---- 状态总览：4 格大数字（缺集打头、唯一加粗）+ 摘要行 ----
        if snap is None:
            links = self._load_links()
            cards.append(_card("状态总览", [_vtext([
                _div("正在生成快照", "text-h6 font-weight-medium"),
                _div(f"启用状态：{'已启用' if self._enabled else '未启用'}", "text-body-2"),
                _div(f"令牌状态：{'已配置' if self._ttd_token else '未配置'}", "text-body-2"),
                _div(f"已联动订阅：{len(links)} 个", "text-body-2"),
                _div("显示快照：回写轮询完成后约 1 分钟内出现，也可点下方“刷新显示”立即生成",
                     "text-caption text-medium-emphasis"),
                _div(f"最近一次回写：{last_status}", "text-caption text-medium-emphasis"),
                _div(test_text, "text-caption text-medium-emphasis"),
            ])], icon="mdi-chart-box-outline"))
        else:
            totals = snap.get("totals", {}) or {}
            shows = snap.get("shows", []) or []
            gen_at = str(snap.get("generated_at") or "")
            gen_hhmm = gen_at[11:16] if len(gen_at) >= 16 else gen_at
            age_min = None
            try:
                age_min = (datetime.now() - datetime.fromisoformat(gen_at)).total_seconds() / 60
            except (TypeError, ValueError):
                age_min = None
            last_tr = totals.get("last_transfer") or {}
            top_missing = [b for b in shows if int(b.get("missing_eps") or 0) > 0][:2]
            lasts = [(b.get("monitor") or {}).get("last") for b in shows
                     if (b.get("monitor") or {}).get("last")]
            nexts = [(b.get("monitor") or {}).get("next") for b in shows
                     if (b.get("monitor") or {}).get("next")]
            stats = [
                ("缺集", f"{totals.get('missing_eps', 0)} 集", True),
                # v1.2.2：联动订阅按 MP 全量显示“16/21 部”，缺的 5 条不再隐形。
                ("联动订阅", f"{totals.get('linked', 0)}/{totals.get('mp_total', totals.get('linked', 0))} 部", False),
                ("已入库", f"{totals.get('have_eps', 0)} 集", False),
                ("今日转存", f"{totals.get('transferred_today_eps', 0)} 集", False),
            ]
            stat_cells = []
            for label, value, hero in stats:
                num_cls = ("text-h4 font-weight-bold text-no-wrap" if hero
                           else "text-h4 font-weight-medium text-no-wrap")
                stat_cells.append({"component": "VCol",
                                   "props": {"cols": 6, "md": 3},
                                   "content": [
                                       _div(label, "text-caption text-medium-emphasis"),
                                       _div(value, num_cls),
                                   ]})
            ov_nodes = [{"component": "VRow", "content": stat_cells}]
            if snap.get("ok") is not True:
                if snap.get("partial"):
                    ov_nodes.append(_chip("快照部分失败", "warning"))
                else:
                    ov_nodes.append(_chip("快照生成失败", "error"))
            if age_min is not None and age_min > 60:
                ov_nodes.append(_chip(f"快照已过期 {int(age_min)} 分钟", "warning"))
            if top_missing:
                most = " · ".join(
                    f"《{b.get('title')}》{b.get('missing_eps')} 集" for b in top_missing)
                ov_nodes.append(_div(f"最缺：{most}", "text-body-2 mt-2"))
            monitor_line = (f"监控 {totals.get('monitor_enabled', 0)}/"
                            f"{totals.get('mp_total', totals.get('monitor_total', 0))} 已启用 · "
                            f"过期 {totals.get('monitor_overdue', 0)} 条")
            if lasts:
                monitor_line += f" · 最近一轮 {max(lasts)}"
            ov_nodes.append(_div(monitor_line, "text-body-2 text-medium-emphasis mt-2"))
            # v1.2.2：未联动行用黄色警示样式，不再用绿色“16/16 已启用”收尾。
            _unl = int(totals.get("unlinked", 0) or 0)
            if _unl:
                ov_nodes.append(_div(
                    f"未联动 {_unl} 部（已暂停 {totals.get('unlinked_paused', 0)} · "
                    f"待定 {totals.get('unlinked_pending', 0)}），见下方“未联动 / 未监控”",
                    "text-body-2 text-warning mt-2"))
            if last_tr.get("title"):
                ov_nodes.append(_div(
                    f"最新转存：{last_tr.get('title')} {last_tr.get('at', '')}",
                    "text-body-2 text-medium-emphasis"))
            ov_nodes.append(_div(f"最近一次回写：{last_status}",
                                 "text-caption text-medium-emphasis mt-2"))
            ov_nodes.append(_div(test_text, "text-caption text-medium-emphasis"))
            for err in (snap.get("errors") or [])[:2]:
                ov_nodes.append(_div(f"快照异常：{err}", "text-body-2 text-error"))
            cards.append(_card("状态总览", [_vtext(ov_nodes)],
                               icon="mdi-chart-box-outline", hint=f"截至 {gen_hhmm}"))

        if snap is not None:
            shows = snap.get("shows", []) or []
            totals = snap.get("totals", {}) or {}

            # ---- 联动入库：顶部海报条（缺集前 6 部）+ 表格 ----
            headers = ["剧名", "季", "已入库", "缺集", "已转存（集）",
                       "已确认回写", "下次检查", "操作"]
            # v1.2.1：表格收紧。真实页（用户截图）里表格被拉满弹窗宽度，
            # 各列空档过大且不均匀；数字列右对齐与表头不对齐；行高偏大。
            # 各列给固定宽度（剧名自适应吸掉余量），数字列统一右对齐、
            # 表头与单元格不换行；行高由 comfortable 改回 compact
            # （用户明确要求降行高；v1.2.0 曾因“紧”改成 comfortable，
            # 这次按用户反馈改回）。窄屏下表格仍可横向滚动（已知限制）。
            col_width = {"季": 64, "已入库": 96, "缺集": 72,
                         "已转存（集）": 120, "已确认回写": 120,
                         "下次检查": 120, "操作": 150}
            header_row = {"component": "tr", "content": [
                {"component": "th",
                 "props": {"class": ("text-end text-no-wrap"
                                     if h in ("已入库", "缺集", "已转存（集）", "已确认回写")
                                     else "text-start text-no-wrap"),
                           "style": (f"width: {col_width[h]}px;"
                                     if h in col_width else "")},
                 "text": h}
                for h in headers]}
            body_rows = []
            for b in shows:
                sid = b.get("sid")
                mon = b.get("monitor") or {}
                nxt = mon.get("next") or "—"
                nxt_cls = None
                if mon.get("overdue"):
                    nxt = f"{nxt}（已过期）"
                    nxt_cls = "text-warning"
                missing = int(b.get("missing_eps") or 0)
                miss_cls = "text-end font-weight-bold" if missing else "text-end text-success"
                transferred = int(b.get("transferred_eps") or 0)
                confirmed = int(b.get("confirmed_eps") or 0)
                body_rows.append({"component": "tr", "content": [
                    {"component": "td",
                     "props": {"class": "font-weight-medium text-no-wrap"},
                     "text": f"《{b.get('title', sid)}》"},
                    {"component": "td",
                     "props": {"class": "text-no-wrap",
                               "style": f"width: {col_width['季']}px;"},
                     "text": f"S{b.get('season') or 1}"},
                    {"component": "td",
                     "props": {"class": "text-end text-no-wrap",
                               "style": f"width: {col_width['已入库']}px;"},
                     "text": f"{b.get('have_eps', 0)}/{b.get('range_eps', 0)}"},
                    {"component": "td",
                     "props": {"class": miss_cls + " text-no-wrap",
                               "style": f"width: {col_width['缺集']}px;"},
                     "text": str(missing)},
                    {"component": "td",
                     "props": {"class": ("text-end text-no-wrap" if transferred
                                         else "text-end text-medium-emphasis text-no-wrap"),
                               "style": f"width: {col_width['已转存（集）']}px;"},
                     "text": str(transferred)},
                    {"component": "td",
                     "props": {"class": ("text-end text-no-wrap" if confirmed
                                         else "text-end text-medium-emphasis text-no-wrap"),
                               "style": f"width: {col_width['已确认回写']}px;"},
                     "text": str(confirmed)},
                    {"component": "td",
                     # 下次检查不加 text-no-wrap：已过期时 "(已过期）" 允许折行，
                     # 避免不换行溢出到操作列；正常 "23:30" 只有 5 个字符不会折。
                     "props": ({"class": nxt_cls,
                                "style": f"width: {col_width['下次检查']}px;"}
                               if nxt_cls else
                               {"style": f"width: {col_width['下次检查']}px;"}),
                     "text": nxt},
                    {"component": "td",
                     "props": {"class": "text-no-wrap",
                               "style": f"width: {col_width['操作']}px;"},
                     "content": [
                        _btn("补搜", "primary", "plugin/MpTtdLink/search_missing",
                             {"subscribe_id": sid}),
                        _btn("回写", None, "plugin/MpTtdLink/confirm_transferred",
                             {"subscribe_id": sid}),
                    ]},
                ]})
            table = {
                "component": "VTable",
                "props": {"hover": True, "density": "compact", "fixed-header": True},
                "content": [
                    {"component": "thead", "content": [header_row]},
                    {"component": "tbody", "content": body_rows},
                ],
            }
            lib_content = []
            poster_shows = [b for b in shows if int(b.get("missing_eps") or 0) > 0][:6]
            if poster_shows:
                poster_cols = []
                for b in poster_shows:
                    poster = (b.get("poster") or "").strip()
                    if poster:
                        img = {"component": "VImg",
                               "props": {"src": poster, "aspect-ratio": "2/3",
                                         "cover": True, "rounded": "lg"}}
                    else:
                        img = {"component": "div",
                               "props": {"class": "d-flex align-center justify-center "
                                                  "text-h4 font-weight-bold text-medium-emphasis",
                                         "style": "aspect-ratio: 2/3; background: "
                                                  "rgba(255,255,255,0.06); border-radius: 8px;"},
                               "text": str(b.get("title") or "?")[:1]}
                    poster_cols.append({"component": "VCol",
                                        "props": {"cols": 4, "md": 2},
                                        "content": [
                                            img,
                                            _div(f"《{b.get('title')}》",
                                                 "text-caption font-weight-medium text-center mt-1"),
                                            _div(f"缺 {b.get('missing_eps')} 集",
                                                 "text-caption text-medium-emphasis text-center"),
                                        ]})
                lib_content.append(_vtext([{"component": "VRow", "content": poster_cols}]))
                lib_content.append(_divider("mb-2"))
            lib_content.append({"component": "div",
                                "props": {"style": "width: 100%; max-height: 780px; overflow: auto; "
                                                   "scrollbar-width: thin;"},
                                "content": [table]})
            # v1.2.2：未联动改成一张小表（剧名/状态/缺集/原因/操作），不再是两行文字。
            _unlinked = snap.get("unlinked") or []
            if _unlinked:
                lib_content.append(_vtext([
                    _div("未联动 / 未监控", "text-subtitle-2 font-weight-medium mt-2"),
                    _div("口径：仅统计 MP 订阅里未建立 TTD 媒体订阅的；已暂停的剧恢复为进行中后自动联动。",
                         "text-caption text-medium-emphasis")]))
                _u_headers = ["剧名", "状态", "缺集", "原因", "操作"]
                _u_header_row = {"component": "tr", "content": [
                    {"component": "th",
                     "props": {"class": ("text-end text-no-wrap"
                                         if h == "缺集" else "text-start text-no-wrap")},
                     "text": h}
                    for h in _u_headers]}
                _u_body_rows = []
                for u in _unlinked:
                    _u_sid = u.get("sid")
                    _u_miss = u.get("missing_eps")
                    _u_miss_text = ("—" if u.get("kind") == "movie" else
                                    str(_u_miss) if _u_miss is not None else "—")
                    _sugg = u.get("suggestion") or "none"
                    if _sugg == "link_disabled":
                        _u_action = [_btn("建停用订阅", "primary",
                                          "plugin/MpTtdLink/link_disabled",
                                          {"subscribe_id": _u_sid})]
                    elif _sugg == "search":
                        _u_action = [_btn("一次性搜索", "primary",
                                          "plugin/MpTtdLink/search_missing",
                                          {"subscribe_id": _u_sid})]
                    elif _sugg == "link":
                        _u_action = [_btn("立即联动", "primary",
                                          "plugin/MpTtdLink/link_disabled",
                                          {"subscribe_id": _u_sid})]
                    else:
                        _u_action = []
                    _u_action_cell = ({"component": "td",
                                       "props": {"class": "text-no-wrap"},
                                       "content": _u_action}
                                      if _u_action else
                                      {"component": "td",
                                       "props": {"class": "text-no-wrap text-medium-emphasis"},
                                       "text": "暂不处理"})
                    _u_body_rows.append({"component": "tr", "content": [
                        {"component": "td",
                         "props": {"class": "font-weight-medium text-no-wrap"},
                         "text": f"《{u.get('title', _u_sid)}》"},
                        {"component": "td",
                         "props": {"class": "text-no-wrap"},
                         "text": state_map.get(str(u.get("state") or ""), str(u.get("state") or "—"))},
                        {"component": "td",
                         "props": {"class": "text-end text-no-wrap"},
                         "text": _u_miss_text},
                        {"component": "td",
                         "props": {"class": "text-medium-emphasis"},
                         "text": u.get("reason") or "未联动"},
                        _u_action_cell,
                    ]})
                lib_content.append({"component": "div",
                                    "props": {"style": "width: 100%; overflow: auto;"},
                                    "content": [{
                                        "component": "VTable",
                                        "props": {"hover": True, "density": "compact"},
                                        "content": [
                                            {"component": "thead", "content": [_u_header_row]},
                                            {"component": "tbody", "content": _u_body_rows},
                                        ],
                                    }]})
            cards.append(_card(
                "联动入库", lib_content,
                icon="mdi-television-play",
                hint=f"{totals.get('linked', 0)} 部 · 缺 {totals.get('missing_eps', 0)} 集"))

            # ---- 转存 ----
            last_tr = totals.get("last_transfer") or {}
            today_eps = totals.get("transferred_today_eps", 0) or 0
            total_eps = totals.get("transferred_eps", 0) or 0
            tr_nodes = [
                _div(f"今日转存 {today_eps} 集"
                     f"（{totals.get('transferred_today_items', 0)} 项）",
                     "text-h6 font-weight-bold"),
                _div(f"累计 {totals.get('transferred_items', 0)} 项 · "
                     f"{total_eps} 集"
                     + (f" · 最新一笔 {last_tr.get('title')} {last_tr.get('at', '')}"
                        if last_tr.get("title") else ""),
                     "text-body-2 mt-2"),
                # v1.2.1：今日 vs 累计、项 vs 集的口径说明（用户反馈易误读）。
                _div(f"口径：今日转存是今天转存的 {today_eps} 集；"
                     f"累计 {total_eps} 集是全部已转存的，其中 {total_eps - today_eps} 集"
                     "是今天之前转存的。",
                     "text-caption text-medium-emphasis"),
                _div(f"转存项标价合计 {totals.get('transferred_points_now', 0)} 分"
                     "（候选标价，不是实际花费）",
                     "text-body-2"),
                _div("整包按 episode 范围展开计集，不直接数项数。",
                     "text-caption text-medium-emphasis mt-2"),
            ]
            cards.append(_card("转存", [_vtext(tr_nodes)],
                               icon="mdi-cloud-download-outline",
                               hint=f"今日 {totals.get('transferred_today_eps', 0)} 集"))

            # ---- 整理与回写 ----
            wb = snap.get("writeback_daily", {}) or {}
            zero_conf = [b.get("title") for b in shows if not b.get("confirmed_eps")]
            prios = {k for b in shows for k in (b.get("confirmed_by_priority") or {})}
            conf_suffix = "，全部 96 档" if prios == {"96"} else ""
            written = wb.get("written", 0) or 0
            rounds = wb.get("rounds", 0) or 0
            org_today = totals.get("organized_today_eps", 0) or 0
            trans_total = totals.get("transferred_eps", 0) or 0
            # v1.2.1：今日整理与累计转存同数时说明是巧合（口径不同），
            # 不同数时只讲今日整理的口径，避免写错。
            if org_today == trans_total:
                org_note = ("口径：今日整理是今天整理成功的去重集数；"
                            "与转存卡累计转存数字相同是巧合，两者口径不同。")
            else:
                org_note = "口径：今日整理是今天整理成功的去重集数（按 TTD 整理记录算）。"
            # v1.2.1：今日写入 vs 累计已确认的关系说明。
            # written == 0 是指今天没有新增可写的集（都已确认过），不是回写没工作。
            if written == 0:
                wb_note = (f"口径：回写确认累计 {totals.get('confirmed_eps', 0)} 集是历史累计；"
                           f"今日轮询 {rounds} 轮写入 0 集次，是今天没有新增可写的集"
                           "（都已确认过），不是回写没工作。")
            else:
                wb_note = (f"口径：回写确认累计 {totals.get('confirmed_eps', 0)} 集是历史累计；"
                           f"今日轮询 {rounds} 轮新增写入 {written} 集次。")
            wb_nodes = [
                _div(f"今日整理 {org_today} 集",
                     "text-h6 font-weight-bold"),
                _div(org_note, "text-caption text-medium-emphasis"),
                _div(f"回写确认累计 {totals.get('confirmed_eps', 0)} 集"
                     f"（{totals.get('confirmed_subs', 0)} 部{conf_suffix}）",
                     "text-body-2 mt-2"),
                _div(f"今日回写轮询 {rounds} 轮，"
                     f"共写入 {written} 集次",
                     "text-body-2"),
                _div(wb_note, "text-caption text-medium-emphasis"),
                _div(f"0 回写 {len(zero_conf)} 部："
                     f"{'、'.join(zero_conf) if zero_conf else '无'}",
                     "text-body-2"),
                _div("洗版明细见 TTD 工具箱最近一次运行结果。",
                     "text-caption text-medium-emphasis mt-2"),
            ]
            cards.append(_card("整理与回写", [_vtext(wb_nodes)],
                               icon="mdi-check-all",
                               hint=f"确认 {totals.get('confirmed_eps', 0)} 集"))

            # ---- 监控中 ----
            # v1.2.1：之前只有一行字，大面积留白。改成有层级的信息行：
            # 检查间隔（快照有 interval 时按实测值，否则 TTD 默认 6 小时）、
            # 最近一轮（各时间点的分布）、下次检查（各时间点的分布，
            # 跨午夜的单独标“次日”）、过期条数。
            from collections import Counter

            def _dist_summary(values):
                # ["17:30", "17:30", "17:31"] -> "17:30 2 部 · 17:31 1 部"；
                # 全部一致时 -> "17:30（3 部一致）"
                cnt = Counter(values)
                if len(cnt) == 1:
                    v, n = next(iter(cnt.items()))
                    return f"{v}（{n} 部一致）"
                return " · ".join(f"{v} {n} 部" for v, n in sorted(cnt.items()))

            def _fmt_interval(minutes):
                return f"{minutes // 60} 小时" if minutes % 60 == 0 else f"{minutes} 分钟"

            intervals = [int((b.get("monitor") or {}).get("interval"))
                         for b in shows
                         if isinstance((b.get("monitor") or {}).get("interval"), (int, float))]
            if intervals and len(set(intervals)) == 1:
                interval_text = (f"检查间隔 {_fmt_interval(intervals[0])}"
                                 f"（{len(intervals)} 部一致）")
            elif intervals:
                interval_text = ("检查间隔 "
                                 + "、".join(sorted({_fmt_interval(m) for m in intervals}))
                                 + "（各部不同）")
            else:
                interval_text = "检查间隔 6 小时（TTD 默认）"
            mon_nodes = [
                # v1.2.2：监控中主数改为“已启用/MP 全量”（16/21），不再是联动内的 16/16。
                _div(f"{totals.get('monitor_enabled', 0)}/{totals.get('mp_total', totals.get('monitor_total', 0))} 已启用",
                     "text-h6 font-weight-bold"),
                _div(interval_text, "text-body-2 mt-2"),
            ]
            _mon_unl = int(totals.get("unlinked", 0) or 0)
            if _mon_unl:
                mon_nodes.append(_div(
                    f"未联动 {_mon_unl} 部（已暂停 {totals.get('unlinked_paused', 0)} · "
                    f"待定 {totals.get('unlinked_pending', 0)}）",
                    "text-body-2 text-warning mt-2"))
            if lasts:
                if len(set(lasts)) == 1:
                    last_text = f"最近一轮 {_dist_summary(lasts)}"
                else:
                    last_text = (f"最近一轮 {max(lasts)}；各部："
                                 f"{_dist_summary(lasts)}")
                mon_nodes.append(_div(last_text, "text-body-2 text-medium-emphasis"))
            if nexts:
                same_day = []
                next_day = []
                for b in shows:
                    mon = b.get("monitor") or {}
                    nxt, lst = mon.get("next"), mon.get("last")
                    if not nxt:
                        continue
                    # 下次检查比最近一轮更早，说明跨了午夜，是次日的
                    if lst and nxt < lst:
                        next_day.append((nxt, b.get("title")))
                    else:
                        same_day.append(nxt)
                if not next_day and len(set(nexts)) == 1:
                    next_text = f"下次检查 {_dist_summary(nexts)}"
                else:
                    parts = []
                    if same_day:
                        parts.append(_dist_summary(same_day))
                    for nxt, title in sorted(next_day):
                        parts.append(f"次日 {nxt}（《{title}》）")
                    next_text = f"下次检查 {' · '.join(parts)}"
                mon_nodes.append(_div(next_text, "text-body-2 text-medium-emphasis"))
            mon_nodes.append(_div(f"过期 {totals.get('monitor_overdue', 0)} 条",
                                  "text-body-2 text-medium-emphasis"))
            for b in shows:
                if (b.get("monitor") or {}).get("overdue"):
                    mon_nodes.append(_div(
                        f"已过期：《{b.get('title')}》下次检查 "
                        f"{(b.get('monitor') or {}).get('next') or '—'}",
                        "text-body-2 text-warning"))
            cards.append(_card("监控中", [_vtext(mon_nodes)],
                               icon="mdi-radar",
                               hint=f"{totals.get('monitor_enabled', 0)}/"
                                    f"{totals.get('mp_total', totals.get('monitor_total', 0))} 已启用"))

            # ---- 积分：实花指针置顶，理论值降级 ----
            # v1.2.1：每个数字单独成行并讲清口径（之前三数挤在一行，
            # 候选标价 / 预估 / 纯浪费的口径分不清）；审计行补上“不选”
            # 的去向（290 值得付费 + 33 值得免费 + 708 不选 = 1031 评估）。
            audit = snap.get("audit", {}) or {}
            waste = snap.get("waste", {}) or {}
            try:
                audit_hhmm = self._cst_hhmm(audit.get("time") or "")
            except Exception:
                audit_hhmm = ""
            worth = (audit.get("worth_paid_eps") or 0) + (audit.get("worth_free_eps") or 0)
            points_nodes = [
                _div("今日实花：MP 插件读不到（HDHive 扣分台账只在 TgtoDrive 容器内）；"
                     "看 TTD 工具箱最近一次运行结果（上限 100 分/日）",
                     "text-body-1 font-weight-medium"),
                _div(f"候选标价 {totals.get('transferred_points_now', 0)} 分："
                     "当前已转存项的标价合计（整包去重，未解锁的才计分，已解锁计 0）；"
                     "是标价，不是实际花费。",
                     "text-body-2 mt-2"),
                _div(f"预估 {audit.get('would_spend_total', 0)} 分（理论值）："
                     f"值得的 {worth} 集若全部执行，按集求和的上限；"
                     "同一整包被多集选中时会重复计。",
                     "text-body-2 text-medium-emphasis"),
                _div(f"整包去重后 {audit.get('would_spend_deduped', 0)} 分，"
                     f"{audit.get('selected_items', 0)} 个不同候选项："
                     "同一候选整包只计一次的实际预估花费。",
                     "text-body-2 text-medium-emphasis"),
                _div(f"纯浪费约 {waste.get('waste_points_deduped', 0)} 分（理论值）："
                     f"{waste.get('waste_items', 0)} 个整包是纯浪费，覆盖 "
                     f"{waste.get('waste_eps', 0)} 集（按集求和约 {waste.get('waste_points', 0)} 分，"
                     "整包只计一次）；混合包 "
                     f"{waste.get('mixed_items', 0)} 个（包内有值得的集，不单独计分）。",
                     "text-body-2 text-medium-emphasis"),
                _div(f"审计 {audit_hhmm or '—'} · 评估 {audit.get('episodes_evaluated', 0)} 集："
                     f"值得付费 {audit.get('worth_paid_eps', 0)} 集、"
                     f"值得免费 {audit.get('worth_free_eps', 0)} 集、"
                     f"不选 {audit.get('skip_eps', 0)} 集。",
                     "text-caption text-medium-emphasis"),
                _div("不选 = 候选不值得：MP 已有同等或更好画质，或积分超 10 分上限，或积分未知，"
                     "或 MP 有集但画质未知且候选要付费。不选按原因的细分只在插件日志里有逐集记录，"
                     "快照里没有分原因汇总。",
                     "text-caption text-medium-emphasis"),
            ]
            cards.append(_card("积分", [_vtext(points_nodes)],
                               icon="mdi-coins-outline", hint="上限 100 分/日"))

        # ---- 操作：只留“刷新显示”一个主按钮 ----
        cards.append(_card("操作", [
            {
                "component": "VCardActions",
                # v1.2.1：按钮行显式占满卡片宽度（之前只占左半）。
                "props": {"class": "flex-wrap ga-2", "style": "width: 100%;"},
                "content": [
                    _big_btn("刷新显示", "primary", "plugin/MpTtdLink/refresh_snapshot",
                             {}, variant="elevated"),
                    _big_btn("全量对账", None, "plugin/MpTtdLink/reconcile", {}),
                    _big_btn("测试连接", None, "plugin/MpTtdLink/test_connection", {}),
                    _big_btn("选片审计", None, "plugin/MpTtdLink/audit_selection", {}),
                    _big_btn("确认回写（全部）", None, "plugin/MpTtdLink/confirm_transferred",
                             {"subscribe_id": ""}),
                    # v1.2.1：一键补全缺集改成明确的禁用态（灰色、不可点），
                    # 不是样式丢失的紫色文字；仍未启用（不改功能）。
                    _big_btn("一键补全缺集（未启用）", None,
                             "plugin/MpTtdLink/search_all_missing",
                             {}, variant="tonal", disabled=True),
                ],
            },
            _vtext([
                _div("刷新显示只读重建快照；选片审计只评估不转存。全量对账补联动遗留订阅"
                     "（进行中建启用，已暂停缺集剧建停用）；一键补全缺集未启用。",
                     "text-caption text-medium-emphasis"),
            ]),
        ], icon="mdi-tune"))

        # ---- 说明：三段，小标题 + 正文，段间分隔 ----
        cards.append(_card("说明", [
            _vtext([
                _div("补搜", "text-subtitle-2 font-weight-medium"),
                _div("按 TTD 影视发现配置选源；HDHive 解锁积分超阈值（10）由 TTD 侧跳过。",
                     "text-body-2 text-medium-emphasis"),
            ]),
            _divider(),
            _vtext([
                _div("回写", "text-subtitle-2 font-weight-medium"),
                _div("已转存且已整理入库的集，按画质定档回写 episode_priority"
                     "（2160p Remux/BluRay→100、2160p WEB-DL→96、1080p WEB-DL→91、"
                     "720p→86，低于 720p 不写）；只对分集洗版订阅生效。",
                     "text-body-2 text-medium-emphasis"),
            ]),
            _divider(),
            _vtext([
                _div("暂停 / 恢复订阅", "text-subtitle-2 font-weight-medium"),
                _div("在 MP 订阅管理里改状态（R/S），改完自动同步到 TTD。",
                     "text-body-2 text-medium-emphasis"),
            ]),
            _divider(),
            _vtext([
                _div("未联动", "text-subtitle-2 font-weight-medium"),
                _div("插件启动与每天一次自动全量核对 MP 订阅：进行中的补联动并启用，"
                     "已暂停且缺集的剧建停用订阅（不检查，恢复后自动启用），"
                     "待定的与电影不建订阅、只在上方“未联动 / 未监控”里列出原因。",
                     "text-body-2 text-medium-emphasis"),
            ]),
        ], icon="mdi-information-outline"))
        return cards

    def get_api(self):
        return [
            {
                "path": "/status",
                "endpoint": self.api_status,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "联动状态（不含令牌）",
            },
            {
                "path": "/test_connection",
                "endpoint": self.api_test_connection,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "测试 TgtoDrive 连接与令牌",
            },
            {
                "path": "/search_missing",
                "endpoint": self.api_search_missing,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "为单条订阅补搜网盘缺集",
            },
            {
                "path": "/search_all_missing",
                "endpoint": self.api_search_all_missing,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "为全部进行中订阅补搜缺集",
            },
            {
                "path": "/confirm_transferred",
                "endpoint": self.api_confirm_transferred,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "确认 TTD 已入库的集并回写 episode_priority",
            },
            {
                "path": "/audit_selection",
                "endpoint": self.api_audit_selection,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "选片审计：逐集评估候选（只记日志，不转存、不花积分）",
            },
            {
                "path": "/refresh_snapshot",
                "endpoint": self.api_refresh_snapshot,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "手动刷新显示快照（只读聚合，不转存、不花积分）",
            },
            {
                "path": "/reconcile",
                "endpoint": self.api_reconcile,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "手动全量对账：补联动遗留订阅（R 建启用，S 缺集剧建停用）",
            },
            {
                "path": "/ledger_build",
                "endpoint": self.api_ledger_build,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "手动重建 Emby 账本（后台执行，只读 Emby/TTD/MP，不转存、不花积分）",
            },
            {
                "path": "/ledger_status",
                "endpoint": self.api_ledger_status,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "Emby 账本状态（行数、在库数、最后对账时间）",
            },
            {
                "path": "/link_disabled",
                "endpoint": self.api_link_disabled,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "为单条已暂停订阅建停用态 TTD 订阅（不触发检查）",
            },
        ]

    def api_status(self) -> Dict[str, Any]:
        links = self._load_links()
        snap_meta = self._load_data("display_snapshot", {}) or {}
        snap_totals = snap_meta.get("totals", {}) if isinstance(snap_meta, dict) else {}
        confirmed = self._load_data("confirmed", {})
        confirmed_eps = 0
        if isinstance(confirmed, dict):
            for per_sub in confirmed.values():
                if isinstance(per_sub, dict):
                    for entry in per_sub.values():
                        if isinstance(entry, dict):
                            confirmed_eps += len(entry.get("episodes") or [])
        return {
            "success": True,
            "enabled": self._enabled,
            "token_configured": bool(self._ttd_token),
            "ttd_base": self._ttd_base,
            "linked_count": len(links),
            # v1.2.2：MP 全量与未联动口径（快照有则用快照，否则只报已联动数）。
            "mp_total": snap_totals.get("mp_total", len(links)),
            "unlinked_count": snap_totals.get("unlinked", 0),
            "unlinked": snap_meta.get("unlinked", []) if isinstance(snap_meta, dict) else [],
            "writeback": self._writeback,
            "selection_audit": self._selection_audit,
            "selection_driver": self._selection_driver,
            "last_selection_audit": self._load_data("selection_audit", {}),
            "last_selection_waste_audit": self._load_data("selection_waste_audit", {}),
            "confirmed_episodes": confirmed_eps,
            "last_status": self._load_data("last_status", ""),
            "display_snapshot_generated_at": snap_meta.get("generated_at", ""),
            "display_snapshot_ok": bool(snap_meta.get("ok")),
            "ledger": self._ledger_status_summary(),
        }

    def api_ledger_build(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """手动重建 Emby 账本：后台线程全量建账（只读 Emby/TTD/MP，不转存、不花积分）。"""
        if not self._ledger_enabled:
            return {"success": False, "message": "账本已关闭，请在插件配置中开启“Emby 账本”"}
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法读取 TTD 侧来源"}
        self._start_background(self._ledger_build_all_job)
        return {"success": True, "message": "已开始重建 Emby 账本（后台执行），完成后见 MP 日志与账本状态"}

    def api_ledger_status(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """Emby 账本状态（只读）。"""
        return {"success": True, "ledger": self._ledger_status_summary()}

    def api_audit_selection(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """手动触发选片审计（只读评估，不调转存接口、不花积分）。"""
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法审计"}
        payload = payload or {}
        sid = None
        raw = payload.get("subscribe_id")
        if raw is not None and str(raw).strip() != "":
            try:
                sid = int(str(raw).strip())
            except (TypeError, ValueError):
                return {"success": False, "message": "订阅 ID 无效，请输入数字"}
        result = self._audit_selection(sid)
        return {
            "success": True,
            "message": f"选片审计完成：检查 {result.get('checked', 0)} 个订阅，"
                       f"评估 {result.get('episodes_evaluated', 0)} 集，"
                       f"值得付费 {result.get('worth_paid_eps', 0)} 集、值得免费 {result.get('worth_free_eps', 0)} 集，"
                       f"若执行会花 {result.get('would_spend_total', 0)} 积分"
                       f"（整包去重后 {result.get('would_spend_deduped', 0)} 分，"
                       f"{result.get('selected_items', 0)} 个不同候选项）",
            "result": result,
        }

    def api_test_connection(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        # 页面渲染器不显示接口返回的 message，所以把结果存进 last_test，
        # get_page() 在状态区回显（成功/失败、message、时间）。

        def _done(success: bool, message: str) -> Dict[str, Any]:
            self._save_data_safe(
                "last_test",
                {
                    "success": success,
                    "message": message,
                    "time": datetime.now().strftime("%m-%d %H:%M"),
                },
            )
            return {"success": success, "message": message}

        if not self._ttd_token:
            return _done(False, "未配置访问令牌，请先在插件配置中填写 TgtoDrive OpenAPI 令牌")
        ok, status, body = self._ttd_request("GET", "/api/media/subscriptions")
        if ok:
            count = len(body) if isinstance(body, list) else len(body.get("data") or body.get("items") or body.get("results") or []) if isinstance(body, dict) else 0
            return _done(True, f"连接成功，TTD 媒体订阅 {count} 条（HTTP {status}）")
        if status == 401:
            return _done(False, "连接通但令牌无效（HTTP 401），请检查令牌是否正确 / 是否已过期")
        if status == 404:
            return _done(False, "连接通但接口不存在（HTTP 404），TTD 版本可能无此接口")
        if status == 0:
            return _done(False, "连接失败：MP 容器连不上 TTD，请检查地址（容器内请用 Docker 网关地址）")
        return _done(False, f"连接失败（HTTP {status}）")

    def api_search_missing(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        payload = payload or {}
        try:
            sid = int(str(payload.get("subscribe_id") or "").strip())
        except (TypeError, ValueError):
            return {"success": False, "message": "订阅 ID 无效，请输入数字"}
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法补搜"}
        self._start_background(self._search_missing_job, sid)
        return {"success": True, "message": f"已开始为订阅 {sid} 补搜网盘，完成后发通知"}

    def api_search_all_missing(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法补搜"}
        self._start_background(self._search_all_missing_job)
        return {"success": True, "message": "已开始一键补全缺集（后台执行），完成后发通知"}

    def api_confirm_transferred(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        if not self._writeback:
            return {"success": False, "message": "回写已关闭，请在插件配置中开启“回写 episode_priority”"}
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法回写"}
        payload = payload or {}
        sid = None
        raw = payload.get("subscribe_id")
        if raw is not None and str(raw).strip() != "":
            try:
                sid = int(str(raw).strip())
            except (TypeError, ValueError):
                return {"success": False, "message": "订阅 ID 无效，请输入数字"}
        result = self._confirm_transferred(sid)
        errors = result.get("errors") or []
        return {
            "success": not errors or bool(result.get("written")),
            "message": f"回写完成：检查 {result.get('checked', 0)} 个订阅，写入 {result.get('written', 0)} 集，跳过 {result.get('skipped', 0)} 集"
                       + (f"，错误：{'; '.join(errors[:3])}" if errors else ""),
            "result": result,
        }

    def api_reconcile(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """手动全量对账（v1.2.2）：补联动安装前遗留的订阅。R 建启用，S 缺集剧建停用；
        P/电影/无 TMDB 身份只记录、不创建。同步执行并返回逐项计数。"""
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法对账"}
        try:
            result = self._reconcile_all(create=True)
        except Exception as err:
            logger.error(f"MpTtdLink 手动全量对账出错: {err}")
            return {"success": False, "message": f"全量对账出错：{err}"}
        try:
            self._build_display_snapshot()
        except Exception:
            pass
        errors = result.get("errors") or []
        return {
            "success": not errors,
            "message": (f"全量对账完成：检查 {result.get('checked', 0)} 条，已联动 "
                        f"{result.get('already', 0)} 条，新建启用 "
                        f"{result.get('created_enabled', 0)} 条、新建停用 "
                        f"{result.get('created_disabled', 0)} 条，跳过 "
                        f"{result.get('skipped', 0)} 条"
                        + (f"，错误：{'; '.join(errors[:3])}" if errors else "")),
            "result": result,
        }

    def api_link_disabled(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """为单条订阅建停用态 TTD 订阅（v1.2.2，完美世界“一键建停用订阅”入口）。

        只接受剧集：电影不建监控订阅（返回一次性搜索建议）；已联动的直接返回；
        R 状态走正常启用联动（_link_added 按状态决定）；S/P 缺集剧建停用，
        建完不触发检查，恢复 R 时自动启用。
        """
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法联动"}
        payload = payload or {}
        try:
            sid = int(str(payload.get("subscribe_id") or "").strip())
        except (TypeError, ValueError):
            return {"success": False, "message": "订阅 ID 无效，请输入数字"}
        if str(sid) in self._load_links():
            return {"success": True, "message": f"订阅 {sid} 已联动，无需重复创建"}
        subscribe = self._get_subscribe(sid)
        if subscribe is None:
            return {"success": False, "message": f"订阅 {sid} 不存在"}
        if _media_kind(subscribe) == "movie":
            return {"success": False,
                    "message": f"《{subscribe.name}》是电影，不建监控订阅；缺资源时请用“一次性搜索”"}
        if not self._tmdb_id_of(subscribe):
            return {"success": False, "message": f"《{subscribe.name}》无 TMDB 身份，无法联动"}
        state = str(getattr(subscribe, "state", "") or "")
        if state == "R":
            self._link_added(sid)
        else:
            self._link_added(sid, enabled=False)
        if str(sid) not in self._load_links():
            return {"success": False, "message": f"《{subscribe.name}》联动失败，请查看 MP 日志"}
        try:
            self._build_display_snapshot()
        except Exception:
            pass
        if state == "R":
            return {"success": True, "message": f"《{subscribe.name}》已联动（启用）"}
        return {"success": True,
                "message": f"《{subscribe.name}》已建停用态 TTD 订阅，不触发检查；恢复为进行中时自动启用"}

    def api_refresh_snapshot(self, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """手动刷新显示快照：后台线程重建（只读聚合，不转存、不花积分），立即返回受理回执。"""
        if not self._ttd_token:
            return {"success": False, "message": "未配置访问令牌，无法刷新快照"}
        if self._snapshot_lock.locked():
            return {"success": False, "message": "快照正在生成中，请稍后再打开页面查看"}

        def _run() -> None:
            # 注意：不要在这里先拿 _snapshot_lock——_build_display_snapshot()
            # 内部自己加锁，threading.Lock 不可重入，先拿会死锁（1.1.7 实测）。
            try:
                snap = self._build_display_snapshot()
                logger.info(f"MpTtdLink 手动刷新快照完成：{snap.get('generated_at', '')}，"
                            f"联动 {snap.get('totals', {}).get('linked', 0)} 部，"
                            f"缺 {snap.get('totals', {}).get('missing_eps', 0)} 集，"
                            f"用时 {snap.get('duration_sec', 0)} 秒")
            except Exception as err:
                logger.error(f"MpTtdLink 手动刷新快照出错: {err}")

        threading.Thread(target=_run, name="mpttdlink-refresh-snapshot", daemon=True).start()
        return {"success": True, "message": "已开始刷新显示快照（后台聚合，约 1 分钟内完成），完成后重新打开页面查看"}

    # ---------------- 显示快照（v1.1.6，显示重做）----------------
    # get_page() 只渲染快照，不调 HTTP、不逐行读库。快照由回写轮询结束时
    # （每 30 分钟）与手动“刷新显示”在后台聚合，写进 plugindata display_snapshot。
    # 快照只聚合、不改任何联动逻辑（不选片、不洗版、不改积分上限、不回写）。
    # 口径（与研究报告一致）：
    # - 缺集 = {start..total} - note，start_episode=0 从 1 起算（_missing_episodes 已处理）。
    # - 已转存集数 = transferred 候选按 episode 范围展开（本季），不数项数。
    # - 回写确认以 plugindata confirmed 为准，不读 subscribe.episode_priority 当前值
    #   （DB 里 100 档是 MP 原生流程抬的，不是插件写的）。
    # - 洗版 replace：TTD 整理历史接口不返回 replace 记录（2026-12-05 实测），
    #   MP 页只显示今日整理成功记录与回写确认；replace 明细见工具箱侧运行结果。
    # - 积分三口径分开：标价（转存项当前 unlock_points，已解锁计 0）、
    #   预估（selection_audit 的 would_spend）、浪费估算（selection_waste_audit）；
    #   实际花费只有工具箱侧台账有，MP 页只放指针，不编数字。
    _SNAPSHOT_BUDGET_SEC = 240

    @staticmethod
    def _cst_hhmm(value: Any) -> str:
        """时间 → CST 'HH:MM'（解析失败返回空）。"""
        dt = MpTtdLink._parse_time(value)
        if dt is None:
            return ""
        from datetime import timezone as _tz
        return dt.astimezone(_tz(timedelta(hours=8))).strftime("%H:%M")

    @staticmethod
    def _cst_date(value: Any) -> str:
        """时间 → CST 'YYYY-MM-DD'（解析失败返回空）。"""
        dt = MpTtdLink._parse_time(value)
        if dt is None:
            return ""
        from datetime import timezone as _tz
        return dt.astimezone(_tz(timedelta(hours=8))).strftime("%Y-%m-%d")

    def _build_display_snapshot(self) -> Dict[str, Any]:
        """聚合五块显示数据，写进 plugindata display_snapshot。只读聚合。

        单订阅失败只记 errors、不中断整轮；超时（240 秒）则标记 partial 后收尾。
        生成失败也保存快照（ok=False），get_page() 按旧快照/无快照分支渲染。
        """
        started = time.time()
        today = datetime.now().strftime("%Y-%m-%d")
        snap: Dict[str, Any] = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "generated_date": today,
            "duration_sec": 0,
            "ok": False,
            "partial": False,
            "errors": [],
            "totals": {},
            "shows": [],
            "unlinked": [],
            "audit": {},
            "waste": {},
            "writeback_daily": {},
            "last_status": "",
        }
        with self._snapshot_lock:
            try:
                self._fill_display_snapshot(snap, today, started)
            except Exception as err:
                snap["errors"].append(f"快照生成失败: {err}")
                logger.error(f"MpTtdLink 显示快照生成失败: {err}")
            finally:
                snap["duration_sec"] = round(time.time() - started, 1)
                snap["ok"] = not snap["partial"] and not snap["errors"]
                self._save_data_safe("display_snapshot", snap)
        return snap

    def _fill_display_snapshot(self, snap: Dict[str, Any], today: str, started: float) -> None:
        """快照聚合本体（_build_display_snapshot 加锁后调用）。"""
        links = self._load_links()
        confirmed = self._load_data("confirmed", {})
        if not isinstance(confirmed, dict):
            confirmed = {}
        audit = self._load_data("selection_audit", {}) or {}
        waste = self._load_data("selection_waste_audit", {}) or {}
        wb_daily = self._load_data("writeback_daily", {}) or {}
        if not isinstance(wb_daily, dict) or wb_daily.get("date") != today:
            wb_daily = {"date": today, "written": 0, "rounds": 0}
        snap["last_status"] = self._load_data("last_status", "") or ""
        snap["writeback_daily"] = {
            "date": today,
            "written": int(wb_daily.get("written") or 0),
            "rounds": int(wb_daily.get("rounds") or 0),
        }
        snap["audit"] = {
            "time": str(audit.get("time") or ""),
            "checked": int(audit.get("checked") or 0),
            "episodes_evaluated": int(audit.get("episodes_evaluated") or 0),
            "worth_paid_eps": int(audit.get("worth_paid_eps") or 0),
            "worth_free_eps": int(audit.get("worth_free_eps") or 0),
            "skip_eps": int(audit.get("skip_eps") or 0),
            "would_spend_total": int(audit.get("would_spend_total") or 0),
            "would_spend_deduped": int(audit.get("would_spend_deduped") or 0),
            "selected_items": int(audit.get("selected_items") or 0),
        }
        snap["waste"] = {
            "time": str(waste.get("time") or ""),
            "transferred_eps": int(waste.get("transferred_eps") or 0),
            "transferred_items": int(waste.get("transferred_items") or 0),
            "waste_eps": int(waste.get("waste_eps") or 0),
            "waste_points": int(waste.get("waste_points") or 0),
            "waste_items": int(waste.get("waste_items") or 0),
            "waste_points_deduped": int(waste.get("waste_points_deduped") or 0),
            "mixed_items": int(waste.get("mixed_items") or 0),
        }

        # TTD 订阅列表只拉一次，供监控块（失败则监控按未知显示，不中断快照）。
        ttd_subs: Dict[Any, Dict[str, Any]] = {}
        ok, _status, body = self._ttd_request("GET", "/api/media/subscriptions")
        if ok:
            for item in self._as_list(body):
                if isinstance(item, dict) and item.get("id") is not None:
                    ttd_subs[item.get("id")] = item
        else:
            snap["partial"] = True
            snap["errors"].append("TTD 订阅列表拉取失败，监控块按未知显示")

        # 先用本地数据算缺集并按缺集倒序排（不调 HTTP；超时截断时缺得多的优先保留）。
        basics: List[Dict[str, Any]] = []
        for sid_key, link in links.items():
            try:
                sid = int(str(sid_key).strip())
            except (TypeError, ValueError):
                continue
            sub = self._get_subscribe(sid)
            if sub is None:
                snap["errors"].append(f"订阅 {sid} 查不到记录")
                continue
            try:
                season = int(getattr(sub, "season", None) or 1)
            except (TypeError, ValueError):
                season = 1
            total = getattr(sub, "total_episode", None)
            try:
                total = int(total) if total is not None else 0
            except (TypeError, ValueError):
                total = 0
            start = getattr(sub, "start_episode", None) or 1
            try:
                start = int(start)
            except (TypeError, ValueError):
                start = 1
            if start < 1:
                start = 1
            range_eps = (total - start + 1) if total > 0 else 0
            missing = self._missing_episodes(sub)
            missing_eps = len(missing) if missing is not None else 0
            poster_raw = getattr(sub, "poster", "") or ""
            poster = ""
            if poster_raw:
                if poster_raw.startswith("http"):
                    # poster 存的是完整 URL（.../t/p/w500/...），换 w342 更省流量
                    poster = poster_raw.replace("/t/p/w500/", "/t/p/w342/")
                elif poster_raw.startswith("/"):
                    poster = "https://image.tmdb.org/t/p/w342" + poster_raw
            basics.append({
                "sid": sid,
                "title": getattr(sub, "name", "") or (link or {}).get("title") or str(sid),
                "state": str(getattr(sub, "state", "") or ""),
                "season": season,
                "total": total,
                "range_eps": range_eps,
                "have_eps": max(range_eps - missing_eps, 0),
                "missing_eps": missing_eps,
                "ttd_id": (link or {}).get("ttd_id"),
                "tmdb_id": self._tmdb_id_of(sub),
                "poster": poster,
            })
        basics.sort(key=lambda b: (-b["missing_eps"], b["title"]))

        for b in basics:
            if time.time() - started > self._SNAPSHOT_BUDGET_SEC:
                snap["partial"] = True
                snap["errors"].append("快照生成超时（240 秒），剩余订阅未聚合")
                break
            try:
                self._snapshot_fill_show(b, ttd_subs, confirmed, today)
            except Exception as err:
                snap["partial"] = True
                snap["errors"].append(f"《{b['title']}》聚合失败: {err}")
                logger.warning(f"MpTtdLink 显示快照订阅 {b['sid']} 聚合失败: {err}")
            snap["shows"].append(b)

        # 未联动清单：全部 MP 订阅中不在 links 里的（R/S/P/电影）。
        try:
            all_subs = SubscribeOper().list() if SubscribeOper is not None else []
        except Exception as err:
            all_subs = []
            snap["partial"] = True
            snap["errors"].append(f"MP 订阅列表读取失败，未联动清单缺失: {err}")
        linked_ids = {int(k) for k in links if str(k).isdigit()}
        for sub in all_subs or []:
            try:
                sid = int(getattr(sub, "id", None))
            except (TypeError, ValueError):
                continue
            if sid in linked_ids:
                continue
            kind = _media_kind(sub)
            entry: Dict[str, Any] = {
                "sid": sid,
                "title": getattr(sub, "name", "") or str(sid),
                "state": str(getattr(sub, "state", "") or ""),
                "kind": kind,
                "season": getattr(sub, "season", None),
            }
            if kind == "tv":
                total = getattr(sub, "total_episode", None)
                try:
                    total = int(total) if total is not None else 0
                except (TypeError, ValueError):
                    total = 0
                entry["total"] = total
                missing = self._missing_episodes(sub)
                entry["missing_eps"] = len(missing) if missing is not None else None
            # v1.2.2：未联动原因与建议操作（插件页与工具箱共用同一份数据）。
            _st = entry["state"]
            _miss = entry.get("missing_eps") or 0
            if kind == "movie":
                entry["reason"] = "电影，无缺集概念，不建监控订阅"
                entry["suggestion"] = "search"
            elif _st == "S" and _miss > 0:
                entry["reason"] = f"已暂停，缺 {_miss} 集"
                entry["suggestion"] = "link_disabled"
            elif _st == "S":
                entry["reason"] = "已暂停，无缺集"
                entry["suggestion"] = "none"
            elif _st == "P":
                entry["reason"] = "待定，暂无可监控内容"
                entry["suggestion"] = "none"
            elif _st == "R":
                entry["reason"] = "进行中但未联动"
                entry["suggestion"] = "link"
            else:
                entry["reason"] = f"状态 {_st or '未知'}，未联动"
                entry["suggestion"] = "none"
            snap["unlinked"].append(entry)
        snap["unlinked"].sort(key=lambda e: (-(e.get("missing_eps") or 0), e["title"]))

        totals: Dict[str, Any] = {
            "linked": len(snap["shows"]),
            # v1.2.2：MP 全量口径——总览与监控卡按 16/21 显示，不再只数联动的 16。
            "mp_total": len(all_subs) if all_subs else len(snap["shows"]) + len(snap["unlinked"]),
            "unlinked": len(snap["unlinked"]),
            "unlinked_paused": sum(1 for e in snap["unlinked"] if e.get("state") == "S"),
            "unlinked_pending": sum(1 for e in snap["unlinked"] if e.get("state") == "P"),
            "range_eps": sum(b["range_eps"] for b in snap["shows"]),
            "have_eps": sum(b["have_eps"] for b in snap["shows"]),
            "missing_eps": sum(b["missing_eps"] for b in snap["shows"]),
            "missing_subs": sum(1 for b in snap["shows"] if b["missing_eps"] > 0),
            "transferred_items": sum(b.get("transferred_items", 0) for b in snap["shows"]),
            "transferred_eps": sum(b.get("transferred_eps", 0) for b in snap["shows"]),
            "transferred_today_items": sum(b.get("transferred_today_items", 0) for b in snap["shows"]),
            "transferred_today_eps": sum(b.get("transferred_today_eps", 0) for b in snap["shows"]),
            "transferred_points_now": sum(b.get("points_now", 0) for b in snap["shows"]),
            "organized_today_eps": sum(b.get("organized_today_eps", 0) for b in snap["shows"]),
            "confirmed_eps": sum(b.get("confirmed_eps", 0) for b in snap["shows"]),
            "confirmed_subs": sum(1 for b in snap["shows"] if b.get("confirmed_eps", 0) > 0),
            "monitor_enabled": sum(1 for b in snap["shows"] if (b.get("monitor") or {}).get("enabled")),
            "monitor_total": sum(1 for b in snap["shows"] if b.get("monitor")),
            "monitor_overdue": sum(1 for b in snap["shows"] if (b.get("monitor") or {}).get("overdue")),
        }
        latest = None
        latest_raw = ""
        for b in snap["shows"]:
            at = b.get("latest_transfer_at") or ""
            # 注意：比较必须用原始 ISO 时间串，不能用格式化后的 "HH:MM"
            # （"2026-..." 与 "23:53" 做字符串比较会在 2x:xx 处比错）。
            if at and (latest is None or at > latest_raw):
                latest_raw = at
                _d = self._cst_date(at)
                _t = self._cst_hhmm(at)
                latest = {"title": b["title"],
                          "at": _t if _d == today else f"{_d[5:]} {_t}",
                          "items": b.get("transferred_today_items", 0)}
        totals["last_transfer"] = latest or {}
        snap["totals"] = totals

    def _snapshot_fill_show(self, b: Dict[str, Any], ttd_subs: Dict[Any, Dict[str, Any]],
                            confirmed: Dict[str, Any], today: str) -> None:
        """单个联动订阅的 TTD 侧聚合（就地写进 b；失败由调用方记 errors）。"""
        sid = b["sid"]
        title = b["title"]
        season = b["season"]
        ttd_id = b.get("ttd_id")
        tmdb_id = b.get("tmdb_id")
        # 监控：enabled + next_check_at 未过期推断；TTD 无逐集“正在监控”状态。
        ttd = ttd_subs.get(ttd_id) or {}
        overdue = False
        if ttd.get("enabled", True):
            ndt = self._parse_time(ttd.get("next_check_at"))
            if ndt is not None:
                from datetime import timezone as _tz
                overdue = ndt < datetime.now(_tz.utc)
        b["monitor"] = {
            "enabled": bool(ttd.get("enabled", True)),
            "status": str(ttd.get("status") or ""),
            "last": self._cst_hhmm(ttd.get("last_checked_at")),
            "next": self._cst_hhmm(ttd.get("next_check_at")),
            "interval": ttd.get("interval_minutes"),
            "overdue": overdue,
        }
        # 转存：复用 _ttd_candidates + _transferred_episodes（本季展开，不数项数）。
        candidates = self._ttd_candidates(ttd_id) if ttd_id else []
        best = self._transferred_episodes(candidates, season)
        b["transferred_items"] = len({str(c.get("item_key") or "")
                                      for c in candidates
                                      if isinstance(c, dict) and c.get("status") == "transferred"})
        b["transferred_eps"] = len(best)
        # 今日转存（按 transferred_at 的 CST 日期）与标价（整包去重，已解锁计 0）。
        today_eps: set = set()
        today_items: set = set()
        latest_at = ""
        points_now = 0
        points_known = True
        priced_keys: set = set()
        for item in candidates:
            if not isinstance(item, dict) or item.get("status") != "transferred":
                continue
            flags = self._candidate_flags(item)
            if flags is None:
                continue
            key = str(flags.get("item_key") or "")
            if key and key not in priced_keys:
                priced_keys.add(key)
                if not flags.get("is_unlocked"):
                    points_now += int(flags.get("points") or 0)
                    if not flags.get("points_known", True):
                        points_known = False
            tat = str(item.get("transferred_at") or "")
            if tat and (not latest_at or tat > latest_at):
                latest_at = tat
            if self._cst_date(tat) != today:
                continue
            ep = self._parse_episode_obj(flags.get("episode_raw"))
            ep_season = ep.get("season_num")
            if ep_season is None:
                # 与 _transferred_episodes 保持一致：episode 无季号时回退到
                # decision.scope.season（整包候选常见）。
                _cand = item.get("candidate")
                if _cand is None:
                    _raw = item.get("candidate_json")
                    if isinstance(_raw, str):
                        try:
                            _cand = json.loads(_raw)
                        except Exception:
                            _cand = None
                    elif isinstance(_raw, dict):
                        _cand = _raw
                if isinstance(_cand, dict):
                    _dec = (_cand.get("_subscription") or {}).get("decision") or {}
                    ep_season = (_dec.get("scope") or {}).get("season")
            try:
                ep_season = int(ep_season) if ep_season is not None else None
            except (TypeError, ValueError):
                ep_season = None
            if ep_season is not None and ep_season != season:
                continue
            # 不复用 _expand_episode_range：它有 200 集上限，E01-E202 以上的整包
            # （凡人修仙传 202、吞噬星空 252、逆天至尊 532、武神主宰 688）会被判
            # 无法识别；与 _ep_count_of 一致放宽到 2000 集，与累计口径对齐。
            try:
                _start = int(ep.get("episode_num"))
            except (TypeError, ValueError):
                continue
            _end = ep.get("end_episode_num")
            try:
                _end = int(_end) if _end is not None else _start
            except (TypeError, ValueError):
                _end = _start
            if _end < _start:
                _end = _start
            if _start < 1 or _end - _start + 1 > 2000:
                continue
            span = (_start, _end)
            today_items.add(key or str(item.get("item_key") or ""))
            for ep_no in range(span[0], span[1] + 1):
                today_eps.add(ep_no)
        b["transferred_today_items"] = len(today_items)
        b["transferred_today_eps"] = len(today_eps)
        b["latest_transfer_at"] = latest_at
        b["points_now"] = points_now
        b["points_known"] = points_known
        # 今日整理成功记录（success，去重到集）。replace 记录接口不返回，这里不统计、
        # 不推断；replace 明细见工具箱侧运行结果。
        organized_today: set = set()
        if tmdb_id:
            try:
                records = self._ttd_organized_records(tmdb_id, season, title)
            except Exception as err:
                logger.warning(f"MpTtdLink 显示快照《{title}》整理历史查询失败: {err}")
                records = []
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                if str(rec.get("status") or "") != "success":
                    continue
                if self._cst_date(rec.get("event_time") or rec.get("created_at")) != today:
                    continue
                try:
                    organized_today.add(int(rec.get("episode_num")))
                except (TypeError, ValueError):
                    continue
        b["organized_today_eps"] = len(organized_today)
        # 回写确认：以 plugindata confirmed 为准（跨日累计，含已达标无需再写的集）。
        sid_conf = confirmed.get(str(sid)) or {}
        conf_eps = 0
        conf_by_priority: Dict[str, int] = {}
        if isinstance(sid_conf, dict):
            for entry in sid_conf.values():
                if not isinstance(entry, dict):
                    continue
                eps = entry.get("episodes") or []
                conf_eps += len(eps)
                pri = str(entry.get("priority"))
                conf_by_priority[pri] = conf_by_priority.get(pri, 0) + len(eps)
        b["confirmed_eps"] = conf_eps
        b["confirmed_by_priority"] = conf_by_priority

    # ---------------- 订阅事件 ----------------

    @eventmanager.register(getattr(EventType, "SubscribeAdded", "subscribe.added"))
    def _on_subscribe_added(self, event: Event) -> None:
        if not self._enabled:
            return
        data = getattr(event, "event_data", None) or {}
        sid = _ev_get(data, "subscribe_id")
        key = _ev_get(data, "idempotency_key")
        if sid is None:
            logger.warning("MpTtdLink 收到 SubscribeAdded 事件但无 subscribe_id")
            return
        if key and self._key_seen(key):
            logger.info(f"MpTtdLink 跳过重复事件 subscribe_id={sid} key={key}")
            return
        if key:
            self._mark_key(key)
        self._start_background(self._link_added_job, int(sid))

    @eventmanager.register(getattr(EventType, "SubscribeModified", "subscribe.modified"))
    def _on_subscribe_modified(self, event: Event) -> None:
        if not self._enabled:
            return
        data = getattr(event, "event_data", None) or {}
        sid = _ev_get(data, "subscribe_id")
        if sid is None:
            return
        key = _ev_get(data, "idempotency_key")
        if key and self._key_seen(key):
            return
        if key:
            self._mark_key(key)
        fields = _ev_get(data, "fields") or []
        # 只响应真实变更：无字段清单时不动作，避免内部刷新引发的事件风暴。
        if not fields:
            return
        info = _ev_get(data, "subscribe_info") or {}
        self._start_background(self._link_modified_job, int(sid), list(fields), info)

    @eventmanager.register(getattr(EventType, "SubscribeDeleted", "subscribe.deleted"))
    def _on_subscribe_deleted(self, event: Event) -> None:
        if not self._enabled:
            return
        data = getattr(event, "event_data", None) or {}
        sid = _ev_get(data, "subscribe_id")
        if sid is None:
            return
        key = _ev_get(data, "idempotency_key")
        if key and self._key_seen(key):
            return
        if key:
            self._mark_key(key)
        info = _ev_get(data, "subscribe_info") or {}
        self._start_background(self._link_deleted_job, int(sid), info)

    @eventmanager.register(getattr(EventType, "SubscribeComplete", "subscribe.complete"))
    def _on_subscribe_complete(self, event: Event) -> None:
        data = getattr(event, "event_data", None) or {}
        sid = _ev_get(data, "subscribe_id")
        logger.info(f"MpTtdLink 订阅已完成 subscribe_id={sid}（仅记录，不联动）")

    # ---------------- 后台任务 ----------------

    def _start_background(self, func, *args) -> bool:
        """事件处理绝不阻塞订阅入库：只起后台线程，外部 API 调用全在线程内。"""
        def runner() -> None:
            try:
                func(*args)
            except Exception as err:
                logger.error(f"MpTtdLink 后台任务出错 {getattr(func, '__name__', func)}: {err}")

        threading.Thread(target=runner, name=f"mpttdlink-{getattr(func, '__name__', 'job')}", daemon=True).start()
        return True

    def _link_added_job(self, sid: int) -> None:
        with self._inflight_lock:
            if sid in self._inflight:
                logger.info(f"MpTtdLink 订阅 {sid} 已在处理中，跳过重复触发")
                return
            self._inflight.add(sid)
        try:
            self._link_added(sid)
        finally:
            with self._inflight_lock:
                self._inflight.discard(sid)

    def _link_added(self, sid: int, enabled: Optional[bool] = None) -> None:
        subscribe = self._get_subscribe(sid)
        if subscribe is None:
            # 事件可能比入库快半拍，等 5 秒再取一次。
            time.sleep(5)
            subscribe = self._get_subscribe(sid)
        if subscribe is None:
            logger.warning(f"MpTtdLink 订阅 {sid} 查不到记录，跳过联动")
            return
        if not self._ttd_token:
            logger.warning(f"MpTtdLink 订阅 {sid}《{subscribe.name}》未联动：未配置令牌")
            return
        kind = _media_kind(subscribe)
        tmdb_id = self._tmdb_id_of(subscribe)
        if kind == "unknown" or not tmdb_id:
            logger.info(f"MpTtdLink 订阅 {sid}《{subscribe.name}》无 TMDB 身份（type={subscribe.type} source={subscribe.media_source}），跳过")
            return
        # v1.2.2：按状态建订阅——R 建启用，S/P 建停用（enabled 参数显式传入时优先）。
        # 此前不分状态一律建启用，暂停的订阅也会被立即检查，是与 _link_modified
        # 的 S 补链限制方向相反的不对称。
        state = str(getattr(subscribe, "state", "") or "")
        if enabled is None:
            enabled = False if state in ("S", "P") else True
        # 去重：先查 TTD 已有订阅。
        existing = self._ttd_find_subscription(tmdb_id, kind, subscribe.name,
                                               year=getattr(subscribe, "year", None))
        if existing:
            ttd_id = self._ttd_id_of(existing)
            if ttd_id:
                self._save_link(sid, ttd_id, tmdb_id, subscribe.name)
                # 已有关联的 TTD 订阅，按当前状态同步启用/停用（幂等）。
                try:
                    if bool(existing.get("enabled", True)) != bool(enabled):
                        self._ttd_patch(ttd_id, {"enabled": bool(enabled)})
                except Exception:
                    pass
                self._set_status(f"订阅 {sid}《{subscribe.name}》TTD 已有同名订阅，未重复创建")
                logger.info(f"MpTtdLink 订阅 {sid} TTD 已存在订阅 {ttd_id}，已关联")
                # Phase 1：新订阅建立时立即为该剧建账（只读 Emby/TTD/MP；失败不阻塞联动）。
                try:
                    self._ledger_build_show(sid, subscribe=subscribe)
                except Exception as err:
                    logger.warning(f"MpTtdLink 订阅 {sid} 账本建账失败（联动不受影响）: {err}")
                return
        ttd_id = self._ttd_create_subscription(subscribe, kind, tmdb_id, enabled=enabled)
        if not ttd_id:
            self._set_status(f"订阅 {sid}《{subscribe.name}》TTD 创建失败，见日志")
            self._notify(f"MpTtdLink 联动失败", f"订阅《{subscribe.name}》创建 TTD 媒体订阅失败，请查看 MP 日志")
            return
        self._save_link(sid, ttd_id, tmdb_id, subscribe.name)
        # Phase 1：新订阅建立时立即为该剧建账（启用/停用态都建；失败不阻塞联动）。
        try:
            self._ledger_build_show(sid, subscribe=subscribe)
        except Exception as err:
            logger.warning(f"MpTtdLink 订阅 {sid} 账本建账失败（联动不受影响）: {err}")
        if enabled:
            self._set_status(f"订阅 {sid}《{subscribe.name}》已联动 TTD 订阅 {ttd_id}")
            self._notify("MpTtdLink 已联动", f"订阅《{subscribe.name}》已在 TgtoDrive 建立媒体订阅")
        else:
            self._set_status(f"订阅 {sid}《{subscribe.name}》已联动 TTD 订阅 {ttd_id}（停用态，恢复订阅时自动启用）")
            logger.info(f"MpTtdLink 订阅 {sid}《{subscribe.name}》已建停用态 TTD 订阅 {ttd_id}，不触发检查")
            return
        if self._auto_run:
            if self._selection_driver:
                # 场景 b（新增订阅首轮）：选片驱动代替整剧盲跑（开关默认关闭；关闭时走旧路）。
                self._selection_run_missing(sid, max_eps=20)
            else:
                ok, _status, _body = self._ttd_request("POST", f"/api/media/subscriptions/{ttd_id}/run")
                if ok:
                    logger.info(f"MpTtdLink 订阅 {sid} 已触发 TTD 立即检查 {ttd_id}")
                else:
                    logger.warning(f"MpTtdLink 订阅 {sid} TTD 立即检查未成功（HTTP {_status}），TTD 定时任务会接手")

    def _link_modified_job(self, sid: int, fields: List[str], info: Dict[str, Any]) -> None:
        with self._inflight_lock:
            if sid in self._inflight:
                return
            self._inflight.add(sid)
        try:
            self._link_modified(sid, fields, info)
        finally:
            with self._inflight_lock:
                self._inflight.discard(sid)

    def _link_modified(self, sid: int, fields: List[str], info: Dict[str, Any]) -> None:
        if not self._ttd_token:
            return
        link = self._load_links().get(str(sid))
        if not link:
            # 未联动的订阅被修改：R 按新增补联动；S 剧缺集>0 时建停用订阅；
            # 其余（P/电影/无缺集）只记一条“未联动（原因）”日志，不再沉默返回。
            state = str(info.get("state") or "")
            if state == "R":
                self._link_added(sid)
            elif state == "S":
                sub = self._get_subscribe(sid)
                missing = self._missing_episodes(sub) if sub is not None else None
                if sub is not None and _media_kind(sub) == "tv" and missing:
                    self._link_added(sid, enabled=False)
                else:
                    reason = ("电影不建监控订阅" if (sub is not None and _media_kind(sub) == "movie")
                              else "已暂停且无缺集" if sub is not None else "查不到记录")
                    logger.info(f"MpTtdLink 订阅 {sid} 未联动（{reason}），修改不同步到 TTD")
            else:
                logger.info(f"MpTtdLink 订阅 {sid} 未联动（状态 {state or '未知'}，待定/未开始），修改不同步到 TTD")
            return
        ttd_id = link.get("ttd_id")
        if not ttd_id:
            return
        if "state" in fields:
            state = str(info.get("state") or "")
            if state == "R":
                self._ttd_patch(ttd_id, {"enabled": True})
                self._set_status(f"订阅 {sid} 已恢复，TTD 订阅 {ttd_id} 已启用")
            elif state == "S":
                self._ttd_patch(ttd_id, {"enabled": False})
                self._set_status(f"订阅 {sid} 已暂停，TTD 订阅 {ttd_id} 已停用")
            elif state == "P":
                # v1.2.2：待定也不监控，停用 TTD 订阅；改回 R 时上面分支再启用。
                self._ttd_patch(ttd_id, {"enabled": False})
                self._set_status(f"订阅 {sid} 已待定，TTD 订阅 {ttd_id} 已停用")
            return
        if any(f in fields for f in FILTER_FIELDS):
            patch = {
                "filter": {
                    k: info.get(k)
                    for k in FILTER_FIELDS
                    if info.get(k) is not None
                }
            }
            ok, status, _ = self._ttd_patch(ttd_id, patch)
            if ok:
                logger.info(f"MpTtdLink 订阅 {sid} 过滤条件已同步到 TTD {ttd_id}")
            else:
                logger.warning(f"MpTtdLink 订阅 {sid} 过滤条件同步失败（HTTP {status}），TTD 可能不支持该字段")

    def _link_deleted_job(self, sid: int, info: Dict[str, Any]) -> None:
        try:
            self._link_deleted(sid, info)
        except Exception as err:
            logger.error(f"MpTtdLink 删除联动出错 subscribe_id={sid}: {err}")

    def _link_deleted(self, sid: int, info: Dict[str, Any]) -> None:
        links = self._load_links()
        link = links.pop(str(sid), None)
        ttd_id = link.get("ttd_id") if link else None
        if not ttd_id:
            # 无本地映射时，按删除快照里的 TMDB 身份去 TTD 查一次。
            tmdb_id = self._tmdb_id_of(info)
            kind = _media_kind(info) if isinstance(info, dict) else "unknown"
            if tmdb_id and kind != "unknown":
                found = self._ttd_find_subscription(tmdb_id, kind, info.get("name") or "")
                ttd_id = self._ttd_id_of(found) if found else None
        title = (link or {}).get("title") or info.get("name") or str(sid)
        if not ttd_id:
            self._save_links(links)
            logger.info(f"MpTtdLink 订阅 {sid}《{title}》在 TTD 无对应订阅，无需删除")
            return
        if not self._ttd_token:
            self._save_links(links)
            logger.warning(f"MpTtdLink 订阅 {sid}《{title}》未删 TTD 订阅 {ttd_id}：未配置令牌（本地映射已清除）")
            return
        ok, status, _ = self._ttd_request("DELETE", f"/api/media/subscriptions/{ttd_id}")
        if ok or status == 404:
            self._save_links(links)
            self._set_status(f"订阅 {sid}《{title}》TTD 订阅 {ttd_id} 已删除")
            self._notify("MpTtdLink 已取消联动", f"订阅《{title}》的 TgtoDrive 媒体订阅已删除")
            return
        if status in (405, 501):
            ok2, _s2, _b2 = self._ttd_patch(ttd_id, {"enabled": False})
            if ok2:
                self._save_links(links)
                self._set_status(f"订阅 {sid}《{title}》TTD 不支持删除，已改为停用")
                self._notify("MpTtdLink 已取消联动", f"订阅《{title}》的 TgtoDrive 媒体订阅已停用（接口不支持删除）")
                return
        self._save_links(links)
        logger.error(f"MpTtdLink 订阅 {sid}《{title}》删除 TTD 订阅 {ttd_id} 失败（HTTP {status}）")

    def _reconcile_startup_job(self) -> None:
        """启动对账：延迟 90 秒，等订阅加载就绪后再跑一次全量对账（后台线程）。"""
        try:
            time.sleep(90)
        except Exception:
            return
        if not self._enabled or not self._ttd_token:
            return
        try:
            result = self._reconcile_all(create=True)
            logger.info(f"MpTtdLink 启动全量对账完成：检查 {result.get('checked', 0)} 条，"
                        f"已联动 {result.get('already', 0)} 条，"
                        f"新建启用 {result.get('created_enabled', 0)} 条，"
                        f"新建停用 {result.get('created_disabled', 0)} 条，"
                        f"跳过 {result.get('skipped', 0)} 条")
        except Exception as err:
            logger.error(f"MpTtdLink 启动全量对账出错: {err}")

    def _reconcile_all(self, create: bool = True) -> Dict[str, Any]:
        """全量对账：MP 全量订阅 vs links 映射，逐条核对（v1.2.2 根因修复）。

        create=True（启动/手动触发）：R 剧按新增补联动（启用）；S 剧缺集>0
        建停用订阅（恢复 R 时自动启用）；P/电影/无 TMDB 身份只记录、不创建。
        create=False（每日轻量核对）：只读比对，发现新增缺口只记日志，
        不创建、不改任何状态。
        幂等：已有映射的跳过；无映射但 TTD 已有同名/TMDB 的只关联不重复建
        （复用 _link_added 内的 _ttd_find_subscription 去重逻辑）。
        """
        summary: Dict[str, Any] = {
            "checked": 0, "already": 0, "linked": 0,
            "created_enabled": 0, "created_disabled": 0,
            "skipped": 0, "errors": [],
        }
        if SubscribeOper is None:
            summary["errors"].append("SubscribeOper 不可用，无法读取订阅列表")
            return summary
        try:
            subscribes = SubscribeOper().list() or []
        except Exception as err:
            summary["errors"].append(f"读取订阅列表失败: {err}")
            return summary
        links = self._load_links()
        for sub in subscribes:
            try:
                sid = int(getattr(sub, "id", None))
            except (TypeError, ValueError):
                continue
            summary["checked"] += 1
            if str(sid) in links:
                summary["already"] += 1
                continue
            title = getattr(sub, "name", "") or str(sid)
            state = str(getattr(sub, "state", "") or "")
            kind = _media_kind(sub)
            tmdb_id = self._tmdb_id_of(sub)
            if kind == "unknown" or not tmdb_id:
                summary["skipped"] += 1
                logger.info(f"MpTtdLink 对账跳过订阅 {sid}《{title}》：无 TMDB 身份（未联动）")
                continue
            if kind == "movie":
                summary["skipped"] += 1
                logger.info(f"MpTtdLink 对账跳过订阅 {sid}《{title}》：电影不建监控订阅（未联动，缺资源走一次性搜索）")
                continue
            if state == "R":
                if not create:
                    summary["skipped"] += 1
                    logger.warning(f"MpTtdLink 每日核对发现缺口：订阅 {sid}《{title}》R 状态未联动（未自动建，待手动处理）")
                    continue
                self._link_added(sid)
                if str(sid) in self._load_links():
                    summary["linked"] += 1
                    summary["created_enabled"] += 1
                else:
                    summary["errors"].append(f"订阅 {sid}《{title}》补联动失败，见日志")
                continue
            if state == "S":
                missing = self._missing_episodes(sub)
                if not missing:
                    summary["skipped"] += 1
                    logger.info(f"MpTtdLink 对账跳过订阅 {sid}《{title}》：已暂停且无缺集（未联动）")
                    continue
                if not create:
                    summary["skipped"] += 1
                    logger.info(f"MpTtdLink 每日核对发现缺口：订阅 {sid}《{title}》已暂停、缺 {len(missing)} 集，未建停用订阅（只读核对）")
                    continue
                self._link_added(sid, enabled=False)
                if str(sid) in self._load_links():
                    summary["linked"] += 1
                    summary["created_disabled"] += 1
                else:
                    summary["errors"].append(f"订阅 {sid}《{title}》建停用订阅失败，见日志")
                continue
            # P 待定与其他状态：只记录，不创建。
            summary["skipped"] += 1
            logger.info(f"MpTtdLink 对账跳过订阅 {sid}《{title}》：状态 {state or '未知'}，未联动（待定，改 R 后自动联动）")
        return summary

    # ---------------- 手动补搜 ----------------

    def _search_missing_job(self, sid: int) -> None:
        subscribe = self._get_subscribe(sid)
        if subscribe is None:
            self._notify("MpTtdLink 补搜失败", f"订阅 {sid} 不存在")
            return
        # 场景 c（用户手动触发）：开关开时从“只搜索”扩展为“搜索→评估→只转存值得的候选”；
        # 开关默认关闭，关闭时保持旧行为（只搜索，转存与整理由 TTD 执行）。
        if self._selection_driver:
            result = self._selection_run_missing(sid, max_eps=20)
            self._set_status(f"订阅 {sid}《{subscribe.name}》选片补齐：搜索 {result.get('searched', 0)} 集，"
                             f"转存 {result.get('transferred', 0)} 集（{result.get('points', 0)} 分），"
                             f"跳过 {result.get('skipped', 0)} 集")
            self._notify("MpTtdLink 选片补齐完成",
                         f"订阅《{subscribe.name}》搜索 {result.get('searched', 0)} 集，"
                         f"只转存了评估值得的 {result.get('transferred', 0)} 集（{result.get('points', 0)} 分）")
            return
        missing = self._missing_episodes(subscribe)
        if missing is None:
            self._notify("MpTtdLink 补搜失败", f"订阅《{subscribe.name}》总集数未知，无法计算缺集")
            return
        kind = _media_kind(subscribe)
        tmdb_id = self._tmdb_id_of(subscribe)
        if not tmdb_id or kind == "unknown":
            self._notify("MpTtdLink 补搜失败", f"订阅《{subscribe.name}》无 TMDB 身份，无法补搜")
            return
        if not missing:
            self._notify("MpTtdLink 补搜完成", f"订阅《{subscribe.name}》无缺集")
            return
        found_total = 0
        for ep in missing[:20]:
            ok, _s, body = self._ttd_search(subscribe, kind, tmdb_id, ep)
            if ok and isinstance(body, (list, dict)):
                items = body if isinstance(body, list) else (body.get("data") or body.get("items") or body.get("results") or [])
                found_total += len(items) if isinstance(items, list) else 0
        self._set_status(f"订阅 {sid}《{subscribe.name}》补搜缺集 {len(missing)} 集（已触发 {min(len(missing), 20)} 集搜索）")
        self._notify("MpTtdLink 补搜完成", f"订阅《{subscribe.name}》缺 {len(missing)} 集，已触发搜索；候选 {found_total} 个，转存与整理由 TTD 执行")

    def _search_all_missing_job(self) -> None:
        if SubscribeOper is None:
            logger.error("MpTtdLink SubscribeOper 不可用，无法批量补搜")
            return
        try:
            subscribes = SubscribeOper().list() or []
        except Exception as err:
            logger.error(f"MpTtdLink 读取订阅列表失败: {err}")
            return
        # 场景 c（用户手动触发，一键补全）：开关开时同样走“搜索→评估→只转存值得的”。
        if self._selection_driver:
            total_searches = 0
            touched = 0
            transferred = 0
            points = 0
            for sub in subscribes:
                if total_searches >= 50 or touched >= 30:
                    break
                if str(getattr(sub, "state", "")) != "R":
                    continue
                missing = self._missing_episodes(sub)
                if not missing:
                    continue
                if _media_kind(sub) != "tv" or not self._tmdb_id_of(sub):
                    continue
                touched += 1
                sub_id = getattr(sub, "id", None)
                if sub_id is None:
                    continue
                result = self._selection_run_missing(int(sub_id), max_eps=10)
                total_searches += result.get("searched", 0)
                transferred += result.get("transferred", 0)
                points += result.get("points", 0)
            self._set_status(f"一键选片补齐完成：{touched} 个订阅，共搜索 {total_searches} 集，"
                             f"转存 {transferred} 集（{points} 分）")
            self._notify("MpTtdLink 一键选片补齐完成",
                         f"共 {touched} 个订阅有缺集，搜索 {total_searches} 集，"
                         f"只转存了评估值得的 {transferred} 集（{points} 分）")
            return
        total_searches = 0
        touched = 0
        for sub in subscribes:
            if total_searches >= 50 or touched >= 30:
                break
            if str(getattr(sub, "state", "")) != "R":
                continue
            missing = self._missing_episodes(sub)
            if not missing:
                continue
            kind = _media_kind(sub)
            tmdb_id = self._tmdb_id_of(sub)
            if not tmdb_id or kind == "unknown":
                continue
            touched += 1
            for ep in missing[:10]:
                if total_searches >= 50:
                    break
                ok, _s, _b = self._ttd_search(sub, kind, tmdb_id, ep)
                if ok:
                    total_searches += 1
        self._set_status(f"一键补全缺集完成：{touched} 个订阅，共触发 {total_searches} 次搜索")
        self._notify("MpTtdLink 一键补全完成", f"共 {touched} 个订阅有缺集，触发搜索 {total_searches} 次；转存与整理由 TTD 执行")

    # ---------------- episode_priority 回写 ----------------
    # 判定：某集可回写当且仅当 A 且 B 同时成立（缺一不可）。
    #   A. 转存确认：candidates 里 status=transferred 且 transferred_at 非空，
    #      candidate._subscription.decision.action=transferred 且 decision.transfer.success=true，
    #      且 episode 范围覆盖该集（整包 item 要展开成逐集）。
    #   B. 整理入库确认：organize-history 里有该集记录，tmdb/season/episode 一致，
    #      status 为 success/replace，source=115网盘（不是 115网盘分享），
    #      file_name 为真实媒体扩展名（不是 .strm）。
    # 画质→优先级映射（分辨率优先；用户偏好“更好才换、分辨率优先”）：
    #   2160p + Remux/BluRay（含 BDMV）-> 100（顶级，锁死洗版）
    #   2160p + WEB-DL -> 96（给 Remux/BluRay 升级留口子）
    #   2160p + 其他 -> 94
    #   1080p + Remux/BluRay -> 94
    #   1080p + WEB-DL -> 91
    #   1080p + 其他 -> 89
    #   720p -> 86；低于 720p -> None（跳过不写）
    # dolby_vision 只记日志，不参与定档。同一集多个 transferred item 覆盖时取最高 resolution_rank。
    # 入口：主程序 SubscribeChain.backfill_existing_episodes（进程内调用，只升不降，
    # 写 note + episode_priority 并刷新进度）；全集洗版订阅（best_version_full=1）本次跳过。
    # backfill 提交后发 SubscribeModified 事件，但其变更字段（note/episode_priority/进度）
    # 不在 _link_modified 的响应集合（state/FILTER_FIELDS）里，不会引起 TTD 回写循环。
    # 已确认的集按 TTD item_key 记入 plugindata confirmed，避免重复回写。

    @staticmethod
    def _rank_of(value: Any) -> int:
        """resolution_rank 归一化为整数（兼容 2160 与 "2160p" 两种形态）。"""
        if isinstance(value, bool):
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        digits = "".join(ch for ch in str(value or "") if ch.isdigit())
        try:
            return int(digits) if digits else 0
        except ValueError:
            return 0

    @staticmethod
    def _quality_to_priority(resolution_rank: Any, quality: Any, dolby_vision: bool = False) -> Optional[int]:
        """画质定档：分辨率优先，同分辨率再看来源类型；低于 720p 返回 None（跳过不写）。"""
        rank = MpTtdLink._rank_of(resolution_rank)
        q = str(quality or "").strip().lower()
        is_top_source = q in ("remux", "bluray", "bdmv", "blu-ray", "bdremux", "blu_ray")
        is_webdl = q in ("web-dl", "webdl", "web", "webrip")
        if rank >= 2160:
            if is_top_source:
                return 100
            if is_webdl:
                return 96
            return 94
        if rank >= 1080:
            if is_top_source:
                return 94
            if is_webdl:
                return 91
            return 89
        if rank >= 720:
            return 86
        return None

    @staticmethod
    def _as_list(body: Any) -> List[Any]:
        """兼容 TTD 的几种响应 envelope：list 直返 / {data|items|results|...} / organize-history 的 source_data.records。"""
        if isinstance(body, list):
            return body
        if isinstance(body, dict):
            for key in ("data", "items", "results", "candidates", "records", "list", "subscriptions"):
                value = body.get(key)
                if isinstance(value, list):
                    return value
            source_data = body.get("source_data")
            if isinstance(source_data, dict) and isinstance(source_data.get("records"), list):
                return source_data["records"]
        return []

    def _ttd_candidates(self, ttd_id: Any) -> List[Dict[str, Any]]:
        """拉取 TTD 订阅的已转存候选（2026-12-05 只读实测：envelope 为 {data, success}，
        status=transferred 参数生效；若参数失效，客户端再按 status 过滤一次）。"""
        ok, _status, body = self._ttd_request(
            "GET", f"/api/media/subscriptions/candidates?subscription_id={ttd_id}&status=transferred&limit=100")
        items: List[Dict[str, Any]] = []
        if ok:
            items = [it for it in self._as_list(body)
                     if isinstance(it, dict) and it.get("status") == "transferred"]
        if not ok:
            ok2, _s2, body2 = self._ttd_request(
                "GET", f"/api/media/subscriptions/candidates?subscription_id={ttd_id}&limit=100")
            if ok2:
                items = [it for it in self._as_list(body2)
                         if isinstance(it, dict) and it.get("status") == "transferred"]
        return items

    def _transferred_episodes(self, candidates: List[Dict[str, Any]], season: int) -> Dict[int, Dict[str, Any]]:
        """A：把 transferred 候选按 episode 范围展开成逐集，逐集取最高 resolution_rank 的那条。
        返回 {集号: {rank, quality, dolby_vision, resolution, item_key, cand_source, resource_url}}。
        cand_source / resource_url 只供账本按临时定义区分 ttd_re0 与 ttd_115（§14 第 64 项），
        不参与回写与选片判断。"""
        best: Dict[int, Dict[str, Any]] = {}
        for item in candidates:
            if not isinstance(item, dict):
                continue
            if item.get("status") != "transferred" or not item.get("transferred_at"):
                continue
            cand = item.get("candidate")
            if cand is None:
                raw = item.get("candidate_json")
                if isinstance(raw, str):
                    try:
                        cand = json.loads(raw)
                    except Exception:
                        cand = None
                elif isinstance(raw, dict):
                    cand = raw
            if not isinstance(cand, dict):
                continue
            decision = (cand.get("_subscription") or {}).get("decision") or {}
            if decision.get("action") != "transferred":
                continue
            transfer = decision.get("transfer") or {}
            if transfer.get("success") is not True:
                continue
            # episode 在部分候选里是 JSON 字符串（2026-12-05 实测），先解析再读。
            episode = self._parse_episode_obj(cand.get("episode"))
            ep_season = episode.get("season_num")
            if ep_season is None:
                scope = decision.get("scope") or {}
                ep_season = scope.get("season")
            try:
                ep_season = int(ep_season) if ep_season is not None else None
            except (TypeError, ValueError):
                ep_season = None
            if ep_season is None or ep_season != season:
                continue
            try:
                start = int(episode.get("episode_num"))
            except (TypeError, ValueError):
                continue
            end = episode.get("end_episode_num")
            try:
                end = int(end) if end is not None else start
            except (TypeError, ValueError):
                end = start
            if end < start:
                end = start
            rank = self._rank_of(cand.get("resolution_rank"))
            for ep_no in range(start, end + 1):
                current = best.get(ep_no)
                if current is None or rank > current["rank"]:
                    best[ep_no] = {
                        "rank": rank,
                        "quality": cand.get("quality"),
                        "dolby_vision": bool(cand.get("dolby_vision")),
                        "resolution": cand.get("resolution"),
                        "item_key": item.get("item_key"),
                        "cand_source": cand.get("source"),
                        "resource_url": cand.get("resource_url"),
                    }
        return best

    def _ttd_organized_records(self, tmdb_id: int, season: int, title: str) -> List[Dict[str, Any]]:
        """B 原始记录：拉取 organize-history（分页），返回全部满足 B 的记录（不过滤最新）。
        只保留 status in (success, replace)、source=115网盘、真实媒体扩展名的记录。
        （2026-12-05 只读实测：记录在 source_data.records 里；keyword 须配合 source 参数才生效；
        status=replace 在接口侧查不到记录，客户端仍保留 replace 判定以备接口恢复。）"""
        records: List[Dict[str, Any]] = []
        page = 1
        total_pages = 1
        while page <= total_pages and page <= 10:
            path = ("/api/organize-history?keyword=" + quote_plus(title)
                    + "&source=" + quote_plus("115网盘")
                    + "&page=%d&limit=100" % page)
            ok, status, body = self._ttd_request("GET", path)
            if not ok:
                logger.warning(f"MpTtdLink 整理历史查询失败《{title}》（HTTP {status}），本轮跳过")
                break
            if isinstance(body, dict):
                try:
                    total_pages = int(body.get("total_pages") or 1)
                except (TypeError, ValueError):
                    total_pages = 1
            page_records = self._as_list(body)
            for rec in page_records:
                if not isinstance(rec, dict):
                    continue
                if str(rec.get("tmdb_id") or "") != str(tmdb_id):
                    continue
                try:
                    rec_season = int(rec.get("season_num"))
                    rec_ep = int(rec.get("episode_num"))
                except (TypeError, ValueError):
                    continue
                if rec_season != season:
                    continue
                if str(rec.get("status") or "") not in ("success", "replace"):
                    continue
                if rec.get("source") != "115网盘":
                    continue
                file_name = str(rec.get("file_name") or "")
                if not file_name.lower().endswith(MEDIA_EXTS):
                    continue
                records.append(rec)
            if len(page_records) < 100:
                break
            page += 1
        return records

    def _ttd_organized(self, tmdb_id: int, season: int, title: str) -> Dict[tuple, Dict[str, Any]]:
        """B：返回 {(season, episode): 最新一条满足 B 的记录}。"""
        organized: Dict[tuple, Dict[str, Any]] = {}
        for rec in self._ttd_organized_records(tmdb_id, season, title):
            key = (int(rec.get("season_num")), int(rec.get("episode_num")))
            event_time = str(rec.get("event_time") or rec.get("created_at") or "")
            current = organized.get(key)
            if current is None or event_time >= str(current.get("event_time") or current.get("created_at") or ""):
                organized[key] = rec
        return organized

    def _writeback_loop(self) -> None:
        """回写轮询：首次延迟 60 秒，此后每 30 分钟跑一次整轮确认。
        TTD 每天 03:30 重启，短暂连接失败由 _ttd_request 重试覆盖，失败的轮次下个周期补上。"""
        stop = getattr(self, "_wb_stop", None)
        if stop is None:
            return
        if stop.wait(60):
            return
        while not stop.is_set():
            # Phase 1：首次轮询时若账本为空则自动建账一次（只读 Emby/TTD/MP）。
            try:
                self._ledger_ensure_built()
            except Exception as err:
                logger.warning(f"MpTtdLink 账本自动建账失败（本轮不重试，可手动触发重建）: {err}")
            try:
                result = self._confirm_transferred()
                logger.info(f"MpTtdLink 回写轮询完成：检查 {result.get('checked', 0)} 个订阅，"
                            f"写入 {result.get('written', 0)} 集，跳过 {result.get('skipped', 0)} 集")
            except Exception as err:
                logger.error(f"MpTtdLink 回写轮询出错: {err}")
            # 选片审计：只评估记日志，不转存、不花积分；审计出错绝不影响下一轮回写。
            # 场景 a（被动检查事后审计）：引擎 6 小时自动检查无法拦截，轮询里只对引擎已转存
            # 的候选做事后打分，浪费的记入决策日志；不新增任何搜索、不改订阅。
            if self._selection_audit and self._ttd_token:
                try:
                    waste = self._audit_transferred_waste()
                    logger.info(f"MpTtdLink 选片事后审计完成：检查 {waste.get('checked', 0)} 个订阅，"
                                f"已转存 {waste.get('transferred_eps', 0)} 集"
                                f"（{waste.get('transferred_items', 0)} 个转存项），"
                                f"浪费 {waste.get('waste_eps', 0)} 集"
                                f"（按集求和约 {waste.get('waste_points', 0)} 分，整包去重后纯浪费 "
                                f"{waste.get('waste_items', 0)} 项约 {waste.get('waste_points_deduped', 0)} 分，"
                                f"另有 {waste.get('mixed_items', 0)} 个整包部分重复）")
                except Exception as err:
                    logger.error(f"MpTtdLink 选片事后审计出错: {err}")
            # v1.1.6 显示快照：每轮结束后聚合一次；失败只记日志，不影响下一轮回写。
            try:
                snap = self._build_display_snapshot()
                logger.info(f"MpTtdLink 显示快照已更新：{snap.get('generated_at', '')}，"
                            f"联动 {snap.get('totals', {}).get('linked', 0)} 部，"
                            f"缺 {snap.get('totals', {}).get('missing_eps', 0)} 集，"
                            f"用时 {snap.get('duration_sec', 0)} 秒")
            except Exception as err:
                logger.error(f"MpTtdLink 显示快照生成出错: {err}")
            # v1.2.2：每日一次轻量只读核对（只记日志，不自动建订阅）。
            try:
                _today = datetime.now().strftime("%Y-%m-%d")
                if getattr(self, "_recon_day", None) != _today:
                    self._recon_day = _today
                    _r = self._reconcile_all(create=False)
                    logger.info(f"MpTtdLink 每日轻量核对完成：检查 {_r.get('checked', 0)} 条，"
                                f"已联动 {_r.get('already', 0)} 条，"
                                f"缺口/跳过 {_r.get('skipped', 0)} 条（只读核对，未自动建订阅）")
                    # Phase 1：账本每日轻量核对（Emby 复核在库状态）；到全量周期时做全量对账。
                    try:
                        _lr = self._ledger_reconcile_daily()
                        logger.info(f"MpTtdLink 账本对账完成（{_lr.get('mode', '')}）：检查 {_lr.get('checked', 0)} 集，"
                                    f"在库 {_lr.get('in_emby', 0)} 集，新确认入库 {_lr.get('newly_in_emby', 0)} 集，"
                                    f"标记删除 {_lr.get('marked_deleted', 0)} 集")
                    except Exception as _lerr:
                        logger.error(f"MpTtdLink 账本对账出错: {_lerr}")
            except Exception as err:
                logger.error(f"MpTtdLink 每日轻量核对出错: {err}")
            if stop.wait(1800):
                return

    def _confirm_transferred(self, sid: Optional[int] = None) -> Dict[str, Any]:
        """整轮确认回写：对 links 里的映射（或指定 sid）执行 A∧B 确认并回写。"""
        summary: Dict[str, Any] = {"checked": 0, "written": 0, "skipped": 0, "errors": []}
        if not self._ttd_token:
            summary["errors"].append("未配置访问令牌")
            return summary
        try:
            from app.chain.subscribe import SubscribeChain
        except Exception as err:
            summary["errors"].append(f"SubscribeChain 不可用: {err}")
            return summary
        if not self._confirm_lock.acquire(blocking=False):
            summary["errors"].append("上一轮回写仍在运行，跳过本轮")
            return summary
        try:
            links = self._load_links()
            if sid is not None:
                link = links.get(str(sid))
                if not link:
                    summary["errors"].append(f"订阅 {sid} 未联动 TTD")
                    return summary
                targets = [(sid, link)]
            else:
                targets = [(int(k), v) for k, v in links.items() if str(k).isdigit()]
                # v1.2.2：回写轮询只覆盖 links 里的订阅；未联动的在这里说明是
                # “未联动故跳过”，而不是沉默（§7.1 第 5 点）。
                try:
                    _all = SubscribeOper().list() if SubscribeOper is not None else []
                    _linked_ids = {int(k) for k, _v in links.items() if str(k).isdigit()}
                    _unl = [getattr(s, "name", "") or str(getattr(s, "id", "?"))
                            for s in (_all or [])
                            if getattr(s, "id", None) is not None
                            and int(getattr(s, "id")) not in _linked_ids]
                    if _unl:
                        logger.info(f"MpTtdLink 回写轮询跳过未联动订阅 {len(_unl)} 条（未联动故跳过）："
                                    + "、".join(f"《{t}》" for t in _unl))
                except Exception:
                    pass
            confirmed = self._load_data("confirmed", {})
            if not isinstance(confirmed, dict):
                confirmed = {}
            for mp_sid, link in targets:
                try:
                    result = self._confirm_one(mp_sid, link, confirmed, SubscribeChain)
                except Exception as err:
                    logger.error(f"MpTtdLink 回写订阅 {mp_sid} 出错: {err}")
                    summary["errors"].append(f"订阅 {mp_sid}: {err}")
                    continue
                summary["checked"] += 1
                summary["written"] += result.get("written", 0)
                summary["skipped"] += result.get("skipped", 0)
                summary["errors"].extend(result.get("errors", []))
            self._save_data_safe("confirmed", confirmed)
            # v1.1.6 显示用：累计当日回写（轮次/写入集次），只记账，不影响回写逻辑。
            try:
                _today = datetime.now().strftime("%Y-%m-%d")
                _daily = self._load_data("writeback_daily", {}) or {}
                if not isinstance(_daily, dict) or _daily.get("date") != _today:
                    _daily = {"date": _today, "written": 0, "rounds": 0}
                _daily["rounds"] = int(_daily.get("rounds") or 0) + 1
                _daily["written"] = int(_daily.get("written") or 0) + int(summary.get("written") or 0)
                self._save_data_safe("writeback_daily", _daily)
            except Exception:
                pass
            if summary["written"]:
                self._set_status(f"回写完成：{summary['checked']} 个订阅，写入 {summary['written']} 集")
            # Phase 1：账本增量更新（消费 _confirm_one 暂存的已转存集；失败只记日志）。
            try:
                self._ledger_update_pending()
            except Exception as err:
                logger.warning(f"MpTtdLink 账本增量更新失败: {err}")
            return summary
        finally:
            self._confirm_lock.release()

    def _confirm_one(self, mp_sid: int, link: Dict[str, Any], confirmed: Dict[str, Any], SubscribeChain) -> Dict[str, Any]:
        """单个订阅的 A∧B 确认与回写。confirmed 按 TTD item_key 去重（dict 引用，调用方保存）。

        去重规则：某集已在 confirmed[item_key] 里，且当前库内 episode_priority 已 >= 定档值，
        才跳过；库内值低于定档值时仍会重新回写（回滚/丢失可自愈；backfill 本身也只升不降）。
        """
        result: Dict[str, Any] = {"written": 0, "skipped": 0, "errors": []}
        subscribe = self._get_subscribe(mp_sid)
        if subscribe is None:
            result["errors"].append(f"订阅 {mp_sid} 查不到记录")
            return result
        title = getattr(subscribe, "name", "") or str(mp_sid)
        if _media_kind(subscribe) != "tv":
            logger.info(f"MpTtdLink 回写跳过订阅 {mp_sid}《{title}》：非电视剧")
            result["skipped"] += 1
            return result
        if not getattr(subscribe, "best_version", None):
            logger.info(f"MpTtdLink 回写跳过订阅 {mp_sid}《{title}》：未开启分集洗版（best_version!=1）")
            result["skipped"] += 1
            return result
        if getattr(subscribe, "best_version_full", None):
            logger.info(f"MpTtdLink 回写跳过订阅 {mp_sid}《{title}》：全集洗版（best_version_full=1），本次不回写")
            result["skipped"] += 1
            return result
        ttd_id = link.get("ttd_id")
        tmdb_id = self._tmdb_id_of(subscribe)
        try:
            season = int(getattr(subscribe, "season", None) or 1)
        except (TypeError, ValueError):
            season = 1
        if not ttd_id or not tmdb_id:
            result["errors"].append(f"订阅 {mp_sid} 缺少 TTD 映射或 TMDB 身份")
            return result
        # A：转存确认（逐集展开，取最高画质）。
        candidates = self._ttd_candidates(ttd_id)
        best_by_episode = self._transferred_episodes(candidates, season)
        if not best_by_episode:
            logger.info(f"MpTtdLink 回写订阅 {mp_sid}《{title}》：TTD 暂无已转存候选")
            return result
        # B：整理入库确认。
        organized = self._ttd_organized(tmdb_id, season, title)
        ready = {ep: cand for ep, cand in best_by_episode.items() if (season, ep) in organized}
        pending = sorted(set(best_by_episode) - set(ready))
        if pending:
            logger.info(f"MpTtdLink 回写订阅 {mp_sid}《{title}》：{len(pending)} 集已转存但整理未确认（下一轮再查）：{pending[:10]}")
        # Phase 1：把本轮 A（已转存）与 B（已整理）的逐集事实暂存，供 _confirm_transferred
        # 末尾的账本增量更新消费（transferred=true 的行即使 Emby 还没扫到也不判缺）。
        try:
            self._ledger_stage_pending(mp_sid, best_by_episode, organized)
        except Exception as err:
            logger.warning(f"MpTtdLink 订阅 {mp_sid} 账本暂存失败: {err}")
        if not ready:
            return result
        # 当前库内优先级（去重时与定档值比较；回滚后低于定档值仍会重写）。
        chain = SubscribeChain()
        snapshot0 = chain.subscription_repository.get(mp_sid)
        if snapshot0 is None:
            result["errors"].append(f"订阅 {mp_sid} 快照获取失败")
            return result
        current0 = dict(getattr(snapshot0, "episode_priority", None) or {})
        # 定档 + item_key 去重，按档位分组。
        sid_confirmed = confirmed.get(str(mp_sid))
        if not isinstance(sid_confirmed, dict):
            sid_confirmed = {}
            confirmed[str(mp_sid)] = sid_confirmed
        by_priority: Dict[int, List[tuple]] = {}
        for ep in sorted(ready):
            cand = ready[ep]
            priority = self._quality_to_priority(cand["rank"], cand["quality"], cand.get("dolby_vision", False))
            if priority is None:
                logger.info(f"MpTtdLink 回写跳过订阅 {mp_sid}《{title}》E{ep}：画质低于 720p，不写")
                result["skipped"] += 1
                continue
            done = sid_confirmed.get(str(cand.get("item_key"))) or {}
            try:
                current = int(current0.get(str(ep)) or 0)
            except (TypeError, ValueError):
                current = 0
            if ep in (done.get("episodes") or []) and current >= priority:
                result["skipped"] += 1
                continue
            by_priority.setdefault(priority, []).append((ep, cand))
        if not by_priority:
            return result
        for priority in sorted(by_priority):
            eps = by_priority[priority]
            episode_numbers = [ep for ep, _ in eps]
            ep_map = {ep: cand for ep, cand in eps}
            snapshot = chain.subscription_repository.get(mp_sid)
            if snapshot is None:
                result["errors"].append(f"订阅 {mp_sid} 快照获取失败")
                continue
            old_priorities = dict(getattr(snapshot, "episode_priority", None) or {})
            try:
                backfill = chain.backfill_existing_episodes(
                    snapshot, episode_numbers, priority=priority, scene="mpttdlink_backfill")
            except Exception as err:
                logger.error(f"MpTtdLink 回写订阅 {mp_sid} 档位 {priority} 失败: {err}")
                result["errors"].append(f"订阅 {mp_sid} 档位 {priority}: {err}")
                continue
            updated = backfill.get("priority_updated") or []
            ignored = backfill.get("priority_ignored") or []
            backfill_ignored = backfill.get("ignored") or []
            # backfill 的 ignored 含两种：duplicate（已在 note，优先级仍会处理，不算拒绝）
            # 与 out_of_range/invalid（目标范围外或无效，才是真拒绝）。
            duplicates = [i for i in backfill_ignored if isinstance(i, dict) and i.get("reason") == "duplicate"]
            rejected = [i for i in backfill_ignored if not (isinstance(i, dict) and i.get("reason") == "duplicate")]
            result["written"] += len(updated)
            result["skipped"] += len(ignored) + len(rejected)
            logger.info(f"MpTtdLink 回写订阅 {mp_sid}《{title}》档位 {priority}：写入 {len(updated)} 集，"
                        f"跳过 {len(ignored)} 集，拒绝 {len(rejected)} 集，"
                        f"已在 note {len(duplicates)} 集，新入 note {len(backfill.get('accepted') or [])} 集")
            for ep_no in updated:
                cand = ep_map.get(ep_no) or {}
                old = old_priorities.get(str(ep_no))
                logger.info(f"MpTtdLink 回写订阅 {mp_sid}《{title}》E{ep_no} episode_priority {old}->{priority}"
                            f"（{cand.get('resolution')} {cand.get('quality')}"
                            + (" DV" if cand.get("dolby_vision") else "") + "）")
                self._mark_confirmed(sid_confirmed, cand, ep_no, priority)
            for item in ignored:
                ep_no = item.get("episode") if isinstance(item, dict) else None
                if isinstance(ep_no, int):
                    cand = ep_map.get(ep_no) or {}
                    self._mark_confirmed(sid_confirmed, cand, ep_no, priority)
            if rejected:
                sample = [f"E{item.get('episode')}({item.get('reason')})"
                          for item in rejected[:10] if isinstance(item, dict)]
                logger.info(f"MpTtdLink 回写订阅 {mp_sid}《{title}》档位 {priority}：{len(rejected)} 集被 backfill 拒绝"
                            f"（不在目标范围或无效）：{sample}")
            if updated or ignored:
                self._save_data_safe("confirmed", confirmed)
        return result

    @staticmethod
    def _mark_confirmed(sid_confirmed: Dict[str, Any], cand: Dict[str, Any], ep_no: int, priority: int) -> None:
        """把已回写（或已达标无需再写）的集记入 confirmed，按 TTD item_key 去重。"""
        item_key = str(cand.get("item_key") or "")
        if not item_key:
            return
        entry = sid_confirmed.get(item_key)
        if not isinstance(entry, dict):
            entry = {"episodes": [], "priority": priority, "resolution": cand.get("resolution"),
                     "quality": cand.get("quality"),
                     "confirmed_at": datetime.now().isoformat(timespec="seconds")}
            sid_confirmed[item_key] = entry
        episodes = entry.get("episodes") or []
        if ep_no not in episodes:
            episodes.append(ep_no)
            entry["episodes"] = sorted(episodes)
        entry["priority"] = priority
        entry["resolution"] = cand.get("resolution")
        entry["quality"] = cand.get("quality")
        entry["confirmed_at"] = datetime.now().isoformat(timespec="seconds")

    # ---------------- 自选片 gate（v1.1.0，第一阶段：评估器 + 审计 + 默认关闭的执行器；
    #   v1.1.2 改顺序：来源 → 动态范围 → 分辨率 → 大小，音频不比）----------------
    # 打分依据（见模块 docstring；不查真实分辨率）：
    #   (1) MP 侧 _quality_to_priority 映射与 MP episode_priority / best_version 机制——
    #       只服务回写，选片比较不用它；
    #   (2) TTD 候选字段（resolution_rank、quality、dolby_vision、resource_effect、
    #       technical_tags、audio_encode、size）；选片顺序即 TTD 115 整理比较顺序
    #       （来源→动态范围→分辨率），再加文件大小（大优先）作第四维；
    #   (3) 用户决定（2026-12-05 15:24）：排优先级改成来源 → 动态范围 → 分辨率，加一个
    #       大小；音频不比；“值不值”那道关保留，只是“更好”按这个新顺序来判。
    # 注意：没有 dolby_atmos 字段，全景声只能从 audio_encode（如 DDP）间接推断、不可靠。
    # DDP 规则已废止（v1.1.2）：DDP-only 不触发付费 / DDP 仅作免费加分的两档逻辑随“音频不比”
    # 一并废止；atmos_direct / atmos_ddp / dolby_atmos 字段仍保留在 flags dict 与日志里
    # （不动日志格式），但不得再影响任何判断。杜比视界仍通过动态范围维体现（dovi 各档）。
    # 第 1 层 gate（每集）：付费值得当且仅当 MP 没有这集、或候选按 _sel_key 严格好于 MP 已有
    # 那集（来源档位、动态范围档位、分辨率、大小依次比；大小维只在双方都已知时才比，MP 侧
    # 大小恒未知，所以候选对 MP 永远不靠大小取胜）；MP 有这集但画质未知时付费仍不值得；
    # points_known=false 直接跳过；积分超 10 不选。
    # 免费值得当且仅当候选按 _sel_key 严格好于 MP（或 MP 没有这集）；MP 有这集但画质未知时
    # 免费也允许（不花积分，记一笔）。
    # 第 2 层 tie-break（同集内）：最高 _sel_key（来源→动态范围→分辨率→大小；大小未知时
    # 该维记相等）→ unlock_points 最少（免费优先）→ is_unlocked=true 优先 → first_seen_at
    # 最早 → item_key（确定性收尾；搜索结果里无 first_seen_at 时以 item_key 为准）。
    # 审计（_audit_selection 手动端点；_audit_transferred_waste 每轮事后审计）：只发 GET、
    # 不调转存、不改订阅；执行器（_selection_run_missing，场景 b/c 共用）默认关闭，
    # 开关 selection_driver 控制；不新增定时搜索/转存循环，不做定时缺集检测补漏。

    @staticmethod
    def _parse_episode_obj(value: Any) -> Dict[str, Any]:
        """episode 可能是 dict，也可能是 JSON 字符串（候选里实测为字符串），统一成 dict。"""
        if isinstance(value, dict):
            return value
        if isinstance(value, str) and value.strip():
            try:
                parsed = json.loads(value)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                return {}
        return {}

    @staticmethod
    def _expand_episode_range(episode: Dict[str, Any]) -> Optional[Tuple[int, int]]:
        """episode 范围展开为 (start, end)；无法可靠识别集数时返回 None（不归属到任何集）。"""
        try:
            start = int(episode.get("episode_num"))
        except (TypeError, ValueError):
            return None
        end = episode.get("end_episode_num")
        try:
            end = int(end) if end is not None else start
        except (TypeError, ValueError):
            end = start
        if end < start:
            end = start
        if start < 1 or end - start > 200:
            return None
        return (start, end)

    @staticmethod
    def _ep_count_of(episode_raw: Any) -> Optional[int]:
        """候选覆盖的集数（v1.1.3 大小维按集平均用）：episode 对象读出
        (episode_num, end_episode_num) 后集数 = end - start + 1；单集为 1。
        注意不复用 _expand_episode_range——它为逐集展开设了 200 集上限（E01–E202
        的整包会被判无法识别），而计数不展开，实测整包可达 202 集（凡人修仙传）
        甚至 380 集（妖神记），故上限放宽到 2000 集；无法可靠识别集数时返回 None
        （调用方按“算不出按集平均”处理，该维记相等，绝不凭空编造数值）。"""
        episode = MpTtdLink._parse_episode_obj(episode_raw)
        try:
            start = int(episode.get("episode_num"))
        except (TypeError, ValueError):
            return None
        end = episode.get("end_episode_num")
        try:
            end = int(end) if end is not None else start
        except (TypeError, ValueError):
            end = start
        if end < start:
            end = start
        if start < 1 or end - start + 1 > 2000:
            return None
        return end - start + 1

    @staticmethod
    def _size_per_episode(d: Dict[str, Any]) -> Optional[int]:
        """按集平均大小（字节/集，v1.1.3 大小维；v1.1.4 单集合理性校验；v1.1.5 按情况判断）：优先用已算好的
        size_per_episode_bytes；否则用 size_bytes / ep_count 现算（整除向下取整——比较只用
        相对大小，取整不影响胜负方向）；任一方缺失/不可解析/集数未知或 <=0 时返回 None。
        单集候选（ep_count==1）按集平均超过 SINGLE_EP_MAX_PLAUSIBLE_BYTES（20GB）时先看
        来源：蓝光原盘类（src_tier >= 5）大尺寸合理、保留；其余来源不可信、返回 None
        （TTD share 链接的 size 是整个分享文件夹总大小，多集合集分享只对应单集时会远
        大于真实单集；实测见常量注释）。来源档位缺失时从 quality/rank 推导，仍无法确定
        时按保守处理（不可信）。"""
        src = d.get("src_tier")
        if src is None:
            src = MpTtdLink._src_tier(d.get("quality"), d.get("rank"))
        disc = MpTtdLink._disc_src_tier(src)
        per = d.get("size_per_episode_bytes")
        if isinstance(per, int) and not isinstance(per, bool) and per > 0:
            ec = d.get("ep_count")
            if (isinstance(ec, int) and not isinstance(ec, bool) and ec == 1
                    and per > SINGLE_EP_MAX_PLAUSIBLE_BYTES and not disc):
                return None
            return per
        sb = d.get("size_bytes")
        ec = d.get("ep_count")
        if (isinstance(sb, int) and not isinstance(sb, bool) and sb > 0
                and isinstance(ec, int) and not isinstance(ec, bool) and ec >= 1):
            val = sb // ec
            if ec == 1 and val > SINGLE_EP_MAX_PLAUSIBLE_BYTES and not disc:
                return None
            return val
        return None

    @staticmethod
    def _parse_time(value: Any):
        """时间归一化为 aware datetime（UTC），供跨格式时间比较。
        organize 的 event_time 是本地时间字符串 'YYYY-MM-DD HH:MM:SS'（TTD 按 CST 计），
        candidates 的 transferred_at 是 ISO 'YYYY-MM-DDTHH:MM:SS+00:00'；直接按字符串
        比较会错（空格 ' ' < 'T'，同一天的 organize 记录都会被误判为“转存前”）。
        解析失败返回 None（调用方按“无法判定时间”处理）。"""
        from datetime import timezone as _tz
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_tz(timedelta(hours=8)))
        return parsed.astimezone(_tz.utc)

    @staticmethod
    def _res_tier(rank: Any) -> int:
        """分辨率档位：2160 / 1080 / 720 / 0（低于 720p）。只看档位，不看具体数值。"""
        r = MpTtdLink._rank_of(rank)
        if r >= 2160:
            return 2160
        if r >= 1080:
            return 1080
        if r >= 720:
            return 720
        return 0

    @staticmethod
    def _src_tier(quality: Any, rank: Any) -> int:
        """来源类型档位（v1.1.2 选片第 1 维，按 TTD 洗版策略的 priorities）：
        uhd_remux 8 > remux 7 > uhd_bluray 6 > bluray 5 > web_dl 4 > web_rip 3 >
        hdtv 2 > dvd 1 > 未知 0。Remux/BluRay 是否带 uhd 前缀只看分辨率 rank
        （Remux + 2160p = uhd_remux，Remux + 1080p = remux；BluRay 同理）；
        quality 字段本身不区分 uhd_remux/remux。WEB-DL 与 WEBRip 分档：quality 文本
        含 webrip/web-rip 记 web_rip，含 web-dl/webdl/单独 web 记 web_dl。"""
        q = str(quality or "").strip().lower()
        r = MpTtdLink._rank_of(rank)
        if "remux" in q:
            return 8 if r >= 2160 else 7
        if "bluray" in q or "blu-ray" in q or "bdmv" in q or "bdremux" in q or "blu_ray" in q:
            return 6 if r >= 2160 else 5
        if "webrip" in q or "web-rip" in q:
            return 3
        if "web-dl" in q or "webdl" in q or q == "web":
            return 4
        if "hdtv" in q:
            return 2
        if "dvd" in q:
            return 1
        return 0

    @staticmethod
    def _disc_src_tier(tier: Any) -> bool:
        """来源档位是否属于蓝光原盘类（v1.1.5 按情况判断）：src_tier >= 5（bluray 5 /
        uhd_bluray 6 / remux 7 / uhd_remux 8）。蓝光原盘单集 20–50GB 是合理的，
        大尺寸可信；其余（web_dl 4 / web_rip 3 / hdtv 2 / dvd 1 / 未知 0）大尺寸
        不可信。档位缺失/无法解析时按保守处理（返回 False，不可信）。"""
        try:
            return int(tier) >= 5
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _dyn_tier(text: Any, dolby_vision: bool = False) -> int:
        """动态范围档位（v1.1.2 选片第 2 维）：
        dovi_p7 9 > dovi_p5 8 > dovi_p8 7 > dovi 6 > hdr10_plus 5 > hdr_vivid 4 >
        hdr10 3 > hdr 2 > sdr 1。profile 从 DoVi/DV/杜比视界字样附近的 P7/P5/P8 解析；
        只有 dolby_vision bool 可用（无文本）时 DV=true 记 dovi（6）；无任何 DV/HDR
        字样时记 sdr（1）——近似：SDR 即无 HDR 标记的状态。注意 P7/P5/P8 的顺序是
        TTD 洗版策略的 priorities 顺序（P7 最高），不是数字大小顺序。"""
        s = str(text or "")
        low = s.lower()
        dv_m = re.search(r"dovi|dolby.?vision|杜比视界|(?<![a-z0-9])dv(?![a-z0-9])", s, re.I)
        if dv_m:
            tail = s[dv_m.start():dv_m.start() + 32]
            if re.search(r"p7|profile.?7", tail, re.I):
                return 9
            if re.search(r"p5|profile.?5", tail, re.I):
                return 8
            if re.search(r"p8|profile.?8", tail, re.I):
                return 7
            return 6
        if dolby_vision:
            return 6
        if re.search(r"hdr10\+|hdr10 plus", low):
            return 5
        if re.search(r"hdr[\s\-]?vivid", low):
            return 4
        if re.search(r"hdr10", low):
            return 3
        if re.search(r"(?<![a-z0-9])hdr(?![a-z0-9])", low):
            return 2
        return 1

    @staticmethod
    def _parse_size(value: Any) -> Optional[int]:
        """candidate.size 解析为总字节数（选片第 4 维的分子）。
        实测形态：字符串 "91.08GB" / "67GB"（TTD 候选，2026-12-05 只读 GET 探测）；
        另兼容纯数字（字节）、数字字符串、"1024MB" / "1.5TB" / "800KB" 等。
        无法解析 / 缺失 / <=0 → None（未知；比较时该维记相等，绝不编造数值）。
        v1.1.3 起比较用的是按集平均大小（_size_per_episode：总大小 / 覆盖集数），
        本函数只负责解析总大小，行为不变。"""
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return int(value) if value > 0 else None
        s = str(value).strip().replace(",", "")
        if not s:
            return None
        m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([kmgtp]?i?b?)$", s, re.I)
        if not m:
            return None
        try:
            num = float(m.group(1))
        except ValueError:
            return None
        unit = m.group(2).lower().replace("ib", "b")
        mult = {"": 1, "b": 1, "kb": 1024, "mb": 1024 ** 2,
                "gb": 1024 ** 3, "tb": 1024 ** 4, "pb": 1024 ** 5}.get(unit)
        if mult is None or num <= 0:
            return None
        return int(num * mult)

    @staticmethod
    def _sel_key(d: Dict[str, Any]) -> Tuple[int, int, int, Optional[int]]:
        """选片专用比较 key（v1.1.3）：(来源档位, 动态范围档位, 分辨率 rank, 按集平均大小字节数|None)。
        与回写的 _quality_to_priority 完全分开——回写映射的语义一个字都不动。
        src_tier/dyn_tier 已有时直接用；缺失时从 quality/rank/dolby_vision 推导
        （保证手拼的旧形态 dict 也能比）。大小维是按集平均大小（总大小 / 该候选覆盖
        的集数，见 _size_per_episode）；只有双方都能算出按集平均大小时才比，任一方
        算不出（size 缺失/不可解析/集数未知）时记 None（该维相等），绝不编造数值。"""
        src = d.get("src_tier")
        if src is None:
            src = MpTtdLink._src_tier(d.get("quality"), d.get("rank"))
        dyn = d.get("dyn_tier")
        if dyn is None:
            dyn = MpTtdLink._dyn_tier(d.get("dyn_text") or "", bool(d.get("dolby_vision")))
        return (int(src), int(dyn), MpTtdLink._rank_of(d.get("rank")),
                MpTtdLink._size_per_episode(d))

    @staticmethod
    def _sel_cmp(a: Tuple[int, int, int, Optional[int]],
                 b: Tuple[int, int, int, Optional[int]]) -> int:
        """比较两条 _sel_key：前三维（来源、动态范围、分辨率）按数值比；大小维（按集
        平均大小，v1.1.3）只在双方都已知时才比——任一方未知（None）时该维记相等，
        返回 0 档的比较结果。返回 1（a 更优）/ 0（相等）/ -1（a 更差）。"""
        for x, y in zip(a[:3], b[:3]):
            if x != y:
                return 1 if x > y else -1
        sa, sb = a[3], b[3]
        if sa is not None and sb is not None and sa != sb:
            return 1 if sa > sb else -1
        return 0

    @staticmethod
    def _sel_first_diff(a: Tuple[int, int, int, Optional[int]],
                        b: Tuple[int, int, int, Optional[int]]) -> str:
        """_sel_key 首次分出胜负的维度名（供日志 reason 用；全相等返回 ''）。
        “大小”指按集平均大小（v1.1.3）。"""
        for idx, name in enumerate(("来源", "动态范围", "分辨率")):
            if a[idx] != b[idx]:
                return name
        if a[3] is not None and b[3] is not None and a[3] != b[3]:
            return "大小"
        return ""

    @staticmethod
    def _parse_title_quality(text: Any) -> Dict[str, Any]:
        """从种子标题 / 文件名解析画质分量（复用 _rank_of 与 _quality_to_priority 的口径）。
        返回 {rank, quality, dolby_vision, dolby_atmos, atmos_direct, atmos_unreliable,
        priority, src_tier, dyn_tier, size_bytes}；其中 priority 仍走回写映射（语义不动），
        src_tier/dyn_tier 供选片 _sel_key 用，size_bytes 恒为 None（标题里没有大小信息）。
        全景声字段（dolby_atmos/atmos_direct/atmos_unreliable）只保留、不再参与任何选片
        判断（v1.1.2 音频不比；DDP 规则已废止）。quality 拆分：webrip/web-rip 记 "WEBRip"，
        与 "WEB-DL" 分档；_quality_to_priority 对两者映射相同（96/91），回写不受影响。"""
        s = str(text or "")
        low = s.lower()
        rank = 0
        if re.search(r"2160p|4k|uhd", low):
            rank = 2160
        elif re.search(r"1080p", low):
            rank = 1080
        elif re.search(r"720p", low):
            rank = 720
        elif re.search(r"480p", low):
            rank = 480
        quality = ""
        if re.search(r"remux", low):
            quality = "Remux"
        elif re.search(r"bluray|blu-ray|bdmv", low):
            quality = "BluRay"
        elif re.search(r"webrip|web-rip", low):
            quality = "WEBRip"
        elif re.search(r"web-dl|webdl|\bweb\b", low):
            quality = "WEB-DL"
        elif re.search(r"hdtv", low):
            quality = "HDTV"
        dv = bool(re.search(r"dovi|dolby.?vision|杜比视界", s, re.I)
                  or re.search(r"(?<![a-z0-9])dv(?![a-z0-9])", s, re.I))
        atmos_direct = bool(re.search(r"atmos|杜比全景声", s, re.I))
        atmos_ddp = bool(re.search(r"\bdd\+?\b|ddp", low))
        atmos = atmos_direct or atmos_ddp
        priority = MpTtdLink._quality_to_priority(rank, quality, dv)
        return {"rank": rank, "quality": quality, "dolby_vision": dv,
                "dolby_atmos": atmos, "atmos_direct": atmos_direct,
                "atmos_unreliable": (atmos_ddp and not atmos_direct),
                "priority": priority,
                "src_tier": MpTtdLink._src_tier(quality, rank),
                "dyn_tier": MpTtdLink._dyn_tier(s, dv),
                "size_bytes": None}

    @staticmethod
    def _candidate_flags(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """把一条候选（candidates 列表项或搜索结果项）归一化为评估用分量。
        兼容两种形态：candidates 列表项 {candidate: {...}, first_seen_at, status, ...}
        与搜索结果项（候选字段直接在顶层）。返回 None 表示无法解析。
        v1.1.2 新增选片字段：src_tier（来源档位）、dyn_tier（动态范围档位）、
        size/size_bytes（candidate.size，如 "91.08GB"；搜索结果项若无该字段记未知）。
        v1.1.3 新增 ep_count（该候选覆盖的集数，从 episode 范围解析；无法识别记 None）
        与 size_per_episode_bytes（按集平均大小 = size_bytes / ep_count；任一方未知记 None）。
        音频字段（dolby_atmos/atmos_direct/atmos_unreliable）只保留、不参与判断。"""
        cand = item.get("candidate") if isinstance(item.get("candidate"), dict) else item
        if not isinstance(cand, dict):
            return None
        specs = cand.get("resource_specs") or {}
        if not isinstance(specs, dict):
            specs = {}
        audio = str(specs.get("audio_encode") or cand.get("audio_encode") or "")
        effect = str(specs.get("resource_effect") or cand.get("resource_effect") or "")
        tags = cand.get("technical_tags") or []
        tag_text = " ".join(str(t) for t in tags) if isinstance(tags, list) else str(tags)
        dv = bool(cand.get("dolby_vision"))
        if not dv and re.search(r"dovi|dolby.?vision|杜比视界", effect + " " + tag_text, re.I):
            dv = True
        atmos_direct = bool(re.search(r"atmos|杜比全景声", audio + " " + effect + " " + tag_text, re.I))
        atmos_ddp = bool(re.search(r"\bdd\+?\b|ddp", audio.lower()))
        points_known = cand.get("points_known")
        if points_known is None:
            points_known = True if cand.get("unlock_points") is not None else False
        try:
            points = int(cand.get("unlock_points") or 0)
        except (TypeError, ValueError):
            points = 0
        priority = MpTtdLink._quality_to_priority(
            cand.get("resolution_rank"), cand.get("quality"), dv)
        first_seen = item.get("first_seen_at") or cand.get("first_seen_at")
        rank = MpTtdLink._rank_of(cand.get("resolution_rank"))
        size_bytes = MpTtdLink._parse_size(cand.get("size"))
        ep_count = MpTtdLink._ep_count_of(cand.get("episode"))
        size_per_ep = (size_bytes // ep_count
                       if isinstance(size_bytes, int) and size_bytes > 0
                       and isinstance(ep_count, int) and ep_count >= 1 else None)
        src_tier = MpTtdLink._src_tier(cand.get("quality"), cand.get("resolution_rank"))
        # v1.1.5 按情况判断：单集按集平均超过 20GB 时先看来源——蓝光原盘类
        # （src_tier >= 5）大尺寸合理、保留；其余来源不可信、记未知、大小维不参与比较。
        if (isinstance(ep_count, int) and ep_count == 1
                and isinstance(size_per_ep, int)
                and size_per_ep > SINGLE_EP_MAX_PLAUSIBLE_BYTES
                and not MpTtdLink._disc_src_tier(src_tier)):
            size_per_ep = None
        return {
            "rank": rank,
            "tier": MpTtdLink._res_tier(cand.get("resolution_rank")),
            "quality": cand.get("quality"),
            "resolution": cand.get("resolution"),
            "dolby_vision": dv,
            "dolby_atmos": atmos_direct or atmos_ddp,
            "atmos_direct": atmos_direct,
            "atmos_unreliable": (atmos_ddp and not atmos_direct),
            "priority": priority,
            "src_tier": src_tier,
            "dyn_tier": MpTtdLink._dyn_tier(effect + " " + tag_text, dv),
            "dyn_text": (effect + " " + tag_text).strip(),
            "size": cand.get("size"),
            "size_bytes": size_bytes,
            "ep_count": ep_count,
            "size_per_episode_bytes": size_per_ep,

            "points": points,
            "points_known": bool(points_known),
            "is_unlocked": bool(cand.get("is_unlocked")),
            "first_seen_at": str(first_seen) if first_seen else None,
            "item_key": str(item.get("item_key") or cand.get("item_key") or ""),
            "slug": cand.get("slug") or "",
            "share_url": cand.get("share_url") or "",
            "source": cand.get("source") or item.get("source") or "",
            "provider": cand.get("provider") or item.get("provider") or "",
            "status": item.get("status") or "",
            "episode_raw": cand.get("episode"),
        }

    @staticmethod
    def _episodes_contains(value: Any, ep: int) -> bool:
        """downloadhistory.episodes 可能是 'E90'、'E86-E103'、'E90,E91' 等形态，判断是否含该集。"""
        text = str(value or "").strip()
        if not text:
            return False
        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            m = re.match(r"(?i)e?(\d+)\s*-\s*e?(\d+)$", part)
            if m:
                try:
                    if int(m.group(1)) <= ep <= int(m.group(2)):
                        return True
                except ValueError:
                    continue
                continue
            m = re.match(r"(?i)e?(\d+)$", part)
            if m:
                try:
                    if int(m.group(1)) == ep:
                        return True
                except ValueError:
                    continue
        return False

    def _downloadhistory_best(self, tmdb_id: int, season: int, ep: int) -> Optional[Dict[str, Any]]:
        """MP 下载历史里该集 PT 下载记录的最好画质（按种子标题解析）。
        查不到 / Oper 不可用时返回 None（调用方按“无记录”处理，不报错）。
        注意：episodes 字段有 'E86-E103' 这类区间形态，不能只按 episodes='E<n>' 精确查，
        先按季查再在进程内按区间过滤。"""
        try:
            from app.db.oper.downloadhistory import DownloadHistoryOper
            from app.schemas.query import DownloadHistoryFilter, QueryPageRequest
        except Exception as err:
            logger.warning(f"MpTtdLink 下载历史 Oper 不可用: {err}")
            return None
        try:
            filt = DownloadHistoryFilter(media_source="themoviedb", media_id=str(tmdb_id),
                                         seasons="S%02d" % season)
            records, _total = DownloadHistoryOper().query(filt, QueryPageRequest(page=1, count=200))
        except Exception as err:
            logger.warning(f"MpTtdLink 下载历史查询失败 TMDB {tmdb_id} S{season:02d}E{ep}: {err}")
            return None
        best: Optional[Dict[str, Any]] = None
        for rec in records or []:
            if not self._episodes_contains(getattr(rec, "episodes", None), ep):
                continue
            title = getattr(rec, "torrent_name", None) or getattr(rec, "title", None) or getattr(rec, "path", None) or ""
            parsed = self._parse_title_quality(title)
            if best is None:
                best = parsed
                continue
            # “最好画质”按选片新顺序比（来源→动态范围→分辨率→大小；PT 标题无大小，
            # 大小维恒相等）。回写用的 priority 不参与这里的比较。
            if MpTtdLink._sel_cmp(MpTtdLink._sel_key(parsed),
                                  MpTtdLink._sel_key(best)) > 0:
                best = parsed
        return best

    def _mp_existing_state(self, tmdb_id: int, season: int, ep: int,
                           organized: Dict[tuple, Dict[str, Any]],
                           note_set: set) -> Dict[str, Any]:
        """MP 现有 rank（按优先级）：① TTD 整理历史 file_name ② MP 下载历史种子标题，
        两者取最高；都没有记录且该集不在 note 里 → missing； 在 note 里但两处都无记录 →
        present_unknown（存在但画质未知）。"""
        cands: List[Dict[str, Any]] = []
        sources: List[str] = []
        rec = organized.get((season, ep))
        if isinstance(rec, dict):
            parsed = self._parse_title_quality(rec.get("file_name") or "")
            parsed["evidence"] = "organize:%s %s" % (parsed["rank"], parsed["quality"])
            cands.append(parsed)
            sources.append("organize")
        dl_best = self._downloadhistory_best(tmdb_id, season, ep)
        if dl_best:
            dl_best["evidence"] = "downloadhistory:%s %s" % (dl_best["rank"], dl_best["quality"])
            cands.append(dl_best)
            sources.append("downloadhistory")
        if not cands:
            if ep in note_set:
                return {"state": "present_unknown", "priority": None, "rank": 0,
                        "tier": 0, "quality": None, "dolby_vision": False,
                        "dolby_atmos": False, "atmos_direct": False,
                        "atmos_unreliable": False, "sources": [],
                        "src_tier": 0, "dyn_tier": 0, "size_bytes": None}
            return {"state": "missing", "priority": None, "rank": 0,
                    "tier": 0, "quality": None, "dolby_vision": False,
                    "dolby_atmos": False, "atmos_direct": False,
                    "atmos_unreliable": False, "sources": [],
                    "src_tier": 0, "dyn_tier": 0, "size_bytes": None}
        best = cands[0]
        for parsed in cands[1:]:
            # 两路取最高：按选片新顺序比（来源→动态范围→分辨率→大小；MP 侧大小恒未知）。
            if MpTtdLink._sel_cmp(MpTtdLink._sel_key(parsed),
                                  MpTtdLink._sel_key(best)) > 0:
                best = parsed
        return {"state": "present", "priority": best["priority"],
                "rank": best["rank"], "tier": self._res_tier(best["rank"]),
                "quality": best["quality"], "dolby_vision": best["dolby_vision"],
                "dolby_atmos": best["dolby_atmos"],
                "atmos_direct": best.get("atmos_direct", False),
                "atmos_unreliable": best["atmos_unreliable"],
                "src_tier": best.get("src_tier"),
                "dyn_tier": best.get("dyn_tier"),
                "size_bytes": None,
                "sources": sources, "evidence": best.get("evidence", "")}

    @staticmethod
    def _evaluate_candidate(mp: Dict[str, Any], cand: Dict[str, Any]) -> Tuple[str, str]:
        """第 1 层 gate（v1.1.2）：返回 (decision, reason)。
        decision: worth_paid / worth_free / skip。
        付费值得当且仅当 MP 没有这集、或候选按 _sel_key（来源→动态范围→分辨率→大小，
        大小指按集平均大小，v1.1.3）严格好于 MP 已有那集；免费值得当且仅当候选按
        _sel_key 严格好于 MP（或 MP 缺集）。
        音频不比：Atmos/DDP 不再影响任何判断（DDP 规则已废止）；杜比视界通过动态范围维体现。
        MP 有这集但画质未知时付费仍不值得、免费仍允许；points_known=false 跳过；
        积分超 10 不选——这些行为与 v1.1.0/v1.1.1 一致。"""
        if not cand["points_known"]:
            return ("skip", "points_unknown（积分未知，引擎也跳过这类）")
        if cand["points"] > MAX_SEL_POINTS:
            return ("skip", f"over_max_points_10（{cand['points']} 分超上限 10）")
        paid = cand["points"] > 0
        state = mp["state"]
        if state == "missing":
            return (("worth_paid" if paid else "worth_free"), "mp_missing（MP 没有这集）")
        if state == "present_unknown":
            if paid:
                return ("skip", "mp_quality_unknown（MP 有这集但画质未知，付费不值得）")
            return ("worth_free", "mp_present_unknown_free_ok（MP 有这集但画质未知，免费允许）")
        # MP 有这集且画质已知：只按选片新顺序比（_sel_key）；音频不比。
        cand_key = MpTtdLink._sel_key(cand)
        mp_key = MpTtdLink._sel_key(mp)
        cmp_result = MpTtdLink._sel_cmp(cand_key, mp_key)
        if cmp_result > 0:
            dim = MpTtdLink._sel_first_diff(cand_key, mp_key)
            return ((("worth_paid" if paid else "worth_free"),
                     f"sel_better（{dim}更优：{mp_key}→{cand_key}）"))
        if cmp_result == 0:
            return ("skip", f"sel_equal（与 MP 已有同等，按新顺序无更优分量：{cand_key}）")
        return ("skip", f"sel_worse（按新顺序不如 MP 已有：{cand_key} vs {mp_key}）")

    @staticmethod
    def _select_best(scored: List[Tuple[Dict[str, Any], str, str]]) -> Optional[Tuple[Dict[str, Any], str, str]]:
        """第 2 层 tie-break（v1.1.2）：通过 gate 的候选中取最优。顺序：最高 _sel_key
        （来源→动态范围→分辨率→大小，大小指按集平均大小，v1.1.3；大小未知时该维记相等）
        → unlock_points 最少
        （免费优先）→ is_unlocked=true 优先 → first_seen_at 最早（缺失排最后）→
        item_key（确定性收尾）。大小维的“未知记相等”用 _sel_cmp 实现，不能直接拼进
        sort key（None 无法与字节数比大小，且未知绝不能按 0 算——否则有大小的候选会
        无故胜过大小未知的候选）。"""
        worth = [s for s in scored if s[1] in ("worth_paid", "worth_free")]
        if not worth:
            return None

        def _cmp(e1: Tuple[Dict[str, Any], str, str],
                 e2: Tuple[Dict[str, Any], str, str]) -> int:
            c = MpTtdLink._sel_cmp(MpTtdLink._sel_key(e1[0]), MpTtdLink._sel_key(e2[0]))
            if c:
                return -c  # 更优的排前面
            if e1[0]["points"] != e2[0]["points"]:
                return -1 if e1[0]["points"] < e2[0]["points"] else 1
            if e1[0]["is_unlocked"] != e2[0]["is_unlocked"]:
                return -1 if e1[0]["is_unlocked"] else 1
            f1 = e1[0]["first_seen_at"] or "9999-12-31T23:59:59"
            f2 = e2[0]["first_seen_at"] or "9999-12-31T23:59:59"
            if f1 != f2:
                return -1 if f1 < f2 else 1
            if e1[0]["item_key"] != e2[0]["item_key"]:
                return -1 if e1[0]["item_key"] < e2[0]["item_key"] else 1
            return 0

        return sorted(worth, key=cmp_to_key(_cmp))[0]

    def _ttd_all_candidates(self, ttd_id: Any) -> List[Dict[str, Any]]:
        """拉取 TTD 订阅的全部候选（不限 status，供审计逐集评估；只读，不解锁）。"""
        ok, _status, body = self._ttd_request(
            "GET", f"/api/media/subscriptions/candidates?subscription_id={ttd_id}&limit=200")
        if not ok:
            return []
        items = [it for it in self._as_list(body) if isinstance(it, dict)]
        if len(items) >= 200:
            logger.warning(f"MpTtdLink 选片审计 TTD 订阅 {ttd_id} 候选达 200 条上限，可能截断")
        return items

    def _audit_one(self, mp_sid: int, link: Dict[str, Any]) -> Dict[str, Any]:
        """单个订阅的选片审计：全部候选按集展开、逐集 gate + tie-break，只记日志、不转存。"""
        result: Dict[str, Any] = {"episodes_evaluated": 0, "worth_paid_eps": 0,
                                  "worth_free_eps": 0, "skip_eps": 0, "unscoped_items": 0,
                                  "would_spend": 0, "would_spend_paid": 0, "would_spend_free": 0,
                                  "would_spend_deduped": 0, "selected_items": 0,
                                  "errors": []}
        subscribe = self._get_subscribe(mp_sid)
        if subscribe is None:
            result["errors"].append(f"订阅 {mp_sid} 查不到记录")
            return result
        title = getattr(subscribe, "name", "") or str(mp_sid)
        if _media_kind(subscribe) != "tv":
            logger.info(f"MpTtdLink 选片审计跳过订阅 {mp_sid}《{title}》：非电视剧（gate 只按集评估）")
            return result
        ttd_id = link.get("ttd_id")
        tmdb_id = self._tmdb_id_of(subscribe)
        try:
            season = int(getattr(subscribe, "season", None) or 1)
        except (TypeError, ValueError):
            season = 1
        if not ttd_id or not tmdb_id:
            result["errors"].append(f"订阅 {mp_sid} 缺少 TTD 映射或 TMDB 身份")
            return result
        note = getattr(subscribe, "note", None) or []
        note_set: set = set()
        if isinstance(note, (list, tuple)):
            for item in note:
                try:
                    note_set.add(int(item))
                except (TypeError, ValueError):
                    continue
        items = self._ttd_all_candidates(ttd_id)
        if not items:
            logger.info(f"MpTtdLink 选片审计订阅 {mp_sid}《{title}》：TTD 暂无候选")
            return result
        organized = self._ttd_organized(tmdb_id, season, title)
        # 按集归集候选（整包展开；无法识别集数的候选不归属、只计数）。
        by_episode: Dict[int, List[Dict[str, Any]]] = {}
        for item in items:
            flags = self._candidate_flags(item)
            if flags is None:
                result["unscoped_items"] += 1
                continue
            episode = self._parse_episode_obj(flags["episode_raw"])
            ep_season = episode.get("season_num")
            try:
                ep_season = int(ep_season) if ep_season is not None else None
            except (TypeError, ValueError):
                ep_season = None
            if ep_season is not None and ep_season != season:
                continue
            span = self._expand_episode_range(episode)
            if span is None:
                result["unscoped_items"] += 1
                continue
            for ep_no in range(span[0], span[1] + 1):
                by_episode.setdefault(ep_no, []).append(flags)
        if not by_episode:
            logger.info(f"MpTtdLink 选片审计订阅 {mp_sid}《{title}》：{len(items)} 个候选均无法识别集数"
                        f"（unscoped={result['unscoped_items']}，引擎同样跳过这类），无可评估集")
            return result
        best_version = bool(getattr(subscribe, "best_version", None))
        # 整包去重：同一候选（整包）被多集选中时积分只计一次；would_spend 是按集求和的上限，
        # would_spend_deduped 是去重后“若执行”的真实花费。
        selected_keys: Dict[str, int] = {}
        for ep_no in sorted(by_episode):
            mp_state = self._mp_existing_state(tmdb_id, season, ep_no, organized, note_set)
            scored = [(cand, *self._evaluate_candidate(mp_state, cand))
                      for cand in by_episode[ep_no]]
            best = self._select_best(scored)
            result["episodes_evaluated"] += 1
            mp_desc = {"missing": "MP缺集",
                       "present_unknown": "MP有集画质未知",
                       "present": "MP已有 %sp %s%s" % (mp_state["tier"], mp_state["quality"] or "",
                                                      " DV" if mp_state["dolby_vision"] else "")}[mp_state["state"]]
            cand_desc = ";".join(
                "%s %s%s %d分%s%s" % (c["resolution"], c["quality"],
                                     (" " + str(c["size"])) if c.get("size") else "",
                                     c["points"],
                                     " 已解锁" if c["is_unlocked"] else "",
                                     " DV" if c["dolby_vision"] else "")
                for c, _d, _r in scored[:4])
            if best is None:
                result["skip_eps"] += 1
                reasons = ";".join(sorted({r for _c, _d, r in scored}))
                logger.info(f"MpTtdLink 选片审计《{title}》S{season:02d}E{ep_no}：{mp_desc} | "
                            f"候选 {len(scored)} 个（{cand_desc}）→ 不选：{reasons}")
                continue
            cand, decision, reason = best
            if decision == "worth_paid":
                result["worth_paid_eps"] += 1
                result["would_spend"] += cand["points"]
                result["would_spend_paid"] += cand["points"]
            else:
                result["worth_free_eps"] += 1
                result["would_spend_free"] += cand["points"]
            if cand["item_key"] not in selected_keys:
                selected_keys[cand["item_key"]] = cand["points"]
            logger.info(f"MpTtdLink 选片审计《{title}》S{season:02d}E{ep_no}：{mp_desc} | "
                        f"候选 {len(scored)} 个（{cand_desc}）→ 选 {cand['resolution']} {cand['quality']} "
                        f"{cand['points']} 分[{str(cand['item_key'])[:8]}]（{decision}：{reason}）"
                        f"{'' if best_version else '【该订阅未开分集洗版】'}；若执行花 {cand['points']} 分")
        result["would_spend_deduped"] = sum(selected_keys.values())
        result["selected_items"] = len(selected_keys)
        logger.info(f"MpTtdLink 选片审计订阅 {mp_sid}《{title}》小结：评估 {result['episodes_evaluated']} 集，"
                    f"值得付费 {result['worth_paid_eps']} 集、值得免费 {result['worth_free_eps']} 集、"
                    f"不选 {result['skip_eps']} 集，未识别集数候选 {result['unscoped_items']} 个，"
                    f"若执行会花 {result['would_spend']} 分（付费 {result['would_spend_paid']} / 免费 {result['would_spend_free']}，"
                    f"整包去重后 {result['would_spend_deduped']} 分，{result['selected_items']} 个不同候选项）")
        return result

    def _audit_selection(self, sid: Optional[int] = None) -> Dict[str, Any]:
        """整轮选片审计：覆盖 links 里的映射（或指定 sid）。只发 GET，不调转存、不改订阅。"""
        summary: Dict[str, Any] = {"checked": 0, "episodes_evaluated": 0,
                                   "worth_paid_eps": 0, "worth_free_eps": 0, "skip_eps": 0,
                                   "unscoped_items": 0, "would_spend_total": 0,
                                   "would_spend_paid": 0, "would_spend_free": 0,
                                   "would_spend_deduped": 0, "selected_items": 0,
                                   "per_sub": {}, "errors": []}
        if not self._ttd_token:
            summary["errors"].append("未配置访问令牌")
            return summary
        links = self._load_links()
        if sid is not None:
            link = links.get(str(sid))
            if not link:
                summary["errors"].append(f"订阅 {sid} 未联动 TTD")
                return summary
            targets = [(sid, link)]
        else:
            targets = [(int(k), v) for k, v in links.items() if str(k).isdigit()]
        for mp_sid, link in targets:
            try:
                one = self._audit_one(mp_sid, link)
            except Exception as err:
                logger.error(f"MpTtdLink 选片审计订阅 {mp_sid} 出错: {err}")
                summary["errors"].append(f"订阅 {mp_sid}: {err}")
                continue
            summary["checked"] += 1
            for key in ("episodes_evaluated", "worth_paid_eps", "worth_free_eps",
                        "skip_eps", "unscoped_items"):
                summary[key] += one.get(key, 0)
            summary["would_spend_total"] += one.get("would_spend", 0)
            summary["would_spend_paid"] += one.get("would_spend_paid", 0)
            summary["would_spend_free"] += one.get("would_spend_free", 0)
            summary["would_spend_deduped"] += one.get("would_spend_deduped", 0)
            summary["selected_items"] += one.get("selected_items", 0)
            title = (link or {}).get("title") or str(mp_sid)
            summary["per_sub"][str(mp_sid)] = {
                "title": title, "episodes_evaluated": one.get("episodes_evaluated", 0),
                "worth_paid_eps": one.get("worth_paid_eps", 0),
                "worth_free_eps": one.get("worth_free_eps", 0),
                "skip_eps": one.get("skip_eps", 0),
                "unscoped_items": one.get("unscoped_items", 0),
                "would_spend": one.get("would_spend", 0),
                "would_spend_deduped": one.get("would_spend_deduped", 0),
                "selected_items": one.get("selected_items", 0),
            }
            summary["errors"].extend(one.get("errors", []))
        summary["time"] = datetime.now().isoformat(timespec="seconds")
        self._save_data_safe("selection_audit", summary)
        return summary

    # ---------------- 选片执行器（默认关闭；只落在实际发生的搜索场景，不新增定时循环）----------------
    # 2026-12-05 设计修正（用户明确）：监控与主动搜索是两套逻辑，分开处理——
    #   场景 a 订阅被动检查：TTD 引擎每 6 小时自动跑，无法拦截，不尝试拦截；只做事后审计
    #     （_audit_transferred_waste，每轮回写后对引擎已转存的候选打分，浪费的记日志）。
    #   场景 b 新增订阅首轮：_link_added 里原先整剧盲跑 POST /run，开关开时改走
    #     _selection_run_missing（按缺集逐集搜索→评估→只转存值得的候选→回写 rank），每个新订阅只做一次。
    #   场景 c 用户手动触发：search_missing / search_all_missing 开关开时从“只搜索”扩展为
    #     “搜索→评估→只转存值得的候选”。
    # 不做定时的缺集检测补漏（用户明确用不着，主动搜索太浪费积分）；不改任何订阅的
    # interval_minutes，不停引擎自动检查，不新增任何定时搜索/转存循环；回写轮询保持原样。
    # 注意：MP 容器内读不到 TTD 容器的 hdhive 台账文件，执行器只能统计自己发起的转存
    # （plugindata selection_spent）；TTD 引擎 auto 的转存花费 MP 侧不可见，每日上限 100
    # 的完整 enforcement 仍由外部 hdhive-daily-cap.py 监控负责（超了停全部订阅、次日恢复）。
    # 转存字段以 2026-12-05 实测为准：前端 media_discovery.js 只凭 source/provider/slug/
    # share_url + 可选 candidate_item_id 转存；openapi 另有 max_points/enforce_points_limit
    # 两个字段，前端此路径不传，其实测接受性须在第二阶段用小额转存验证后才可依赖。

    def _selection_daily_spent(self) -> Dict[str, Any]:
        """当日执行器自己发起的转存花费（MP 侧台账；跨天清零）。"""
        today = datetime.now().strftime("%Y-%m-%d")
        spent = self._load_data("selection_spent", {})
        if not isinstance(spent, dict) or spent.get("date") != today:
            spent = {"date": today, "total": 0, "transfers": []}
        return spent

    def _selection_record_spent(self, spent: Dict[str, Any], points: int, title: str, ep: int) -> None:
        spent["total"] = int(spent.get("total") or 0) + points
        transfers = spent.get("transfers") or []
        transfers.append({"title": title, "episode": ep, "points": points,
                          "time": datetime.now().strftime("%H:%M:%S")})
        spent["transfers"] = transfers
        self._save_data_safe("selection_spent", spent)

    def _selection_transfer_best(self, title: str, mp_sid: int, ep: int,
                                 mp_state: Dict[str, Any], chain,
                                 scored: List[Tuple[Dict[str, Any], str, str]],
                                 spent: Dict[str, Any]) -> Tuple[str, int]:
        """对一集的已评估候选做 tie-break 并转存最优者（执行器共用核）。
        返回 (outcome, points)：transferred / skipped / capped / failed，及本次花费积分。
        转存前做 MP 侧当日 100 分自查（只计执行器自己发起的转存；引擎侧花费不可见，
        外部 hdhive-daily-cap.py 监控仍为兜底）。成功后直接用 _quality_to_priority 回写 rank。"""
        best = self._select_best(scored)
        if best is None:
            return ("skipped", 0)
        cand, decision, reason = best
        if int(spent.get("total") or 0) + cand["points"] > DAILY_POINTS_CAP:
            logger.warning(f"MpTtdLink 选片执行《{title}》E{ep}：执行器当日已花 "
                           f"{spent.get('total')} 分，再花 {cand['points']} 分将超每日上限 "
                           f"{DAILY_POINTS_CAP}，跳过（TTD 引擎侧花费 MP 不可见，外部监控仍为兜底）")
            return ("capped", 0)
        payload = {"source": cand["source"], "provider": cand["provider"],
                   "slug": cand["slug"], "share_url": cand["share_url"],
                   "candidate_item_id": cand["item_key"] or None,
                   "max_points": MAX_SEL_POINTS, "enforce_points_limit": True}
        ok, status, _body = self._ttd_request(
            "POST", "/api/media/resources/transfer", json=payload, timeout=120)
        if not ok:
            logger.error(f"MpTtdLink 选片执行《{title}》E{ep} 转存失败（HTTP {status}）")
            return ("failed", 0)
        self._selection_record_spent(spent, cand["points"], title, ep)
        priority = cand["priority"]
        if priority is not None and chain is not None:
            try:
                snapshot = chain.subscription_repository.get(mp_sid)
                if snapshot is not None:
                    chain.backfill_existing_episodes(
                        snapshot, [ep], priority=priority, scene="mpttdlink_selection")
            except Exception as err:
                logger.warning(f"MpTtdLink 选片执行《{title}》E{ep} 转存成功但回写失败: {err}")
        logger.info(f"MpTtdLink 选片执行《{title}》E{ep}：已转存 {cand['resolution']} "
                    f"{cand['quality']} {cand['points']} 分（{decision}：{reason}）")
        return ("transferred", cand["points"])

    def _selection_run_missing(self, mp_sid: int, max_eps: int = 20) -> Dict[str, Any]:
        """选片驱动核心（场景 b 新增首轮 / 场景 c 手动触发共用）：
        按缺集逐集搜索（免费）→ 评估器判断 → 只对值得的候选调转存接口 → 成功后回写 rank。
        不做定时轮询；调用方只在实际搜索场景触发（新增订阅一次、用户手动一次）。
        开关关闭时调用方根本不会调到这里（_link_added 与手动任务各有旧路分支）。"""
        result: Dict[str, Any] = {"enabled": self._selection_driver, "searched": 0,
                                  "transferred": 0, "points": 0, "skipped": 0, "errors": []}
        if not self._selection_driver:
            return result
        if not self._ttd_token:
            result["errors"].append("未配置访问令牌")
            return result
        try:
            from app.chain.subscribe import SubscribeChain
        except Exception as err:
            result["errors"].append(f"SubscribeChain 不可用: {err}")
            return result
        subscribe = self._get_subscribe(mp_sid)
        if subscribe is None:
            result["errors"].append(f"订阅 {mp_sid} 查不到记录")
            return result
        title = getattr(subscribe, "name", "") or str(mp_sid)
        if _media_kind(subscribe) != "tv":
            result["errors"].append(f"订阅 {mp_sid} 非电视剧，执行器跳过")
            return result
        tmdb_id = self._tmdb_id_of(subscribe)
        try:
            season = int(getattr(subscribe, "season", None) or 1)
        except (TypeError, ValueError):
            season = 1
        if not tmdb_id:
            result["errors"].append(f"订阅 {mp_sid} 缺少 TMDB 身份")
            return result
        missing = self._missing_episodes(subscribe)
        if missing is None:
            result["errors"].append(f"订阅 {mp_sid} 总集数未知，无法计算缺集")
            return result
        if not missing:
            logger.info(f"MpTtdLink 选片执行《{title}》：无缺集")
            return result
        note_set = set(getattr(subscribe, "note", None) or [])
        organized = self._ttd_organized(tmdb_id, season, title)
        spent = self._selection_daily_spent()
        chain = SubscribeChain()
        for ep in missing[:max_eps]:
            mp_state = self._mp_existing_state(tmdb_id, season, ep, organized, note_set)
            ok, _s, body = self._ttd_search(subscribe, "tv", tmdb_id, ep)
            result["searched"] += 1
            if not ok:
                result["errors"].append(f"E{ep} 搜索失败（HTTP {_s}）")
                continue
            items = self._as_list(body)
            scored = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                flags = self._candidate_flags(item)
                if flags is None:
                    continue
                episode = self._parse_episode_obj(flags["episode_raw"])
                span = self._expand_episode_range(episode)
                if span is None or not (span[0] <= ep <= span[1]):
                    continue
                scored.append((flags, *self._evaluate_candidate(mp_state, flags)))
            outcome, pts = self._selection_transfer_best(
                title, mp_sid, ep, mp_state, chain, scored, spent)
            if outcome == "transferred":
                result["transferred"] += 1
                result["points"] += pts
            elif outcome == "failed":
                result["errors"].append(f"E{ep} 转存失败")
            else:
                result["skipped"] += 1
                if outcome == "skipped":
                    logger.info(f"MpTtdLink 选片执行《{title}》E{ep}：无值得转存的候选，跳过")
        return result

    def _audit_transferred_waste_one(self, mp_sid: int, link: Dict[str, Any]) -> Dict[str, Any]:
        """场景 a 事后审计（单订阅）：对引擎已转存的候选逐集打分。
        浪费判定：转存前 MP 已通过其它渠道（PT 下载历史，或该次转存之前已有的整理记录）
        拥有同集且画质不差（档位不低于候选、无 DV/Atmos 增益），引擎还花了积分转存。
        只读 GET，不新增搜索、不改订阅。积分按候选标价估算（已解锁计 0；实际花费 TTD
        不持久化，估算口径与 hdhive-daily-cap.py 的重搜估算不同，只作复查参考）。"""
        result: Dict[str, Any] = {"transferred_eps": 0, "waste_eps": 0,
                                  "waste_points": 0, "free_eps": 0,
                                  "transferred_items": 0, "waste_items": 0,
                                  "mixed_items": 0, "waste_points_deduped": 0, "errors": []}
        subscribe = self._get_subscribe(mp_sid)
        if subscribe is None:
            result["errors"].append(f"订阅 {mp_sid} 查不到记录")
            return result
        title = getattr(subscribe, "name", "") or str(mp_sid)
        if _media_kind(subscribe) != "tv":
            return result
        ttd_id = link.get("ttd_id")
        tmdb_id = self._tmdb_id_of(subscribe)
        try:
            season = int(getattr(subscribe, "season", None) or 1)
        except (TypeError, ValueError):
            season = 1
        if not ttd_id or not tmdb_id:
            result["errors"].append(f"订阅 {mp_sid} 缺少 TTD 映射或 TMDB 身份")
            return result
        note = getattr(subscribe, "note", None) or []
        note_set: set = set()
        if isinstance(note, (list, tuple)):
            for item in note:
                try:
                    note_set.add(int(item))
                except (TypeError, ValueError):
                    continue
        candidates = self._ttd_candidates(ttd_id)
        if not candidates:
            return result
        best_by_episode = self._transferred_episodes(candidates, season)
        if not best_by_episode:
            return result
        # 转存前已有的整理记录（event_time 早于各集转存时间的不取，逐集按 transferred_at 过滤）。
        all_records = self._ttd_organized_records(tmdb_id, season, title)
        by_ep_records: Dict[int, List[Dict[str, Any]]] = {}
        for rec in all_records:
            try:
                by_ep_records.setdefault(int(rec.get("episode_num")), []).append(rec)
            except (TypeError, ValueError):
                continue
        transferred_at_by_ep: Dict[int, str] = {}
        for item in candidates:
            if not isinstance(item, dict) or item.get("status") != "transferred":
                continue
            cand = item.get("candidate")
            if isinstance(cand, dict):
                pass
            elif isinstance(item.get("candidate_json"), str):
                try:
                    cand = json.loads(item["candidate_json"])
                except Exception:
                    cand = None
            if not isinstance(cand, dict):
                continue
            episode = self._parse_episode_obj(cand.get("episode"))
            span = self._expand_episode_range(episode)
            if span is None:
                continue
            tat = str(item.get("transferred_at") or "")
            for ep_no in range(span[0], span[1] + 1):
                if not transferred_at_by_ep.get(ep_no) or tat < transferred_at_by_ep[ep_no]:
                    transferred_at_by_ep[ep_no] = tat
        # 已转存候选的完整 flags（取自原始候选，含 unlock_points/is_unlocked/全景声），
        # _transferred_episodes 只保留了 rank/quality，积分与全景声须从这里补。
        flags_by_key: Dict[str, Dict[str, Any]] = {}
        for item in candidates:
            if not isinstance(item, dict) or item.get("status") != "transferred":
                continue
            flags = self._candidate_flags(item)
            if flags is not None and flags.get("item_key"):
                flags_by_key[flags["item_key"]] = flags
        # 按转存项归集判定（整包去重）：引擎一次转存常是一个覆盖几十上百集的整包，
        # 按集求和会把同一笔积分重复计算多遍。逐集判定只用于定性；积分只按项计一次：
        # 某项覆盖的集全是浪费才计整项积分（纯浪费）；部分浪费的项只记“混合”，不计积分。
        items_outcome: Dict[str, Dict[str, Any]] = {}
        for ep_no in sorted(best_by_episode):
            cand = best_by_episode[ep_no]
            result["transferred_eps"] += 1
            full = flags_by_key.get(str(cand.get("item_key") or "")) or {}
            item_key = str(cand.get("item_key") or full.get("item_key") or "")
            entry = items_outcome.setdefault(item_key, {
                "points": int(full.get("points") or 0) or 10,
                "unlocked": bool(full.get("is_unlocked")),
                "needed": [], "waste": [], "reasonable": [], "unknown": []})
            # 转存前 MP 状态：PT 下载历史 + 转存时间之前的整理记录（排除本次转存自己的文件）。
            # 时间必须解析成 datetime 再比较：organize 的 event_time 是本地时间字符串
            # 'YYYY-MM-DD HH:MM:SS'，transferred_at 是 ISO '...T...+00:00'；直接按字符串
            # 比较会错（空格 ' ' < 'T'，同一天内转存后才整理的记录会被误判为“转存前”）。
            prior_organized: Dict[tuple, Dict[str, Any]] = {}
            tat_dt = self._parse_time(transferred_at_by_ep.get(ep_no))
            for rec in by_ep_records.get(ep_no, []):
                event_dt = self._parse_time(rec.get("event_time") or rec.get("created_at"))
                if event_dt is None or tat_dt is None:
                    continue
                if event_dt < tat_dt:
                    key = (season, ep_no)
                    cur = prior_organized.get(key)
                    cur_dt = self._parse_time(cur.get("event_time") or cur.get("created_at")) if cur else None
                    if cur is None or (cur_dt is not None and event_dt >= cur_dt):
                        prior_organized[key] = rec
            # 注意：_mp_existing_state 里 note 含本集时若无记录会判 present_unknown；
            # 事后审计里本集必在 note（已转存入库），所以先以“转存前记录”判断：无转存前记录
            # 且 PT 也无记录 → 转存前 MP 没有这集，不算浪费；否则用记录算画质。
            mp_before = self._mp_existing_state(tmdb_id, season, ep_no, prior_organized, set())
            if mp_before["state"] == "missing":
                entry["needed"].append(ep_no)
                continue
            if mp_before["state"] == "present_unknown":
                entry["unknown"].append(ep_no)
                logger.info(f"MpTtdLink 选片事后审计《{title}》S{season:02d}E{ep_no}："
                            f"转存前 MP 有这集但画质未知，无法判定是否浪费（候选 "
                            f"{cand.get('resolution')} {cand.get('quality')}）")
                continue
            if not full.get("points_known", True):
                entry["unknown"].append(ep_no)
                logger.info(f"MpTtdLink 选片事后审计《{title}》S{season:02d}E{ep_no}："
                            f"候选积分未知，无法判定是否浪费")
                continue
            cand_flags = {"points": int(full.get("points") or 0),
                          "points_known": bool(full.get("points_known", True)),
                          "tier": self._res_tier(cand["rank"]),
                          "rank": cand["rank"],
                          "quality": cand.get("quality"),
                          "priority": self._quality_to_priority(cand["rank"], cand["quality"], cand.get("dolby_vision", False)),
                          "dolby_vision": bool(cand.get("dolby_vision")),
                          "dolby_atmos": bool(full.get("dolby_atmos")),
                          "atmos_direct": bool(full.get("atmos_direct")),
                          "atmos_unreliable": bool(full.get("atmos_unreliable")),
                          # 选片新顺序字段（full 即 _candidate_flags 的输出；缺失时 _sel_key
                          # 会从 quality/rank/dolby_vision 推导，size 缺失记未知）。
                          "src_tier": full.get("src_tier"),
                          "dyn_tier": full.get("dyn_tier"),
                          "size_bytes": full.get("size_bytes")}
            decision, reason = self._evaluate_candidate(mp_before, cand_flags)
            if decision == "skip":
                # 免费转存不算浪费（没花积分）；付费才计。积分按候选标价估算（TTD 不持久化
                # 实际解锁花费；已解锁计 0；标价缺失时按上限 10 记，宁可高估）。
                if full.get("is_unlocked"):
                    result["free_eps"] += 1
                    entry["reasonable"].append(ep_no)
                else:
                    est = int(full.get("points") or 0) or 10
                    result["waste_eps"] += 1
                    result["waste_points"] += est
                    entry["waste"].append(ep_no)
                    logger.info(f"MpTtdLink 选片事后审计《{title}》S{season:02d}E{ep_no}：浪费？"
                                f"转存前 MP 已有 {mp_before['tier']}p {mp_before['quality'] or ''}"
                                f"{' DV' if mp_before['dolby_vision'] else ''}，引擎仍转存 "
                                f"{cand.get('resolution')} {cand.get('quality')}（候选标价 {est} 分，"
                                f"按标价估算，实际花费 TTD 未持久化；整包去重见小结）")
            elif decision in ("worth_paid", "worth_free"):
                entry["reasonable"].append(ep_no)
                logger.info(f"MpTtdLink 选片事后审计《{title}》S{season:02d}E{ep_no}：转存合理"
                            f"（{reason}，候选 {cand.get('resolution')} {cand.get('quality')}）")
        # 整包去重结算：纯浪费项（覆盖集全浪费且至少有一集是付费浪费）计一次积分；
        # 混合项（既有浪费集又有需要/合理集）不计积分——整包不可拆分，只要包内有一集值得，
        # 整包就不算纯浪费，只在小结里报混合项数。
        waste_items = 0
        mixed_items = 0
        waste_points_deduped = 0
        for key, entry in items_outcome.items():
            if not entry["waste"]:
                continue
            if entry["needed"] or entry["reasonable"]:
                mixed_items += 1
                continue
            waste_items += 1
            if not entry["unlocked"]:
                waste_points_deduped += int(entry["points"] or 0)
        result["transferred_items"] = len(items_outcome)
        result["waste_items"] = waste_items
        result["mixed_items"] = mixed_items
        result["waste_points_deduped"] = waste_points_deduped
        if waste_items or mixed_items:
            logger.info(f"MpTtdLink 选片事后审计订阅 {mp_sid}《{title}》小结：已转存 "
                        f"{result['transferred_eps']} 集（{len(items_outcome)} 个转存项），"
                        f"浪费 {result['waste_eps']} 集（按集求和约 {result['waste_points']} 分，"
                        f"整包去重后纯浪费 {waste_items} 项约 {waste_points_deduped} 分，"
                        f"另有 {mixed_items} 个整包部分重复）")
        return result

    def _audit_transferred_waste(self, sid: Optional[int] = None) -> Dict[str, Any]:
        """场景 a 整轮事后审计：覆盖 links 里的映射（或指定 sid）。只读，不新增搜索、不改订阅。"""
        summary: Dict[str, Any] = {"checked": 0, "transferred_eps": 0, "waste_eps": 0,
                                   "waste_points": 0, "free_eps": 0,
                                   "transferred_items": 0, "waste_items": 0,
                                   "mixed_items": 0, "waste_points_deduped": 0,
                                   "per_sub": {}, "errors": []}
        if not self._ttd_token:
            summary["errors"].append("未配置访问令牌")
            return summary
        links = self._load_links()
        if sid is not None:
            link = links.get(str(sid))
            if not link:
                summary["errors"].append(f"订阅 {sid} 未联动 TTD")
                return summary
            targets = [(sid, link)]
        else:
            targets = [(int(k), v) for k, v in links.items() if str(k).isdigit()]
        for mp_sid, link in targets:
            try:
                one = self._audit_transferred_waste_one(mp_sid, link)
            except Exception as err:
                logger.error(f"MpTtdLink 选片事后审计订阅 {mp_sid} 出错: {err}")
                summary["errors"].append(f"订阅 {mp_sid}: {err}")
                continue
            summary["checked"] += 1
            for key in ("transferred_eps", "waste_eps", "waste_points", "free_eps",
                        "transferred_items", "waste_items", "mixed_items", "waste_points_deduped"):
                summary[key] += one.get(key, 0)
            title = (link or {}).get("title") or str(mp_sid)
            summary["per_sub"][str(mp_sid)] = {
                "title": title, "transferred_eps": one.get("transferred_eps", 0),
                "waste_eps": one.get("waste_eps", 0),
                "waste_points": one.get("waste_points", 0),
                "waste_points_deduped": one.get("waste_points_deduped", 0),
                "waste_items": one.get("waste_items", 0),
                "mixed_items": one.get("mixed_items", 0),
            }
            summary["errors"].extend(one.get("errors", []))
        summary["time"] = datetime.now().isoformat(timespec="seconds")
        self._save_data_safe("selection_waste_audit", summary)
        return summary

    # ---------------- TTD 客户端 ----------------

    def _ttd_headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._ttd_token}", "Content-Type": "application/json"}

    def _ttd_request(self, method: str, path: str, json: Any = None,
                     retries: int = 3, timeout: int = 10) -> Tuple[bool, int, Any]:
        """调 TTD：连接失败/5xx/429 重试 3 次（退避 2s、5s）；4xx 不重试。

        仅连接层失败时回退到备用地址（默认 Docker 网关）。返回 (成功, 状态码, 解析后 body)，
        状态码 0 表示连接失败。绝不记录令牌与完整响应体。
        超时：列表/创建等调用默认 10 秒；媒体搜索实测约 25 秒，调用方需传更大 timeout。
        """
        bases = [self._ttd_base] + [b for b in FALLBACK_BASES if b != self._ttd_base]
        last_status = 0
        last_body: Any = None
        for base in bases:
            for attempt in range(retries):
                try:
                    resp = requests.request(method, base + path, headers=self._ttd_headers(),
                                            json=json, timeout=timeout)
                except requests.RequestException as err:
                    logger.warning(f"MpTtdLink 连接 TTD 失败 {method} {base}{path}（尝试 {attempt + 1}/{retries}）: {type(err).__name__}")
                    last_status, last_body = 0, None
                    if attempt < retries - 1:
                        time.sleep(2 if attempt == 0 else 5)
                    continue
                last_status = resp.status_code
                try:
                    last_body = resp.json()
                except Exception:
                    last_body = resp.text[:500]
                if 200 <= resp.status_code < 300:
                    return True, resp.status_code, last_body
                if resp.status_code in (429,) or resp.status_code >= 500:
                    if attempt < retries - 1:
                        time.sleep(2 if attempt == 0 else 5)
                        continue
                if resp.status_code == 401:
                    logger.warning(f"MpTtdLink TTD 令牌无效（HTTP 401）{method} {path}")
                return False, resp.status_code, last_body
            # 本地址重试耗尽且是连接失败：换备用地址再试。
            if last_status != 0:
                break
            logger.warning(f"MpTtdLink 地址 {base} 连不上，尝试备用地址")
        return False, last_status, last_body

    def _ttd_find_subscription(self, tmdb_id: int, kind: str, title: str,
                               year: Any = None) -> Optional[Dict[str, Any]]:
        ok, _status, body = self._ttd_request("GET", "/api/media/subscriptions")
        if not ok:
            logger.warning(f"MpTtdLink 查询 TTD 订阅列表失败（HTTP {_status}），按无已有处理")
            return None
        items = body if isinstance(body, list) else (body.get("data") or body.get("items") or body.get("results") or []) if isinstance(body, dict) else []
        try:
            want_year = int(year) if year is not None else None
        except (TypeError, ValueError):
            want_year = None
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            item_tmdb = item.get("tmdb_id", item.get("tmdbId", item.get("media_id")))
            try:
                item_tmdb = int(item_tmdb) if item_tmdb is not None else None
            except (TypeError, ValueError):
                item_tmdb = None
            if item_tmdb == tmdb_id:
                return item
            item_title = str(item.get("title") or item.get("name") or "")
            if title and item_title and item_title.strip() == title.strip():
                # v1.2.2：标题匹配时同时比对年份（同名不同年如翻拍会误关联）。
                # 只有双方年份都已知且不一致时才跳过；任一方未知时仍按标题匹配。
                item_year = item.get("year", item.get("release_year"))
                try:
                    item_year = int(item_year) if item_year is not None else None
                except (TypeError, ValueError):
                    item_year = None
                if want_year is not None and item_year is not None and item_year != want_year:
                    continue
                return item
        return None

    def _ttd_create_subscription(self, subscribe: Any, kind: str, tmdb_id: int,
                                 enabled: bool = True) -> Optional[Any]:
        # 字段名 2026-12-04 带令牌实测确认：tmdb_id/media_type/title/enabled/year 均被接受；
        # season 会被服务端忽略——TTD 订阅按整剧建（entity_key=tmdb:tv:<id>，不分季），
        # 同剧多季的 MP 订阅会对应到同一个 TTD 订阅；默认值 interval 360、target_provider 115、
        # preferences/rules 的 max_points 均为 4（与影视发现配置一致）。失败时日志只记状态码与截断响应。
        payload: Dict[str, Any] = {
            "tmdb_id": tmdb_id,
            "media_type": kind,
            "title": subscribe.name,
            # v1.2.2：按状态建订阅——R 启用，S/P 停用（调用方 _link_added 决定）。
            "enabled": bool(enabled),
        }
        if getattr(subscribe, "year", None):
            payload["year"] = subscribe.year
        if kind == "tv":
            payload["season"] = subscribe.season if subscribe.season is not None else 1
        ok, status, body = self._ttd_request("POST", "/api/media/subscriptions", json=payload)
        if not ok:
            logger.error(f"MpTtdLink 创建 TTD 订阅失败《{subscribe.name}》（HTTP {status}）: {str(body)[:300]}")
            return None
        ttd_id = self._ttd_id_of(body if isinstance(body, dict) else {})
        if ttd_id:
            return ttd_id
        # 创建成功但没回 ID：再查一遍列表按 TMDB 匹配。
        found = self._ttd_find_subscription(tmdb_id, kind, subscribe.name,
                                            year=getattr(subscribe, "year", None))
        return self._ttd_id_of(found) if found else None

    def _ttd_patch(self, ttd_id: Any, patch: Dict[str, Any]) -> Tuple[bool, int, Any]:
        return self._ttd_request("PATCH", f"/api/media/subscriptions/{ttd_id}", json=patch)

    def _ttd_search(self, subscribe: Any, kind: str, tmdb_id: int, episode: Optional[int]) -> Tuple[bool, int, Any]:
        """手动搜索：只传身份与集号，资源源与积分阈值由 TTD 影视发现配置执行。

        2026-12-04 带令牌实测：不传 title 会 400 TITLE_REQUIRED（标题必填）；
        不传 sources 时服务端默认用影视发现配置的源（实测 sources=['re0','guanying','seedhub']）。
        """
        payload: Dict[str, Any] = {
            "tmdb_id": tmdb_id,
            "media_type": kind,
            "title": getattr(subscribe, "name", "") or "",
        }
        if kind == "tv":
            payload["season"] = subscribe.season if subscribe.season is not None else 1
            if episode is not None:
                payload["episode"] = episode
        # 搜索实测约 25 秒，默认 10 秒超时会在 TTD 返回前断开并重试 3 次全失败。
        return self._ttd_request("POST", "/api/media/resources/search", json=payload, timeout=120)

    @staticmethod
    def _ttd_id_of(item: Optional[Dict[str, Any]]) -> Optional[Any]:
        if not isinstance(item, dict):
            return None
        for key in ("id", "subscription_id", "subscriptionId"):
            if item.get(key) is not None:
                return item.get(key)
        data = item.get("data")
        if isinstance(data, dict):
            for key in ("id", "subscription_id", "subscriptionId"):
                if data.get(key) is not None:
                    return data.get(key)
        return None

    # ---------------- 订阅数据 ----------------

    def _get_subscribe(self, sid: int):
        if SubscribeOper is None:
            return None
        try:
            return SubscribeOper().get(sid)
        except Exception as err:
            logger.error(f"MpTtdLink 读取订阅 {sid} 失败: {err}")
            return None

    @staticmethod
    def _tmdb_id_of(subscribe: Any) -> Optional[int]:
        """MP 订阅没有 tmdbid 列，TMDB 身份 = media_source==themoviedb 时的 media_id。"""
        if subscribe is None:
            return None
        if isinstance(subscribe, dict):
            source = subscribe.get("media_source")
            media_id = subscribe.get("media_id")
        else:
            source = getattr(subscribe, "media_source", None)
            media_id = getattr(subscribe, "media_id", None)
        if str(source or "") != "themoviedb":
            return None
        try:
            return int(media_id) if media_id is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _missing_episodes(subscribe: Any) -> Optional[List[int]]:
        """缺集 = {start..total} − set(note)。total 未知时返回 None。"""
        total = getattr(subscribe, "total_episode", None)
        if total is None:
            return None
        try:
            total = int(total)
        except (TypeError, ValueError):
            return None
        start = getattr(subscribe, "start_episode", None) or 1
        try:
            start = int(start)
        except (TypeError, ValueError):
            start = 1
        note = getattr(subscribe, "note", None) or []
        have: set = set()
        if isinstance(note, (list, tuple)):
            for item in note:
                try:
                    have.add(int(item))
                except (TypeError, ValueError):
                    continue
        return [ep for ep in range(start, total + 1) if ep not in have]

    # ---------------- Emby 账本与按集去重（Phase 1，v1.3.0；设计文档 §9/§17）----------------
    # 账本 = plugindata key `emby_ledger` 的一个 JSON 值：
    #   {"version": 1, "server_name": ..., "server_id": ...,
    #    "built_at": ..., "updated_at": ...,
    #    "last_light_reconcile_at": ..., "last_full_reconcile_at": ...,
    #    "rows": {"<tmdb>:<season>:<episode>": {...行...}}}
    # 行 = 一集的记录，同时就是“已转存一次”的按集去重记录（K-A：键里不含画质/来源；
    # 来源只作审计字段，不参与“缺不缺”判断；只按集记，不另记包记录 P-A）。
    # §6.4 的 A/B/C 三个 TTD 侧落点选项仍待用户定，暂由本账本承担该职责，不在 TTD 侧新建表。
    # 写账本一律持 _ledger_lock、全量保存，绝不截断（不学 processed_keys 只留后 200 条）。

    @staticmethod
    def _ledger_parse_full_days(value: Any) -> int:
        """解析对账周期配置：接受 "1/7"、7、"7"；非法值回退默认 7（取值范围 1–30）。"""
        try:
            if isinstance(value, str) and "/" in value:
                value = value.split("/")[-1]
            days = int(value)
        except (TypeError, ValueError):
            return LEDGER_FULL_DAYS_DEFAULT
        if days < 1:
            return 1
        if days > 30:
            return 30
        return days

    def _ledger_server_options(self) -> List[Dict[str, str]]:
        """emby_server 下拉选项 = MP 已配置的 Emby 服务器列表（读不到时只给默认值）。"""
        fallback = [{"title": LEDGER_DEFAULT_SERVER, "value": LEDGER_DEFAULT_SERVER}]
        if get_mediaserver_configs is None:
            return fallback
        try:
            names = []
            for conf in get_mediaserver_configs(include_disabled=False) or []:
                ctype = str(getattr(conf, "type", "") or "").strip().lower()
                name = str(getattr(conf, "name", "") or "").strip()
                if name and ctype in ("emby", ""):
                    names.append(name)
            if not names:
                return fallback
            if LEDGER_DEFAULT_SERVER not in names:
                names.append(LEDGER_DEFAULT_SERVER)
            return [{"title": n, "value": n} for n in names]
        except Exception as err:
            logger.warning(f"MpTtdLink 读取 Emby 服务器列表失败，用默认值: {err}")
            return fallback

    def _ledger_server_name(self) -> str:
        return str(getattr(self, "_emby_server", None) or LEDGER_DEFAULT_SERVER).strip() or LEDGER_DEFAULT_SERVER

    @staticmethod
    def _ledger_key(tmdb_id: int, season: int, episode: int) -> str:
        return f"{int(tmdb_id)}:{int(season)}:{int(episode)}"

    @staticmethod
    def _ledger_new() -> Dict[str, Any]:
        now = datetime.now().isoformat(timespec="seconds")
        return {
            "version": LEDGER_VERSION,
            "server_name": LEDGER_DEFAULT_SERVER,
            "server_id": None,
            "built_at": None,
            "updated_at": now,
            "last_light_reconcile_at": None,
            "last_full_reconcile_at": None,
            "rows": {},
        }

    def _ledger_load(self) -> Dict[str, Any]:
        """读账本。结构不对时返回空账本，不抛错。调用方在改写序列里持 _ledger_lock。"""
        data = self._load_data(LEDGER_KEY, None)
        if not isinstance(data, dict):
            return self._ledger_new()
        rows = data.get("rows")
        if not isinstance(rows, dict):
            return self._ledger_new()
        data.setdefault("version", LEDGER_VERSION)
        data.setdefault("server_name", self._ledger_server_name())
        data.setdefault("server_id", None)
        data.setdefault("built_at", None)
        data.setdefault("updated_at", None)
        data.setdefault("last_light_reconcile_at", None)
        data.setdefault("last_full_reconcile_at", None)
        return data

    def _ledger_save(self, ledger: Dict[str, Any]) -> None:
        """全量保存账本（整值重写，绝不截断）。调用方负责持 _ledger_lock。"""
        ledger["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._save_data_safe(LEDGER_KEY, ledger)

    @staticmethod
    def _ledger_row(tmdb_id: int, season: int, episode: int) -> Dict[str, Any]:
        """一行一集的空行（§17.1 三层字段；dolby_atmos 与 size 留空，见模块说明）。"""
        return {
            "tmdb_id": int(tmdb_id),
            "season": int(season),
            "episode": int(episode),
            "mp_sid": None,
            "ttd_id": None,
            "series_id": [],
            "episode_item_id": None,
            "server_name": LEDGER_DEFAULT_SERVER,
            "server_id": None,
            "in_emby": False,
            "emby_library": None,
            "file_path": None,
            "emby_first_seen_at": None,
            "emby_last_verified_at": None,
            "emby_verified_by": None,
            "resolution_rank": None,
            "resolution": None,
            "quality": None,
            "dolby_vision": None,
            "dolby_atmos": None,
            "size": None,
            "emby_provider_ids": {"tmdb": int(tmdb_id)},
            "source": "unknown",
            "source_detail": None,
            "transferred": False,
            "last_checked_at": None,
            "stale": True,
            "deleted_in_emby_at": None,
        }

    @staticmethod
    def _ledger_library_of(path: Optional[str]) -> Optional[str]:
        """emby_library：记分集文件所在文件夹（设计 §17.1 允许记文件夹路径）。"""
        if not path:
            return None
        text = str(path)
        parent = text.rsplit("/", 1)[0] if "/" in text else text
        return parent or None

    @staticmethod
    def _ledger_classify_transferred(cand: Dict[str, Any]) -> str:
        """已转存候选的来源分类（临时定义，§14 第 64 项待用户确认）：
        候选发现源是 Re0/HDHive（source=hdhive 或 resource_url 含 re0.me）且已 transferred
        → ttd_re0；否则 → ttd_115（转存落点本就是 115）。"""
        source = str((cand or {}).get("cand_source") or "").strip().lower()
        url = str((cand or {}).get("resource_url") or "").strip().lower()
        if source in ("hdhive", "re0") or "re0.me" in url:
            return "ttd_re0"
        return "ttd_115"

    def _ledger_is_stale(self, row: Dict[str, Any]) -> bool:
        """过期 = 超过全量对账周期未验证（默认 7 天），或从未验证过。"""
        last = (row or {}).get("emby_last_verified_at")
        if not last:
            return True
        try:
            last_dt = datetime.fromisoformat(str(last))
        except (TypeError, ValueError):
            return True
        days = int(getattr(self, "_ledger_full_days", LEDGER_FULL_DAYS_DEFAULT) or LEDGER_FULL_DAYS_DEFAULT)
        return (datetime.now() - last_dt).days >= days

    def _ledger_emby_service(self):
        """取配置的 Emby 服务器实例（显式 server，绝不用默认多服务器合并口径）。
        失败返回 None（调用方按“查询失败”处理，不得判缺）。"""
        if MediaServerHelper is None:
            logger.warning("MpTtdLink 账本：MediaServerHelper 不可用，无法取 Emby 实例")
            return None
        try:
            service = MediaServerHelper().get_service(name=self._ledger_server_name(), type_filter="emby")
        except Exception as err:
            logger.warning(f"MpTtdLink 账本：取 Emby 服务失败: {err}")
            return None
        if service is None or getattr(service, "instance", None) is None:
            logger.warning(f"MpTtdLink 账本：Emby 服务器 {self._ledger_server_name()} 未配置或未启用")
            return None
        return service.instance

    def _ledger_query_emby(self, emby, tmdb_id: int, season: int, title: str, year: Any) -> Dict[str, Any]:
        """方式 A：调 MP 的 get_tv_episodes（显式 server 实例）逐剧拉取。
        返回 {"status": ok/not_found/failed, "series_id", "episodes": set,
                "episode_ids": {ep: item_id}, "paths": {ep: path}, "server_id"}。
        失败（(None, None)）与未找到（(None, {})）严格区分：失败时 status=failed，
        调用方不得把该剧的集判缺。集号按 (season, episode) 去重（仙逆 333 行 → 169 集）。"""
        result: Dict[str, Any] = {"status": "failed", "series_id": None, "episodes": set(),
                                   "episode_ids": {}, "paths": {}, "server_id": None}
        media_source: Any = "themoviedb"
        if MediaSource is not None:
            try:
                media_source = MediaSource.TMDB
            except Exception:
                media_source = "themoviedb"
        try:
            item_id, seasons = emby.get_tv_episodes(
                title=title, year=year, media_source=media_source,
                media_id=str(tmdb_id), season=season)
        except Exception as err:
            logger.warning(f"MpTtdLink 账本 Emby 查询失败《{title}》S{season}: {err}")
            return result
        if item_id is None and seasons is None:
            # 查询失败（配置/请求/身份校验不可用），不是“没有”。
            return result
        if not item_id:
            # 未找到（剧名+年份无匹配，或 TMDB 身份冲突）。
            result["status"] = "not_found"
            return result
        result["series_id"] = str(item_id)
        eps: set = set()
        if isinstance(seasons, dict):
            for value in seasons.values():
                for ep in value or []:
                    try:
                        eps.add(int(ep))
                    except (TypeError, ValueError):
                        continue
        result["episodes"] = eps
        result["status"] = "ok"
        # 补充分集条目 Id（失败不影响在库结论）。
        try:
            episode_ids = emby.get_season_episode_ids(str(item_id), season)
            if isinstance(episode_ids, dict):
                result["episode_ids"] = {int(k): str(v) for k, v in episode_ids.items() if str(v)}
        except Exception:
            pass
        # 补 server_id（取自剧集条目；取不到留空，不阻塞建账）。
        try:
            info = emby.get_iteminfo(str(item_id))
            if info is not None:
                server_id = getattr(info, "server_id", None)
                if server_id:
                    result["server_id"] = str(server_id)
        except Exception:
            pass
        # 补分集文件路径与所在文件夹（单次原始 Episodes 调用；失败不影响在库结论）。
        try:
            host = getattr(emby, "_host", None)
            apikey = getattr(emby, "_apikey", None)
            if host and apikey:
                from app.utils.http import RequestUtils
                url = f"{host}emby/Shows/{item_id}/Episodes"
                params = {"Season": season, "IsMissing": "false", "api_key": apikey,
                          "Fields": "Path"}
                res = RequestUtils().get_res(url, params)
                items = (res.json().get("Items") or []) if res is not None else []
                for item in items:
                    try:
                        ep = int(item.get("IndexNumber"))
                    except (TypeError, ValueError):
                        continue
                    path = item.get("Path") or ""
                    if not path:
                        continue
                    # 仙逆式重复：同一集在 STRM 与 CD2 各有一份时，优先 STRM 指针。
                    prev = result["paths"].get(ep)
                    if prev and "/media-115-strm" in prev:
                        continue
                    if prev and "/media-115-strm" not in path:
                        continue
                    result["paths"][ep] = str(path)
                    if ep not in result["episode_ids"] and item.get("Id"):
                        result["episode_ids"][ep] = str(item.get("Id"))
        except Exception as err:
            logger.warning(f"MpTtdLink 账本 Emby 路径查询失败《{title}》S{season}: {err}")
        return result

    def _ledger_crosscheck_mediaserveritem(self, tmdb_id: int, season: int, title: str,
                                           in_emby_eps: set) -> Dict[str, Any]:
        """方式 C 交叉校验：MP mediaserveritem 缓存里该剧该季的集数 vs Emby 现查集数。
        只记日志与返回差异，不写行、不参与仲裁（Emby 为准）。"""
        result: Dict[str, Any] = {"cached_eps": 0, "emby_eps": len(in_emby_eps),
                                   "only_cached": [], "only_emby": []}
        try:
            from app.db.oper.mediaserver import MediaServerOper
        except Exception as err:
            result["error"] = f"MediaServerOper 不可用: {err}"
            return result
        try:
            item = MediaServerOper().exists(media_source="themoviedb", media_id=str(tmdb_id),
                                            mtype="tv", server=self._ledger_server_name(),
                                            season=season, title=title)
        except Exception as err:
            result["error"] = f"查询失败: {err}"
            return result
        if item is None:
            result["error"] = "缓存里无该剧"
            return result
        cached: set = set()
        seasoninfo = getattr(item, "seasoninfo", None) or {}
        if isinstance(seasoninfo, dict):
            for value in seasoninfo.values():
                for ep in value or []:
                    try:
                        cached.add(int(ep))
                    except (TypeError, ValueError):
                        continue
        result["cached_eps"] = len(cached)
        result["only_cached"] = sorted(cached - set(in_emby_eps))[:20]
        result["only_emby"] = sorted(set(in_emby_eps) - cached)[:20]
        if result["only_cached"] or result["only_emby"]:
            logger.info(f"MpTtdLink 账本交叉校验《{title}》S{season}：缓存 {len(cached)} 集 vs Emby {len(in_emby_eps)} 集，"
                        f"仅缓存 {result['only_cached']}，仅 Emby {result['only_emby']}（以 Emby 为准）")
        else:
            logger.info(f"MpTtdLink 账本交叉校验《{title}》S{season}：缓存与 Emby 一致（{len(cached)} 集）")
        return result

    @staticmethod
    def _ledger_apply_emby(ledger: Dict[str, Any], tmdb_id: int, season: int,
                           query: Dict[str, Any], now: str) -> Dict[str, int]:
        """把一次 Emby 查询结果写到账本行上（只动在库列，不动来源/版本/transferred）。
        只更新账本里已有的行，不新建行。返回计数。"""
        stats = {"checked": 0, "in_emby": 0, "newly_in_emby": 0, "marked_deleted": 0}
        rows = ledger.get("rows") or {}
        in_eps = set(query.get("episodes") or []) if query.get("status") == "ok" else set()
        ep_ids = query.get("episode_ids") or {}
        paths = query.get("paths") or {}
        server_id = query.get("server_id")
        for key, row in rows.items():
            if not isinstance(row, dict):
                continue
            try:
                if int(row.get("tmdb_id") or 0) != int(tmdb_id) or int(row.get("season") or 0) != int(season):
                    continue
            except (TypeError, ValueError):
                continue
            stats["checked"] += 1
            try:
                ep = int(row.get("episode"))
            except (TypeError, ValueError):
                continue
            was_in = bool(row.get("in_emby"))
            is_in = ep in in_eps
            row["in_emby"] = is_in
            row["emby_last_verified_at"] = now
            row["emby_verified_by"] = "api" if query.get("status") == "ok" else "not_found"
            row["last_checked_at"] = now
            row["stale"] = False
            if server_id:
                row["server_id"] = server_id
            if is_in:
                stats["in_emby"] += 1
                if not was_in:
                    stats["newly_in_emby"] += 1
                    if not row.get("emby_first_seen_at"):
                        row["emby_first_seen_at"] = now
                    row["deleted_in_emby_at"] = None
            else:
                if was_in:
                    stats["marked_deleted"] += 1
                    row["deleted_in_emby_at"] = now
            if ep in ep_ids:
                row["episode_item_id"] = ep_ids[ep]
            if ep in paths:
                row["file_path"] = paths[ep]
                row["emby_library"] = MpTtdLink._ledger_library_of(paths[ep])
        return stats

    def _ledger_build_show(self, mp_sid: int, subscribe: Any = None, link: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """为一部 TV 订阅建账/刷新账（目标范围 start..total，start=0 按 1 起；电影跳过）。
        Emby 方式 A 为主；TTD 已转存/已整理 + MP note 作来源与版本交叉；方式 C
        （mediaserveritem）只作计数校验，不写入行。Emby 查询失败时整部跳过、不写行。
        历史转存的来源归属无法逐集确认时记 unknown，不猜；有新证据才覆盖旧来源。
        返回 {"ok", "show", "rows", "in_emby", "transferred", "source_counts", "error"}。"""
        summary: Dict[str, Any] = {"ok": False, "show": "", "rows": 0, "in_emby": 0,
                                    "transferred": 0, "source_counts": {}, "error": ""}
        if not getattr(self, "_ledger_enabled", True):
            summary["error"] = "账本已关闭"
            return summary
        if subscribe is None:
            subscribe = self._get_subscribe(mp_sid)
        if subscribe is None:
            summary["error"] = f"订阅 {mp_sid} 查不到记录"
            return summary
        title = getattr(subscribe, "name", "") or str(mp_sid)
        summary["show"] = title
        if _media_kind(subscribe) != "tv":
            summary["error"] = "非电视剧，不进账本"
            return summary
        tmdb_id = self._tmdb_id_of(subscribe)
        if not tmdb_id:
            summary["error"] = "无 TMDB 身份"
            return summary
        try:
            season = int(getattr(subscribe, "season", None) or 1)
        except (TypeError, ValueError):
            season = 1
        try:
            total = int(getattr(subscribe, "total_episode", None) or 0)
        except (TypeError, ValueError):
            total = 0
        if total <= 0:
            summary["error"] = "无总集数"
            return summary
        try:
            start = int(getattr(subscribe, "start_episode", None) or 1)
        except (TypeError, ValueError):
            start = 1
        if start < 1:
            start = 1
        target = list(range(start, total + 1))
        year = getattr(subscribe, "year", None)
        if link is None:
            link = self._load_links().get(str(mp_sid)) or {}
        ttd_id = link.get("ttd_id") if isinstance(link, dict) else None
        # ① Emby 方式 A（显式 server 实例）。
        emby = self._ledger_emby_service()
        if emby is None:
            summary["error"] = "Emby 实例不可用"
            return summary
        query = self._ledger_query_emby(emby, tmdb_id, season, title, year)
        if query["status"] == "failed":
            summary["error"] = "Emby 查询失败，未写行（不得判缺）"
            logger.warning(f"MpTtdLink 账本建账跳过《{title}》：Emby 查询失败")
            return summary
        in_emby_eps = set(query["episodes"]) if query["status"] == "ok" else set()
        if query["status"] == "not_found":
            logger.warning(f"MpTtdLink 账本建账《{title}》：Emby 里未找到该剧（按全缺建账）")
        # ② TTD 已转存（A）与已整理（B）：逐集来源与版本。
        transferred: Dict[int, Dict[str, Any]] = {}
        organized: Dict[tuple, Dict[str, Any]] = {}
        if ttd_id:
            try:
                candidates = self._ttd_candidates(ttd_id)
                transferred = self._transferred_episodes(candidates, season)
            except Exception as err:
                logger.warning(f"MpTtdLink 账本建账《{title}》：TTD 已转存查询失败: {err}")
            try:
                organized = self._ttd_organized(tmdb_id, season, title)
            except Exception as err:
                logger.warning(f"MpTtdLink 账本建账《{title}》：TTD 整理历史查询失败: {err}")
        # ③ MP note（已订阅到）与 episode_priority（档位指针）。
        note_set: set = set()
        priorities: Dict[str, Any] = {}
        try:
            note = getattr(subscribe, "note", None) or []
            for item in note:
                try:
                    note_set.add(int(item))
                except (TypeError, ValueError):
                    continue
            priorities = dict(getattr(subscribe, "episode_priority", None) or {})
        except Exception:
            pass
        # ④ 方式 C 交叉校验（只记日志，不写行）。
        try:
            self._ledger_crosscheck_mediaserveritem(tmdb_id, season, title, in_emby_eps)
        except Exception as err:
            logger.warning(f"MpTtdLink 账本建账《{title}》：方式 C 交叉校验失败: {err}")
        # ⑤ 写行（持账本锁，全量保存，不截断）。
        now = datetime.now().isoformat(timespec="seconds")
        server_name = self._ledger_server_name()
        with self._ledger_lock:
            ledger = self._ledger_load()
            ledger["server_name"] = server_name
            if query.get("server_id"):
                ledger["server_id"] = query["server_id"]
            for ep in target:
                key = self._ledger_key(tmdb_id, season, ep)
                row = ledger["rows"].get(key)
                if not isinstance(row, dict):
                    row = self._ledger_row(tmdb_id, season, ep)
                    ledger["rows"][key] = row
                row["mp_sid"] = int(mp_sid)
                row["ttd_id"] = ttd_id
                row["server_name"] = server_name
                if query.get("server_id"):
                    row["server_id"] = query["server_id"]
                if query.get("series_id"):
                    series_ids = list(dict.fromkeys([*(row.get("series_id") or []), str(query["series_id"])]))
                    row["series_id"] = series_ids
            # Emby 在库状态写入行（apply 的统计含范围外行，只作内部用，摘要另计）。
            self._ledger_apply_emby(ledger, tmdb_id, season, query, now)
            # 来源与版本（TTD 优先，其次 MP note；无新证据保留旧来源，不猜 unknown 覆盖）。
            source_counts: Dict[str, int] = {}
            for ep in target:
                key = self._ledger_key(tmdb_id, season, ep)
                row = ledger["rows"].get(key)
                if not isinstance(row, dict):
                    continue
                cand = transferred.get(ep)
                org = organized.get((season, ep))
                if cand is not None:
                    row["transferred"] = True
                    row["source"] = self._ledger_classify_transferred(cand)
                    row["source_detail"] = f"ttd:item_key={cand.get('item_key')}"
                    if cand.get("rank"):
                        row["resolution_rank"] = cand.get("rank")
                    if cand.get("resolution"):
                        row["resolution"] = cand.get("resolution")
                    if cand.get("quality"):
                        row["quality"] = cand.get("quality")
                    if cand.get("dolby_vision") is not None:
                        row["dolby_vision"] = bool(cand.get("dolby_vision"))
                elif org is not None:
                    row["transferred"] = True
                    row["source"] = "ttd_115"
                    row["source_detail"] = f"ttd:organized:{org.get('id') or org.get('file_name')}"
                    parsed = self._parse_title_quality(org.get("file_name") or "")
                    if parsed.get("rank"):
                        row["resolution_rank"] = parsed.get("rank")
                    if parsed.get("quality"):
                        row["quality"] = parsed.get("quality")
                    if parsed.get("dolby_vision") is not None:
                        row["dolby_vision"] = bool(parsed.get("dolby_vision"))
                elif ep in note_set:
                    row["transferred"] = True
                    row["source"] = "mp_download"
                    prio = priorities.get(str(ep))
                    row["source_detail"] = "mp:note" + (f":p{prio}" if prio is not None else "")
                else:
                    if (row.get("source") or "unknown") == "unknown":
                        row["source"] = "unknown"
                        row["source_detail"] = None
                source_counts[row["source"]] = source_counts.get(row["source"], 0) + 1
                if row.get("transferred"):
                    summary["transferred"] += 1
            ledger["built_at"] = ledger.get("built_at") or now
            self._ledger_save(ledger)
            # 在库数只计目标范围内的行（范围外已转存行不计入本剧摘要）。
            summary["in_emby"] = sum(
                1 for ep in target
                if (ledger["rows"].get(self._ledger_key(tmdb_id, season, ep)) or {}).get("in_emby"))
        summary["ok"] = True
        summary["rows"] = len(target)
        summary["source_counts"] = source_counts
        logger.info(f"MpTtdLink 账本建账《{title}》S{season}：{len(target)} 集，在库 {summary['in_emby']} 集，"
                    f"已转存/已下载 {summary['transferred']} 集，来源 {source_counts}")
        return summary

    def _ledger_build_all_job(self) -> None:
        """手动重建账本的后台入口（api_ledger_build 调用）。"""
        try:
            result = self._ledger_build_all()
            logger.info(f"MpTtdLink 账本全量建账完成：{result}")
        except Exception as err:
            logger.error(f"MpTtdLink 账本全量建账出错: {err}")

    def _ledger_build_all(self) -> Dict[str, Any]:
        """全量建账：逐部已联动 TV 订阅建账（18 部，目标范围）。返回逐部汇总。"""
        summary: Dict[str, Any] = {"shows": 0, "rows": 0, "in_emby": 0, "transferred": 0,
                                    "failed": [], "per_show": {}}
        if not getattr(self, "_ledger_enabled", True):
            summary["error"] = "账本已关闭"
            return summary
        links = self._load_links()
        for sid_str in sorted(links.keys(), key=lambda x: int(x) if str(x).isdigit() else 9999):
            if not str(sid_str).isdigit():
                continue
            sid = int(sid_str)
            try:
                result = self._ledger_build_show(sid, link=links[sid_str])
            except Exception as err:
                logger.error(f"MpTtdLink 账本建账订阅 {sid} 出错: {err}")
                summary["failed"].append(str(sid))
                continue
            summary["per_show"][str(sid)] = result
            if result.get("ok"):
                summary["shows"] += 1
                summary["rows"] += int(result.get("rows") or 0)
                summary["in_emby"] += int(result.get("in_emby") or 0)
                summary["transferred"] += int(result.get("transferred") or 0)
            else:
                summary["failed"].append(f"{sid}:{result.get('error')}")
        with self._ledger_lock:
            ledger = self._ledger_load()
            now = datetime.now().isoformat(timespec="seconds")
            ledger["built_at"] = ledger.get("built_at") or now
            # 全量建账本身就是一次全量对账，记时间，避免随后每日核对立即再跑一遍全量。
            ledger["last_full_reconcile_at"] = now
            ledger["last_light_reconcile_at"] = now
            self._ledger_save(ledger)
        logger.info(f"MpTtdLink 账本全量建账完成：{summary['shows']} 部，{summary['rows']} 行，"
                    f"在库 {summary['in_emby']} 集，已转存/已下载 {summary['transferred']} 集，"
                    f"失败 {summary['failed']}")
        return summary

    def _ledger_ensure_built(self) -> Dict[str, Any]:
        """首次轮询时自动建账一次：账本为空才建；已有行则跳过。进程内只尝试一次。"""
        if getattr(self, "_ledger_built_checked", False):
            return {"ok": True, "skipped": True, "reason": "already_checked"}
        self._ledger_built_checked = True
        if not getattr(self, "_ledger_enabled", True):
            return {"ok": False, "skipped": True, "reason": "ledger_disabled"}
        with self._ledger_lock:
            rows = (self._ledger_load().get("rows") or {})
        if rows:
            return {"ok": True, "skipped": True, "reason": "already_built", "rows": len(rows)}
        return self._ledger_build_all()

    def _ledger_stage_pending(self, mp_sid: int, transferred: Dict[int, Dict[str, Any]],
                              organized: Dict[tuple, Dict[str, Any]]) -> None:
        """暂存本轮 A∧B 的逐集事实（_confirm_one 调用；_confirm_transferred 末尾消费）。"""
        if not getattr(self, "_ledger_enabled", True):
            return
        if not transferred and not organized:
            return
        entry = self._ledger_pending.get(int(mp_sid)) or {"transferred": {}, "organized": {}}
        for ep, cand in (transferred or {}).items():
            try:
                entry["transferred"][int(ep)] = cand
            except (TypeError, ValueError):
                continue
        for key, rec in (organized or {}).items():
            entry["organized"][key] = rec
        self._ledger_pending[int(mp_sid)] = entry

    def _ledger_update_pending(self) -> Dict[str, Any]:
        """消费暂存的已转存集：写 transferred/source，并对相关剧做一次 Emby 复核
        （只复核有新增转存的剧；Emby 查询失败时只写 transferred，不动 in_emby）。"""
        summary: Dict[str, Any] = {"shows": 0, "episodes": 0, "newly_in_emby": 0}
        if not getattr(self, "_ledger_enabled", True):
            return summary
        pending = dict(getattr(self, "_ledger_pending", {}) or {})
        self._ledger_pending = {}
        if not pending:
            return summary
        for mp_sid, entry in pending.items():
            transferred = entry.get("transferred") or {}
            organized = entry.get("organized") or {}
            if not transferred and not organized:
                continue
            subscribe = self._get_subscribe(mp_sid)
            if subscribe is None or _media_kind(subscribe) != "tv":
                continue
            tmdb_id = self._tmdb_id_of(subscribe)
            if not tmdb_id:
                continue
            try:
                season = int(getattr(subscribe, "season", None) or 1)
            except (TypeError, ValueError):
                season = 1
            link = self._load_links().get(str(mp_sid)) or {}
            ttd_id = link.get("ttd_id") if isinstance(link, dict) else None
            now = datetime.now().isoformat(timespec="seconds")
            with self._ledger_lock:
                ledger = self._ledger_load()
                new_eps = 0
                for ep, cand in transferred.items():
                    try:
                        ep_no = int(ep)
                    except (TypeError, ValueError):
                        continue
                    key = self._ledger_key(tmdb_id, season, ep_no)
                    row = ledger["rows"].get(key)
                    was_transferred = bool(row.get("transferred")) if isinstance(row, dict) else False
                    if not isinstance(row, dict):
                        # 范围外已转存的集也建行（去重需要），在库状态待下次对账确认。
                        row = self._ledger_row(tmdb_id, season, ep_no)
                        row["mp_sid"] = int(mp_sid)
                        row["ttd_id"] = ttd_id
                        row["server_name"] = self._ledger_server_name()
                        ledger["rows"][key] = row
                    if not was_transferred:
                        new_eps += 1
                    row["transferred"] = True
                    row["last_checked_at"] = now
                    new_source = self._ledger_classify_transferred(cand)
                    old_source = row.get("source") or "unknown"
                    if old_source == "unknown":
                        row["source"] = new_source
                        row["source_detail"] = f"ttd:item_key={cand.get('item_key')}"
                    if cand.get("rank"):
                        row["resolution_rank"] = cand.get("rank")
                    if cand.get("resolution"):
                        row["resolution"] = cand.get("resolution")
                    if cand.get("quality"):
                        row["quality"] = cand.get("quality")
                    if cand.get("dolby_vision") is not None:
                        row["dolby_vision"] = bool(cand.get("dolby_vision"))
                    summary["episodes"] += 1
                for (org_season, org_ep), rec in organized.items():
                    try:
                        if int(org_season) != season:
                            continue
                        org_ep_no = int(org_ep)
                    except (TypeError, ValueError):
                        continue
                    key = self._ledger_key(tmdb_id, season, org_ep_no)
                    row = ledger["rows"].get(key)
                    if isinstance(row, dict) and (row.get("source") or "unknown") == "unknown":
                        if not row.get("transferred"):
                            new_eps += 1
                        row["transferred"] = True
                        row["source"] = "ttd_115"
                        row["source_detail"] = f"ttd:organized:{rec.get('id') or rec.get('file_name')}"
                self._ledger_save(ledger)
            # 稳态下暂存的仍是同一批已转存集，无新增时跳过 Emby 复核（日常轻量核对负责复核）。
            if new_eps == 0:
                continue
            # Emby 复核本剧（只更新在库列；失败不影响 transferred 事实）。
            try:
                emby = self._ledger_emby_service()
                if emby is not None:
                    title = getattr(subscribe, "name", "") or str(mp_sid)
                    year = getattr(subscribe, "year", None)
                    query = self._ledger_query_emby(emby, tmdb_id, season, title, year)
                    if query["status"] in ("ok", "not_found"):
                        with self._ledger_lock:
                            ledger = self._ledger_load()
                            applied = self._ledger_apply_emby(ledger, tmdb_id, season, query,
                                                              datetime.now().isoformat(timespec="seconds"))
                            if query.get("server_id"):
                                ledger["server_id"] = query["server_id"]
                            self._ledger_save(ledger)
                        summary["newly_in_emby"] += int(applied.get("newly_in_emby") or 0)
                        summary["shows"] += 1
            except Exception as err:
                logger.warning(f"MpTtdLink 账本增量更新订阅 {mp_sid} Emby 复核失败: {err}")
        if summary["episodes"]:
            logger.info(f"MpTtdLink 账本增量更新：{summary['shows']} 部复核，{summary['episodes']} 集已转存，"
                        f"新确认入库 {summary['newly_in_emby']} 集")
        return summary

    def _ledger_reconcile_daily(self) -> Dict[str, Any]:
        """每日一次：轻量核对；到全量周期（默认 7 天）时做全量对账。"""
        if not getattr(self, "_ledger_enabled", True):
            return {"mode": "disabled", "shows": 0, "checked": 0, "in_emby": 0,
                    "newly_in_emby": 0, "marked_deleted": 0, "errors": ["账本已关闭"]}
        with self._ledger_lock:
            ledger = self._ledger_load()
            last_full = ledger.get("last_full_reconcile_at")
        full_due = True
        if last_full:
            try:
                last = datetime.fromisoformat(str(last_full))
                full_due = (datetime.now() - last).days >= int(
                    getattr(self, "_ledger_full_days", LEDGER_FULL_DAYS_DEFAULT) or LEDGER_FULL_DAYS_DEFAULT)
            except (TypeError, ValueError):
                full_due = True
        return self._ledger_reconcile(full=full_due)

    def _ledger_reconcile(self, full: bool = False) -> Dict[str, Any]:
        """账本对账：轻量只用 Emby 复核在库列；全量 = 逐部重建（含来源/版本刷新）。
        差异行以 Emby 为准；行不物理删除，删集只标 deleted_in_emby_at。"""
        mode = "full" if full else "light"
        summary: Dict[str, Any] = {"mode": mode, "shows": 0, "checked": 0, "in_emby": 0,
                                    "newly_in_emby": 0, "marked_deleted": 0, "errors": []}
        if not getattr(self, "_ledger_enabled", True):
            summary["errors"].append("账本已关闭")
            return summary
        links = self._load_links()
        now = datetime.now().isoformat(timespec="seconds")
        if full:
            for sid_str in sorted(links.keys(), key=lambda x: int(x) if str(x).isdigit() else 9999):
                if not str(sid_str).isdigit():
                    continue
                sid = int(sid_str)
                try:
                    result = self._ledger_build_show(sid, link=links[sid_str])
                except Exception as err:
                    summary["errors"].append(f"订阅 {sid}: {err}")
                    continue
                if result.get("ok"):
                    summary["shows"] += 1
                    summary["checked"] += int(result.get("rows") or 0)
                    summary["in_emby"] += int(result.get("in_emby") or 0)
            with self._ledger_lock:
                ledger = self._ledger_load()
                ledger["last_full_reconcile_at"] = now
                ledger["last_light_reconcile_at"] = now
                self._ledger_save(ledger)
            return summary
        # 轻量：逐部 Emby 复核在库列（不碰来源/版本，不新建行）。
        emby = self._ledger_emby_service()
        if emby is None:
            summary["errors"].append("Emby 实例不可用")
            return summary
        for sid_str in sorted(links.keys(), key=lambda x: int(x) if str(x).isdigit() else 9999):
            if not str(sid_str).isdigit():
                continue
            sid = int(sid_str)
            subscribe = self._get_subscribe(sid)
            if subscribe is None or _media_kind(subscribe) != "tv":
                continue
            tmdb_id = self._tmdb_id_of(subscribe)
            if not tmdb_id:
                continue
            try:
                season = int(getattr(subscribe, "season", None) or 1)
            except (TypeError, ValueError):
                season = 1
            title = getattr(subscribe, "name", "") or str(sid)
            year = getattr(subscribe, "year", None)
            query = self._ledger_query_emby(emby, tmdb_id, season, title, year)
            if query["status"] == "failed":
                summary["errors"].append(f"订阅 {sid}《{title}》Emby 查询失败，本轮跳过")
                logger.warning(f"MpTtdLink 账本轻量核对跳过《{title}》：Emby 查询失败")
                continue
            with self._ledger_lock:
                ledger = self._ledger_load()
                applied = self._ledger_apply_emby(ledger, tmdb_id, season, query, now)
                if query.get("server_id"):
                    ledger["server_id"] = query["server_id"]
                self._ledger_save(ledger)
            summary["shows"] += 1
            summary["checked"] += int(applied.get("checked") or 0)
            summary["in_emby"] += int(applied.get("in_emby") or 0)
            summary["newly_in_emby"] += int(applied.get("newly_in_emby") or 0)
            summary["marked_deleted"] += int(applied.get("marked_deleted") or 0)
        with self._ledger_lock:
            ledger = self._ledger_load()
            ledger["last_light_reconcile_at"] = now
            self._ledger_save(ledger)
        return summary

    def _ledger_check_episode(self, tmdb_id: int, season: int, episode: int) -> Dict[str, Any]:
        """缺判断快速通道（Phase 2 接 gate 时用；Phase 1 只提供查询，不接任何 gate）。
        返回 {"has": True|False|None, "reason": str, "need_live_check": bool, "row": row|None}。
        has=True → 不缺；has=None → 未知，必须现查 Emby 或按 fallback 策略处理；
        现查失败 (None, None) 时不得判缺。账本说“有”即可信；账本说“没有”只是现查信号。"""
        if not getattr(self, "_ledger_enabled", True):
            return {"has": None, "reason": "ledger_disabled", "need_live_check": True, "row": None}
        if not getattr(self, "_dedup_enabled", True):
            return {"has": None, "reason": "dedup_disabled", "need_live_check": True, "row": None}
        with self._ledger_lock:
            ledger = self._ledger_load()
            row = (ledger.get("rows") or {}).get(self._ledger_key(tmdb_id, season, episode))
            row = dict(row) if isinstance(row, dict) else None
        if row is None:
            return {"has": None, "reason": "no_row", "need_live_check": True, "row": None}
        if row.get("in_emby"):
            if self._ledger_is_stale(row):
                return {"has": True, "reason": "emby_stale", "need_live_check": False, "row": row}
            return {"has": True, "reason": "emby", "need_live_check": False, "row": row}
        if row.get("transferred"):
            # 正常中间态：已转存、Emby 还没扫到 → 已拿到，不缺。
            return {"has": True, "reason": "transferred", "need_live_check": False, "row": row}
        # 账本说没有：只是“需要现查”的信号，不能直接判缺。
        return {"has": None, "reason": "not_in_ledger", "need_live_check": True, "row": row}

    def _ledger_status_summary(self) -> Dict[str, Any]:
        """账本状态摘要（api_status / api_ledger_status 用，只读）。"""
        try:
            with self._ledger_lock:
                ledger = self._ledger_load()
            rows = ledger.get("rows") or {}
            in_emby = sum(1 for r in rows.values() if isinstance(r, dict) and r.get("in_emby"))
            transferred = sum(1 for r in rows.values() if isinstance(r, dict) and r.get("transferred"))
            by_show: Dict[str, Dict[str, int]] = {}
            for r in rows.values():
                if not isinstance(r, dict):
                    continue
                sid = str(r.get("mp_sid") or "?")
                entry = by_show.setdefault(sid, {"rows": 0, "in_emby": 0, "transferred": 0})
                entry["rows"] += 1
                if r.get("in_emby"):
                    entry["in_emby"] += 1
                if r.get("transferred"):
                    entry["transferred"] += 1
            return {
                "enabled": bool(getattr(self, "_ledger_enabled", True)),
                "dedup_enabled": bool(getattr(self, "_dedup_enabled", True)),
                "server": ledger.get("server_name") or self._ledger_server_name(),
                "server_id": ledger.get("server_id"),
                "rows": len(rows),
                "in_emby": in_emby,
                "transferred": transferred,
                "by_show": by_show,
                "built_at": ledger.get("built_at"),
                "updated_at": ledger.get("updated_at"),
                "last_light_reconcile_at": ledger.get("last_light_reconcile_at"),
                "last_full_reconcile_at": ledger.get("last_full_reconcile_at"),
            }
        except Exception as err:
            return {"enabled": bool(getattr(self, "_ledger_enabled", True)), "error": str(err)}

    # ---------------- 持久化与通知 ----------------

    def _load_data(self, key: str, default: Any = None) -> Any:
        try:
            value = self.get_data(key)
            return default if value is None else value
        except Exception:
            return default

    def _save_data_safe(self, key: str, value: Any) -> None:
        try:
            self.save_data(key, value)
        except Exception as err:
            logger.warning(f"MpTtdLink 保存数据 {key} 失败: {err}")

    def _load_links(self) -> Dict[str, Any]:
        links = self._load_data("links", {})
        return links if isinstance(links, dict) else {}

    def _save_links(self, links: Dict[str, Any]) -> None:
        self._save_data_safe("links", links)

    def _save_link(self, sid: int, ttd_id: Any, tmdb_id: int, title: str) -> None:
        links = self._load_links()
        links[str(sid)] = {
            "ttd_id": ttd_id,
            "tmdb_id": tmdb_id,
            "title": title,
            "updated": datetime.now().isoformat(timespec="seconds"),
        }
        self._save_links(links)

    def _key_seen(self, key: str) -> bool:
        keys = self._load_data("processed_keys", [])
        return isinstance(keys, list) and key in keys

    def _mark_key(self, key: str) -> None:
        keys = self._load_data("processed_keys", [])
        if not isinstance(keys, list):
            keys = []
        keys.append(key)
        self._save_data_safe("processed_keys", keys[-200:])

    def _set_status(self, text: str) -> None:
        logger.info(f"MpTtdLink {text}")
        self._save_data_safe("last_status", f"{datetime.now().strftime('%m-%d %H:%M')} {text}")

    def _notify(self, title: str, text: str) -> None:
        if not self._notify_enabled:
            return
        try:
            mtype = NotificationType.Subscribe if NotificationType is not None else None
            self.post_message(mtype=mtype, title=title, text=text)
        except Exception as err:
            logger.warning(f"MpTtdLink 发送通知失败: {err}")
