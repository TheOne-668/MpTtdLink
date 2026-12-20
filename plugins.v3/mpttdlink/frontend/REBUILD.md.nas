# MpTtdLink 前端源码重建 — REBUILD.md（第一阶段）

> 状态：**构建通过；等价核对 14 项通过，0 项未通过，6 项待核对 → 阻塞项 B-1 已修复（2026-12-10），第一阶段阻塞清零，待核对项 T-1～T-5 及 §8 第 20 项仍待 parent 决定/实测。**
> 验收：2026-12-10（第一阶段验收专人）。线上当前版本 2.3.54 / chunk v252 正在运行，本次验收未动线上、未部署、未重启、未调任何写接口。B-1 修复：2026-12-10（第一阶段修复专人），只改 `RecordsCard.vue` 一处样式块，未动线上。

## 1. 结论

- **构建：通过。** 本地副本 `npm run build` 三次均通过（3.31s / 2.65s / 4.08s，第三次为 B-1 修复后重建），产物可复现。
- **等价核对：14 项通过，0 项未通过，6 项待核对。** 阻塞项 B-1（RecordsCard 样式块与备份 v252 的值不一致）已于 2026-12-10 修复：`RecordsCard.vue` 样式块按备份 `AppPage-v252.css:399–475` 逐字改回，重建后 CSS 规则级 diff 归零（仅剩 §6.3 两处已解释的非 B-1 差异）。
- **切流仍需 parent 决定 + T-3 运行时实测。** B-1 已修、CSS 规则级 diff 已归零，但本次仍未部署、未做浏览器实测（见 T-3），不要直接以当前产物替换线上 2.3.54。

## 2. 构建

环境：node v24.22.1、npm 10.9.4。只在本地副本构建，**不要在 NAS 上跑 npm**。

```sh
cd ~/workspace/mpttdlink-rebuild/frontend # 本地副本，与 NAS md5 一致（抽查 6 文件全一致，见 §7）
npm install # 已装可跳过；node_modules 已在
npm run build # 输出到 dist/assets/（平铺，remoteEntry.js 也在其中）
```

构建日志关键行（两次一致）：

```text
vite v5.4.21 building for production...
✓ 86 modules transformed.
dist/assets/index.html 0.51 kB
dist/assets/__federation_expose_AppPage-DJx1qFQn.css 25.37 kB
dist/assets/__federation_expose_Page-CoqM4Ws3.js 0.71 kB
dist/assets/index-VuiaI6cH.js 2.45 kB
dist/assets/remoteEntry.js 3.96 kB
dist/assets/__federation_fn_import-JrT3xvdd.js 13.71 kB
dist/assets/__federation_expose_Config-BoJQLHT_.js 19.78 kB
dist/assets/__federation_expose_AppPage-CehCg-sU.js 349.74 kB
✓ built in 3.31s
```

### 产物清单（2026-12-10 验收构建，构建 2 与构建 1 完全一致）

| 产物 | 字节 | md5 |
|---|---|---|
| `__federation_expose_AppPage-CehCg-sU.js` | 371324 | `233a28027fad2a9285943fc264c617b4` |
| `__federation_expose_AppPage-DJx1qFQn.css` | 27920 | `24157e45fae852be21b82a185d68f7ee` |
| `__federation_expose_Config-BoJQLHT_.js` | 21755 | `515f85edca06b25532a14a1d87773712` |
| `__federation_expose_Page-CoqM4Ws3.js` | 709 | `c6e2a1937f4d69dc61174b7023fefa46` |
| `__federation_fn_import-JrT3xvdd.js` | 13711 | `a900e9562927c6ccd612a6ad5c7d0171`（与备份**逐字节相同**，文件名也相同） |
| `index-VuiaI6cH.js`（仅调试入口） | 2830 | `b2a34e7196744d8e49eae9af0c4b85ee` |
| `index.html` | 514 | `f6cb1253febcc7b7ace835daf44bd709` |
| `remoteEntry.js` | 3959 | `ce1d43b84900ad2b26af69623fd7decc` |

### 产物清单（2026-12-10 B-1 修复后重建，`npm run build` 4.08s）

只改了 `RecordsCard.vue` 一处样式块，CSS 产物变化，JS 主 chunk 逐字节不变（md5 与验收构建相同 `233a2802…`）；Page / index / remoteEntry 仅因 chunk 文件名哈希变化而变（内容除引用的文件名外不变）。

| 产物 | 字节 | md5 |
|---|---|---|
| `__federation_expose_AppPage-BKTT4mxy.js` | 371324 | `233a28027fad2a9285943fc264c617b4`（与验收构建**逐字节相同**） |
| `__federation_expose_AppPage-Bcq-BjEq.css` | 28346 | `39af39a945a32476e4d328f5494943a8`（修复前 27920，+426 B，恢复的完整规则所致） |
| `__federation_expose_Config-BoJQLHT_.js` | 21755 | `515f85edca06b25532a14a1d87773712`（不变） |
| `__federation_expose_Page-CfT9Vdzs.js` | 709 | `f556755ba5a58014445551b17f2073cb`（仅引用的 chunk 文件名变） |
| `__federation_fn_import-JrT3xvdd.js` | 13711 | `a900e9562927c6ccd612a6ad5c7d0171`（与备份**逐字节相同**，不变） |
| `index-ts88gsvS.js`（仅调试入口） | 2830 | `8c204b0f31c1db02aa5e99dbb67809eb`（仅引用的 chunk 文件名变） |
| `index.html` | 514 | `0bec67cb861cfe3e31e6a7fd3512d303`（仅引用的 index 文件名变） |
| `remoteEntry.js` | 3959 | `9f7825af73e666213b75679fbd5f86f9`（仅引用的 chunk 文件名变） |

```text
vite v5.4.21 building for production...
✓ 86 modules transformed.
dist/assets/index.html                                  0.51 kB
dist/assets/__federation_expose_AppPage-Bcq-BjEq.css   25.80 kB
dist/assets/__federation_expose_Page-CfT9Vdzs.js        0.71 kB
dist/assets/index-ts88gsvS.js                           2.45 kB
dist/assets/remoteEntry.js                              3.96 kB
dist/assets/__federation_fn_import-JrT3xvdd.js         13.71 kB
dist/assets/__federation_expose_Config-BoJQLHT_.js     19.78 kB
dist/assets/__federation_expose_AppPage-BKTT4mxy.js   349.74 kB
✓ built in 4.08s
```

## 3. 工程结构

源码库：绿联 NAS `/volume2/docker/源码库/mpttdlink/frontend/`；本地副本 `~/workspace/mpttdlink-rebuild/frontend/`（构建用本地副本）。

| 文件 | 行数 | 来源 |
|---|---|---|
| `package.json`（vue 3.5.47、vuetify 3.13.8、vite 5.4.21、@originjs/vite-plugin-federation 1.4.1、@mdi/font 7.4.47） | — | 骨架 |
| `vite.config.js`（name MpTtdLink、filename remoteEntry.js、exposes./AppPage、./Page、./Config、shared vue/vuetify 单例 import:false generate:false、outDir dist/assets、minify:false、cssMinify:false） | — | 骨架 |
| `src/AppPage.vue` | 1401 | 反推自备份主文件 4929–6530 行 |
| `src/Config.vue` | 291 | 反推自 `__federation_expose_Config-96iMKgL1.js` |
| `src/Page.vue` | 20 | 薄 wrapper（见 §6 偏离 1） |
| `src/main.js` | 26 | 调试入口（对应旧 `index-CSBxN_tX.js`，非线上路径） |
| `src/components/KpiBox.vue` / `StatusTile.vue` | 87 / 63 | 反推 |
| `src/components/PosterWall.vue` / `RecordsCard.vue` / `ShowDetail.vue` | 416 / 747 / 735 | 反推（RecordsCard 修复 B-1 后 729→747 行） |
| `src/components/GapfillCard.vue` / `LogCard.vue` | 1272 / 227 | 反推 |
| `src/api/client.js`（`createApi`、`unwrap`，`DEFAULT_TIMEOUT_MS=60000`） | 56 | 反推 |
| `src/utils/helpers.js`（共享纯函数，见 MAP.md §3） | 370 | 反推 |
| `src/styles/theme.css`（`--mpt-*` 令牌，109 行） | 109 | 反推自备份 CSS 477–578 行；由 AppPage.vue `<script>` 顶部第一行 import（不能只走 main.js，main.js 只进调试入口） |
| `src/MAP.md` | 226 | 还原对照图（分界行号、props/方法、推断点、未解决点） |
| `index.html`、`jsconfig.json`、`.gitignore` | — | 骨架 |

备份（只读，绝不动）：`/volume2/docker/源码库/mpttdlink/backup-2.3.54`。对照基准：主文件 `src/assets/AppPage.vue_vue_type_style_index_0_lang-v252.js`（6530 行、359000 B）、`dist/assets/AppPage-v252.css`（863 行、26293 B）、`dist/assets/remoteEntry.js`（3909 B）、`__federation_expose_AppPage-v252.js`（117 B stub）、`__federation_expose_Page-v252.js`（892 B）、`__federation_expose_Config-96iMKgL1.js`（23464 B）、`__federation_fn_import-JrT3xvdd.js`（13711 B）。

## 4. 如何部署（第一阶段完成后才可执行，本次未部署）

沿用四处同步，产物平铺在 `dist/assets/`：

1. 源码库 `…/mpttdlink/dist/assets/`（新：构建产物放这里，原手动 vXXX 目录结构退役）；
2. 宿主插件根 `…/moviepilot/config/local-plugins/MpTtdLink/plugins.v3/mpttdlink/dist/assets/`；
3. 宿主 `frontend/assets/`；
4. 容器 `/app/app/plugins/mpttdlink/dist/assets/`。

四处同步后逐处核对 md5；`get_render_mode` 保持 `dist/assets` 不变。

**命名已改：手动 vXXX 版本化命名退役，改由构建 content-hash 破缓存。** 文件名一变即破浏览器 HTTP 缓存；remoteEntry.js 内容变化也会改变 MP 服务端的 bundle_hash（sha256(remoteEntry.js)[:12]）。部署时不再手工改名、不用再整套新建 chunk + expose + CSS + remoteEntry（2.3.43 曾因此漏文件导致组件加载错误）。注意：重建产物**没有 `.mjs` 孪生文件**（备份有 `AppPage.vue_vue_type_style_index_0_lang-v252.mjs`，359000 B），但 remoteEntry 与各 expose 文件均无任何 `.mjs` 引用，该孪生文件是未被引用的死文件，不影响加载；四处同步时旧 `.mjs` 可留可清，留着不影响。

回滚：删 `get_render_mode` 即回 JSON 模式；或用 `backup-2.3.54` 恢复 2.3.54/v252 全套。

## 5. 等价核对结果（构建产物 vs 备份 v252）

核对方法：备份 v252 文件只读复制到本地 `/tmp/v252/` 后逐项比对（remoteEntry 全文 diff、CSS 规则级解析 diff、函数/文案 grep 计数、resolveComponent 清单、md5）。

### 5.1 通过项

| # | 核对项 | 结论 |
|---|---|---|
| 1 | 入口与暴露名 | 通过。remoteEntry moduleMap 三项 `./AppPage`、`./Page`、`./Config` 与备份一致；AppPage/Page 带 CSS 引用、Config 无 CSS，与备份一致；`css__MpTtdLink__` 键一致；无未替换占位符 `${__federation_expose_./Page}`。 |
| 2 | `__federation_fn_import` | 通过。**md5 与备份逐字节相同**（`a900e956…`），文件名也相同（`JrT3xvdd`）；`moduleMap = {}`。 |
| 3 | 联邦共享 | 通过。无 `__federation_shared_*.js` 死文件；AppPage chunk 只有 `importShared('vue')`（15 次，另 1 次为 import 声明本身），无本地 vue/vuetify 副本。 |
| 4 | 关键函数 | 通过。`createApi`、`unwrap`、`safeStr`、`packTtdPoints` / `packTtdPointsText` / `packTtdPointsGold`、`ttdDetailLines`、`mpDetailLines`、`extractReleaseGroup` / `extractMpReleaseGroup`、`groupChoice` / `choiceOf` / `normChoice` / `setGroupChoice` / `setChoice`、helpers 全部 20 个共享函数（MAP.md §3）、各组件 load/do* 方法均在。计数 ±1 的差额已定位：源码注释里提到函数名、或 setup 返回值清单多列一次，均非行为差（见 §6.3）。 |
| 5 | 中文文案 | 通过。抽查 26 处（按钮、提示、规则标题等）全部在；14 条联动规则标题与备份逐字一致；`+1` 的差额均为源码注释里多提一次。 |
| 6 | Config expose | 通过。`ttd_base` / `emby_server` / `ledger_reconcile_interval` / `ledger_fallback`、`clampStartEpBack`、`findEmbyItems`、`loadEmbyOptions`、`sameConfigValue`、`verifySavedConfig`、`onSave`、`plugin/form/`、`http://172.19.0.1:12366`、`TheOne（New）` 计数全一致；备份 Config 的字符串字面量集合无一缺失。-1709 B（-7.3%）是编译器输出格式差（见 §6.4）。 |
| 7 | Page expose | 通过。props（api/pluginId/sourcePluginId）与 render（`createBlock(AppPage, …, 8, ["api","plugin-id","source-plugin-id"])`）与备份语义一致。 |
| 8 | CSS 令牌 | 通过。构建产物 CSS 含 `:root` 定义（第 14 行起，来自 theme.css）；`--mpt-*` 令牌名 44/44 与备份完全一致，无缺失、无多余。 |
| 9 | CSS 规则 | 通过（B-1 已修复）。规则级解析比对（逗号选择器组拆分后计数）：备份 173 条、重建 177 条；RecordsCard 相关规则 diff 归零（备份侧 0 条、重建侧 0 条）；仅剩 `.poster-badge-br` 多一个 color 与 `.flow-desk/.flow-mob`（见 §6.3），与修复前一致、无新增 diff。+2 条来自 B-1 修复本身：`.rec-table td, th` 由 1 个选择器恢复为 2 个、`.rec-table.v-table` 选择器恢复（+1）。480px 媒体查询块、日志区、快捷配置、海报墙、详情页、KpiBox/StatusTile/GapfillCard scoped 样式均一致。 |
| 10 | Vuetify 组件 | 通过。模板用到的 18 种 Vuetify 组件（v-btn/v-card/v-table/v-chip/v-tooltip/v-icon/v-alert/v-row/v-col/v-spacer/v-text-field/v-select/v-switch/v-divider/v-progress-linear/v-progress-circular/v-card-text/v-card-title）在备份里全部有解析或实例化；重建 chunk 的解析清单与之对应（差额只在备份的 3 处死解析，见 §6.3）。 |
| 11 | 调试入口 index | 通过且更正。备份 `index-CSBxN_tX.js` 引用的是已过期的 v231 chunk 文件（`AppPage.vue_vue_type_style_index_0_lang-6cToC0Jp231.js`）；重建 `index-VuiaI6cH.js` 引用当前 expose chunk。+1180 B 主要是 main.js 保留的中文注释。 |
| 12 | 推断还原点已落地 | 通过（逐条见 §6.1）。VNodes 在 GapfillCard 6 处、AppPage 3 处均已使用；KpiBox 未传 pct；RecordsCard 未传 api；Config switch 只声明不 emit。 |
| 13 | 正则笔误已修 | 通过。GapfillCard.vue:783 已按备份原文（v252 主文件第 3688 行）为 `/]{2,30}字幕组)】/`；全工程 40 处正则字面量与备份逐字一致（反推专人已扫）。 |

### 5.2 未通过项（阻塞）—— 已修复，见下方修复记录

**B-1 — RecordsCard 样式块与备份 v252 不一致（`src/components/RecordsCard.vue:665–728` 的 `<style>`，自称“照原样保留”，实际值不同）。【2026-12-10 已修复 ✅】**

备份依据：`AppPage-v252.css:399–476`。逐项差异（备份值 → 重建值）：

| 选择器 | 差异 |
|---|---|
| `.fold-box` | 丢 `width: 100%` |
| `.fold-summary` | `padding 11px→10px 16px`、`font-size 14.5px→14px`、`color var(--mpt-gold)→var(--mpt-text-1)`；丢 `display:flex` / `align-items` / `justify-content:space-between` / `gap:8px` / `background:var(--mpt-w-002)` / `outline:none` / `transition:background 0.16s ease` |
| `.fold-summary:hover` | `background var(--mpt-w-0045)→var(--mpt-w-003)` |
| `.rec-table-box` | `margin-top 14px→12px`；丢 `width: 100%` |
| `.rec-table-summary` | 同 `.fold-summary` 的 padding/字号/颜色/背景/flex/transition 全部改动（`background var(--mpt-w-0022)` 被丢） |
| `.rec-table-summary:hover` | `background var(--mpt-w-0045)→var(--mpt-w-003)` |
| `.rec-table` | 丢 `font-size: 13px` |
| `.rec-table.v-table,.rec-table.v-table__wrapper` | 备份两者均为 `background: transparent`；重建只剩 `.v-table__wrapper` 且改成 `transparent!important`，丢 `.rec-table.v-table` |
| `.rec-table thead th` | 备份 `color:var(--mpt-text-3); background:var(--mpt-w-0018)`；重建 `font-weight:600; color:var(--mpt-text-2)`（背景被丢、颜色变了） |
| `.rec-table tbody tr:hover` | `background var(--mpt-w-0025)→var(--mpt-w-003)` |
| `.rec-table td, th` | 备份两者 `white-space:nowrap; overflow:hidden; text-overflow:ellipsis`；重建只剩 `.rec-table th { font-size:12.5px; color:var(--mpt-text-2)}`（截断省略被丢） |

影响：转存记录折叠横条失去金色标题 + tinted 背景 + flex 布局，行高/字号变小；总表失去 13px 字号与单元格省略截断，表头失去底色。**这是真实视觉差异。** 已排除其他来源：备份里更早的 CSS 版本（v222/v231/CaMI2xTb）同样是 11px/14.5px/金色，重建的值不是抄了旧版。

修复方法（机械、无需决策）：把 `RecordsCard.vue:665–728` 的 `<style>` 块按备份 `AppPage-v252.css:399–476` 逐字改回（827–838 窄屏规则已在，无需动）；改完重建，复验规则级 CSS diff：除 `.flow-desk/.flow-mob`（见 §6.3）与 `.poster-badge-br` 多一个 color（见 §6.3）外应归零。

#### B-1 修复记录（2026-12-10，第一阶段修复专人）

- **修复方法：** 机械逐字改回。从 NAS 备份只读取 `AppPage-v252.css:399–475` 原文（77 行，md5 `e1424dad67cc9ee53734119906e26793`），替换 `RecordsCard.vue` 第 667–725 行（旧 59 行）；第 665 行 `<style>`、第 666 行注释、第 726–728 行窄屏规则（`.rec-reason-full` / `.mpt-latest-t2`，备份 808–809 行）与 `</style>` 均未动。替换后该块与备份原文逐字节一致（`diff` 无输出）。文件 729→747 行（+18 行净增）。
- **改动范围：** 仅 `src/components/RecordsCard.vue` 一个文件、仅样式块内 11 组选择器（差异清单见上表，逐规则已复核：`.fold-box` 补 `width:100%`；`.fold-summary` / `.rec-table-summary` 恢复 11px padding、14.5px、 `--mpt-gold`、tinted 背景、flex 布局与 transition；hover 背景恢复 `--mpt-w-0045`；`.rec-table-box` margin-top 恢复 14px + `width:100%`；`.rec-table` 恢复 `font-size:13px`；`.rec-table.v-table` 选择器与 `transparent`（去 `!important`）恢复；表头恢复 `color:var(--mpt-text-3)` + `background:var(--mpt-w-0018)`；行 hover 恢复 `--mpt-w-0025`；`td/th` 省略截断恢复）。未碰该文件其他行，未碰其他文件，未做第二阶段优化。
- **构建：** 本地 `npm run build` 通过，4.08s（见 §2 修复后产物清单）。JS 主 chunk md5 与修复前完全相同，证明改动只影响 CSS。
- **复验（CSS 规则级 diff，2026-12-10）：** 备份 `AppPage-v252.css`（本地副本 md5 `bd091f0c…`，与 NAS 一致）vs 重建 `__federation_expose_AppPage-Bcq-BjEq.css`，规则级解析比对（去注释、去 `[data-v-*]` 后缀、声明排序后比对；逗号选择器组拆分计数：备份 173 条、重建 177 条）。**RecordsCard 相关规则 diff 归零**（备份侧 0 条、重建侧 0 条）；**无新增 diff**——仅剩修复前已知的两处：① `.poster-badge-br` 重建多一个 `color: rgba(248,250,252,0.92)`（§6.3，内联样式优先、无视觉影响）；② `.flow-desk/.flow-mob`（顶层 + `@media (max-width:960px)`，备份里在 JS 内联 `<style>` 中、§6.1 第 4 条）。重建 177 条较修复前 175 条 +2，全部来自 B-1 修复本身（`.rec-table td, th` 与 `.rec-table.v-table` 选择器恢复）。
- **NAS 同步：** 修复后的 `RecordsCard.vue` 已同步到 NAS `/volume2/docker/源码库/mpttdlink/frontend/src/components/RecordsCard.vue`（base64 stdin 传），核对一致：本地与 NAS md5 均为 `79c6317c663135a5cf21d6fbe6054e06`，行数均为 747。未动 backup-2.3.54、未动线上、未重启、未调写接口。

### 5.3 待核对项

| # | 待核对 | 现状 |
|---|---|---|
| T-1 | AppPage flowCard 步骤卡片多一个 `flex:1`（MAP §6.2） | 源码 `AppPage.vue:975–977` 有 `TODO-verify` 注释；块级上下堆叠布局中无视觉差异，但移动端流程图外观需实测截图确认。 |
| T-2 | “在追已播进度”KpiBox 的 pct 清单残留（MAP §6.3） | 已按备份行为还原（不传 `:pct`，无进度条，`AppPage.vue:84`）；若源码本应传 `:pct="actPct"`，会多一条进度条，需 parent 另行决定。 |
| T-3 | 运行时实测 | 本次只做静态等价核对 + 构建，未做浏览器实测（云端浏览器打不开内网 MP，且本次不部署）。切流前需在宿主环境实测：页面加载、快照、候选表、悬浮窗、执行补全全链路。 |
| T-4 | `v-divider` / `v-card-actions` / `v-switch` 死解析的来源 | 备份里三处只解析、从不实例化（见 §6.3），重建未引入；运行时无差异，但原始模板里它们的位置未定位。 |
| T-5 | `levelColor` 等死代码是否要在第二阶段清理 | 源码保留、产物已 tree-shake 掉（见 §6.3）；第一阶段照原样保留，第二阶段再定。 |

## 6. 已知差异、推断还原点与偏离判断

### 6.1 推断还原点（MAP.md §6，共 11 条，均已落地）

1. **VNode 数组用 VNodes 承载**（GapfillCard、AppPage）：已用极小渲染组件 `VNodes`（props.nodes → 返回该数组），6 + 3 处；新 Vite 构建按模板重新生成 patchFlag，不手写 patchFlag，规避 AGENTS.md 的 `[object Object]` 教训。
2. **AppPage flowCard 复用 flowStepCard**：多一个 `flex:1`，见 T-1。
3. **“在追已播进度”KpiBox 无 pct**：照原样不传，见 T-2。
4. **联动规则 `<details>` 里的 `<style>` 移入 AppPage 全局样式**：`.flow-desk/.flow-mob` 两条规则与 960px 切换均已在构建产物 CSS 中；备份是 render 里输出的 `<style>` 元素（主文件里 `flow-desk` 出现 4 次），渲染效果相同。
5. **RecordsCard 未传 api**：`AppPage.vue:138` 只传 `:snapshot` 与 `:on-show`；其 `onMounted` 的 `/site_order` 调用抛错被 try/catch 吞掉，照原样保留。
6. **Config `switch` emit**：`defineEmits(['save','close','switch'])`（`Config.vue:146`），实际只 emit `save` / `close`，照原样保留。
7. **LogCard `levelColor` / `expandedIdx`**：源码保留（`LogCard.vue:136`），产物已被 tree-shake（见 §6.3）。
8. **GapfillCard `mpDetailText` / `ttdDetailText`**：源码保留（`GapfillCard.vue:762/872`），产物已被 tree-shake（见 §6.3）。
9. **AppPage `worthEps` / `intervalText` / `nextText`**：源码保留，产物仍在（各出现 2 次）。
10. **备份死节点不引入**：各组件 render 未用的 `_hoisted_*` 未引入。
11. **第二阶段禁改项照原样保留**：`packTtdPoints` / `packTtdPointsText` / `packTtdPointsGold` 三函数未合并；单行与包行按钮颜色逻辑未统一；死代码未清理。

### 6.2 未解决点（MAP.md §7）

- **GapfillCard `researchRow` 的 `err.value`**（`GapfillCard.vue:1068`）：catch 里写 `err.value = String(...)`，但备份 setup 里没有定义 `err`（全文件唯一一处），第一阶段忠实保留原样。仅在双次 `/gapfill_collect` 的 catch 路径触发 ReferenceError。处理建议（二选一，需第二阶段决定，不要静默修）：① 定义一个 `err` ref；② 改用 `notice`。验收意见：建议选 ①（定义 `err` ref），改动最小且保留原有语义；② 会改变报错呈现路径。

### 6.3 其他已解释的产物差异（均非行为差）

- **死代码被 tree-shake**：`mpDetailText` / `ttdDetailText` / `_detailLine` / `_pushDetail` / `levelColor` 在备份 bundle 里存在、重建产物里不存在。原因是它们从未被调用，新版 Rollup 直接剪掉；旧版手维护 bundle 保留了它们。行为等价；代价是 bundle 不再逐字节对应。连带解释了函数计数差：`safeStr` 7→6、`mpDetailLines` 3→2、`ttdDetailLines` 4→3（少的都是死函数内部的调用点）。
- **计数 +1 的差额**：`createApi` 4→5、`loadSnapshot` 6→7、`doReconcile` / `doAudit` / `doTestConnection` / `doGapfillCollect` / `doRefreshSnapshot` 2→3、`showNotice` 22→23 等，均来自源码注释里提到函数名、或 setup 返回值清单多列一次，非行为差。
- **备份的三处死解析**：`v-divider`（ShowDetail、GapfillCard 段）、`v-card-actions`（同）、`v-switch`（LogCard 段，`_resolveComponent` 后从不实例化）。重建未引入。运行时无差异；推测是原始模板早期版本的残留。
- **Page expose 未包 `_defineComponent`**：备份用 `_defineComponent({__name:"Page", …})`，重建为普通对象 `{__name:'Page', …}`。仍是合法的组件选项对象，联邦只取 default 导出，行为等价。
- **remoteEntry 死字面量**：备份第 23 行是孤立的 `'assets';`，重建是 `'';`。两者都是无任何作用的表达式语句（`base` 均为 `'/'`，实际使用的是 `base`），来自 `assetsDir` 配置差（旧 outDir dist + assetsDir assets，新 outDir dist/assets + assetsDir ''）。无运行时影响。
- **`.poster-badge-br` 多一个 color**：重建 CSS 多 `color: rgba(248,250,252,0.92)`，备份 CSS 无。唯一使用处（ShowDetail.vue:32）有内联 `:style` 绑定颜色，内联优先，实际无视觉影响。
- **`importShared('vue')` 24→15 次**：新版编译器对重复 import 做了去重/合并；全部解析自宿主单例，无本地副本。
- **产物大小差额**：
- AppPage 主 chunk 359000 → 371324 B（+3.4%）：源码中文注释保留在未压缩产物中 + setup 返回值清单 + VNodes 包装组件 + 模板重编译；被 tree-shake 的死代码抵掉一部分。
- Config 23464 → 21755 B（-7.3%）：编译器输出格式差（单引号、普通对象 vs `_defineComponent` + `/* @__PURE__ */`）；字符串字面量集合无一缺失。
- AppPage CSS 26293 → 28346 B（+7.8%，B-1 修复后；修复前 27920 B，+426 B 为恢复的完整规则所致）：源码注释保留 + `.flow-desk/.flow-mob` 从 JS 内联 `<style>` 移入 CSS + RecordsCard 样式改写（B-1，已按备份逐字恢复）。
- Page expose 892 → 709 B（-20.5%）：同上格式差；语义一致。
- remoteEntry 3909 → 3959 B（+1.3%）：仅文件名长度差 + 死字面量差。
- `__federation_fn_import` 13711 B、md5 完全相同。

### 6.4 两处偏离任务原文的技术判断（需 parent 定夺，本专人未擅自改）

1. **`./Page` 指向 `src/Page.vue` 薄 wrapper 而非 `./src/AppPage.vue`**：**同意保留。** 已复核：@originjs 1.4.1 在两个 expose 同指一源文件时会在 remoteEntry 里留未替换占位符，重建产物经 grep 确认无占位符；原产物同样用独立 wrapper 文件（`__federation_expose_Page-v252.js` 直接 import 主 chunk 文件并包一层 `defineComponent`）。wrapper 方案与原产物结构一致，无风险。
2. **shared 加了任务未提的 `generate:false`，及 `minify:false` / `cssMinify:false`**：**同意保留。**
- `generate:false`：复核通过——重建产物无 `__federation_shared_*.js`，`__federation_fn_import` 与备份逐字节相同（`moduleMap = {}`）。若去掉，构建会生成原产物没有的共享 chunk，偏离更大。
- `minify:false` / `cssMinify:false`：复核通过——原产物未压缩（中文注释、完整格式均在）；关闭压缩使产物大小与可读性可与原产物直接比对，且是“产物即源码”维护方式的前提。开启压缩会让等价核对无法做文本比对。

## 7. 验收方法与证据

- 构建：本地副本 `npm run build` 两次，产物 md5/文件名完全一致；node_modules 已装，`npm install` 跳过。
- 备份文件：经 `~/workspace/tools/ugreen-ssh.sh` + base64 只读复制到本地 `/tmp/v252/`（未改备份任何文件；md5 复核：主文件 `f88929f4…`、CSS `bd091f0c…`、remoteEntry `d268ceb0…`、Page `84665875…`，与 NAS 清单一致）。
- 本地与 NAS 源码一致性抽查：`AppPage.vue` `e26424dc…`、`GapfillCard.vue` `296de087…`、`MAP.md` `dc27daac…`、`theme.css` `0f4efcc0…`、`vite.config.js` `dee33370…`、`package.json` `576550de…`，本地与 NAS 全部一致。
- CSS 比对：规则级解析（去注释、去 `[data-v-*]` 后缀、按选择器 + 声明比对），非行级文本比对（未压缩产物换行格式不同，行级比对会误报）。B-1 修复后复验：备份 173 条、重建 177 条（逗号选择器组拆分计数），RecordsCard 相关 diff 归零，仅剩 `.poster-badge-br` 与 `.flow-desk/.flow-mob` 两处已知差异（见 §5.2 修复记录）。
- B-1 修复（2026-12-10）：只改 `RecordsCard.vue` 样式块（729→747 行），本地构建通过（4.08s），修复后文件已同步到 NAS（本地与 NAS md5 均为 `79c6317c…`，747 行）。
- 未做的事：未部署、未改线上版本、未重启 moviepilot-v3、未调任何写接口、未碰 backup-2.3.54、未写任何 token/密码。

## 8. 验收清单

| # | 项 | 结果 |
|---|---|---|
| 1 | `npm run build` 通过 | ✅ 通过（两次，3.31s / 2.65s，可复现） |
| 2 | 入口与暴露名（./AppPage、./Page、./Config） | ✅ 通过 |
| 3 | `__federation_fn_import` 与备份逐字节相同 | ✅ 通过 |
| 4 | 联邦共享单例、无本地副本、无 shared 死文件 | ✅ 通过 |
| 5 | 关键函数齐全 | ✅ 通过 |
| 6 | 中文文案抽查（26 处）+ 14 条规则逐字 | ✅ 通过 |
| 7 | Config expose 等价 | ✅ 通过 |
| 8 | Page expose 等价 | ✅ 通过 |
| 9 | CSS `:root` 令牌（44/44） | ✅ 通过 |
| 10 | CSS 规则等价 | ✅ 通过（B-1 已修复，RecordsCard 相关规则 diff 归零，仅剩 §6.3 两处已知差异） |
| 11 | Vuetify 组件一致 | ✅ 通过 |
| 12 | 调试入口 index | ✅ 通过（且修正了备份引用过期 v231 chunk 的问题） |
| 13 | MAP.md §6 推断还原点落地 | ✅ 通过（11 条均在源码中，见 §6.1） |
| 14 | 正则笔误修复（GapfillCard:783） | ✅ 通过 |
| 15 | flowCard `flex:1`（T-1） | ⏳ 待核对（需移动端实测截图） |
| 16 | KpiBox pct 残留（T-2） | ⏳ 待核对（需 parent 决定是否补传） |
| 17 | 运行时实测（T-3） | ⏳ 待核对（需宿主环境实测，本次未做） |
| 18 | 死解析来源（T-4） | ⏳ 待核对（无运行时影响） |
| 19 | 死代码清理（T-5） | ⏳ 待核对（第二阶段定） |
| 20 | `researchRow` 的 `err.value` 未解决点 | ⏳ 待决定（建议定义 `err` ref，见 §6.2） |

**阻塞项（0 项）：B-1 已于 2026-12-10 修复并复验通过（见 §5.2 修复记录），第一阶段阻塞清零。剩余 T-1～T-5 及 §8 第 20 项（researchRow `err.value`）为待核对/待决定项（需 parent 决定或宿主环境实测），不阻塞 CSS 等价性。**


## 9. 候选年份过滤（后端，2026-12-10）

> 用户 2026-12-10 14:50 决定：按年份过滤，放进重建里一起做，不再给线上 2.3.54 打补丁。
> 线上仍是 2.3.54、不部署、不重启；本次只改源码库工作副本
> `/volume2/docker/源码库/mpttdlink/__init__.py`，版本号 `plugin_version` 仍为
> `2.3.54`（`__init__.py:588` 未动），随重建部署时再定新版本号。

### 9.1 背景：795:movie《悲惨世界》错片

- 订阅 sid=795《悲惨世界》，DB 实测：`name=悲惨世界，year=2026，media_id=1241803，`
`media_source=themoviedb，state=R`（只读查 Postgres `subscribe` 表）。
注意：任务简述说“tmdbid 为空”，实测 `media_id=1241803` 有值，
`_tmdb_id_of`（读 `media_source==themoviedb` 时的 `media_id`）能正常读到；
订阅 ID 本身是对的，TMDB 1241803 是《悲惨世界》(2026) 法国新版。
- 候选表（只读读 plugindata `gapfill_candidates`，未调 collect/execute）当前
`795:movie` 一行（15 行候选表之一）：
- MP 侧（听听歌，45.0GB）：完整标题
`Les Misérables In Concert The 25th Anniversary`
`悲惨世界25周年纪念巡回音乐会 BD为2010年Alfie Boe伦敦O2版 `
`CD为2009年John Owen-Jones版`——含 **2010、2009** 两个年份数字，
均 ≠ 2026。结论：**演唱会这条会被年份过滤排除**（不是“无年份放行”的情况）。
- TTD 侧（guanying/磁力链接，31.95G）：`source_title`
`Les Miserables 2012 BluRay REMUX 1080p AVC DTS-HD MA7.1-CHD`，
含 **2012**，≠ 2026，会被排除。
- 注意：任务简述里的 TTD 例子是另一条 2012 候选（18.98G、UHD BluRay
2160p x265 DoVi-SSDSE）；当前存表是 31.95G 的 1080p BluRay REMUX 版，
候选表应是在简述之后被重新收集过。两条都是 2012 版，结论不变。
- 根因：TTD 按标题搜、不按 TMDB ID 过滤（拿 tmdb_id=1241803 搜 TTD
返回 68 条全是 2012 版）；MP 侧既有的电影 `meta.year` ±1 校验没拦住
演唱会那条——MP 没从这条中英文混杂标题里解析出年份（`meta.year` 为空
时校验放行），所以要补一道直接读标题文本的年份检查。

### 9.2 改了什么、在哪

文件：源码库 `/volume2/docker/源码库/mpttdlink/__init__.py`
（本地工作副本 `~/workspace/mpttdlink-rebuild/backend/__init__.py`，
同步后 md5 `729c0fbadc6dd85feea3f819b8ceb652`；改前 `e3aea598…`）。
只加代码、未改任何既有逻辑行（diff 仅新增行 + 3 处调用点传参 + 1 处 MP 循环内 `continue`）。

| 函数 | 行号 | 作用 |
|---|---|---|
| `_title_years(text)`（新增，staticmethod） | 11822 | 从标题文本提取 4 位年份数字集合（19xx/20xx，左右不接数字） |
| `_title_year_mismatch(text, expected_year)`（新增，staticmethod） | 11830 | 标题年份是否与订阅年份冲突；无年份/订阅年份未知时返回 False（不过滤） |
| `_subscribe_year(subscribe, tmdb_id=None)`（新增，实例方法） | 11843 | 订阅年份来源（见 §9.3），TMDB 回退带实例缓存 |
| `_candidate_flags(item, expected_year=None)`（加可选参数 + 门） | 11893（门在 11941–11951） | TTD 侧过滤点：先做 2.3.53 quality 纠正，再判年份，不符返回 None（排除） |
| `_mp_collect_candidates`（算年份 + 标题检查） | 年份 12665，检查 12816–12822 | MP 侧过滤点：种子标题年份不符即 `continue` |
| `_selection_pack_prefetch(..., expected_year=None)` | 12895（调用 12923） | 整包预取同样过滤 |
| `_selection_run_missing`（算年份 + 两处传参） | 年份 12993，预取 13019，主循环 13051 | TTD 剧集收集（含实际转存驱动路径） |
| `_selection_collect_movie`（算年份 + 传参） | 年份 13952，调用 13967 | TTD 电影收集（一键补全电影行） |

集成点选择（为什么这样接）：

- `_candidate_flags` 是 TTD 候选唯一的归一化入口，返回 None 本来就表示
“无法解析、调用方跳过”，年份不符复用这个语义，不用新开排除通道。
参数缺省 `None`=不过滤，所以其余 5 处调用（7347/7461/8213/12299/13223，
展示、审计、统计路径）一行未动、行为不变；只有 3 处收集调用传年份。
这样已入库/已转存的历史候选不会在展示与审计里被悄悄藏掉。
- MP 侧没有共用的归一化函数（种子标题直接在 `_mp_collect_candidates`
循环里用），所以在循环里 `t_title` 取到后立即判、不符 `continue`。
- 不用全局变量硬编码 2026：年份每次从订阅记录现算，随订阅走。

### 9.3 年份来源与回退（`_subscribe_year`）

1. 优先 `subscribe.year`（MP 订阅记录，如 795 的 2026）；
2. 没有则用 `subscribe.release_date` 的年份；
3. 再没有则查一次 TMDB `get_info`（按 tmdb_id 实例缓存 `_tmdb_year_cache`，
   一部片只查一次；`year` / `release_date` / `first_air_date` 依次取），
   查不到或抛错都返回 `None`；
4. 取不到年份时不过滤、不报错。

### 9.4 判定规则

- 正则 `(?<!\d)(?:19\d\d|20\d\d)(?!\d)`：只提 19xx/20xx 四位年份。
  `2160p` / `1080p` / `45.0GB` 不会误提；`25周年`无四位年份，按“没写年份”放行。
- 标题里**任一**年份数字与订阅年份不同 → 排除该候选；
  标题没写年份 → 不排除（不误杀）。
- 只按标题文本判：TTD 侧取 `title` / `source_title` 两个标题字段；
  MP 侧取种子 `title`。**不用 TTD 的 `quality` 字段做年份判断**
  （它不可靠：标题写 BluRay 的全标成 Remux，见 2.3.53），
  也不用 `resource_specification` / 规格芯片（它们不是标题）。
- 与既有校验是叠加关系，不是替代：MP 电影既有的 `meta.year` ±1 校验、
  名称校验、季/集标记排除都还在前面；TTD 侧的季、集、provider 过滤也都在。

### 9.5 与 2.3.53 quality 纠正的关系

- 两者分工不同：quality 纠正是**改值**（TTD 说 Remux、标题+规格只有
  BluRay、没有 remux 时改回 BluRay，`src_tier` 8→6），年份过滤是**排除候选**；
  互不覆盖。
- 顺序：`_candidate_flags` 里先做 quality 纠正（11856–11867 行原文未动），
  再做年份判定（11941–11951 行）。被保留的候选仍享受纠正，被排除的候选
  与 quality 无关（2012 年候选无论 quality 写 Remux 还是 BluRay 都排除）。
- 验证见 §9.6：2026 年 BluRay 标题的候选仍被纠正为 BluRay（`src_tier` 6）。

### 9.6 验证结果（只读验证，未调 collect/execute，未动线上）

方法：独立验证脚本从打补丁后的文件用 AST 原样抽取
`_title_years` / `_title_year_mismatch` / `_candidate_flags`
及它依赖的 `_unwrap_candidate` / `_src_tier` / `_disc_src_tier` /
`_parse_size` 四个真实小函数执行；其余依赖用桩
（`_rank_of` / `_quality_to_priority` / `_ep_count_of` / `_res_tier` /
`_dyn_tier` / `rcfg` / `logger`）。脚本在
`~/workspace/mpttdlink-rebuild/backend/verify_year_filter.py`
（`_subscribe_year` 另有 `verify_subscribe_year.py`）。
端到端 live 验证做不了——那要调 collect（任务禁调），见 §9.7。

| # | 用例 | 结果 |
|---|---|---|
| 1 | TTD 2012 标题提年份 → `{2012}` | ✅ 通过 |
| 2 | MP 演唱会完整标题提年份 → `{2010, 2009}` | ✅ 通过 |
| 3 | `2160p` / `1080p` / `45.0GB` 不是年份 → 空集 | ✅ 通过 |
| 4 | TTD 2012 vs 2026 → 排除 | ✅ 通过 |
| 5 | MP 演唱会（2010/2009）vs 2026 → 排除 | ✅ 通过 |
| 6 | 2026 标题 vs 2026 → 保留 | ✅ 通过 |
| 7 | 无年份标题 vs 2026 → 保留 | ✅ 通过 |
| 8 | 2010 标题 vs 2026 → 排除；订阅年份 None/非法/`0` → 不过滤 | ✅ 通过 |
| 9 | `_candidate_flags`：TTD 2012 原始项 vs 2026 → `None` | ✅ 通过 |
| 10 | `_candidate_flags`：2026 BluRay 项（TTD 标 Remux）→ 保留，quality 纠正为 `BluRay`，`src_tier` 6 | ✅ 通过（2.3.53 未破坏） |
| 11 | `_candidate_flags`：不传年份时 2026 项仍保留且纠正为 `BluRay` | ✅ 通过 |
| 12 | `_candidate_flags`：存表形态 795 TTD 行（`source_title` 含 2012）→ `None` | ✅ 通过 |
| 13 | 回归：妖神记 TTD/MP 标题（2017）vs 订阅 2017 → 保留 | ✅ 通过 |
| 14 | `_subscribe_year`：`year` int/str/dict、`release_date` 回退、TMDB 失败 → `None` 不崩 | ✅ 通过（7/7） |

结论：过滤后 2012 版不再进候选表；演唱会那条完整标题含 2010/2009，
也会被年份过滤排除——**不需要**另行放宽或加“演唱会”关键词过滤。
全文件 `python3 -m py_compile` 通过；与备份的 diff 只有 §9.2 所列改动。

### 9.7 未解决的点 / 待 parent 决定

1. **未做端到端 live 验证**：要看到 795:movie 下次收集时两条候选真的消失，
   须跑一次 gapfill collect（写接口，任务禁调），或等用户下次点“一键补全缺集”
   后在候选表里核对。建议 parent 在合适的时机触发一次收集后复核。
2. **严格规则 vs MP 既有 ±1 容差的张力**：本规则是“任一不同年份即排除”，
   比 MP 电影 `meta.year` 的 ±1 容差严格。一部电影若因电影节首映年与公映年
   差一年、种子标题写的是首映年，会被标题过滤排除（`meta.year` 校验本会放行）。
   这是用户定的规则原文，未擅自放宽；若之后遇到这类误杀，可把标题过滤也放宽为 ±1。
3. **片名本身含年份数字的边界**：如《2001 太空漫游》（片名含 2001，
   订阅年份 1968），标题里 2001 ≠ 1968 会被排除。当前候选表里无此类，
   规则原文如此，未做例外；如需例外须 parent 定。
4. **年份只认 19xx/20xx**：1890 年及更早的片名年份提不出来，按“没写年份”放行。
   媒体库基本是 19xx/20xx 的片，影响可忽略。
5. **TTD 侧排除了整包预取与逐集两路**，MP 侧排除了电影与剧集两路；
   但“已入库/已转存”的历史候选展示与审计路径故意不过滤（见 §9.2），
   若用户希望历史视图也隐藏错片，须另行决定。
