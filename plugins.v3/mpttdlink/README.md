# MpTtdLink 插件（MP-TTD联动）前端工程（可维护源码）

**MpTtdLink 插件（MP-TTD联动）**（MoviePilot × TgtoDrive 联动，插件 ID 不变）的前端部分，与 TTD 侧 **ttd-toolbox（MP-TTD联动工具箱）** 成对使用。

> 现行口径（2026-12-20）：MP 侧 **v2.6.0**、TTD 侧 **v2.4.1**、订阅助手自用版 **v1.1.0**；后端已重构为模块化包（`core/`、`db/`、`ledger/`、`wash/`、`scoring/`、`funnel/`、`gateway/`、`verifier/`、`notify/`），前端完整 Vue 源码在 `frontend/src`（Vue/Vite 工程），构建产物同步到插件根 `dist/`（served）。所有私服/路径均已通用化，支持在 `Config.vue` 中自由自定义，开箱即用。

---

## 前端工程（Vue 源码）

前端是完整的 **Vue 3 + Vuetify 3 + Vite + Module Federation** 工程，
源码在 `frontend/src`，改界面改这里，不要手改构建产物：

- `frontend/src/AppPage.vue` —— 顶层容器（控制台主页）
- `frontend/src/Page.vue` / `frontend/src/Config.vue` —— 联邦暴露的 Page / Config
- `frontend/src/components/` —— RecordsCard（转存记录）、PosterWall（海报墙）、
  GapfillCard（一键补全）、PlanCard、ShowDetail、WashCard、LogCard 等组件
- `frontend/src/api/`、`frontend/src/utils/`、`frontend/src/styles/` —— 接口、工具与样式
- `frontend/vite.config.js` / `frontend/package.json` —— 构建配置（`npm run build`）

构建产物在 `frontend/dist/assets/`，部署时整套同步到插件根 `dist/assets/`
（MP 实际 served 的是插件根 `dist/`，不是 `frontend/dist/`），并同步宿主与
容器两处副本。产物文件名带内容哈希（如
`__federation_expose_AppPage-<hash>.js` / `.css`、`remoteEntry.js`），
改名/升版必须整套文件一起同步，部署后核对 served 的
`remoteEntry.js` 引用的 expose JS/CSS 真实存在且三处 md5 一致。

> 历史注记：早期版本曾无 `.vue` 源码、靠「产物即源码」手改构建产物维护，
> 该阶段已结束；旧文档中的 v221/v222 chunk、组件别名后缀（`ref$3` 等）
> 与 `scripts/deploy.sh` 流程均已过时，不要再按那套操作。

---

## 后端（Python）说明

插件后端由入口 `__init__.py` 与 9 个职责清晰的子包组成（`core/`、`db/`、`ledger/`、`wash/`、`scoring/`、`funnel/`、`gateway/`、`verifier/`、`notify/`）。
当前版本 `2.6.0`（与 `package.v3.json` 的 `version` 对碰，单测守卫）。**前端与后端分离**：
- 改界面 → 只动 `frontend/src/`，构建同步 dist 后不用重启 MP
- 改接口/数据 → 改 `__init__.py`，**必须重启 `moviepilot-v3` 容器**

后端本地副本：`__init__.py`（仓库根）

后端部署（**会重启 MP，请先确认没有人在看片**）：

```bash
python3 scripts/deploy_backend.py --stage upload    # 分块上传 + md5 校验
python3 scripts/deploy_backend.py --stage install   # 备份 + 三处同步（源码库/宿主/容器）+ 清 __pycache__
python3 scripts/deploy_backend.py --stage restart   # 重启 moviepilot-v3
```

---

## 回归测试（2026-12-09 新增）

项目此前**没有任何自动化测试**（`archive/TEST_PLAN.md` 是 v1.0.0 时代的手工步骤）。

```bash
cd tests && python3 -m unittest discover -s . -p 'test_*.py' -v
node tests/test_config_save_receipt.mjs
node tests/test_ttd_deeplink_host_2516.mjs
cd ttd-toolbox/tests && python3 -m unittest discover -s . -p 'test_*.py' -v
```

版本断言一律与 `package.v3.json`（MP 侧）/ `ttd-toolbox/plugin.json`
（TTD 侧）的 `version` 对碰，不硬编码版本号；升版只改源头两处。
v2.5.27 全量：MP 侧 198 条（FAIL 0 / ERROR 0 / SKIP 3，3 条为无
`__init__.py.orig` 的串行 A/B 比对）、ttd-toolbox 58 条全过、
`.mjs` 两文件全过。

| 文件 | 覆盖 |
| --- | --- |
| `test_static_invariants.py` | 无裸 except、无静默吞异常、无 print、接口全鉴权、无硬编码凭据、版本号一致、关键键严格读取、账本批量实现未被改回 |
| `test_pure_logic.py` | 纯函数：集数区间、理由简写、时间解析、媒体类型归一 |
| `test_concurrency.py` | 并发不丢更新：`_mutate_data` / `gapfill_set_choice` / `links` / `processed_keys`；读库失败不得当空数据 |
| `test_ledger_batching.py` | 账本读写次数与条目数脱钩（性能修复守卫） |
| `live_smoke.sh` | 线上只读接口冒烟（9 项），在 NAS 上执行 |

`live_smoke.sh` 用法：在 NAS 上 `sh live_smoke.sh`（令牌只在脚本内部取用，不打印）。

⚠️ 改后端有历史教训：**停 MP → 改库 → 启 MP**，否则运行时会把内存状态写回覆盖改动。

---

## 改动历史

见 `changes/` 目录，每个 `.patch` 是一次改动的完整 diff。

| 日期 | 补丁 | 内容 |
| --- | --- | --- |
| 2026-12-08 | `v221-filterbar-and-table.patch` | 筛选栏「来源」独立成第二行并按渠道精准对齐；剧名/原因列居中；来源列仅 Re0 保留金色 |
| 2026-12-08 v2.2.3-v2.2.6 | (后续改动未单独存档 patch) | 站点顺序API、码率标记、查看全部、115网盘渠道、扣积分归来源、过滤详情、两列对齐等 |

---

## 给下一个 agent 的建议

1. **改之前先备份**（源码库 `backup-<旧版>-pre<新版>-<时间戳>/`）。
2. **改界面改 `frontend/src` 的 Vue 源码**，构建后整套产物同步插件根
   `dist/` + 宿主 + 容器，核对 served `remoteEntry.js` / expose / CSS
   三处 md5 一致；不要手改构建产物。
3. **改后端跑全量测试**（MP 侧 + ttd-toolbox + `.mjs`），版本断言与
   `package.v3.json` 对碰，不要硬编码。
4. **不要声称"已生效"除非用户真机确认** —— 前端改动无法服务端验证。
5. 两台 NAS / 两套 TTD 不要混淆：本插件部署在绿联 MP，TTD 侧工具箱
   在绿联 TTD；飞牛是 Quark TTD，与本项目无关。

---

## 🔴🔴 头号大坑：容器内外是两份独立文件（2026-12-08 实际踩过）

**MP 实际服务的是容器内 `/app/app/plugins/mpttdlink/`，不是宿主 `/config/local-plugins/`！**

```
宿主 /volume2/docker/moviepilot/config/local-plugins/MpTtdLink/plugins.v3/mpttdlink/
容器 /app/app/plugins/mpttdlink/        ← MP 真正加载这个（必须 docker cp 写进去）
```

只改宿主那份 → **刷新完全没效果、版本号都不变**。
（踩坑现场：宿主 md5 已是新的 `0c78151d...`，容器内还是旧的 `c871a668...`，
用户反馈"刷新没效果，没看到版本号有变动"。）

### 正确部署（必须两处都写）

```bash
# 1. 先写宿主
cp <新文件> /volume2/docker/moviepilot/config/local-plugins/MpTtdLink/plugins.v3/mpttdlink/dist/assets/<文件名>

# 2. 再 docker cp 推进容器
docker cp <新文件> moviepilot-v3:/app/app/plugins/mpttdlink/dist/assets/<文件名>
```

后端 `__init__.py` 同理，两处都要覆盖，然后 `docker restart moviepilot-v3`。

### 验证是否真生效（md5 必须与本地一致）

```bash
docker exec moviepilot-v3 md5sum /app/app/plugins/mpttdlink/dist/assets/AppPage.vue_vue_type_style_index_0_lang-v221.js
docker exec moviepilot-v3 md5sum /app/app/plugins/mpttdlink/__init__.py
# 后端还要看日志确认加载版本
docker logs moviepilot-v3 --since 90s 2>&1 | grep -i mpttdlink | head -5
```

### 版本号约定

页面标题栏的版本号来自**后端** `plugin_version`（`api_snapshot` 会写进 `snap["version"]`）。
所以**改了前端也建议升版本号**（如 2.2.1 → 2.2.2），这样用户刷新后能一眼确认是否生效，
避免"改了但看不出有没有生效"的困惑。

升级步骤：
1. 改本地 `__init__.py` 的 `plugin_version`
2. 改 `package.v3.json` 的 `"version"`
3. 覆盖宿主 + 容器两处 `__init__.py`
4. 清两处 `__pycache__`
5. `docker restart moviepilot-v3`，等约 55 秒
6. 查日志确认 `加载插件：MpTtdLink 版本：X.X.X`

---

## 🔴 三级缓存机制（改前端必读，2026-12-08 踩坑总结）

改前端后「刷新没效果 / 组件加载失败」，几乎都是缓存导致。MP 有**三层缓存**：

### 第 1 层：浏览器 HTTP 缓存
- 文件**内容变了但文件名不变** → 浏览器直接吃缓存
- ✅ 破法：改资源文件名后缀（`v221` → `v222`），并同步改 `remoteEntry.js` 和 expose 文件的 import 路径

### 第 2 层：MP 服务端 bundle_hash（App 端磁盘缓存失效用）
- `/api/v1/plugin/remotes` 接口返回 `bundle_hash = sha256(remoteEntry.js)[:12]`
- 源码在容器 `/app/app/runtime/extensions/plugin/projection.py:_remote_bundle_hash()`
- 服务端读的是**容器内** `/app/app/plugins/mpttdlink/dist/assets/remoteEntry.js`
- ✅ 破法：改 remoteEntry.js 内容即可（hash 会自动变）；接口 URL 还会带 `?v=<plugin_version>`

### 第 3 层：浏览器/App 端联邦模块缓存（最顽固）
- App 客户端按 bundle_hash 缓存了联邦模块清单，里面记着**旧的哈希文件名**
  （如 `__federation_expose_AppPage-DPuU6WOq.js`，服务器上根本不存在这个文件）
- 表现：日志里看到 `GET .../DPuU6WOq.js → 404 Not Found`，插件页显示「组件加载失败」
- ✅ 破法：**用无痕/隐私窗口打开**（全新缓存空间），或清站点数据
- ⚠️ 普通 Cmd+Shift+R **不一定能清掉这层**

### 排查命令

```bash
# 看服务端当前 hash 和版本（应与你改的一致）
curl -s 'http://127.0.0.1:3000/api/v1/plugin/remotes?token=<mp_token>' | python3 -m json.tool | grep -A6 mpttdlink

# 容器内 remoteEntry 的 hash（必须和上面对上）
docker exec moviepilot-v3 sha256sum /app/app/plugins/mpttdlink/dist/assets/remoteEntry.js | cut -c1-12

# 看客户端实际请求的文件名（是不是还在请求旧哈希文件）
docker logs moviepilot-v3 --since 5m 2>&1 | grep '<NAS_IP>' | grep 'mpttdlink/dist/assets' | tail -20
```

### 本次采纳的方案

资源文件名从 `v221` 改为 `v222`（共 8 个文件：主 JS×2、CSS×2、expose×2、remoteEntry、index），
后端版本 `2.2.1` → `2.2.2`。两级 hash 都变了，第 3 层需用户无痕窗口绕开。

---

## 🔴 每次改动必须同步升版本号（2026-12-08 老大明确要求）

用户靠**标题栏版本号**判断改动是否生效。以前改前端不升版本，用户刷新后看不出变化、
反复怀疑"没生效"，浪费大量时间排查缓存。

### 硬性约定

**任何改动（前端或后端）都必须升版本号**，哪怕只改一行 CSS：
- `2.2.2` → `2.2.3` → `2.2.4` …
- 改 `__init__.py` 的 `plugin_version`
- 改 `package.v3.json` 的 `"version"`
- 覆盖宿主 + 容器两处 `__init__.py`、清 `__pycache__`
- `docker restart moviepilot-v3`
- 查日志确认 `加载插件：MpTtdLink 版本：X`

### 附带好处

`/api/v1/plugin/remotes` 返回的 URL 带 `?v=<版本号>`，版本号变了 → 缓存键变了 →
顺带破掉一部分浏览器缓存问题（但联邦模块缓存仍需无痕窗口或兼容别名，见上一节）。

## 备份与恢复（2026-12-13）

每日自动备份（约 04:51，Muse 定时任务 mpttdlink-daily-backup）：
脚本 `/volume2/docker/源码库/mpttdlink-backups/backup-mpttdlink.sh`，
备份代码+配置+plugindata 到 `mpttdlink-backups/auto/`，保留最近 14 份。
误删插件恢复步骤见备份包内 RESTORE.md 与 frontend/REBUILD.md §66。
