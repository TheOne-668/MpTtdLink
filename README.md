# 🖤 MpTtdLink 插件（MP-TTD联动）

![Version](https://img.shields.io/badge/version-2.5.68-d4af37) ![MoviePilot](https://img.shields.io/badge/MoviePilot-%3E%3D3.1.8-1c1c1e) ![Platform](https://img.shields.io/badge/platform-Docker-1c1c1e) ![License](https://img.shields.io/badge/license-GPL--3.0-1c1c1e)

> MpTtdLink 插件（MP-TTD联动）让 MoviePilot 订阅和 TgtoDrive 转存联动起来：订阅缺集自动补、Re0 免费直接转/付费查缺才解锁、洗版只换更好版本、下载/转存/真入库聚合通知统一发一条。当前版本 **2.5.68**，TTD 侧配对 ttd-toolbox（MP-TTD联动工具箱）**2.3.20**。

MoviePilot 擅长 PT 下载订阅，TgtoDrive 擅长网盘（115 等）频道监控与转存。两边各管一摊时，同一部剧容易重复下载、缺集没人补、入库状态对不上。MpTtdLink 插件（MP-TTD联动）把两边接成一条链路：**MP 是唯一事实来源**，订阅单向同步给 TTD 白名单；MP-PT 与 TTD 网盘双渠道并行找资源，同一把选片标尺打分；谁先拿到、整理进 Emby 媒体库，就回写另一边，避免重复下载与重复扣积分。

## 🧩 三件套（一并安装）

本插件是**三件套**配合使用，缺一不可：

| 组件 | 装在哪 | 管什么 |
|---|---|---|
| MpTtdLink 插件（MP-TTD联动）2.5.68 | MoviePilot | MP↔TTD 联动、选片/洗版、入库回写、聚合通知 |
| ttd-toolbox（MP-TTD联动工具箱）2.3.20 | TgtoDrive 工具箱 | TTD 侧对账、Re0 按缺集解锁（gate）、媒体订阅定时到期检查 |
| 订阅助手自用版（SubscribeAssistantPlus） | MoviePilot | 订阅生命周期与洗版时限（电影顶档判定完成 3 天、未判定完成 7 天；剧集全集 3 天、分集 7 天） |

只装 MP 侧会缺 TTD 媒体订阅定时到期检查、缺集对账与 Re0 按缺集解锁；不装订阅助手自用版，洗版时限与待定（P）仲裁不完整。ttd-toolbox 按 [`ttd-toolbox/README.md`](ttd-toolbox/README.md) 导入 TgtoDrive 工具箱并建定时计划，订阅助手自用版在 MoviePilot 插件市场添加其仓库后安装。

## ✨ 功能

- 🔗 **订阅联动**：MP 新增订阅自动同步到 TTD 白名单，删除/完成自动清理联动；改状态（R 进行中 / S 已暂停 / P 待定）自动同步，不用两边各改一次；电影与剧集按类型 + TMDB 分键隔离，同剧多季删单季保留共享订阅。转存提交成功订阅进 P 待定（转存待入库），整理成功即解除、失败重试/超时自动释放回缺集池
- 🖼️ **海报墙**：联动作品海报墙一览，今日更新 / 播出日历 / 暂停·完结分组，缺集角标、入库状态一目了然
- 🧩 **缺集补全**：按季/集核对缺口（以 Emby 在库为准），一键补全双渠道搜、各出一个集合覆盖最优方案，逐剧确认执行；新增订阅自动补全本季已播缺集，匹配从严，失败多轮降级（免费 TTD→付费 TTD→MP 兜底），补不上自动进候选表；已有版不优于库里版本不重复提交
- 🧼 **智能洗版**：片源 → 动态范围 → 分辨率 → 高码 → 单集大小，同档积分最少、免费优先；手动一键洗版扫全库，自动扫库每月一轮静默推进，只产候选不自动执行；严格更好才换，同级不换、非高码不换库里高码版
- 💰 **积分红线**：Re0 只在确实缺集时解锁、绝不为洗版花积分；单集上限、每日上限可配，超限当天停用并通知，次日自动恢复；免费资源同链接也转，付费只在既无资源又无下载/转存中时才解锁
- ✅ **入库回写**：文件整理进 Emby 媒体库才算入库；立即回写 + 1 小时轮询 + 24 小时对账三层兜底，双向回写防重复下载。转存后立即触发 115 网盘整理（延迟 45 秒防抖），整理成功精准刷新 Emby（延迟 60 秒首刷、900 秒兜底重刷），源目录小广告视频自动清理
- 📲 **聚合通知**：下载 / 转存 / 真入库 / 洗版入库 / 新增订阅 / 整理失败统一发一条，带海报、来源三层（入库方式+最初来源+渠道）、分类按整理方显示（TTD 整理显示 TTD 分类、MP 整理显示 MP 分类），积分行只有 Re0 资源显示，剧情折叠在最后一行（TG 为 HTML 折叠，AppPush/WebPush 纯文本）

## 🔀 联动流程图

插件页面「联动规则」里的 6 张流程图，按顺序完整呈现：

### 1. 电影添加流程

![电影添加流程](docs/images/flow-movie.png)

### 2. 电视剧添加流程

![电视剧添加流程](docs/images/flow-tv.png)

### 3. 首次订阅自动补全

![首次订阅自动补全](docs/images/flow-first-subscribe.png)

### 4. 一键洗版流程

![一键洗版流程](docs/images/flow-wash.png)

### 5. 日常追更与回写

![日常追更与回写](docs/images/flow-daily.png)

### 6. 一键补全流程

![一键补全流程](docs/images/flow-gapfill.png)

## 📦 安装

MoviePilot 插件市场添加本仓库后安装「MP-TTD联动」，或手动将 `plugins.v3/mpttdlink/` 放入 MP 插件目录。**三件套一并安装**（见上表）：本插件 + [`ttd-toolbox/`](ttd-toolbox/)（导入 TgtoDrive 工具箱并建定时计划）+ 订阅助手自用版（SubscribeAssistantPlus，MoviePilot 插件）。

配置只在 MpTtdLink 插件配置页填写，自动同步到 TTD 侧工具箱只读展示，工具箱侧不用填（TTD 自身设置除外）。

## 📲 聚合通知与旧通知关闭清单

整合通知默认开。开启后，下载 / 转存 / 真入库 / 洗版入库 / 新增订阅 / 整理失败由 MpTtdLink 统一发一条。为避免重复，**先开整合通知并收到测试样例（配置页「发送整合通知测试」），再关下面旧通知**，防空窗。

### MP 侧要关

1. **MP 本体「资源下载」+「整理入库」通知**：整合通知开启时插件会自动从通知渠道接收类型里移除这两类（顶层与 rules 规则层 `message_types` 两处都删，只删顶层不生效）。自动处理后请核对一遍渠道设置确认已移除；关整合通知时不自动恢复，需要时手动加回。
2. **MediaServerMsg（媒体库服务器通知）新入库**：手动摘掉事件类型 `library.new` 与 `library.new|ItemAdded` 两个新入库值；播放等其他类型按需保留（全摘则播放通知一并没）。
3. **渠道总开关必须开**：`ChannelSettings.notifications.enabled` 关着时插件日志显示已发但 TG 收不到；渠道接收类型须保留「插件」（聚合通知走插件类型）。
4. 「订阅」类型默认不在渠道接收类型里，MP 本体订阅通知只进 App/Web；要不要加进 TG 自选。

### TTD 侧要关

1. **TTD 网盘整理入库通知**：关（聚合通知真入库已覆盖 115 网盘整理实文件入库）。
2. **TTD STRM 明细通知**：关。
3. **保留不关**：TTD 分享整理通知保留（分享整理不进聚合通知，靠 TTD 自己的 bot 发）；TTD bot 本体不动。

### 聚合通知发什么 / 跳过什么

- 发：MP 开始下载、TTD 新转存、真入库（MP 下载本地入库 / 115 网盘整理实文件 / 午夜转移）、洗版入库（带旧版对比）、新增订阅已提交/未补上、整理失败（带智能整理/手动编辑/忽略按钮）。
- 跳过：分享整理（TTD bot 单独发）、MP 下载传 115 的第二份、同一集多版本只发第一条（洗版例外）、入库后迟到的转存通知。

### 通知开关默认值

新装/缺字段配置按此默认，已有显式配置不被覆盖：

| 开关 | 默认 |
|---|---|
| 发送通知（总开关 `notify`） | 开 |
| 整合通知（`integrated_notify`） | 开 |
| 入库含洗版入库、整理失败（`notify_ingest`） | 开 |
| 联动失败（`notify_link_failed`） | 开 |
| 新增订阅补全（`notify_auto_gapfill`） | 开 |
| 已联动（`notify_linked`） | 关 |
| 已取消联动（`notify_unlinked`） | 关 |
| 一键补全汇总（`notify_gapfill`） | 关 |
| 一键洗版汇总（`notify_wash`） | 关 |
| 电影一次性搜索（`notify_movie_oneshot`） | 关 |

## ⚙️ 配置

| 配置项 | 说明 |
|---|---|
| TTD 地址 | TgtoDrive 服务地址，如 `http://172.19.0.1:12366`（Docker 网关，MP 容器内可达） |
| TTD 令牌 | TgtoDrive 访问令牌（只存配置，不进日志与通知） |
| Emby 地址 | 浏览器可达的 Emby 主机名/IP（详情页跳转用，可选） |
| CD2 地址/令牌 | 可选。**只有 Emby 通过 CD2 挂载路径读 115 时才需要填**：115 整理成功先通知 CD2 强制刷新落点目录链，防新建分类目录挂载可见滞后；缺省不填则跳过 CD2 刷新，Emby 延迟刷新照常。Emby 不经 CD2 挂载（如本地盘/其他挂载）不用填 |
| 洗版规则 | 选片优先级、积分上限等，见插件配置页 |

## 🛠️ 开发

前端 Vue 源码在 `plugins.v3/mpttdlink/frontend/`，构建产物在 `dist/assets/`（联邦模块 remoteEntry，content-hash 文件名）。单测在 `plugins.v3/mpttdlink/tests/` 与 `ttd-toolbox/tests/`，standalone 运行不连 NAS/MP/TTD。

## 📄 说明

个人自用插件开源分享（GPL-3.0），问题欢迎提 Issue。搭配 [Virtual Library](https://github.com/TheOne-668/virtual-library) 食用更佳。
