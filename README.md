# 🖤 MpTtdLink · TTD 联动

![Version](https://img.shields.io/badge/version-2.5.13-d4af37) ![MoviePilot](https://img.shields.io/badge/MoviePilot-%3E%3D3.1.8-1c1c1e) ![Platform](https://img.shields.io/badge/platform-Docker-1c1c1e)

> 联动 MoviePilot 与 TgtoDrive（TTD）订阅：自动建订阅、补搜缺集、回写已入库。

## ✨ 功能

- 🔗 **订阅联动**：MP 新增订阅自动同步到 TTD，删除/完成自动清理联动
- 🖼️ **海报墙**：联动作品海报墙一览，缺集角标、入库状态一目了然
- 🧩 **缺集补全**：按季/集核对缺口，自动补搜，积分只花在真缺集上
- 🧼 **智能洗版**：片源 → 动态范围 → 分辨率 → 高码 → 单集大小，同档积分最少、免费优先
- ✅ **入库回写**：文件整理进 Emby 媒体库后回写状态，已完结电影洗版到期自动取消订阅
- 📲 **Telegram 通知**：入库/联动通知带海报

## 📦 安装

MoviePilot 插件市场添加本仓库后安装「TTD 联动」，或手动将 `plugins.v3/mpttdlink/` 放入 MP 插件目录。

> ⚠️ 本项目是**一对**：MP 侧插件（本目录）+ TTD 侧工具箱插件（[`ttd-toolbox/`](ttd-toolbox/)）。只装 MP 侧会缺 TTD 媒体订阅定时到期检查、缺集对账与 Re0 按缺集解锁，请按 [`ttd-toolbox/README.md`](ttd-toolbox/README.md) 一并导入 TgtoDrive 工具箱并建定时计划。

## ⚙️ 配置

| 配置项 | 说明 |
|---|---|
| TTD 地址 | TgtoDrive 服务地址，如 `http://127.0.0.1:12366` |
| TTD 令牌 | TgtoDrive 访问令牌 |
| Emby 地址 | 浏览器可达的 Emby 主机名/IP（详情页跳转用） |
| 洗版规则 | 选片优先级、积分上限等，见插件配置页 |

## 🛠️ 开发

前端 Vue 源码在 `plugins.v3/mpttdlink/frontend/`，构建产物在 `dist/assets/`（联邦模块 remoteEntry）。

## 📄 说明

个人自用插件开源分享，问题欢迎提 Issue。搭配 [Virtual Library](https://github.com/TheOne-668/virtual-library) 食用更佳。
