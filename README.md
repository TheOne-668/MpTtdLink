# 🖤 MpTtdLink 插件（MP-TTD联动）

![Version](https://img.shields.io/badge/version-2.5.27-d4af37) ![MoviePilot](https://img.shields.io/badge/MoviePilot-%3E%3D3.1.8-1c1c1e) ![Platform](https://img.shields.io/badge/platform-Docker-1c1c1e) ![License](https://img.shields.io/badge/license-GPL--3.0-1c1c1e)

> **MpTtdLink 插件（MP-TTD联动）**（MP 侧 v2.5.27）与 **ttd-toolbox（MP-TTD联动工具箱）**（TTD 侧 v2.3.19）成对使用：联动 MoviePilot 与 TgtoDrive（TTD）订阅，自动建订阅、补搜缺集、Re0 积分门控、智能洗版、整合通知、入库回写。

MoviePilot 擅长 PT 下载订阅，TgtoDrive 擅长网盘（115 等）频道监控与转存。两边各管一摊时，同一部剧容易重复下载、缺集没人补、入库状态对不上。MpTtdLink 插件（MP-TTD联动）把两边接成一条链路：**MP 是唯一事实来源**，订阅单向同步给 TTD 白名单；MP-PT 与 TTD 网盘双渠道并行找资源，同一把选片标尺打分；谁先拿到、整理进 Emby 媒体库，就回写另一边，避免重复下载与重复扣积分。

## ✨ 功能

- 🔗 **订阅联动**：MP 新增订阅自动同步到 TTD 白名单，删除/完成自动清理联动；改状态（R 进行中 / S 已暂停 / P 待定）自动同步，不用两边各改一次；电影与剧集按类型 + TMDB 分键隔离，同剧多季删单季保留共享订阅
- 🖼️ **海报墙**：联动作品海报墙一览，今日更新 / 播出日历 / 暂停·完结分组，缺集角标、入库状态一目了然
- 🧩 **缺集补全**：按季/集核对缺口（以 Emby 在库为准），一键补全双渠道搜、各出一个集合覆盖最优方案，逐剧确认执行；首次订阅自动补全本季已播缺集，匹配从严，补不上自动进候选表
- 🧼 **智能洗版**：片源 → 动态范围 → 分辨率 → 高码 → 单集大小，同档积分最少、免费优先；手动一键洗版扫全库，自动扫库每月一轮静默推进，只产候选不自动执行
- 💰 **积分红线**：Re0 只在确实缺集时解锁、绝不为洗版花积分；单集上限、每日上限可配，超限当天停用并通知，次日自动恢复
- ✅ **入库回写**：文件整理进 Emby 媒体库才算入库；立即回写 + 1 小时轮询 + 24 小时对账三层兜底，双向回写防重复下载
- 📲 **整合通知**：下载/转存/新入库/洗版入库/整理失败一条整合通知带海报，8 类通知可分别开关，配置页可发五条测试样例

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

MoviePilot 插件市场添加本仓库后安装「MP-TTD联动」，或手动将 `plugins.v3/mpttdlink/` 放入 MP 插件目录。

> ⚠️ 本项目是**一对**：MP 侧 MpTtdLink 插件（MP-TTD联动）+ TTD 侧 ttd-toolbox（MP-TTD联动工具箱）（[`ttd-toolbox/`](ttd-toolbox/)）。只装 MP 侧会缺 TTD 媒体订阅定时到期检查、缺集对账与 Re0 按缺集解锁，请按 [`ttd-toolbox/README.md`](ttd-toolbox/README.md) 一并导入 TgtoDrive 工具箱并建定时计划。

## ⚙️ 配置

| 配置项 | 说明 |
|---|---|
| TTD 地址 | TgtoDrive 服务地址，如 `http://172.19.0.1:12366`（Docker 网关，MP 容器内可达） |
| TTD 令牌 | TgtoDrive 访问令牌 |
| Emby 地址 | 浏览器可达的 Emby 主机名/IP（详情页跳转用） |
| 洗版规则 | 选片优先级、积分上限等，见插件配置页 |

## 🛠️ 开发

前端 Vue 源码在 `plugins.v3/mpttdlink/frontend/`，构建产物在 `dist/assets/`（联邦模块 remoteEntry）。

## 📄 说明

个人自用插件开源分享（GPL-3.0），问题欢迎提 Issue。搭配 [Virtual Library](https://github.com/TheOne-668/virtual-library) 食用更佳。
