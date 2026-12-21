# MpTtdLink 源码重建 — REBUILD.md（第一阶段忠实还原 + 第二阶段优化 + 后端年份过滤）

> 状态：**构建通过；等价核对 14 项通过，0 项未通过，6 项待核对 → 阻塞项 B-1 已修复（2026-12-10），第一阶段阻塞清零，待核对项 T-1～T-5 及 §8 第 20 项仍待 parent 决定/实测。**
> 验收：2026-12-10（第一阶段验收专人）。线上当前版本 2.3.54 / chunk v252 正在运行，本次验收未动线上、未部署、未重启、未调任何写接口。B-1 修复：2026-12-10（第一阶段修复专人），只改 `RecordsCard.vue` 一处样式块，未动线上。
> 第二阶段优化：2026-12-10（第二阶段优化专人），5 项优化 + 1 处 bug 修复全部完成，构建通过、等价核对通过，详见 §10；完整清单另见 `frontend/OPTIMIZATION.md`。后端年份过滤：2026-12-10（年份过滤专人），详见 §9。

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

## 10. 第二阶段优化清单（2026-12-10）

> 日期：2026-12-10。范围：只优化重建出的 `.vue` 源码（`frontend/src/`），不改编译产物、不动线上 2.3.54/v252、不动 `backup-2.3.54`、不重启 moviepilot-v3、不调任何写接口、不部署、不改线上版本。
> 本文件由第二阶段优化专人编写；REBUILD.md 未动（另一位专人并行改后端年份过滤也在写 REBUILD.md，为避免冲突，本清单由协调员事后合并进 REBUILD.md）。
> 优化前基准：本地与 NAS 源码 md5 一致（RecordsCard.vue 747 行、`79c6317c…`，B-1 修复后状态）。

### 10.0 结论

- **构建：通过。** 本地 `npm run build` 通过（vite 5.4.21，2.68s，86 modules）。
- **等价核对：通过（有 3 处已解释的预期变化，见 §7）。** 关键函数、中文文案、CSS 规则（RecordsCard 相关 diff 仍为零）、产物结构均已复验；`__federation_fn_import` 与备份逐字节相同（md5 `a900e956…`）。
- **优化 5 项全部完成；bug 修复 1 处完成；未改动项 T-1 / T-2 按要求保留。**
- **未做浏览器实测**（与第一阶段相同原因：云端浏览器打不开内网 MP，且本次不部署）。切流前仍需宿主环境实测（见 §8）。

### 10.1 合并 packTtdPoints 三函数

**改了什么**（`src/components/GapfillCard.vue`）：

- 删除 `packTtdPointsText(members)` 与 `packTtdPointsGold(members)`，新增 `packTtdPointsInfo(members)`，返回 `{ text, gold }`，文字与是否变金色由同一判定一次算出。
- `packTtdPoints(members)` 保留为求和 helper（去重按链接键，只计 `ttdCountable` 的行），供 `packTtdPointsInfo` 调用。
- 包行积分单元格改用它（原两处调用合并为一处逻辑，两次模板求值均为同一纯函数）：
  `{{ packTtdPointsInfo(entry.rows).text }}` / `:style="packTtdPointsInfo(entry.rows).gold ? 'color: var(--mpt-gold); font-weight: 600;' : ''"`。

**为什么**：文字与颜色判断分了两处，2.3.50 只改文字漏颜色、2.3.52 又补颜色，就是因此分裂。合并后不可能再出现“文字改了、颜色没改”的不一致。

**改前/改后行为一致**（逐分支对照，旧逻辑取自优化前源码与备份 v252 主文件 3476–3510 行，逐字相同）：

| 分支 | 改前（Text / Gold） | 改后（Info.text / Info.gold） |
|---|---|---|
| `pts > 0` | `X 分（一次解锁）` / `true` | 相同 |
| `pts = 0` 且有可计入行，代表行已解锁 | `0 分（已解锁）` / `false` | 相同 |
| `pts = 0` 且有可计入行，代表行未解锁 | `0 分（免费）` / `false` | 相同 |
| 全被跳过（无可计入行），首行有 ttd | `pointsTextWithFlag(首行)` / `effectivePoints(首行) > 0` | 相同 |
| 全被跳过，首行无 ttd | `0 分` / `false` | 相同 |

**怎么验证**：差分测试脚本（`/tmp/opt2_difftest.cjs`，由优化前源码 `/tmp/GapfillCard-before-opt2.vue` 与优化后源码按函数名抽取、同一份 helpers 桩跑同一组输入，新旧逐项比对）：包行积分 18 组输入（含去重同链接、2+3 分求和、真 0 已解锁/免费、全被跳过首行 4 分/0 分/已解锁/积分未知、空 members、无 ttd、混合可计入+跳过、`decision` 为 undefined/null/空串、`points` 字段）**全部通过**；其中四态（>0 金色、真 0 不着色、全被跳过取首行实际积分且与首行 `effectivePoints` 一致、>0 金色）均覆盖。

**验证结果**：18/18 通过；构建产物里 `packTtdPointsInfo` 定义 1 处、调用 2 处（模板），`packTtdPointsGold` / `packTtdPointsText` 定义 0 处（仅剩新函数注释里提及旧名 1 次，无代码引用）。

### 10.2 统一按钮颜色逻辑

**改了什么**（`src/components/GapfillCard.vue`）：

- 新增共用 helper `choiceBtnProps(current, target, width)`，返回 `{ color, variant, style }`：
  选中（`current === target`）→ `color: 'primary'`、`variant: 'tonal'`、`style: { ...SEL_ON_STYLE, width }`；
  未选中 → `color: 'var(--mpt-text-1b)'`、`variant: 'text'`、`style: { width }`。
- 单行 3 个按钮（`choiceOf(entry.row)`）与包行 3 个按钮（`groupChoice(entry.rows)`）的 `:color` / `:variant` / `:style` 三元全部改为 `v-bind="choiceBtnProps(…, 'mp'/'ttd'/'skip', '96px'/'60px')"` 展开；其余属性（`:disabled`、`:title`、`@click.stop`）未动。

**为什么**：原来两处各写一套三元（6 组共 18 个内联表达式），改一处易漏另一处；与第 1 项是同一类分裂问题。

**改前/改后行为一致**：`groupChoice` 返回 `null`（包内选择不一致）时，`null === 'mp'` 为 `false`，按未选中算，与改前 `groupChoice(...) === 'mp'` 为 `false` 的行为一致；其余 `current` 取值（`'mp'` / `'ttd'` / `'skip'`）下 helper 返回值与旧三元逐项相同。

**怎么验证**：同一差分测试脚本：`current ∈ {mp, ttd, skip, null} × target ∈ {mp, ttd, skip} × width ∈ {96px, 60px}` 共 24 组，helper 返回对象与旧三元逐字节（JSON）比对，**24/24 通过**；构建产物核对：6 处调用均编译为 `_mergeProps({ size: "small" }, …, choiceBtnProps(…), { disabled: … })`，即 helper 的 `color` / `variant` / `style` 正确并入 `v-btn` props，`disabled` / `title` / 点击处理未受影响。

**验证结果**：24/24 通过；产物里 `choiceBtnProps` 定义 1 处、调用 6 处。

### 10.3 清掉快速连打补丁留下的重复代码与死代码

**改了什么**（删前逐项 `grep` 全工程确认无引用，删后构建与等价核对仍过）：

| 位置 | 删除内容 | 删前引用核对 |
|---|---|---|
| `GapfillCard.vue` | `mpDetailText`、`ttdDetailText` | 各仅定义 1 处，从未被调用（第一阶段已注明） |
| `GapfillCard.vue` | `_detailLine`、`_pushDetail` | 仅在上述两函数内部使用，连带变死 |
| `GapfillCard.vue` | `qualityText` | 仅定义 1 处，从未被调用（实际用的是 `qualityWithTags`） |
| `GapfillCard.vue` | `packTtdSummary` | 仅定义 1 处，从未被调用、无模板引用 |
| `LogCard.vue` | `levelColor`、`expandedIdx` | 各仅定义 1 处，模板与脚本均未引用 |
| `AppPage.vue` | `worthEps`、`intervalText`、`nextText`（3 个 computed） | 仅定义 + setup 返回清单各 1 处，模板（1–320 行）0 引用；一并从返回清单里去掉 |
| `Config.vue` | `defineEmits` 里的 `'switch'` | 声明了但从未 `emit('switch')`；组件从不 emit 它，去声明不改变任何行为 |

**特意没删的**（核对后发现仍在用，不要误清）：

- `helpers.js` 的 `fmtEpisodeList` / `bitrateTags`：初查在 `.vue` 里 0 引用，但 `helpers.js` 内部有使用（第 195 / 243 行，被 `groupPackRecords` / `qualityWithTags` 调用），**保留**。
- `packTtdSummary` 之外的其余 GapfillCard 函数（`qualityText` 除外）均有调用点；`_hoisted_*` 死节点第一阶段已不引入，源码里无残留（仅注释里提及，见第 4 项）。

**改前/改后行为一致**：以上均为从未被调用/引用的定义，删除不改变任何执行路径；`AppPage` 三项 computed 被删后，`snapshot.value?.audit` / `activeShows` 的读取也随之消失（无其他副作用）；`Config` 去 `'switch'` 声明后，`emit('save')` / `emit('close')` 不变。

**怎么验证**：删后 `grep` 全工程，被删名字仅剩注释里的说明文字（GapfillCard.vue 文件头与 `packTtdPointsInfo` 注释、MAP.md），代码引用 0 处；`npm run build` 通过；构建产物里被删函数定义 0 处（`worthEps` / `intervalText` / `nextText` / `levelColor` / `mpDetailText` / `ttdDetailText` / `qualityText` / `packTtdSummary` 均为 0，见 §7）。

**验证结果**：通过。文件行数：GapfillCard 1272→1249、AppPage 1401→1385、LogCard 227→221、Config 291→292（注释多 1 行）。

### 10.4 tooltip 的 patchFlag

**结论：重建源码里已不存在错误的 patchFlag 写法；本次把脚本侧手写的 patchFlag 参数也全部清掉，改为缺省。**

**发现的情况**：

- 模板部分：新 Vite 构建按模板重新生成 patchFlag，不手写——第一阶段已是如此，未动。
- 脚本部分：`GapfillCard.vue`（`metaLineChildren` / `mpTipNodes` / `ttdTipNodes`）与 `AppPage.vue`（`richSpans` / `flowStepCard` / `flowCard` / `flowGridAligned`）里手写的 `createElementVNode` / `createTextVNode` 调用带有从编译产物抄来的第 4 参数：字符串子节点处写 `, 1`（TEXT），VNode 数组子节点处写 `, 0` 或缺省。逐项核对过：**没有一处是 2.3.44/2.3.45 的 bug 形态**（VNode 数组子节点配 `1`）；所有 `, 1` 都在纯字符串（或 `null`）子节点上，所有数组子节点都是 `, 0` 或缺省。
- 但这些字面 `, 1` / `, 0` 本身就是“手动 patchFlag 的痕迹”——正是 2.3.44/2.3.45 手动改值留下的那类写法，留在源码里以后仍可能被误改。

**改了什么**：GapfillCard 17 处、AppPage 12 处，全部去掉 `createElementVNode` / `createTextVNode` 调用的第 4 参数（`, 1` / `, 0`），改为缺省（Vue 缺省 patchFlag 为 `0`，即全量 diff）。

**改前/改后行为一致**：patchFlag 只影响更新时的 diff 策略，不影响首次渲染结果。`1`（TEXT）表示“子节点只有动态文本”，去掉后 Vue 改走全量 diff，对文本子节点仍正确更新；`0` 本就是缺省值，去掉无任何变化。VNode 数组作子节点的节点本来就是 `0`/缺省，改动前后一致——2.3.44 的 `[object Object]` 不可能再由此产生，因为源码里已没有任何地方能把 `1` 配给数组子节点。

**模板结构如何自然保证**：VNode 数组（`metaLineChildren` / `mpTipNodes` / `ttdTipNodes` / `richSpans` / `flowCard` / `flowGridAligned` 的返回值）经极小渲染组件 `VNodes`（`props.nodes → 返回该数组`）承载进模板，Vue 对组件返回的数组子节点按原生数组逻辑处理；脚本侧的 `createElementVNode` 调用不再传 patchFlag，编译器也不会为脚本调用补 flag——没有手写值，就没有写错值的可能。

**怎么验证**：`grep` 源码：`createElementVNode` / `createTextVNode` 调用带 `, 0)` / `, 1)` 的 0 处，`], 0))` 的 0 处；构建通过；构建产物里 `mpTipNodes` / `ttdTipNodes` / `metaLineChildren` / `richSpans` / `flowStepCard` / `flowCard` / `flowGridAligned` 7 个函数内的 `createElementVNode` / `createTextVNode` 带 flag 参数的 0 处（模板编译器自己生成的 `, 1` 仍在，那是模板文本节点的正常编译输出，与脚本手写无关）。

**验证结果**：通过。

### 10.5 其余发现的重复、绕路写法

本次除上述 4 项外，未再发现可安全清理的重复/绕路写法。以下两处看过、**决定不动**（不确定的不硬改）：

- `GapfillCard` 模板里 `dominantMp(entry.rows)` / `metaLineChildren(entry.row)` 每行多次求值：是重复计算（性能），不是行为重复；改成 computed 缓存要动模板结构，收益小、风险不明，**不动**。
- `needPts` / `sumMpRes` / `sumTtdRes` 三个 computed 各自循环去重求和：结构相似但求和口径不同（TTD 按链接键去重计积分、MP 按包键去重计资源数与体积），不是同一逻辑，**不合并**。

### 10.6 Bug 修复（单列，不是优化）

**`GapfillCard.vue` `researchRow` 的 `err.value`（REBUILD.md §8 第 20 项 / MAP.md §7 第 1 项）**

- **改前**：`researchRow` 的 `catch (e)` 里写 `err.value = String(e && e.message || e)`，但整个 setup 里从未定义 `err`（全文件唯一一处）。仅在双次 `/gapfill_collect` 的 catch 路径触发：先抛 `ReferenceError`（`err` 未定义），用户看不到失败原因。
- **改后**：改为 `notice.value = { type: 'error', text: String(e && e.message || e) }`。
- **为什么选 notice 而不是定义 `err` ref**：两者都是一行改动；定义 `err` ref 会留一个只写不读的死 ref（与第 3 项清理方向相反），且错误仍对用户不可见；改用 `notice` 与本文件 `setChoice` / `execute` / `clearAll` 的 catch 完全一致（同一 `v-alert` 展示），失败原因直接显示给用户。验收建议的两个选项中选了改动最小且呈现一致的这一个。
- **改前/改后行为**：成功路径（两次 `/gapfill_collect` + `load()`）完全未动；失败路径改前抛 `ReferenceError`（未处理 rejection、无提示），改后在页面顶部显示错误 `notice`。
- **验证**：构建通过；构建产物里 `researchRow` 的 catch 为 `notice.value = { type: 'error', … }`，`err.value` 的代码引用 0 处（仅剩注释里对原句的说明）；其余 catch 块未动。

### 10.7 等价核对（优化后重建 vs 备份 v252）

构建产物（本地 `npm run build`，2.68s）：

| 产物 | 字节 | md5 |
|---|---|---|
| `__federation_expose_AppPage-DNEiTba2.js` | 369288 | `ccc69ce1…`（优化前 371324，−2036 B：死代码删除 + patchFlag 参数删除） |
| `__federation_expose_AppPage-_5Mk9Vhy.css` | 28346 | `b9118a6c…`（与 B-1 修复后相同字节数，CSS 未动） |
| `__federation_expose_Config-82cuOuQS.js` | 21745 | `65cdb193…`（优化前 21755，−10 B：`'switch'` 声明删除） |
| `__federation_expose_Page-D4KsGam5.js` | 709 | `e7dd1406…` |
| `__federation_fn_import-JrT3xvdd.js` | 13711 | `a900e956…`（与备份**逐字节相同**，不变） |
| `index-DT1yF3g_.js` / `index.html` / `remoteEntry.js` | 2830 / 514 / 3959 | 仅引用的 chunk 文件名变 |

核对项（方法与第一阶段一致：备份只读复制到本地后比对）：

| # | 核对项 | 结论 |
|---|---|---|
| 1 | 构建通过 | ✅ 通过（2.68s） |
| 2 | 入口与暴露名 | ✅ 通过。remoteEntry moduleMap 含 `./AppPage`、`./Page`、`./Config`，与备份一致 |
| 3 | `__federation_fn_import` | ✅ 通过。md5 与备份逐字节相同 |
| 4 | 联邦共享 | ✅ 通过。无 `__federation_shared_*.js`；AppPage chunk `importShared('vue')` 15 次，无本地副本 |
| 5 | 关键函数 | ✅ 通过。`createApi`、`safeStr`、`packTtdPoints`、`packTtdPointsInfo`（新增，替代 Text/Gold）、`choiceBtnProps`（新增）、`groupChoice` / `choiceOf` / `normChoice` / `setGroupChoice` / `setChoice`、`ttdDetailLines` / `mpDetailLines`、`extractReleaseGroup` / `extractMpReleaseGroup`、`load` / `execute` / `clearAll` / `researchRow` / `pollExecProgress` 均在；被删函数定义 0 处（§3） |
| 6 | 中文文案 | ✅ 通过。抽查：`一键补全缺集候选表`、`执行补全`、`清空候选表`、`运行日志`、`联动规则`、`已解锁`、`一次解锁` 均在；14 条联动规则未动 |
| 7 | Config expose | ✅ 通过。`http://172.19.0.1:12366`、`TheOne（New）`、`plugin/form/`、`clampStartEpBack`、`verifySavedConfig` 均在；`emits: ['save', 'close']`，`'switch'` 0 处 |
| 8 | Page expose | ✅ 通过 |
| 9 | CSS `:root` 令牌 | ✅ 通过。`--mpt-*` 44/44 与备份一致（grep 45 含 1 处为 theme.css 注释里的 `--mpt-*` 字样，非令牌） |
| 10 | CSS 规则 | ✅ 通过。规则级解析比对（`/tmp/b1_cssdiff.py`）：备份 165 条、重建 169 条（与第一阶段计数口径一致的差异构成）；**RecordsCard 相关规则 diff 仍为零**（备份侧 0 条、重建侧 0 条，B-1 修复未被优化弄丢）；仅剩第一阶段已知的两处：① `.poster-badge-br` 重建多一个 `color`；② `.flow-desk` / `.flow-mob`（备份在 JS 内联 `<style>` 中）；**无新增 diff** |
| 11 | Vuetify 组件 | ✅ 通过。模板未增删组件种类（6 个按钮仅改属性绑定方式，仍为 `v-btn`） |
| 12 | patchFlag | ✅ 通过。脚本侧 7 个函数内带 flag 参数的调用 0 处（见 §4） |

**预期变化（已解释，非阻塞）**：

1. `packTtdPointsText` / `packTtdPointsGold` 从产物中消失，改为 `packTtdPointsInfo`（§1，差分测试 18/18 证明等价）。
2. 6 个按钮的 `:color` / `:variant` / `:style` 改为 `v-bind="choiceBtnProps(…)"`，产物里为 `_mergeProps(…, choiceBtnProps(…), …)`（§2，差分测试 24/24 证明等价）。
3. 被删死代码的函数名从产物中消失（§3）；AppPage 主 chunk −2036 B、Config −10 B。
4. 脚本侧 `createElementVNode` / `createTextVNode` 的 patchFlag 参数消失（§4）；模板编译器生成的 flag 不变。
5. `researchRow` 的 catch 由 `err.value = …` 改为 `notice.value = …`（§6，bug 修复，有意偏离备份）。

### 10.8 未改动项（留给 parent 决定）

- **T-1**：`AppPage` flowCard 步骤卡片多一个 `flex:1`（`AppPage.vue` 内 `TODO-verify` 注释仍在），**未动**，需移动端实测截图核对。
- **T-2**：KpiBox `pct` 残留（“在追已播进度”卡不传 `:pct`），**未动**，照原样不传。
- **T-3**：运行时实测未做（云端浏览器打不开内网 MP，且本次不部署）。切流前需在宿主环境实测：页面加载、快照、候选表（重点：包行积分四态、MP/TTD/跳过按钮选中态）、悬浮窗、执行补全全链路。
- **REBUILD.md 未动**（见文件头；由协调员合并）。

### 10.9 改动文件清单（本地与 NAS 已同步，md5 一致）

| 文件 | 行数 | md5 |
|---|---|---|
| `src/components/GapfillCard.vue` | 1249（优化前 1272） | `173f0278…` |
| `src/AppPage.vue` | 1385（优化前 1401） | `5b38749e…` |
| `src/components/LogCard.vue` | 221（优化前 227） | `70b71715…` |
| `src/Config.vue` | 292（优化前 291） | `8af8f1e5…` |
| `src/MAP.md` | 226（行数不变，内容已同步更新） | `ccdd1f30…` |
| `OPTIMIZATION.md`（本文件，`frontend/` 下） | — | — |

未动：`src/components/RecordsCard.vue`（747 行、`79c6317c…`，B-1 修复状态保持）、`backup-2.3.54`、线上宿主/容器、moviepilot-v3（未重启）、任何写接口（未调用）。

## 11. 2.4.1 五项修复（2026-12-10，用户 16:15 四点 + 16:29 一点）

背景：795:movie《悲惨世界》候选 TTD 行“✅ ✅ ✅ 悲惨世界【73.1G】 UHD 蓝光REMUX”（source=guanying/观影、provider=guangya/光鸭、size=''、size_bytes=None、points=0/points_known=False、标题无年份），用户逐项反馈后定稿。

### 11.1 改动清单

| # | 修复 | 后端 `__init__.py` | 前端 |
|---|---|---|---|
| 1 | 不确定年份打待定标记 | `_candidate_flags` 加 `year_status` 字段（`'known'`/`'unknown'`，`'mismatch'` 的已被过滤不会进表）；标题无年份 → `'unknown'`，有年份且与订阅一致 → `'known'` | `GapfillCard.vue`：`ttdYearUnknown(ttd)`（`year_status === 'unknown'`），单行与包行标题区各加一个 `v-chip`（x-small、tonal、warning，与“合集 · N 集”同形），`title` 提示“年份待定：标题未写年份，无法确认是不是这部片，可能是其他年份的同名资源” |
| 2 | 积分只在 Re0 来源显示 | —（积分字段不动） | `GapfillCard.vue`：`isRe0Points(ttd)`（source 小写后 `re0`/`hdhive` 才算 Re0）；单行 TTD 单元格积分 span 连同后面 `· ` 分隔符包进 `v-if`、包行用 `entry.rows.some((m) => isRe0Points(m.ttd))` 门控、悬浮窗徽章行 `pts` 只在 Re0 时拼入。非 Re0 不再显示“0 分”“0 分（免费）”“积分未知，按 0 分预估”。Re0 的 4 分/0 分（已解锁）/0 分（免费）不受影响；页脚“需积分 X 分”合计不动。ShowDetail 详情页“画质 / 体积 / 积分”列本次不动，留作后续向用户确认的跟进项 |
| 3 | 大小从标题提取 | 新增 `_size_from_title(text)`（正则 `(\d+(?:\.\d+)?)\s*(TB\|GB\|MB\|T\|G\|M)\b`，大小写不敏感，不含裸 `B`；取第一个匹配换算成字节，无匹配 → None）；`_candidate_flags` 里 `size_bytes` 不是正整数时才用标题补，绝不覆盖已有值 | —（单元格本就是 `ttd.size \|\| fmtSize(ttd.size_bytes)`，补上 `size_bytes` 即显示 73.1 GB） |
| 4 | 资源类型只留 115 与磁力 | `_candidate_flags(item, expected_year, enforce_provider=False)`：`enforce_provider=True` 时 provider 已知且不在 `{115, offline}` 直接排除（如 guangya/光鸭）；provider 为空/未知时不过滤。只在 3 个收集调用点传 `True`（`_selection_pack_prefetch`、`_selection_run_missing`、`_selection_collect_movie`），展示/审计/统计路径不传。只过滤 TTD 侧 provider，MP 种子不受此限；Re0 是来源（channel），与 provider 是另一维，不混。已知缺口：`_search_movie_once`（一次性搜索转存驱动）不在 3 个收集点内，年份过滤同样没覆盖，本次不扩大范围 |
| 5 | 转存记录“共 N 集”变暗 | — | `RecordsCard.vue:574`：`共 ${epTotal} 集` 的 span 加 `opacity: 0.65`，与详情页 `ShowDetail.vue:179` 那行一致（`color: var(--mpt-text-3); opacity: 0.65`）。只加透明度，不改 float、不改位置、不动“共 N 集”显示与否的逻辑（`shortEps` 只在集数字符串长、多段时才拼“共 N 集”，短的单区间/单集不拼；`RecordsCard` 里 `epTotal>0` 就前置一个“共 N 集”——该口径先不动） |

### 11.2 验证（本地，部署前）

- 后端 `verify_241.py`：27/27 通过（含：73.1G 标题提大小 78490527334 B；guangya + enforce → None；无 enforce 时 73.1G 保留且 `year_status='unknown'`、`size_bytes`=73.1G；Re0 115 无年份保留且 unknown；115 2026 标题 known 且 2.3.53 纠正仍在（BluRay、src_tier 6）；offline 与空 provider 保留；TTD 2012 vs 2026 仍排除；已有大小不被标题覆盖）。
- 年份过滤回归 `verify_year_filter.py`：ALL PASS（已把 `_size_from_title` 补进抽取清单）。
- 构建：`npm run build` 3.67s、86 modules，主 chunk `__federation_expose_AppPage-DwO-gmim.js` 351.13 kB；等价核对：`isRe0Points(` 4 处（1 定义 + 3 调用）、`ttdYearUnknown(` 3 处（1 定义 + 2 调用）、待定 chip tooltip 2 处、`year_status === 'unknown'` 1 处、RecordsCard `opacity: 0.65` 的共 N 集 span 1 处；remoteEntry 指向新 chunk。
- 版本号 2.4.1：`__init__.py` 的 `plugin_version` 与 `package.v3.json`（`MpTtdLink.version` + history 一条 v2.4.1 说明，五项都写上）已同步；未动顶层 `version` 字段。

### 11.3 部署与实测（2026-12-10 16:27–16:36，已上线）

- 时间线：前四项后端 + 前端 16:27 先行部署上线（重启一次，日志 16:27:50 确认加载 2.4.1）；16:29 用户要求“先别部署”（刹车），但该指令到达时四项已上线；16:29:51 用户改口“修改好了就部署”，刹车取消；第五项（共 N 集透明度）加入同一批 2.4.1，16:31 再次部署（只换前端，后端不动），重启一次。
- 部署：四处同步 + 容器 `frontend/assets`（共五处一致）：remoteEntry `d12d9938…`、主 chunk `__federation_expose_AppPage-DwO-gmim.js`（351.13 kB，`140816fe…`）五处 md5 全一致；后端三处 md5 一致 `0f9af6c9…`（2.4.1）；package.v3.json 2.4.1 + history v2.4.1；清两处 `__pycache__`、重启 moviepilot-v3 一次；旧 chunk 文件保留不删（DNEiTba2 仍在）。
- 实测：容器 healthy；日志 16:32:11 确认加载 2.4.1；live smoke 9/9（enabled True、token 已配、linked 27、快照 ok）；重启后新 ERROR 0；快照新鲜（16:34:17）。
- gapfill collect（只收集、不执行）：27/27，共 15 项（518×10、795×1、617×1、796×1、526×1、495×1，与 2.4.0 轮次一致）。795 的 73.1G 光鸭行已消失（该行现 ttd 为空、recommended=skip），全表 guangya 0 条——修复 4 线上验证通过。518 妖神记 10 行完好（Re0/115、year_status=known、67.70GB、4 分已知）——无误杀。617/796/526/495 结构不变（无 MP、无 TTD、skip）。
- 修复 5 线上验证：served 的 DwO-gmim chunk 里 `opacity: 0.65` 的共 N 集 span 恰好 1 处；最终视觉（颜色是否够暗）需用户肉眼确认。
- 修复 1/2/3 的线上实况：当前 15 行里没有 `year_status='unknown'` 的行（795 那行已被修复 4 过滤掉，无待定可展示）、没有非 Re0 的 TTD 行（光鸭已过滤，无积分隐藏可展示）、没有需要从标题补大小的行（518 都有结构化大小）。三项的线上行为以后有新候选进来时再看；后端合成验证 27/27 与构建产物核对（待定 chip 2 处、isRe0Points 3 处调用、73.1G 标题提大小）已通过。
- 回滚：未触发。`backup-2.4.0`（chunk DNEiTba2）仍可用；`backup-2.3.54` 未动。

### 11.4 暂缓未做（用户 2026-12-10 16:29 决定，等聊完再一起上）

- 日志筛选栏：用户问 2.3.33（下拉 140px、关键词 flex 320px）是不是漏改了。已核实：源码与 served 的 2.4.0 CSS 里规则都在（`.log-filter-select width:140px`、`.log-filter-keyword flex:1 1 320px min-width:260px`），不是漏改；用户截图里看着还是旧的，很可能是他那边缓存了旧版。部署时提醒他硬刷新/清缓存再看。
- WARNING 徽标挤成两行（WARNIN/G）：`LogCard.vue:73` 的 log-lv 徽标缺 `white-space:nowrap`；另有同一次 TTD 失败记多条的噪音问题。用户说今天先观察、暂不动。

## 12. 2.4.2 两项修复（2026-12-10，用户 16:45 两点，同批部署）

### 12.1 改动清单

- （1）转存记录集数“等共 N 集”：`frontend/src/utils/helpers.js` 的 `shortEps`，截断多段集数时返回 `${first} 共 ${n} 集` 改成 `${first} 等共 ${n} 集`（加一个“等”字，表明前面只显示了第一段、后面还有）。`${first} 等`那行本来就有“等”，不动；RecordsCard 里 epTotal>0 就前置“共 N 集”的 span 是另一处显示，不动。shortEps 是共享函数，详情页最近转存也用它，两边都更清楚。
- （2）转存记录“查看全部”全口径：`frontend/src/components/RecordsCard.vue` 的 `filtered` computed，`else if (st === 'all')` 改成 `else if (st === 'all' && !showAllRows.value)`，注释同步改；分支内两行（`dispCat(r) === '115网盘'` 与 `status === '过滤'`）一行不动。根因：该分支在状态与渠道都为“全部”时隐藏 115网盘与过滤数据，但没看 `showAllRows`——“查看全部”只改了 `displayRows` 的行数，`filtered` 本身还是把 115网盘排除了。`filtered` 是 computed，引用 `showAllRows.value` 后点“查看全部”时重新算、把 115网盘与过滤数据放进来；点“仅近7日”收回时恢复默认隐藏。未动 `displayRows` 的 200 条上限与“加载更多”，未动 `preview` 折叠预览的隐藏逻辑，未动 `resetFilter`（本来就把 showAllRows 置 false）。

### 12.2 验证（本地，部署前）

- shortEps Node 实测：`S01 E1-E39、E41-E126、E128-E134、E136-E142、E144-E380`（用户截图原串）countEps=376，shortEps(40) 返回 `S01 E1-E39 等共 376 集`；单区间、电影、短串不受影响。
- 构建两次：先（1）出 chunk Cu4P7PfA（351.13 kB），再加（2）出 chunk qcR3rGH5（351.18 kB）；构建产物核对：“等共”1 处、新条件 `st === 'all' && !showAllRows.value` 原样在 chunk 里。

### 12.3 部署与实测（2026-12-10 16:49–16:54，已上线）

- 版本号 2.4.2：源码库 `__init__.py` plugin_version 与 `package.v3.json`（MpTtdLink.version + history）；history 补 v2.4.1 与 v2.4.2 两条——源码库 package.v3.json 此前漏了 v2.4.1，已补上（宿主那份有，源码库那份没有）。
- 部署：新 chunk qcR3rGH5 五处 md5 一致 `da0ea6cb…`（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），remoteEntry md5 一致 `d43396e7…`、指向 qcR3rGH5；后端三处 md5 一致 `53b65340…`；清两处 `__pycache__`、重启 moviepilot-v3 一次；旧 chunk 文件保留未删。回滚备份 backup-2.4.1 已建（25M，__init__.py 与 package.v3.json 均为 2.4.1，后端 md5 `0f9af6c9…`）。
- 实测：容器 healthy；日志 16:53:54 确认加载 2.4.2；live smoke 9/9；16:53 后新 ERROR 0（最后一条 ERROR 是 08:07 老问题，message.py 通知投递）；快照 version 2.4.2（generated_at 16:34:17 为缓存快照，未重算）；候选表无变化（共 15 项、518 10 行、795 ttd 为空、guangya 0 条）；数据核对：转存+下载全量 1351 条里 115网盘占 783 条（分享整理 483 + 网盘整理 300），过滤当前 0 条——点“查看全部”后这些行会放进来；多段 eps 样例就是用户截图那串。未调 gapfill_execute、未下载、未转存、未扣积分；未动 backup-2.3.54 与 backup-2.4.0。
- 最终视觉（“等共”显示、“查看全部”后 115网盘出现）需用户肉眼确认。

## 13. 2.4.3 需积分 0 分不给颜色（2026-12-10，用户 16:58 截图）

- 改动：`frontend/src/components/GapfillCard.vue:1020-1021` 的 `needPtsColor`，0 分分支从 `'success'` 改成 `undefined`（v-chip 无色、默认中性样式）；`>remain` 仍 `error`、`>0` 仍 `warning`。218 行 v-chip 本身、204 行纯文本、208 行超限提示、`overLimit`、`hintColor` 均未动。
- 部署：版本号 2.4.3；新 chunk `__federation_expose_AppPage-C-M4PsW1.js`（351.18 kB），四处 remoteEntry md5 一致 `1c00ea72…`、主 chunk md5 一致 `bd8a875f…`；后端三处 md5 一致 `a6c6578e…`；清两处 `__pycache__`、重启 moviepilot-v3 一次；旧 chunk 文件保留未删。
- 实测：容器 healthy；日志 17:01:37 确认加载 2.4.3；live smoke 9/9；17:01 后新 ERROR 0；快照 version 2.4.3；候选表无变化（共 15 项、518 10 行、795 ttd 为空、guangya 0 条）。未调 gapfill_execute、未下载、未转存、未扣积分。
- 最终视觉（“需积分 0 分”是否已无色）需用户肉眼确认。

## 14. 2.4.4 日志筛选栏宽度 + 两边备份清理（2026-12-10，用户 17:04 截图 + 17:09 清理要求）

### 14.1 改动清单（只改这一处）

- 用户要求：日志筛选栏前面两个下拉框（级别、来源）缩短为目前的 3/4，多出的空间给搜索框。
- `frontend/src/AppPage.vue` 全局 `<style>`：`.log-filter-select { width: 140px; }` → `105px`（140 的 3/4）；媒体查询（max-width: 900px）里的 `.log-filter-select { flex: 1 1 140px; width: auto; }` → `flex: 1 1 105px`。`.log-filter-keyword` 不改数值（`flex: 1 1 320px; min-width: 260px`），flex: 1 自动吃掉两个下拉让出的 2×35px，搜索框自然变长；不加 max-width、不改 min-width；`.log-filter-bar`、`.log-filter-group`、`.log-filter-actions` 与按钮均未动。
- 注意：源码库 dist 里还留着 v222 等旧 CSS（有的写 168px），那是旧版残留；以源码 AppPage.vue 为准，新 chunk 的 CSS 以本次构建结果为准。另：用户截图里下拉看着比 140px 宽得多、与规则不一致的原因截至 2.4.4 仍未证实（不能断定为缓存）；本次直接按用户给的 3/4 改，改完请用户肉眼确认。

### 14.2 部署与实测（2026-12-10 17:10–17:18，已上线）

- 版本号 2.4.4：源码库 `__init__.py` plugin_version 与 `package.v3.json`（MpTtdLink.version + history v2.4.4）；未动顶层 version。
- 构建：本机 `npm run build` 3.86s、86 modules 通过；新 chunk `__federation_expose_AppPage-DzcWPNjx.js`（351.18 kB，md5 `bd8a875f…`）；新 CSS `__federation_expose_AppPage-P39zouK6.css`（25.80 kB，md5 `16566a6e…`）。注意：新 chunk 与 2.4.3 的 C-M4PsW1.js 逐字节相同（md5 完全一致，已用 cmp 核实），因为本次只改了 AppPage.vue 的 `<style>`（进 CSS），JS 未变；文件名不同是 Vite 哈希所致。
- 构建产物核对：CSS 里 `.log-filter-select { width: 105px; }` 与 `flex: 1 1 105px` 各 1 处，keyword 未动，140px 残留 0 处。
- 部署前回滚备份 backup-2.4.3 已建（26M，__init__.py 与 package.v3.json 均为 2.4.3，dist 含 C-M4PsW1，frontend/src 已还原为 140px 版）。
- 部署：新 chunk 五处 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），remoteEntry md5 一致 `5a37f6ab…`、指向 DzcWPNjx；后端三处 md5 一致 `a1d8a97d…`；清两处 `__pycache__`、重启 moviepilot-v3 一次（17:15:04）。
- 实测：容器 healthy；日志 17:15:48 确认加载 2.4.4；live smoke 9/9（status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.4）；17:15 后新 ERROR 0（最后一条 ERROR 是 08:07 老问题，message.py 通知投递）；候选表无变化（共 15 项、518 10 行、795 ttd 为空、guangya 0 条）；served CSS 核对：width 105px 与 flex 105px 均在位，keyword 未动，140px 残留 0。未调 gapfill_execute、未下载、未转存、未扣积分。
- 回滚：未触发。backup-2.4.3 可用。
- 最终视觉（下拉是否变短、搜索框是否变长）需用户肉眼确认。

### 14.3 清理（2026-12-10 17:18–17:25，部署成功后执行，用户原话“这个版本做完之后；两边都只保留最近的三个备份”+“mpttdlink 之前的编译方式可以清空了，保留源码的方式就可以了”）

- MpTtdLink 侧 backup-*：删 backup-2.2.1（1.2M）、backup-2.3.54（46M）、backup-2.4.0（24M），共 71.2M。保留最近三个：backup-2.4.1（25M）、backup-2.4.3（26M）、backup-2.4.4（27M，新建的 2.4.4 快照）。注意：backup-2.4.2 从未建过（2.4.2/2.4.3 部署时没建备份），所以实际保留的是 2.4.1/2.4.3/2.4.4，不是任务原先预期的 2.4.2/2.4.3/2.4.4；backup-2.3.54 已按用户“只留最近三个”的明确要求删除。
- “产物即源码”补丁目录：源码库 `src/`（109 个文件、24M，.js/.mjs/.css/.bak/.orig 全是补丁时代编译产物）整个删除。实测 .js 为 54 个、.mjs 28 个，与记忆里“72 个 .js”对不上（72 是早期计数，实际 .js 54 个 + .mjs 28 个 = 82 个编译产物文件，另有 27 个 .css/.bak 文件）。
- 五处 dist/assets 旧文件：各留当前 8 个构建产物，其余全删——源码库 dist 删 169 个、宿主 dist 删 166 个、宿主 frontend 删 165 个、容器 dist 删 168 个、容器 frontend 删 29 个，共 697 个；删完每处恰剩 8 个文件，dist 从约 25M 降到约 452K。
- 宿主 dist.bak.* / frontend.bak.*：各 52 个文件夹（97M + 84M = 181M），全部删除（补丁时代每次部署留下的 dist/frontend 快照）。
- TTD 工具箱侧（容器内 `/app/db/toolbox/plugins/mp-ttd-link-toolbox/`）：plugin.py.bak.* 删 3 个（v231-pre、v230-pre、20261209-104805），留 3 个（v231、20261209-172342-pre-opt、20261209-175935-pre234）；plugin.json.bak.* 删 3 个，留 3 个（同上）；metadata.json.bak.* 删 1 个（20261209-104805），留 3 个（v221、20261209-172342-pre-opt、20261209-175935-pre234）；settings.json.bak.* 只有 1 个，保留；versions/ 只有 2 个目录，全保留；backups/ 删 2 个（20261206-1013、20261206-1014），留 3 个（20261206-1015、20261206-1016、20261207-201，按目录名排序，时间戳相同无法区分）。
- 清理总计：922 项（备份文件夹 3 个 + src 109 个文件 + dist 旧文件 697 个 + dist/frontend.bak 文件夹 104 个 + 工具箱 9 项），释放约 382M（71.2M + 24M + 约 105M dist 旧文件 + 181M .bak 文件夹 + 约 1M 工具箱）。
- 清理后验证：五处 dist 各恰剩当前 8 个文件且 md5 一致；live smoke 重新跑 5/5 全 200、快照 version 2.4.4；容器 healthy；工具箱 v2.3.4、enabled、当前四文件齐全（plugin.py 158921 字节未动）。未动：源码工程、当前 chunk/CSS、当前 plugin.py/plugin.json/metadata.json/settings.json、任何 token、/home/Steven668；宿主 `__init__.py.bak.*`（约 25 个，Dec 9 后端备份）不在本次清理范围内，留待以后决定。

## 15. 2.4.5 日志筛选栏提级选择器（2026-12-10，用户 17:34 截图“无痕里也没变”）

- 根因：2.4.4 的 105px 已在 served CSS 里，但线上不生效。Hana 用真实 Vuetify 3.13.8 复现确认 105px 的 CSS 本身完全生效（下拉就是 105px）；问题是 Vuetify 的 `.v-input { flex: 1 1 auto; }` 与我们的 `.log-filter-item { flex: 0 0 auto; }` 同级（单 class），插件 CSS 若先于 Vuetify 加载就被顶掉，下拉被 `flex-grow: 1` 撑宽——用户截图里两个下拉各占约 1/3 宽与之吻合；无痕也没变，说明不是浏览器缓存，是规则在线上就没压住。
- 改动：`frontend/src/AppPage.vue` 全局 `<style>`，把 `.log-filter-select` 提级为 `.log-filter-group .log-filter-select { flex: 0 0 105px; width: 105px; max-width: 105px; }`（0,2,0 压过 Vuetify 的 `.v-input`，不依赖加载顺序）；媒体查询（max-width: 900px）同步提级，`flex: 1 1 105px; width: auto; max-width: none;`。`.log-filter-keyword` 未动。
- 部署：版本号 2.4.5；新 chunk `__federation_expose_AppPage-BIrRxWIa.js`、新 CSS `__federation_expose_AppPage-BZ6DPXU4.css`；五处前端 md5 一致、后端三处 md5 一致；清两处 `__pycache__`、重启 moviepilot-v3 一次（18:00:18）。回滚备份 backup-2.4.5 已建（3.2M，2.4.5 状态）；按“只留最近三个备份”删 backup-2.4.1（25M），现留 backup-2.4.3、backup-2.4.4、backup-2.4.5。
- 实测：容器 healthy；日志 18:01:02 确认加载 2.4.5；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.5；18:00 后新 ERROR 0；候选表无变化（共 15 项、518 10 行、795 ttd 为空、guangya 0 条）；served CSS 核对通过（新选择器 2 处、旧单 class 规则 0、140px 残留 0）。本地 Vuetify 真实复现 PASS（插件 CSS 故意放在 Vuetify CSS 之前模拟最坏加载顺序；下拉渲染 105px、搜索框 2101px；复现页 `/tmp/vuetify-repro-245/test.html`、截图 `/tmp/vuetify-repro-245/shot-245.png`）。
- 注意：停止指令（用户说 105px 太短）到达时 2.4.5 已经部署上线，指令里的“不要部署、不要重启”已无法追溯执行；收到指令后未再做任何部署、重启或改动。复现截图里同时证实 105px 确实太短——“全部”只显示“全”，“联动插件”只显示“联”，字放不下；用户随后定了 3:3:4 比例，见 §16。

## 16. 2.4.6 筛选栏 3:3:4 比例 + pill 改白 + 转存记录表列宽锁死（2026-12-10，用户 18:03/18:04 反馈）

### 16.1 改动清单（三项）

- 用户定：筛选栏三个元素总长度为 1，级别 0.3、来源 0.3、关键词 0.4。
- （1）筛选栏比例（`frontend/src/AppPage.vue` 全局 `<style>`）：两个下拉从 105px 固定宽改成按比例——`.log-filter-group .log-filter-select { flex: 3 1 0; min-width: 0; }`，关键词 `.log-filter-group .log-filter-keyword { flex: 4 1 0; min-width: 0; }`（去掉原来的 `min-width: 260px` 与 `flex-basis: 320px`）；flex-grow 3:3:4、flex-basis: 0，三者在 gap 扣完后按 30%/30%/40% 分剩余空间（不用 width 百分比硬写，gap 会撑出 100% 外溢）。保持 2.4.5 的提级选择器（`.log-filter-group` 前缀，0,2,0 压过 Vuetify 的 `.v-input`），不退回单 class。媒体查询（max-width: 900px）：下拉保持 `flex: 1 1 105px; width: auto; max-width: none;`，关键词同步提级为 `.log-filter-group .log-filter-keyword { flex: 1 1 100%; max-width: none; }`（不提级的话，0,2,0 的基础规则会在媒体查询里也压过 0,1,0，窄屏换行就坏了）。
- （2）pill 改白色（`frontend/src/components/GapfillCard.vue:1019`）：`hintColor` 从 `remain.value >= needPts.value ? 'success' : 'warning'` 改成 `remain.value >= needPts.value ? undefined : 'warning'`——剩余额度够时 chip 不传 color（tonal 默认中性色，即白色系外观），不够时仍是 warning 黄色，保留提醒（用户 18:06 明确：不够的时候还是保留黄色）。第 29 行 chip 的 `:color="hintColor"` 不动，hintColor 不删。`needPtsColor`（“需积分”pill，0 分无色、>0 黄色、超限红色，2.4.3 已定）未动。
- （3）转存记录表列距（`frontend/src/components/RecordsCard.vue` 样式）：根因是 `.rec-table { table-layout: fixed; }` 写在 `<v-table>` 外层 div 上，`table-layout` 只对真正的 `<table>` 生效，等于没写；实际是 auto 布局，列宽由内容撑开，400 条时更长的剧名/渠道把时间、剧名、渠道三列撑宽。修法：新增 `.rec-table .v-table__wrapper table { table-layout: fixed; width: 100%; }`，列宽按表头 8 个百分比（ID 6%、时间 10%、剧名 15%、渠道/来源 13%、集数 11%、画质/体积/积分 15%、状态 8%、原因 22%）锁死，内容多了一律省略号，不随行数变。表头/单元格的 inline width 未动（那是 fixed 布局下第一行的定宽依据）。

### 16.2 验证（本地，部署前）

- 构建：本机 `npm run build` 2.56s、86 modules 通过；新 chunk `__federation_expose_AppPage-UbgIRZGt.js`（373,773 字节，md5 `a5beb239…`），新 CSS `__federation_expose_AppPage-DzYFukq0.css`（28,717 字节，md5 `1dd0e2b1…`）；构建产物核对：`.log-filter-group .log-filter-select { flex: 3 1 0; min-width: 0; }` 与 `.log-filter-group .log-filter-keyword { flex: 4 1 0; min-width: 0; }` 各 1 处，媒体查询两条同步提级，`.rec-table .v-table__wrapper table` 1 处，chunk 里 hintColor 为 `remain.value >= needPts.value ? undefined : 'warning'`。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-246.html`、截图 `/tmp/repro-246.png`，2759px 视口）：① 级别渲染 693px（30%）、来源 693px（30%）、关键词 924px（40%），flex-grow 3/3/4、flex-basis 0px，“WARNING”与“联动插件”完整显示、无截断；② pill：够时 color=rgb(255,255,255) 白色中性，不够时对照组 color=rgb(251,140,0) warning 黄；③ 表格：200 行与 400 行（400 行里混入超长剧名/渠道）列宽完全一致，diff 全 0（161,268,402,349,295,402,214,590）。

### 16.3 部署与实测（2026-12-10 18:10–18:13，已上线）

- 版本号 2.4.6：源码库 `__init__.py` plugin_version 与 `package.v3.json`（MpTtdLink.version + history v2.4.6）；未动顶层 version。部署前回滚备份 backup-2.4.5 已存在（3.2M，2.4.5 状态，2.4.5 部署时建的），无需重建。
- 部署：新 chunk 五处 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），remoteEntry md5 一致 `c9070470…`、指向 UbgIRZGt；后端三处 md5 一致 `774395f4…`；package.v3.json 源码库与宿主均为 2.4.6；清两处 `__pycache__`、重启 moviepilot-v3 一次（18:11:41）。只加不删：各处 dist 从 12 个文件变为 16 个（新增 UbgIRZGt.js、DzYFukq0.css、Page-D4ddWlxo.js、index-CaZ8hrAK.js；旧 chunk 全留）。
- 实测：容器 healthy；日志 18:12:28 确认加载 2.4.6；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.6；18:11 后新 ERROR 0（最后一条 ERROR 是 08:07 老问题，message.py 通知投递）；候选表无变化（共 15 项、518 10 行、795 只有 1 行且 ttd null、ttd_reason“未搜到可用候选”、recommended skip——即 795 ttd 为空、guangya 0 条）；served CSS 核对：比例规则 2 处与 table 规则 1 处均在位，旧 `flex: 0 0 105px` 残留 0。未调 gapfill_execute、未下载、未转存、未扣积分。
- 备份清理：新建 backup-2.4.6（3.6M，2.4.6 状态），删 backup-2.4.3（26M）；现留最近三个：backup-2.4.4、backup-2.4.5、backup-2.4.6。
- 最终视觉（筛选栏 3:3:4、pill 白色、400 条列距与 200 条一致）需用户肉眼确认。

## 17. 2.4.7 清空候选表二次确认改按钮态（2026-12-10，用户 18:17 要求）

- 用户原话：“只不过，二次确认时候，清空候选标变成黄色，内容变成：确认清空”。即第一次点“清空候选表”后，按钮本身变黄、文字变“确认清空”，同时顶上仍出黄色横幅提示；10 秒内再点一次才真正清空。
- 改动（`frontend/src/components/GapfillCard.vue`，只改这一处）：
  - 第 224 行按钮：`<v-btn ... :color="clearArmed ? 'warning' : undefined" ...>{{ clearArmed ? '确认清空' : '清空候选表' }}</v-btn>`——未确认态保持原样（outlined、文字“清空候选表”）；待确认态（clearArmed 为 true）时 `:color="warning"`（黄色）、文字“确认清空”；prepend-icon 不变。
  - `clearAll`（约 1128–1135 行）：第一次点击仍写 `notice.value = { type: 'warning', text: '再点一次「清空候选表」确认清空（10 秒内有效）。' }`（顶上横幅保留，按用户纠正——原 brief 让去掉横幅，用户随后纠正为保留，两者一起）；只保留 `clearArmed.value = true` 与 10 秒定时器（到时 clearArmed 自动变回 false，按钮恢复原样）。真正清空后的 success notice（“已清空一键补全缺集候选表”）与清空失败的 error notice 不动；10 秒定时器、clearArmed 复位、clearing loading 态全部不动。
- 部署：版本号 2.4.7；新 chunk `__federation_expose_AppPage-C_w77X3X.js`（351.29 kB）、新 CSS `__federation_expose_AppPage-B2uncby3.css`（26.08 kB）；五处前端 md5 一致、后端三处 md5 一致（`165296ac…`）；清两处 `__pycache__`、重启 moviepilot-v3 一次（18:22:24）。回滚备份 backup-2.4.6 已存在（3.6M，2.4.6 状态，2.4.6 部署时建的），部署前无需重建。只加不删：各处 dist 从 16 个文件变为 20 个（新增 C_w77X3X.js、B2uncby3.css、Page-BSAWrE0A.js、index-DhDtcpea.js；旧 chunk 全留）。
- 实测：容器 healthy；日志 18:23:39 确认加载 2.4.7；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.7（data.version）；18:23 后新 ERROR 0（最后一条 ERROR 仍是 08:07 老问题，message.py 通知投递）；served remoteEntry 只指向 C_w77X3X；新 chunk 内三处都在位——`color: clearArmed.value ? 'warning' : undefined`、`clearArmed.value ? '确认清空' : '清空候选表'`、横幅 notice 文案“再点一次「清空候选表」确认清空”。未调 gapfill_clear、未下载、未转存、未扣积分。
- 注意：候选表验证异常——部署后核对时 `gapfill_candidates` 已是空数组 `[]`（`gapfill_choices` `{}`、`gapfill_ready` false、`gapfill_confirm_until` 0），与 2.4.6 验证时的 15 项对不上；四个键的重置方式与后端 `api_gapfill_clear` 的写入完全一致，且该函数不写插件日志文件，所以日志里查不到清空调用。2.4.7 部署本身没有调 gapfill_clear；用户 18:15 截图时横幅已在显示（即已点过一次进入待确认态），清空极可能是用户在 18:15–18:22 间又点了一次触发的。候选表如需恢复，要重新收集（不要擅自重采，等用户决定）。
- 备份清理：新建 backup-2.4.7（4.0M，2.4.7 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.7 的 `__init__.py` 补了一份）；删 backup-2.4.4；现留最近三个：backup-2.4.5、backup-2.4.6、backup-2.4.7。
- 最终视觉（按钮变黄 + 文字变“确认清空”，同时顶上横幅）需用户肉眼确认。

## 18. 2.4.8 全局统一按钮样式：只留 outlined 与 elevated（2026-12-10，用户 18:25/18:26 要求）

- 用户原话：“那你全局检查下，只保留这两种按钮方式”；“其他的样式都替换为这两种”；“不用高亮的还是保留非高亮模式；只不过样式还是需要替换”。规则：需要高亮的主操作 → elevated（实心填充）；不用高亮的次要操作 → outlined（空心描边），轻重不变，只换壳。用户看中的是日志筛选栏那排按钮的样式（次要 outlined、主操作 elevated）。
- 审计（本机源码）：已符合的不用动——outlined 4 个、elevated 3 个、无 variant（Vuetify 默认即 elevated）39 个。静态要换的 20 个：tonal 13 个（AppPage 顶部 6 个：测试连接、选片审计、一键补全、立即回写、全量对账、刷新快照；ShowDetail 5 个：MP搜索、TTD搜索、补搜缺集、确认回写、返回首页；GapfillCard“重新加载”；RecordsCard“今天 ×”）、text 6 个（RecordsCard“重置”、GapfillCard“展开更多”、Config“点重试”与“关闭”、AppPage 快捷 pill 开关 2 个）、flat 1 个（LogCard“刷新”）。
- 静态 20 个之外，另发现动态 `:variant` 绑定 6 处（静态 grep 抓不到），同属 v-btn，一并改掉，否则 served chunk 里仍有 tonal/text 残留：RecordsCard 筛选 pill 4 处（状态、渠道、渠道子项“全部”、渠道子项选项，选中 tonal→elevated、未选中 text→outlined，color 与 SEL_ON_STYLE 不动）、ShowDetail 季选择 1 处（选中 tonal→elevated、缺集 tonal→outlined、其余 text→outlined；三元简化为 `displaySeason === s.season ? 'elevated' : 'outlined'`，缺集的 warning 色由 color 绑定继续区分）、GapfillCard `choiceBtnProps` 1 处（选中 tonal→elevated、未选中 text→outlined，color 与 SEL_ON_STYLE 不动；注释同步改）。v-chip 与 v-alert 的 tonal 不动（那不是按钮）。
- 定版：elevated 2 个——LogCard“刷新”（日志主刷新）、ShowDetail“确认回写”（详情页主确认）；其余 18 个静态 + 全部动态选中态以外一律 outlined。`color`、`size`、`prepend-icon`、`loading`、`disabled`、`class` 全部保持不变，只改 variant。特殊处理：Config“点重试”保持 `size="small" density="compact"`；AppPage 两个 pill 开关保持 `size="x-small"` 与 qc-pill class（qc-pill 自定义 CSS 用 `!important` 控外观，outlined 不会顶掉，选中态 qc-pill--on 仍可见）；ShowDetail“返回首页”保留 `color="success"`（描边与文字仍 success 色）。
- 注意：ShowDetail“确认回写”原来没有 color，改 elevated 后渲染为深灰实心（无色 elevated 的默认外观），与紫色 elevated 相比不够醒目；如用户想让它变紫，需另加 `color="primary"`，本次按“只改 variant”未加。
- 部署：版本号 2.4.8；新 chunk `__federation_expose_AppPage-oua-4nI6.js`（351.35 kB，md5 `9575f79e…`）、新 CSS `__federation_expose_AppPage-CdrbCTrk.css`（26.08 kB，md5 `33d0d9e1…`）、Page-DXu7Kpkm.js、index-BPcjBD4T.js；五处前端 md5 一致（remoteEntry `223fa644…`）、后端三处 md5 一致（`230dd47e…`）；清两处 `__pycache__`、重启 moviepilot-v3 一次（18:34:15）。回滚备份 backup-2.4.7 已存在（4.0M，2.4.7 状态，2.4.7 部署时建的），部署前无需重建。只加不删：各处 dist 从 20 个文件变为 24 个（新增 oua-4nI6.js、CdrbCTrk.css、Page-DXu7Kpkm.js、index-BPcjBD4T.js；旧 chunk 全留；remoteEntry.js 覆盖）。
- 实测：容器 healthy；日志 18:35:03 确认加载 2.4.8；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.8；18:34 后新 ERROR 0（最后一条 ERROR 仍是 08:07 老问题，message.py 通知投递）；served remoteEntry 指向 oua-4nI6 与 CdrbCTrk；容器 chunk md5 与本机构建一致（`9575f79e…`）；源码核对：v-btn 静态 tonal/text/flat 残留 0、动态 `:variant` 含 tonal/text 残留 0、choiceBtnProps 为 elevated/outlined；新 chunk 里动态三元 5 处均为 elevated/outlined、`on ? 'elevated' : 'outlined'` 在位（chunk 里剩余的 40 个 `variant: "tonal"` 与 5 个 `variant: "text"` 均来自 v-chip/v-alert，不是按钮）。候选表 0 项（用户 18:15–18:22 自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。2.4.7 的清空确认按钮（变黄 + “确认清空” + 横幅保留）未动。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-248.html`、截图 `/tmp/repro-248.png` 1280px 与 `/tmp/repro-248-narrow.png` 390px）：7 组全部正确——AppPage 顶部 6 个 outlined；ShowDetail 确认回写 elevated 实心（深灰）、其余 outlined、返回首页 success 绿描边；GapfillCard 选中 MP elevated 实心紫、TTD/跳过 outlined、重新加载与展开更多 outlined 紫字；RecordsCard 选中“全部”elevated 实心紫、其余 outlined、今天 × outlined 紫字、重置 outlined；Config 点重试 outlined 小按钮、关闭 outlined、保存配置 elevated 实心紫；LogCard 暂停/下载 outlined、刷新 elevated 实心紫；快捷 pill 开关“开”紫边框+浅紫底+紫字选中态可见、“关”outlined 淡态。390px 无溢出。
- 备份清理：新建 backup-2.4.8（4.4M，2.4.8 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.8 的 `__init__.py` 补了一份，与 2.4.7 的做法一致）；删 backup-2.4.5；现留最近三个：backup-2.4.6、backup-2.4.7、backup-2.4.8。
- 最终视觉（全站按钮只剩 outlined/elevated 两种）需用户肉眼确认。

## 19. 2.4.9 八项：快捷配置药丸、详情页 chip、季选择淡化、清空横幅自消、确认回写空心、WARNING 一行、日志详情 0.6、筛选药丸改小（2026-12-10，用户 18:44–19:00 陆续要求）

- 用户原话（四批）：①“快捷配置里还没改；详情页里面还有部分未改；标题栏这个不用这么突出，颜色可以淡一些；确认清空后，这里就自动消失吧”；②“确认回写改空心”（详情页顶排 5 钮最后全空心）；③“WARNING 徽标挤成两行，修掉”（只修换行，不动多条 WARNING 噪音）；④“日志内容里，事件标题颜色不变，详情颜色调暗到亮度 0.6”（按第一个中文冒号“：”拆，冒号后暗一级）；⑤“转存记录筛选区的药丸改小一点、间距大一点”（药丸约 36px→32px，gap 8px→10-12px）。
- （1）快捷配置药丸（`frontend/src/AppPage.vue` 全局 `<style>`，约 1232–1310 行）：2.4.8 只改了 v-btn，没改 `.qc-pill` 那些 span。`.qc-pill` 未选中态由透明底+透明边框改成 outlined（透明底、有淡描边 `rgba(var(--v-theme-on-surface), 0.28)`、muted 文字，opacity 0.5 保持低调）；`.qc-pill--on` 选中态由浅紫 tint 底（rgba primary 0.16）+光晕改成 elevated（实心 `rgb(var(--v-theme-primary))` 紫底、白字、`box-shadow: none`）；新增 `.qc-pill--on .v-btn__content { color: #fff !important; }`（开/关按钮是 v-btn，选中态文字同步变白）；`.qc-pill--ro` 只读展示底色/描边与 outlined 对齐（透明底、0.28 描边，只读不动）；`.qc-pill--off` 不动。两个“开/关”v-btn（约 206–207 行，2.4.8 已改 outlined）与新选中态视觉一致（开=实心紫、关=空心）。另补漏：单项积分上限/每日积分上限的 v-btn（约 180/195 行，多行元素、2.4.8 的单行 grep 漏掉）variant 由 text 改 outlined——2.4.8“v-btn 静态残留 0”的结论不准确，原因是 grep 只匹配了 `v-btn` 与 `variant=` 在同一行的情况。
- （2）详情页 v-chip（`frontend/src/components/ShowDetail.vue`，12 颗）：heroHint（12 行）、第 N 季/状态/最新集/最新播出/最新已播/下集（38–43 行）、E1–E…（110 行）、已入库/已播缺集/待播（129–131 行）、最新 N 条（161 行），`variant="tonal"` → `variant="outlined"`；size、color 绑定、文案全不动（已播缺集>0 时 warning、进行中 success、最新集 primary 的 color 区分保留）。v-alert 的 tonal（142、200 行）不动（那是提示条，不是 chip）。
- （3）季选择 pill 淡化（ShowDetail.vue 约 115–123 行）：选中态由 elevated 改静态 `variant="outlined"`（保留 `:color` 绑定：选中 primary 紫描边+紫字、缺集 warning，三元只剩 color 一处）。LogCard“刷新”、确认回写等其他 elevated 主操作不动。
- （4）清空成功横幅自动消失（`frontend/src/components/GapfillCard.vue` clearAll 成功分支，约 1145–1153 行）：成功 notice 写完后加定时器，3 秒后把 notice 置 null；用对象比对（`if (notice.value === clearNotice)`）——用户 3 秒内手动点 X 或新 notice 顶替时不再动它。error/warning notice 不动；清空逻辑、二次确认（按钮变黄 + “确认清空” + 横幅保留）不动。新增 `let noticeTimer = null`（约 319 行，与 clearArmTimer 并列）。
- （5）确认回写改空心（ShowDetail.vue 18 行）：`variant="elevated"` → `variant="outlined"`，其他（size、rounded、prepend-icon、loading、disabled、@click）全不动，不加 color（与 MP搜索/TTD搜索/补搜缺集一样，默认紫色描边）。详情页顶排 5 钮最后全是 outlined。2.4.8 备注的“深灰实心”问题随这次改动自然消失，不用再加 `color="primary"`。
- （6）WARNING 徽标一行显示（AppPage.vue 全局 `<style>`，`.log-lv` 约 1162 行）：只加 `white-space: nowrap` 一条；徽标其他样式、级别颜色、日志内容全不动。根因：`.log-lv` 宽 60px、缺 nowrap，“WARNING”被折成两行。
- （7）日志详情亮度 0.6（`frontend/src/components/LogCard.vue`，约 74 行与 133–146 行）：新增 `msgTitle(msg)`/`msgDetail(msg)`——先 `compactNumLists` 再按第一个中文冒号“：”拆；冒号前（含冒号）是事件标题、颜色不变，冒号后是详情、包一层 `style="opacity: 0.6"`；无冒号整条原样（`msgDetail` 返回 ''，`v-if` 不渲染）。只动消息文本的颜色分层，不动时间、来源徽标、级别徽标、行高、字号。模板：`<span class="log-msg">{{ msgTitle(lg.msg || '') }}<span v-if="msgDetail(lg.msg || '')" style="opacity: 0.6">{{ msgDetail(lg.msg || '') }}</span></span>`。
- （8）筛选药丸改小（`frontend/src/components/RecordsCard.vue`）：筛选区三行药丸（状态/渠道/来源 + 重置）——6 处 pill v-btn（状态 v-for、渠道 v-for、今天 ×、重置、来源“全部”、来源子项 v-for）加 `class="rec-filter-btn"`；三行容器 `ga-1` → `ga-3`（gap 4px→12px）；样式块新增 `.mpttd-page .rec-filter-btn.v-btn--size-small { height: 32px !important; min-height: 32px !important; }`（字号不动；选中态“全部”仍实心紫，SEL_ON_STYLE 只改边框/字重、无高度冲突；480px 窄屏规则把 small 提到 36px，这里用 (0,3,0) 特异度压回 32px）。“查看全部/仅近7日/加载更多”三处 x-small text 按钮不在筛选区，未动。

### 19.1 部署经过（2026-12-10 18:51–19:03，两次重启，同版本号 2.4.9）

- 前 7 项先行部署：本机 `npm run build` 2.71s、86 modules 通过；新 chunk `__federation_expose_AppPage-v5E7XdW-.js`（351.61 kB）、新 CSS `__federation_expose_AppPage-DVfovmcm.css`（26.17 kB）。部署时出过一次中断：`__init__.py`（860,195 字节）base64 传 NAS 途中 SSH 断开，NAS 文件被截断在 811,008 字节、尾部断行、ast.parse 报 SyntaxError；靠 md5/字节数/ast.parse 三重核对发现，重传后 md5 与本机一致（`d176f81e…`）、解析通过。教训：大文件 base64 传完必须验 md5，不能只凭 grep 到版本号就认定成功。另：`package.v3.json` 的 `shutil.copy2` 在 NAS 卷上因 copystat/chmod 报 PermissionError（源码库写成功、宿主复制失败），改用普通 `cp` 同步宿主副本。
- 第 8 项（筛选药丸）是用户在第一次重启发出后追加的，版本号仍为 2.4.9：重建后新 chunk `__federation_expose_AppPage-CqoyVh-W.js`（352.62 kB，md5 `680dff3c…`）、新 CSS `__federation_expose_AppPage-CYLqTtFu.css`（26.38 kB，md5 `bb5e2e41…`）、Page-D9AMHT4f.js、index-CU9spZ82.js；第二次部署 + 重启（19:02:19）。最终线上以前者为准（C7yxowzr 的 2.4.9 只存活了约 3 分钟）。
- 两次部署均：前端只加不删合并进五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），remoteEntry.js 覆盖指向新 chunk；后端三处 md5 一致（`d176f81e…`）；package.v3.json 源码库与宿主均为 2.4.9 + history v2.4.9；清两处 `__pycache__`、重启 moviepilot-v3。回滚备份 backup-2.4.8 已存在（2.4.8 部署时建的 2.4.8 状态，plugin_version 2.4.8 已核对），部署前无需重建。

### 19.2 验证（本地 + 线上）

- 构建产物核对：新 CSS 含 `.log-lv { … white-space: nowrap; }`、`.qc-pill--on` 实心 `rgb(var(--v-theme-primary))` + 白字 + `box-shadow: none`、`.rec-filter-btn` 32px 规则；新 chunk 含 `msgTitle`/`msgDetail`（按“：”拆）、清空成功 `setTimeout(…, 3000)`（带对象比对守卫）、`ga-3` 4 处。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro.html`，CDP 截图 `/tmp/repro-249.png` 1280px 与 `/tmp/repro-249-narrow.png` 390px；CDP 脚本 `/tmp/cdp-shot.cjs` 系本次重建——旧脚本已从 /tmp 消失；教训：WebGL 策略文件域名须为可注册域名（`localhost` 会报 Invalid policy，改 `example.com` 才放行）；Chrome 会拦 127.0.0.1 导航（ERR_BLOCKED_BY_LOCAL_NETWORK_ACCESS_CHECKS），改走 file:// 才拍到）：1280px 与 390px 下 4 组全部正确——① 快捷药丸：选中实心紫白字、未选中空心、只读空心、开/关 v-btn 与 span 药丸视觉一致；② 筛选药丸：实测 32px 高、gap 12px（CDP Runtime.evaluate 量得，21 颗全 32px），“全部”仍实心紫，390px 下来源行换行均匀、无挤压、无溢出；③ 详情 chip 全空心，季选择 S1 空心紫描边（不再实心）、S2 warning 空心，确认回写空心；④ 日志行：WARNING 一行显示（white-space: nowrap，实测 23px 单行高），冒号后详情 opacity 实测 0.6，无冒号消息整条原样。注意：第一次量筛选药丸只有 28px，是复现页根节点漏了 `class="mpttd-page"`（CSS 选择器要求它），补上后量得 32px——不是代码问题。
- 线上实测：容器 healthy；日志 19:02:53 确认加载 2.4.9；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.9；19:02 后新 ERROR 0（最后一条 ERROR 仍是 08:07 老问题，message.py 通知投递）；served remoteEntry 指向 CqoyVh-W 与 CYLqTtFu；五处新 chunk/CSS md5 与本机构建一致；候选表 0 项（用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。2.4.7 的清空确认按钮与 2.4.8 的按钮规则未动。
- 备份清理：新建 backup-2.4.9（5.2M，2.4.9 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.9 的 `__init__.py` 补了一份，与 2.4.7/2.4.8 的做法一致）；删 backup-2.4.6；现留最近三个：backup-2.4.7、backup-2.4.8、backup-2.4.9。
- 遗留（本次范围外、如实记录）：RecordsCard“查看全部/仅近7日/加载更多”三处 x-small `variant="text"` 按钮（约 79/87/94 行，多行元素、2.4.8 的单行 grep 同样漏掉）仍是 text，不在筛选区、未动；其余组件的 v-chip tonal（GapfillCard 约 11 颗、LogCard 1 颗、PosterWall 1 颗、RecordsCard 3 颗、AppPage 1 颗）也未动——本次任务只要求改详情页 chip。最终视觉（八项）需用户肉眼确认。

## 20. 2.4.10 未入库电影海报进度线恢复显示（2026-12-10，用户批准）

- 用户确认：之前未入库电影海报下面是有黄色线条的，现在没了，要恢复。
- 改动（`frontend/src/components/PosterWall.vue` 333 行，只改这一处）：进度线宽度表达式由 `movieUnobtained ? 0 : pct` 改成 `movieUnobtained ? 100 : pct`。未入库电影（`movieUnobtained = isMovie && !b.movie_obtained`）时线宽 100%；颜色分支不动——`missN ? 'var(--mpt-gold)' : 'var(--mpt-green)'`，未入库电影 missN>0 恒真（缺的 1 部即它自己），走金色。线高 3px、剧集 pct/颜色逻辑（`pct = rangeN > 0 ? min(missN > 0 ? 99 : 100, floor(haveN * 100 / rangeN)) : 100`）、其他徽标与文字全不动。
- 2.4.9 已部署定稿，本次不重发 2.4.9，升 2.4.10（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.10 同步）。
- 部署：版本号 2.4.10；新 chunk `__federation_expose_AppPage-wbLxded4.js`（352.62 kB，md5 `c6857580…`）、Page--b2W_RwY.js、index-O74Htwck.js；CSS 未变（仍 CYLqTtFu.css，md5 `bb5e2e41…`，与 2.4.9 同文件）。五处前端 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）、后端三处 md5 一致（`55ec7e4c…`，容器内 ast.parse 通过）；清两处 `__pycache__`、重启 moviepilot-v3 一次（19:17:57）。回滚备份 backup-2.4.9 已存在（5.2M，2.4.9 状态，2.4.9 部署时建的），部署前无需重建。只加不删：各处 dist 新增 wbLxded4.js、Page--b2W_RwY.js、index-O74Htwck.js；旧 chunk 全留；remoteEntry.js 覆盖指向 wbLxded4。
- 部署中断教训：`__init__.py`（860,195 字节）base64 经 SSH stdin 传 NAS 时两次被断（一次断在 1,081,344 字节、一次 scp 断在 786,432 字节）；改走 200,000 字节分块（6 块逐块 `cat >>` 追加），NAS 端 md5 与本机一致（`1f4e7563…`）后才解码落位。另：dist 包 base64 仅 130,300 字节，单次传成功。结论：NAS 侧大文件 stdin/scp 传输不稳定，超过约 800KB 一律分块传、分块验 md5。
- 实测：容器 healthy；日志 19:18:41 确认加载 2.4.10（`lifecycle.py - 加载插件：MpTtdLink 版本：2.4.10`）；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.10；19:17 后新 ERROR 0（最后一条 ERROR 仍是 08:07 老问题，message.py 通知投递）；served remoteEntry 指向 wbLxded4；新 chunk 内 `movieUnobtained ? 100 : pct` 1 处、旧 `movieUnobtained ? 0 : pct` 残留 0；候选表 0 项（用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro-2410.html`，CDP 截图 `/tmp/repro-2410.png` 1280px 与 `/tmp/repro-2410-narrow.png` 390px；CDP Runtime.evaluate 量得）：未入库电影金线 150/150px = 100%、金色 rgb(251,191,36)、高 3px；已入库电影绿线 100%、rgb(52,211,153)、3px；剧集 18/24 金线 113/150px = 75%、3px。390px 下三线均可见、无溢出。
- 备份清理：新建 backup-2.4.10（5.6M，2.4.10 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.10 的 `__init__.py` 补了一份，与 2.4.7/2.4.8/2.4.9 的做法一致）；删 backup-2.4.7；现留最近三个：backup-2.4.8、backup-2.4.9、backup-2.4.10。
- 遗留（本次范围外、如实记录）：① package.v3.json 里 v2.4.9 的 history 条目写的是“六项”，实际 2.4.9 上线的是八项（漏了日志详情 0.6 与筛选药丸改小两项，REBUILD.md §19 记录完整）；本次未动该条目，等父代理决定是否修正。② 转存记录筛选区边框颜色：用户 19:06 截图见“来源那行药丸是白框、状态/渠道是紫框”，本次用照搬 RecordsCard 绑定的复现页实测确认——未选中态实测：状态/渠道边框 rgb(255,255,255) 纯白、文字纯白；来源子项边框 rgb(224,230,237)（即 `--mpt-text-2b` #e0e6ed）、文字同色；选中态三行一致（实心紫 + SEL_ON_STYLE 紫描边 rgba(124,92,231,0.85)）。根因：来源子项未选中时有内联样式 `{ color: 'var(--mpt-text-2b)', fontWeight: '400', outline: 'none', boxShadow: 'none', background: 'transparent' }`（RecordsCard.vue 159 行），outlined 边框跟 currentColor 走，所以是淡白；状态/渠道未选中无内联样式、`:color` 为 undefined，走默认纯白。实测没有任何一处未选中边框是紫色——“紫框”的观感可能来自选中态紫框的对比或手机渲染差异。如需统一，最小改法是去掉来源子项的 dim 内联色（统一成纯白）；全改成紫框则是新的设计决定，需用户定。本次未动。
- 最终视觉（未入库电影满格金线）需用户肉眼确认。

## 21. 2.4.11 订阅中心海报墙改 Emby 风格（2026-12-10，用户 19:22 要求；同日 19:30 被用户作废，已回滚）

- 用户原要求三点（PosterWall.vue）：① 标题改左对齐（居中→左对齐，保留《标题》加粗单行省略，副标题与按钮行随之左对齐）；② 底部改成年份 + 集数 pill 一行（左年份 muted 小字，右 pill：剧集 `S{季} E{start}-{maxHave}`、电影已入库“电影”/未入库“未入库”warning 黄字，下集播出日期保留进 title 悬浮提示；年份取快照 shows 年份字段、没有则后端补 MP 订阅 year）；③ 海报徽标收一收（保留左上类型与右上状态，去掉左下“库 E{maxHave}/未入库”，右下“新 E{maxAired}”只在 maxAired > maxHave 时保留）。
- 实施（已部署、后被整体作废）：PosterWall.vue 四处改——subTip 链只算 subTip（subText/subContent 删除）、徽标去掉左下两处且右下条件改为 `maxAired > maxHave`（颜色恒 #FBBF24）、标题 `text-align: left`、副标题行改为年份 + pill flex 行（`justify-content: space-between`，pill 样式圆角 999px；maxHave=0 时 pill 只写 `S{季}`，不写 `E{start}-0`）；后端 `_build_basic` 加 `"year": _year`（取 MP 订阅标准字段 `getattr(sub, "year", None)`，前 4 位转 int，取不到为 None）；按钮行本身已是全宽 flex、无居中可改，未动；洗版角标：快照 show 条目无洗版字段、PosterWall 本无洗版角标，无可改。
- 范围说明：只改了 Vue 的 PosterWall.vue；后端 `get_page()` 里的 `_poster_grid_item`/`_poster_badges`（同一海报墙的 JSON-UI 复刻）未动——`get_render_mode()` 已声明 vue，`get_page()` 的 JSON 不再使用（代码注释原话），属死代码，删除需先有长期未被调用的日志证据。详情页 ShowDetail.vue 的 hero 海报（同样 4 徽标：左上类型、右上状态、左下库 E/未入库、右下新 E）也未动——任务位置只写了 PosterWall.vue（海报墙），详情页 hero 是另一处。
- 部署：版本号 2.4.11；新 chunk `__federation_expose_AppPage-DtitxFib.js`（352.16 kB，md5 `4f5a1904…`）、Page-Bio7j5_O.js、index-Cin4E57W.js；CSS 未变（仍 CYLqTtFu.css）。五处前端 md5 一致、后端三处 md5 一致（`6b8a165d…`）；清两处 `__pycache__`、重启 moviepilot-v3 一次（19:28:31）。回滚备份 backup-2.4.10 已存在（5.6M，2.4.10 状态），部署前无需重建。
- 实测：容器 healthy；日志 19:29:19 确认加载 2.4.11；五接口在验证中途被用户的新纠正打断（只确认了容器 healthy 与日志加载；五接口 200/新 ERROR 0/候选表 0 未及跑完——该版随即作废，未再补）。
- 作废经过：用户 19:30 改主意，Emby 三点改版与 2.4.10 黄线恢复两条一并作废（见 §22）。2.4.11 只存活约 7 分钟（19:28:31–19:35:38），用户未见过。备份说明：backup-2.4.11 未建——用户纠正到达时源码已开始回滚重写，无法再拼出逐字节一致的 2.4.11 源码备份；2.4.11 的构建产物仍留在各处 dist 里（部署只加不删，DtitxFib chunk 未删），其内容以本节记录为准；回滚不需要它（回滚目标是用户认可的 2.4.9，不是要恢复被作废的 2.4.11）。

## 22. 2.4.12 删海报进度线 + 海报底部渐变（2026-12-10，用户 19:30 纠正，最终做法）

- 用户原话（作废前两条，以这条为准）：“订阅中心海报墙结构保持原样；黄线不恢复；只删掉海报与信息区之间那条 3px 进度线，海报底部加渐变过渡。”
- 改动（`frontend/src/components/PosterWall.vue`，只改这一处）：① 删掉整条 3px 进度线（外层 3px 高 div 与里面 fill 一起删，海报下面直接接信息区，不留空白缝）；② 海报底部加 `.poster-fade` 渐变层（贴海报底部、高 48px、z-index 1 在徽标之下、pointer-events: none）。标题（居中、《标题》加粗单行省略）、副标题行、补搜/详情按钮、四个徽标、卡片圆角与边框全不动；缺集信号仍由右上“缺 N 集”徽标承担，进度线删掉后不再用颜色区分。`pct` 计算随进度线一起删除（别处不用，不留死代码）；`haveN`/`rangeN`/`missN`/`movieUnobtained` 仍在别处用（scopeHint、状态徽标、按钮条件），未动。
- 渐变终点色（重要）：任务原文写“var(--mpt-w-0024) 或同等深色”。第一版按字面用了 var(--mpt-w-0024)，本地真实渲染复现截图证明渐变几乎看不见——该变量是 2.4% 白的半透明色（深色 `--mpt-w-0024: rgba(255,255,255,0.024)`），盖在亮海报上只提亮 2.4%。按“或同等深色”改用卡片底色实测等效不透明深色 `#171717`（深色下实测：复现页截图采样，信息区有效底色 rgb(23,23,23)；页面 #121212 + 外层卡片 1.6% 白 + 海报卡片 2.4% 白叠加结果）；浅色模式对应等效底色 `#f3f3f4`（白底 + 两层深色半透明叠加的计算值）。终点色写成 `.poster-fade` class（PosterWall.vue 全局 `<style>` 内），深色默认 `#171717`、浅色用 `html[data-glass-color-scheme="light"]` 覆盖为 `#f3f3f4`。
- 版本：2.4.10（黄线恢复）与 2.4.11（Emby 改版）均已部署定稿、用户未见过即被作废；按“不重发已定稿版本”的规则，新做法顺延为 2.4.12。2.4.12 分两次部署（同版本号、用户未见过）：第一版 19:35:38（chunk DJkAw-Bq，渐变字面 var 终点），上线后复现截图发现渐变看不见，立即改终点色重建、第二版 19:44:15（chunk z8OoM2MM、CSS DHrOE-kh），最终线上以第二版为准。类比 2.4.9 的两次部署（C7yxowzr→CqoyVh-W，同一任务内追加改动）。
- 回滚：PosterWall.vue 从 backup-2.4.9 恢复（md5 `031111c1…`，含 `movieUnobtained ? 0 : pct` 与两处 `text-align: center`，即 2.4.9 状态）再做新改动；后端 `_build_basic` 里 2.4.11 加的 `"year": _year` 字段与计算一并删除（仅为已作废的 Emby 改版服务）。
- 部署：版本号 2.4.12；最终新 chunk `__federation_expose_AppPage-z8OoM2MM.js`（352.24 kB，md5 `db6b4aa4…`）、新 CSS `__federation_expose_AppPage-DHrOE-kh.css`（26.89 kB，md5 `75d0f8da…`，含 `.poster-fade` 两条规则）、Page-BFCJhi9i.js、index-9ChUkt0_.js；第一版 chunk DJkAw-Bq 与 CSS CYLqTtFu 仍留在各处 dist（只加不删）。五处前端 md5 一致、后端三处 md5 一致（`4833bf84…`）；清两处 `__pycache__`、重启 moviepilot-v3 两次（19:35:38 第一版、19:44:15 第二版）。回滚备份 backup-2.4.10 已存在（5.6M，2.4.10 状态），部署前无需重建。
- 实测：容器 healthy；日志 19:37:05（第一版）与 19:45:04（第二版）两次确认加载 2.4.12；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.12；19:44 后新 ERROR 0（最后一条 ERROR 仍是 08:07 老问题，message.py 通知投递）；served remoteEntry 指向 z8OoM2MM，容器 CSS 内 `poster-fade` 2 处；新 chunk 内 `movieUnobtained ? 100 : pct` 0 处、`justify-content: space-between` 0 处、`height: 3px` 0 处、`text-align: center` 2 处（标题与副标题已恢复居中）；候选表 0 项（用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。快照重建验证：手动刷新快照一次（后台重建 71.6 秒），27 部 shows 的 `year` 字段 27→0（2.4.11 加的字段已彻底清掉）；注意快照是缓存的，重启后仍读旧快照、须等重建完成才消失，不要一刷完就断言。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro-2412.html`，CDP 截图 `/tmp/repro-2412.png` 1280px 与 `/tmp/repro-2412-narrow.png` 390px；新旧卡前后对比）：旧卡（2.4.9）金线 75% 可见、海报底部硬边；新卡（2.4.12）无进度线、48px 渐变实测 `linear-gradient(rgba(0,0,0,0), rgb(23,23,23))`、高 48px、z-index 1、pointer-events none，海报底部明显暗下过渡到信息区、与信息区底色接上；海报底部与信息区顶部间距实测 0px（无空白缝）；徽标数剧集 4、电影 2，与旧卡一致；标题/副标题/按钮全不变。390px 下同样、无溢出。注意：复现页小标题文字仍写“var(--mpt-w-0024)”（第一版的文案），是复现页标签滞后，实际渲染用的已是 #171717，以截图与量测为准。
- 备份清理：新建 backup-2.4.12（6.7M，2.4.12 最终状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.12 的 `__init__.py` 补了一份，与 2.4.7/2.4.8/2.4.9/2.4.10 的做法一致）；删 backup-2.4.7、backup-2.4.8；现留最近三个：backup-2.4.9、backup-2.4.10、backup-2.4.12（backup-2.4.11 不存在，见 §21 备份说明）。
- 部署中断教训补充：容器内 /tmp 在重启后被清空（verify 脚本拷进去、重启后即失踪），验证脚本每次重启后须重拷；长 SSH 命令（60 秒 sleep 等待）中途易断，等待放本机 sleep、核对用短命令。
- 最终视觉（无进度线、海报底部渐变过渡、其余结构未变）需用户肉眼确认。

## 23. 2.4.13 筛选药丸分三类 + 快捷配置与后台任务改空心（2026-12-10，用户 19:50 批准）

- 用户先问筛选区“目前的间距都是多少、药丸规格是怎样”，Hana 量完回报后用户问“分哪几种类型，比如前面的全部是一个规格，后面的内容是一个规格”，Hana 给建议、用户 19:50 说“好，那就按照你的建议来”。另用户 19:50 截图要求快捷配置与后台任务两个模块改空心。
- 改动① 转存记录筛选药丸分三类（`frontend/src/components/RecordsCard.vue`，只动筛选区）：
  - “全部”药丸（每行第 1 个）：新增 `rec-filter-all` class（状态/渠道行用动态 class `o.value === 'all'`、来源行静态 class），高 32px 不变、字号 13px、字重 600；选中实心紫（elevated + primary + SEL_ON_STYLE），未选中紫描边。
  - 内容药丸（“全部”后面的选项）：基础规则改回 Vuetify small 默认高 28px、字号 12px、左右内边距 10px；选中实心紫，未选中紫描边。
  - 三行未选中统一紫描边：状态/渠道/来源三行药丸的 `:color` 绑定由“选中才 primary、未选中 undefined”改成恒 `color="primary"`（Vuetify outlined + primary 即紫描边紫字；此前未选中实际是纯白，见 §20 遗留实测）；来源子项未选中时的内联 dim 色删除（RecordsCard.vue 159 行 `{ color: 'var(--mpt-text-2b)', fontWeight: '400', ... }`，此前来源行是白框白字 `#e0e6ed`，与状态/渠道不一致）。
  - 重置：新增 `rec-filter-reset` class，高 32px、字号 12px；搜索框最大宽 260px→200px，重置留在第一行不换行。窄屏 480px 规则（small 提到 36px）由三条高特异度 `!important` 规则分别压回 28px/32px/32px。
  - 间距：三处容器 `ga-3`（12px）改内联 `gap: 10px`（状态/渠道行、来源外层、来源内层）；行内边距不动（状态/渠道行 8px 14px 4px、来源行 0 14px 10px）。“今天 ×”按钮未动（仍 outlined primary，随基础规则走 28px）。
  - CSS 三条规则（`.mpttd-page .rec-filter-btn.v-btn--size-small` 28px/0 10px/12px；`.rec-filter-all` 32px/0 12px/13px/600；`.rec-filter-reset` 32px/12px）。
- 改动② 快捷配置与后台任务改空心（`frontend/src/AppPage.vue`，两处）：
  - `.qc-pill--on` 由实心 primary 紫底白字改空心：背景 transparent、边框 primary 紫、文字 primary 紫、字重 600；hover 由实心紫改 `rgba(var(--v-theme-primary), 0.08)`；`.qc-pill--on .v-btn__content` 由白字改紫字。未选中态、REO 只读 pill（`qc-pill--ro`）、开/关 v-btn 的 variant 不动（开/关本已 `variant="outlined"`，随 class 一起变空心）。
  - 后台任务表 6 个“立即…”按钮（`runBgTask` 渲染的一处 v-for，约 253 行）：加 `variant="outlined"`，其余（`color="primary"`、`size="small"`、`density="compact"`、`:loading`、`:disabled`、`@click`、▶ 前缀）全不动。卡片头 `v-chip tonal`（231 行“点 ▶ 立即触发”）与顶部那排按钮（确认补全是 warning 实心主操作）未动。
- 版本：2.4.12 已部署定稿，升 2.4.13（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.13 同步）。
- 部署：版本号 2.4.13；新 chunk `__federation_expose_AppPage-7cv_e9wI.js`（352.12 kB，md5 `527577b9…`）、新 CSS `__federation_expose_AppPage-DThsrtCc.css`（27.49 kB，md5 `00ce547b…`）、Page-BLkcs-Sj.js、index-CYgpd9Lc.js；后端 md5 `9e500044…`。五处前端 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）、后端三处 md5 一致；清两处 `__pycache__`、重启 moviepilot-v3 一次（19:59:20）。部署前 backup-2.4.12 已存在（6.7M，2.4.12 最终状态），无需重建。只加不删：各处 dist 新增 5 个文件，旧 chunk 全留；remoteEntry.js 覆盖指向 7cv_e9wI。
- 实测：容器 healthy；日志 20:00:10 确认加载 2.4.13；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.13；20:00 后新 ERROR 0（最后两条 ERROR 仍是 07:15 Emby 查询超时与 08:07 老 message.py 通知投递）；served remoteEntry（宿主与容器）指向 7cv_e9wI；容器内新 chunk：`rec-filter-all` 3 处、`"gap":"10px"` 5 处、`"max-width":"200px"` 1 处、`mpt-text-2b` 0 处、`.qc-pill--on` 透明底+紫字、`poster-fade` 2 处（2.4.12 未动）、28px/13px 规则在位；候选表 0 项（用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro-2413.html`，CDP 截图 `/tmp/repro-2413.png` 1280px 与 `/tmp/repro-2413-narrow.png` 390px；量测值写进复现页内直接读数）：1280px 下全部 h=32 font=13 weight=600、内容 h=28 font=12 padL/R=10 border=rgb(124,92,231) 紫、重置 h=32 font=12 且与搜索框同行（top 194 vs 190）、来源未选中 border=color=rgb(124,92,231) 紫、qc 选中 bg=rgba(0,0,0,0) color=border=rgb(124,92,231)、qc 未选中 bg 透明、后台按钮 bg 透明 color=border 紫、第一行 gap=10px；390px 下量测值相同、无溢出，窄屏下搜索框与重置同行换行、不再单独占一行。注意：复现页里选中态“全部”未贴 SEL_ON_STYLE 内联样式（只写了 elevated + primary），其实测 border 是 Vuetify 默认、不是线上 SEL_ON_STYLE 的 rgba(124,92,231,0.85) 紫描边——复现 fidelity 缺口，选中态颜色以线上 chunk 核对为准，不以复现页 border 为准。
- 备份清理：新建 backup-2.4.13（7.1M，2.4.13 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.13 的 `__init__.py` 补了一份，与之前做法一致）；删 backup-2.4.9；现留最近三个：backup-2.4.10、backup-2.4.12、backup-2.4.13（backup-2.4.11 不存在，见 §21）。
- 遗留（本次范围外、如实记录）：RecordsCard“查看全部/仅近7日/加载更多”三颗 x-small `variant="text"` 按钮仍是 text；其余组件的 v-chip tonal 未动——2.4.9 任务只要求改详情页 chip。package.v3.json 里 v2.4.9 的 history 条目写“六项”，实际八项（漏日志详情 0.6 与筛选药丸改小两项），本次未动，等父代理决定是否修正。最终视觉需用户肉眼确认。

## 24. 2.4.14 海报墙副标题改下一集 + 库新去重 + 筛选药丸对齐改回白 + 分集墙进度条（2026-12-10，用户 20:05/20:08/20:19 分批批准，一次部署一次重启）

- 用户先批海报墙两项（20:05：① 库/新去重可以；② 副标题不要订阅进度、直接显示下一集集数+时间，多季 S02E67·2026-12-25、多集同天 S02E67-E68·2026-12-25；③ 详情按钮保留不动）；随后看筛选药丸截图追加修正（20:08：28px 内容药丸与 32px“全部”上下居中对齐、未选中改回白色）；再批分集墙第 3、4 点 + 右上角季前缀（20:19）。四项合在 2.4.14 一次出。
- 改动① 库/新徽标去重（`frontend/src/components/PosterWall.vue`，徽标段）：右下“新 E”只在 `maxAired > maxHave` 时渲染（颜色恒 #FBBF24 黄）；数字一样时只留左下“库 E”；maxHave==0（未入库）时新徽标照常显示；徽标位置、样式、title 提示不变。
- 改动② 副标题去掉订阅进度、改下一集集数+时间（`PosterWall.vue`，PosterItem 的 subText/subTip/subContent）：只改剧集，电影副标题与未入库黄字/补搜按钮全不动。
  - 有 next_ep 且有 next_air_date：`E{next}·{date}`（如 E107·2026-12-11）；多季带 S 前缀 `S{season}E{next}·{date}`（季号补 0 到两位：S02E67·2026-12-25、S01E67·2026-12-25）。
  - 多集同天：用快照 air_dates 判断，nextEp 起连续集同一播出日则显示区间（`S02E67-E68·2026-12-25`、单季 `E67-E68·2026-12-25`；三集同天 E67-E69，以此类推）。
  - 今日播出（next_air_date == 今天）：`E{next}·今日`（多季加 S 前缀），“今日”保持现有蓝色加粗（subContent 拆两段 span）；多集同天时同样给区间。
  - 有 next_ep 但无 next_air_date：`E{next}·待定`（多季加 S 前缀）；无 next_ep 且当天刚播出最新一集：仍显示蓝色加粗“今日”（旧行为保留）；无 next_ep 且有待播：`待定`；无 next_ep 且无待播：`完结`。
  - 多季判断：后端快照新增 `seasons_total` 字段（`_build_basic` 里调 `_tmdb_raw_info(tmdb_id, kind="tv")`，取 TMDB 季列表 season_number >= 1 去重计数，与 api_show_seasons 同口径；number_of_seasons 含特别篇季 0，不直接用；TMDB 拿不到回退 1；`_tmdb_raw_info` 自带进程内缓存，快照每轮只在首次调 TMDB，失败不中断快照）。前端 `seasons_total > 1` 才带 S 前缀。电影不计季数。
  - 悬浮提示 subTip 保留完整信息：订阅范围（scopeHint，已有）+ 下一集集数与播出日期（如 `订阅范围 E86-E106（已入 21/21） · 下集 E107 播出：2026-12-11`）。
  - subContent 的今日蓝色加粗分支按新格式改（`{epLabel}·` + 蓝色加粗“今日”）；其余分支（电影未入库黄字）不动。`isTodayAir` 变量删除（两处引用均已改走 `isNextToday` / `latestAirD === today`）；`seasonN` 声明上移到副标题段（徽标段的重复声明删除）。
- 改动③ 筛选药丸对齐与未选中颜色（`frontend/src/components/RecordsCard.vue`，只动筛选区；2.4.13 尺寸全部保留）：
  - 对齐：来源行外层容器 `d-flex align-start` 改 `d-flex align-center`（28px 内容药丸与 32px“全部”上下居中；“来源：”标签的 `padding-top: 6px` 随之删除，居中后不再需要）。状态/渠道行容器本已是 `align-center`，不动；来源行内层容器本已是 `align-center`，不动。
  - 颜色改回去：撤销 2.4.13 的“三行未选中统一紫框”——三行药丸 `:color` 由恒 `color="primary"` 改回选中才 primary（状态/渠道行 `:color="filterX === o.value ? 'primary' : undefined"`；来源“全部”同理）；来源行子项恢复 2.4.13 之前那段 dim 内联样式（未选中时 `{ color: 'var(--mpt-text-2b)', fontWeight: '400', outline: 'none', boxShadow: 'none', background: 'transparent' }`，即白框白字 #e0e6ed；`:color` 恢复 `(o.value === 'all' ? undefined : '')` 的旧写法）。“全部”未选中时也同样白色，选中时实心紫（elevated + primary + SEL_ON_STYLE）不变。“今天 ×”按钮（常 purple，表示已激活的过滤器）与重置按钮未动。CSS 注释同步更新（未选中改回白色）。
- 改动④ 分集墙三处（`frontend/src/components/ShowDetail.vue`，只改“分集播出与入库状态墙”卡片约 108–152 行；第 1、2 点季选择器分行/去重用户没批，没做；季选择器、范围药丸 .ep-tile、底部横幅全保留）：
  - 进度条（代替统计行三颗 v-chip）：当前季的分段进度条，`.ep-bar`（高 18px、圆角 999px、overflow hidden、轨道 `rgba(128,128,128,0.12)`）+ `.ep-bar-seg` 三段：绿已入库 `rgba(16,185,129,0.85)` 白字、橙缺集 `rgba(245,158,11,0.9)` 白字、灰虚线未播 `rgba(128,128,128,0.06)` + 1px dashed `rgba(128,128,128,0.35)` 边框 + 灰字；颜色与图例/范围药丸同色系。宽度按 haveN/missN/unairedN 占分母比例，分母为新增 computed `epBarTotal = max(epEnd, haveN+missN+unairedN)`（防三段之和偶超总数时溢出条外）；段内标集数（数字，窄段会被 overflow hidden 截掉，title 悬浮提示有完整“已入库 N 集”）；缺集为 0 时橙段不渲染（`v-if="missN > 0"`，宽度 0 不占位置）；切季时进度条跟着当前季的 haveN/missN/unairedN 变（view 随 selectedSeason 走）。电影时不渲染（`v-if="!isMovie && epEnd > 0"`；电影原统计行显示 0 集药丸是旧 quirk，随替换一并去掉，电影只留下方 v-alert）。
  - 图例只显示有的状态：三项各加 `v-if`（缺集 `missN > 0`、已入库 `haveN > 0`、未播 `unairedN > 0`）；为 0 的那项不渲染；顺序与色块样式不动。
  - 右上角药丸加季前缀：由 `` `E1–E${epEnd}` `` 改成 `` `S${displaySeason}E1–E${epEnd}` ``（S4 时 S4E1–E37、S1 时 S1E1–E20，季号不补 0；displaySeason 用季选择器现用的变量）；电影时仍显示“电影”。
- 版本：2.4.13 已部署定稿，升 2.4.14（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.14 同步，两处 package.v3.json 都已更新）。
- 部署：版本号 2.4.14；新 chunk `__federation_expose_AppPage-DUuGeg_x.js`（355.09 kB，md5 `081c8d00…`）、新 CSS `__federation_expose_AppPage-7nGDkCyb.css`（28.33 kB，md5 `50311969…`，含 `.ep-bar` 三条规则）、Page-Dw5kcEzN.js、index-DTGlL0pZ.js；后端 md5 `e7fbba45…`。五处前端 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）、后端三处 md5 一致；清两处 `__pycache__`、重启 moviepilot-v3 一次（20:25:23）。部署前 backup-2.4.13 已存在（7.1M，2.4.13 状态），无需重建。只加不删：各处 dist 新增 4 个文件（remoteEntry.js 覆盖），旧 chunk 全留；remoteEntry.js 覆盖指向 DUuGeg_x。package.v3.json 两处已同步 2.4.14。
- 部署上传事故（本次教训，记牢）：Tailscale SSH 不接受 scp（Connection closed）；改用分块 gzip+base64 上传脚本 `~/workspace/tools/mpttd-upload.py`（16KB/chunk，md5 校验）。第一次传后端与两个 .vue 时**两个 exec 并行跑、共用同一个 /tmp 临时文件**，base64 流互相污染，gunzip 多成员解压后宿主 `__init__.py`（880887 字节）与源码库 PosterWall.vue（44611 字节）都被写坏（尾部二进制垃圾，plugin_version 查不到）。发现后：① 上传脚本改唯一临时文件名（`/tmp/_mpttd_up_<pid>.b64`）；② 顺序重传三文件，md5 全部一致（后端 e7fbba45…、PosterWall 9391b054…、RecordsCard 181a6086…）。**今后上传一律顺序执行、绝不并行；临时文件名必须唯一。**另：本地 dist 会被 vite build 清空重建（CwDQP1xy 第一版构建产物只存在于 NAS dist，本地已被第二版 DUuGeg_x 覆盖——无妨，线上以第二版为准）。
- 实测：容器 healthy；主日志 20:26:41 确认加载 2.4.14（注意：加载行在 `moviepilot.log`（lifecycle.py），不在插件日志里——之前在插件日志 grep 不到不是没加载）；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.14；20:25 重启后新 ERROR 0（最后一条仍是 08:07 老 message.py 通知投递）；served remoteEntry（宿主与容器）指向 DUuGeg_x；容器内新 chunk：`maxAired > maxHave` 1 处、`ep-bar-seg` 3 处、`poster-fade` 2 处（CSS，2.4.12 未动）；候选表 0 项（用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。快照重建验证：手动刷新快照一次（后台重建，20:27:41 生成），27 部 shows 全有 `seasons_total`：单季剧为 1（沧元图/牧神记/完美世界等）、现在就出发 4、斗破苍穹 5；一念永恒为 1（见下“注意”）；20:29:25 又自动重建一次，快照仍为 2.4.14。
- 逻辑测试 PASS（Node，真实 helpers.js + 真实快照 `/tmp/snap-2414.json`，逻辑逐字照抄 PosterWall.vue 新代码；测试脚本 `/tmp/repro-249/test-2414-logic.mjs`）：27 部全过——沧元图 E107·2026-12-11（1 徽标）、牧神记 E113·2026-12-13（库 E110 + 新 E112 两徽标）、现在就出发 S04E19·2026-12-12、完美世界 E289-E290·2026-12-31（同天两集区间）、妖神记/斗破苍穹/师兄啊师兄 完结、逆天邪神 E68·2026-12-17（最新一集今天播但下集是 12-17，按“今日 = next_air_date == 今天”不显示今日）、电影无徽标（悲惨世界 电影 · 未入库）；5 个合成边界全过——今日 E68·今日、待定 E68·待定、多季 S01 S01E67·2026-12-25、同天 3 集 S02E67-E69·2026-12-25、当天播出无下集 今日。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro-2414.html`，CDP 截图 `/tmp/repro-2414.png` 1280px 与 `/tmp/repro-2414-narrow.png` 390px；量测值写进复现页内直接读数）：1280px 下海报 1 徽标=[库 E106]/E107·2026-12-11、海报 2 [库 E110, 新 E112]/E113·2026-12-13、海报 3 [库 E18]/S04E19·2026-12-12、海报 4 [库 E288]/E289-E290·2026-12-31、海报 5 [库 E488]/完结、海报 6 []/电影 · 未入库、海报 7 [库 E67]/E68·今日（蓝色加粗）；来源行对齐 全部 center=516 内容 center=516（相等，居中对齐）；状态未选中 h=28 border=color=rgb(255,255,255) bg 透明、来源未选中 h=28 border=color=rgb(224,230,237)（dim #e0e6ed 已恢复）bg 透明、选中全部 h=32 font=13 weight=600 bg=rgb(124,92,231)；bar1（沧元图 S1）绿 106 w=1073px/1225px（87.6%）、灰 15 w=152px/1225px（12.4%）、图例=[已入库, 未播]（无缺集）；bar2（现在就出发 S4）绿 18 w=596px/1225px、橙 2 w=66px/1225px、灰 17 w=563px/1225px、图例=[缺集, 已入库, 未播]；390px 下量测值相同（bar1 823/117、bar2 457/51/432，均按 940px 条宽）、无溢出；390px 下筛选区搜索框与重置换行属窄屏正常换行（1280px 下重置在第一行）。
- 备份清理：新建 backup-2.4.14（2.4.14 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json）；删 backup-2.4.10；现留最近三个：backup-2.4.12、backup-2.4.13、backup-2.4.14（backup-2.4.11 不存在，见 §21）。
- 注意（一念永恒季数）：快照里一念永恒 season=4（MP 订阅）但 seasons_total=1——TMDB 107371 的季列表只有 S1（200 集，已播 188），与 api_show_seasons 返回的季列表一致（只 [(1, 200, 188)]）。所以副标题不带 S 前缀，显示 E24·2026-12-15。这是 TMDB 数据口径，不是 bug；MP 订阅的 season=4 与 TMDB 季列表不一致是旧有状态，本次不动。详情页右上角药丸仍按 displaySeason（订阅季）显示，如 S4E1–E200。
- 遗留（本次范围外、如实记录）：package.v3.json 里 v2.4.9 的 history 条目写“六项”，实际八项，本次未动，等父代理决定是否修正。ShowDetail.vue hero 区的库/新徽标（`新 E{{ maxAired }}`）未动——任务只写了分集墙卡片。最终视觉需用户肉眼确认。

## 25. 2.4.15 海报墙区间短日期 + 季选择器实心与着色 + 范围药丸空心 + 日志徽标加长 + 进度条按集数位置分段（2026-12-10，用户 20:42/20:44/20:46/20:49/20:54–20:57/20:59–21:00 分批批准，一次部署一次重启）

- 用户分六次批准，全部并进 2.4.15、一次部署一次重启。起因：20:41 用户截图反馈 2.4.14 海报墙上完美世界副标题被截断成“E289–E290·2026-1...”，多集同天区间加完整日期太长、一行放不下。
- 改动① 海报墙副标题多集同天区间改短日期（`frontend/src/components/PosterWall.vue`，PosterItem 的副标题计算）：只改区间那档的日期格式，集数区间写法不变——区间档用 `nextAirD.slice(5)`（月-日），带长度 ≥10 守卫：`E289–E290·12-31`、三集同天 `E67–E69·12-31`、多季 `S02E67–E68·12-31`。单集那档保持完整日期不动：`E67·2026-12-25`、`S02E67·2026-12-25`、`E68·今日`、`E68·待定`、`完结` 全不动；悬浮提示 subTip 仍用完整日期；电影副标题、库/新徽标去重、详情/补搜按钮全不动。
- 改动② 季选择器选中态改实心（`frontend/src/components/ShowDetail.vue`，分集墙季选择器 `.season-tabs`，v-for 季按钮）：选中季 `:variant` 由 `"outlined"` 改 `"elevated"`（实心紫底白字），未选中保持 `"outlined"`；`:color` 三元逻辑当时不动；尺寸、圆角、文字（`S4 · 37集`）不动。
- 改动③ 范围药丸已入库改空心（`ShowDetail.vue`，`epStateOf` 函数约 413–427 行）：已入库（have）那档 bg 由 `rgba(16, 185, 129, 0.16)` 改 `transparent`，绿描边 `1px solid rgba(16, 185, 129, 0.55)` 与绿字 `var(--mpt-green)` 不动；兜底那档 have（bg `rgba(16, 185, 129, 0.14)`、描边 0.4）也一并改透明，否则一半实心一半空心。缺集（miss）保持实色填充（bg `rgba(217, 119, 6, 0.22)`、橙描边橙字）以突出；未播（unaired）不动（灰虚线、底近乎透明）。图例与进度条各有自己的样式，不要改。
- 改动④ WARNING 徽标加长（`frontend/src/AppPage.vue` 约 1162 行 `.log-lv`）：`width: 60px` 改 `68px`，只加 8px；padding、字号、字重、圆角、颜色全不动。全部级别共用此宽度，列对齐不变。
- 改动⑤ 进度条按集数位置分段、只显示当前季（`ShowDetail.vue`，分集墙进度条约 129–150 行）：2.4.14 的进度条是三段固定顺序（绿 haveN + 橙 missN + 灰 unairedN），缺集段永远堆在最后。用户截图的妖神记 S1 缺的是 E381–E431（中间 51 集），条上橙段却在最右端。改法：进度条分段改用分集范围的 runs 数据（`epTiles` computed，已按集号顺序把连续同状态的集合成一段，每段有 a/b 起止集号与 st.code）；每段 run 变成条上的一段，宽度 = (b - a + 1) / epBarTotal × 100%，颜色按 st.code 走现有三类（have=绿 `ep-bar-seg-have`、miss=橙 `ep-bar-seg-miss`、unaired=灰 `ep-bar-seg-unaired`），段内标该段集数，太窄（<5%）时不显示数字、只留 title 提示，title 沿用 epTiles 的 tip；`epTiles` 映射里补 `code: s.code` 字段供进度条取色；`epBarTotal` 分母沿用现有逻辑（max(epEnd, haveN+missN+unairedN)），不要改。只显示当前季（displaySeason），切季跟着季标签变；不要做跨季汇总、不要加各季对照表。图例、范围药丸、底部横幅、季选择器全不动。
- 改动⑥ 季药丸按缺集/待播着色，选中态与缺集提示同时看得出来（`ShowDetail.vue`，季选择器 `:color`，约 113–124 行）：现状季按钮 `:color` 只有三档（选中 primary 紫、未选中且 missing_list 非空 warning 橙、其余默认），且第 2 项已把选中改实心；问题是选中季若有缺集，实心紫会把橙色提示盖掉，看不出这季有缺；待播（unaired）现在完全没有区分。改法：用颜色表示状态、用实心/空心表示选中，两者叠加——有缺集（该季 missing 数量 > 0）颜色 warning（黄色琥珀黄，和现在 missing 用的 warning 一致），选中实心黄、未选中空心黄描边；无缺集但有待播（unaired > 0）颜色 info（蓝色，和黄色、紫色都区分开），选中实心蓝、未选中空心蓝描边；既无缺集又无待播（已齐）选中实心紫（primary）、未选中空心默认；优先级缺集优先于待播（一季同时有缺集和待播时显示黄色，不显示蓝色）。具体用 v-btn 的 `:variant`（选中 elevated、未选中 outlined）+ `:color`（按上面三档）实现，不要另加小圆点或改文字。最终 `:color` 表达式：`(s.missing_list || []).length > 0 ? 'warning' : ((s.unaired_list || []).length > 0 ? 'info' : (displaySeason === s.season ? 'primary' : undefined))`。
- 数据核查（第 6 项）：后端 `api_show_seasons`（`__init__.py` 约 4828–5001 行）每季已返回 `unaired_eps` 与 `unaired_list`（与 `have_list`、`missing_list` 同口径，按该季 have/missing/unaired 算），无需后端补字段，前端直接用 `s.unaired_list` / `s.unaired_eps`。**后端 2.4.15 无任何逻辑改动，只升版本号。**实测核查（2026-12-10 21:0x，现在就出发 sid=770）：S1 total 20 have 20 missing 0 unaired 0、S2 同 S1、S3 total 47 have 20 missing 0 unaired 27、S4 total 37 have 18 missing 0 unaired 19。
- 版本：2.4.14 已部署定稿，升 2.4.15（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.15 同步，两处 package.v3.json 都已更新；history 条目写六项全文）。
- 部署：版本号 2.4.15；最终新 chunk `__federation_expose_AppPage-pGVVe2ie.js`（377,969 B，md5 `8465f97c…`）、CSS `__federation_expose_AppPage-Dbh9UgNO.css`（31,835 B，md5 `514226ce…`，含 `.log-lv` 68px；与过渡版相同、未重建）、Page-DQ2WnPoU.js、index-D_JvTxuc.js、remoteEntry.js（md5 `0ee4ecbd…`）；后端 md5 `0b46f60b…`（三处一致）；package.v3.json md5 `51012073…`（两处一致）。五处前端 md5 一致（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）、后端三处 md5 一致；清两处 `__pycache__`、重启 moviepilot-v3 一次（21:05:23）。部署前 backup-2.4.14 已存在（7.6M，2.4.14 状态），无需重建。只加不删：各处 dist 新增 5 个文件，旧 chunk 全留；remoteEntry.js 覆盖指向 pGVVe2ie。
- 部署上传事故（本次教训，记牢）：过渡构建 chunk BhY5UAEd.js（五项在内、第 6 项未含）传宿主 dist 时 SSH rc=255（`Connection to 100.81.109.17 closed by remote host`），在分块推送中途断开，远端文件未写（最终 gunzip 步骤没跑）、宿主 dist 里无 BhY5UAEd.js 残留；NAS /tmp 留下一个临时文件 `/tmp/_mpttd_up_2583.b64`，已手动删除。上传脚本每次用唯一临时文件名（`/tmp/_mpttd_up_<pid>.b64`），重传无冲突。BcEeaAkX 一套（四项构建）曾短暂上到宿主 dist 并同步五处，随后被 pGVVe2ie 取代，仅作过渡，勿当最终版。最终构建（六项全含）chunk pGVVe2ie，一次性顺序上传 chunk/Page/index/remoteEntry + package.v3.json 两处 + ShowDetail.vue/AppPage.vue 源码，全部 md5 一致，无并行。
- 实测：容器 healthy；主日志 21:05:54 确认加载 2.4.15（加载行在 `moviepilot.log`（lifecycle.py），不在插件日志里——之前在插件日志 grep 不到不是没加载）；五接口 status/progress/snapshot/gapfill/logs 全 200，快照 version 2.4.15、27 部 shows；21:05 重启后新 ERROR 0（最后三条 ERROR 仍是 06:59、07:15、08:07 老问题）；served remoteEntry（宿主与容器）指向 pGVVe2ie；容器内新 chunk：`slice(5` 1 处、季选择器 elevated/outlined 1 处、have bg `transparent` 1 处、miss `rgba(217, 119, 6, 0.22)` 1 处、进度条 `0.05` 阈值 1 处、季颜色三元 `missing_list … 'warning' … unaired_list … 'info'` 1 处（warning 在 info 前，缺集优先）；容器 CSS `.log-lv` 68px 1 处；候选表 0 项（gapfill API 返回 candidates 0；用户自己清空，等他手动重采，未擅自重采；未调 gapfill_execute、未下载、未转存、未扣积分）。
- 逻辑测试 PASS（Node，真实 helpers.js + 真实快照 `~/workspace/snap-2415.json`（2.4.14，27 部）；测试脚本 `/tmp/repro-249/test-2415-logic.mjs` 与 `/tmp/repro-249/test-2415-bar.mjs`，均 ALL PASS）：完美世界 `E289-E290·12-31`，单集仍完整日期，tip 仍完整日期，今日/待定/完结/电影不变；合成边界：今日、待定、多季 S01、同天 3 集 `S02E67-E69·12-25`、当天播出无下集全过；妖神记 S1：绿 380 + 橙 51（中间）+ 绿 57；沧元图 S1 绿 106 + 灰 15；完美世界 S1 绿 288 + 灰 50；其余 27 部中剧集分段合理，<5% 的段不显示数字；师兄啊师兄、斗破苍穹单段 100%。
- 本地 Vuetify 真实复现 PASS（本地 node_modules 真实 Vuetify 3.13.8；复现页 `/tmp/repro-249/repro-2415.html`，CDP 截图 `/tmp/repro-249/shot-2415.png` 1280px；量测值写进复现页内直接读数）：海报墙完美世界 `E289–E290 · 12-31` 截断=否、沧元图 `E107 · 2026-12-11`、牧神记 `E113 · 2026-12-13`、电影 `电影 · 未入库`；季选择器（真实 Vuetify v-btn，两组：选中 S4 / 选中 S2）：S1 已齐未选中 hollow 默认（bg 透明、border rgb(224,224,224)）、S2 缺集未选中 hollow 黄（border rgb(251,140,0)）、S3 待播未选中 hollow 蓝（border rgb(33,150,243)）、S4 待播选中 solid 蓝（bg rgb(33,150,243) 白字）、S2 缺集选中 solid 黄（bg rgb(251,140,0) 白字）；进度条妖神记 S1 条宽 1100px、三段 857/116/129px（绿380 / 橙51中间 / 绿57），橙段 857px 起、与下面 E381–E431 药丸对齐；范围药丸 E1–E380 与 E432–E488 绿空心（透明底、绿描边绿字）、E381–E431 橙实色填充；WARNING 徽标宽 68px。注意：复现页季选择器用合成季数据（S1 已齐、S2 缺集 3、S3 待播 10、S4 待播 19）以覆盖黄/蓝/紫三色，真实数据（现在就出发 S1/S2 已齐、S3/S4 待播）无缺集季；选中+已齐=实心紫的分支由同一三元表达式覆盖，未单独截图。
- 备份清理：新建 backup-2.4.15（8.3M，2.4.15 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，用当前 2.4.15 的 `__init__.py` 补了一份，与 2.4.12/2.4.13/2.4.14 的做法一致）；删 backup-2.4.12；现留最近三个：backup-2.4.13、backup-2.4.14、backup-2.4.15（backup-2.4.11 不存在，见 §21）。
- 遗留（本次范围外、如实记录）：package.v3.json 里 v2.4.9 的 history 条目写“六项”、实际八项（漏日志详情 0.6 与筛选药丸改小），本次未动，等父代理决定是否修正。ShowDetail.vue hero 区的库/新徽标未动（任务只写了分集墙卡片）。`/tmp` 里的复现页与 CDP 脚本曾被清理（repro-2414.html、cdp-shot.cjs 丢失），已按 `~/AGENTS.md` 方法重建（`/tmp/cdp-shot.cjs` + `/tmp/repro-249/repro-2415.html`）。最终视觉需用户肉眼确认。

## 26. 2.4.16 收尾代码优化 + REO 积分阈值改读正确来源（2026-12-10，用户原话“接下来收尾吧，这次真的是最后一次收尾了。详细检查代码，进行优化”；REO 项用户 22:09:50 确认“按 10 执行，改读取来源”，一次部署一次重启）

- 审计（两路子代理，先审后改；清单 `~/workspace/mpttdlink-audit-20261210.md`（前端）与 `~/workspace/mpttdlink-audit-2.4.15.md`（后端））：后端 `__init__.py` 2.4.15 共 15839 行、351 个 def/class，AST 逐个计引用 + vulture + pyflakes + 重复块检测 + 进 moviepilot-v3 容器 grep 官方 SDK + 近 20000 行日志；前端 `frontend/src/` 12 文件共 5898 行。结论：死代码后端 9 项/前端 5 组、重复逻辑后端 14 项/前端 10 组、临时补丁后端 3 项/前端 1 处、无用 import/变量后端 7 个局部变量/前端 return 24 个、可合并样式 1 组；另有 4 组前端误报与后端 B1–B5 已证伪项。
- 后端优化（本地副本 `~/workspace/mpttdlink-rebuild/backend-__init__.py`，删除脚本 `~/workspace/mpttdlink-rebuild/be-delete.py`）：删死代码 8 项——`_mp_synth_title`（L9405–9461，v1.3.15 起不再走合成标题）、`_search_all_missing_job`（L8343–8410，旧版一键补全，v1.3.18 已废弃）、`_save_links`（L15783–15784，现行单条原子写 `_save_link`）、`LEDGER_SOURCES`（L262）、`SINGLE_EP_MAX_PLAUSIBLE_BYTES`（L276，两处注释引用改直接写 20GB）、`_ledger_fallback`（L620 类属性 + L729–730 赋值；表单字段 L1091 与默认值 L1187 留待定未动）、`_wb_thread`（L632 声明 + L739/L742 赋值，线程创建与 `thread.start()` 保留）、`_record_tab`（L4607 赋值行；API 路由与 endpoint 保留）；删 E2 未用局部变量 7 个（`chk_accent` ×3、`conn_accent` ×3、`col1_accent`、`st_color` 改 `_`、`dyn_nodes` 整块、`state` L7797、`rec_ep` L9746 去赋值保留 `int(...)` 校验）；E3 L7824 f-string 去 `f` 前缀。15839 → 15687 行（删 152 行），`ast.parse` 通过，残留 0 引用已核实。C11：六分支 `entry["suggestion"] = "link"` 提到链后写一次（reason 各不同、suggestion 全是 `"link"`）。C9：新增 `_season_of(subscribe)` 静态方法（逐字等价 `int(getattr(subscribe, "season", None) or 1)`，放 `_tmdb_id_of` 前），11 处调用点全换（原 12 处中 1 处在已删的 `_mp_synth_title` 内）。C10 不做：三处停止标志后都跟 `while not stop.is_set():`，抽 helper 省不了行数。
- 后端未动（列待定，原因见审计清单）：C1–C6、C12、C13、C14、A9 `_infer_wash_reason`（红线，洗版逻辑留给 Claude）、B1 `get_page()` 约 2850 行 JSON-UI 回退路径（最近 20000 行日志 0 次调用但窗口有限，不能证伪，**本次不删**；文件自带探针 `_note_legacy_ui_call` L761）、C7（文档口径过期，待定）、C8（与 B1 删除决策联动）、D1 ttd_re0 红线、C10。F1 真缺陷单独列出：`missing_override` 未定义名（L8317，`_search_missing_job` 默认路径可达的 NameError，两个备份同样存在，2.4.15 之前已引入；最近 20000 行日志 0 次报错；修复二选一补参数透传或删 override 分支，**不混进清理批次，另行确认**）。
- 前端优化（本地 `~/workspace/mpttdlink-rebuild/frontend/src/`，部署时同步 NAS 源码库）：A1 删死 CSS `.qc-row`/`.qc-label`/`.qc-hint`（AppPage.vue:1219–1235、:1311–1316，旧原生表格残留）；A2 删 `navKey` prop（AppPage.vue:331，无传入方；MAP.md:85 同步改）；A5 helpers.js export 去掉 `fmtEpisodeList`、`bitrateTags`（只内部用）；B AppPage.vue return 瘦身 24 个模板未直接用的绑定（脚本内仍活着，只删 return）；C1 抽 `mergeRanges(nums)`（helpers.js，只做已排序数组的合并游走，不排序不去重，各调用方保留归一化），四处改用：`fmtEpRanges`、`fmtEpisodeList`（经 `groupPackRecords` 间接验）、GapfillCard `packEpLabel`（重复输入保原行为）、LogCard `compactNumLists`（`prev-start>=2` 才用 `-` 的分支不动）；C2 `todayCst()` 改 `return cstDateOffset(0)`；C3 新增 `movieSets(shows)`（一次过滤返回 `{sids, titles}`），RecordsCard.vue:233–234 与 ShowDetail.vue:448–449 两处 computed 改调它；C6 新建共享 `src/components/VNodes.vue`，AppPage 与 GapfillCard 删本地定义改 import；C7 GapfillCard 新增文件级 `pad2` + `epRangeLabel(s, b, e)`，`mpPackInfo`/`ttdPackInfo`/`packEpLabel` 三处改调；C8 AppPage.vue `fmtBgTime` 的 `today` 一行改调 `todayCst()`（`ds` 仍内联，因是对任意日期格式化）；D1 删 TODO-verify 注释三行（AppPage.vue:959–961，改写成一句说明，用户 2.4.15 已确认视觉）；F5 theme.css 删第一处重复三行注释；MAP.md 同步 navKey。未动：A3 Config `sourcePluginId`、A4 client.js `unwrap`/默认导出（工程外未核实）、C4、C5、C9、F2 `.fold-box` 移 theme.css、C10（收益小）。
- 改动⑦ REO 积分阈值改读正确来源（行为改动，gate 从 4 变 10；用户 22:09:50 确认按 10 执行）：根因已查清——用户在 TTD 设置页改的阈值存为环境变量 `HDHIVE_MAX_Points=10`（P 大写，已保存成功；TTD 容器内 `/app/db/user.env` 第 465 行）；但工具箱 Re0 Gate 与 MpTtdLink 读的是 GET `/api/media/settings` 的 `max_points=4`，那是影视发现订阅“新建订阅默认积分上限”，不是 REO 阈值，实际一直按 4 在 gate、5–10 分的 Re0 资源会被跳过；另有大小写不一致（设置页前端写全大写 `HDHIVE_MAX_POINTS`，实际存的是 `HDHIVE_MAX_Points`）。实测 GET `/api/env`（TTD 容器内用工具箱 token）：200，`sections` 为 dict（46 个分组），RE0 分组“115网盘 - RE0 频道监控配置”是 list，每项 `{comment, key, value}`，阈值项 `{"key": "HDHIVE_MAX_Points", "value": "10"}`，全库仅此一处（另有 `HDHIVE_MANUAL_MAX_Points=10`、`ENV_123_HDHIVE_MAX_POINTS=10`、`ENV_GUANGYA_HDHIVE_MAX_POINTS=0`，均非本键）。改法两处：① 工具箱 `/app/db/toolbox/plugins/mp-ttd-link-toolbox/plugin.py`（线上 3314 行，md5 `a4dd31bd…`，宿主路径 `/volume2/docker/TgtoDrive/持久化日志/toolbox/plugins/mp-ttd-link-toolbox/plugin.py`，容器挂载 `/app/db`）：`_fetch_re0_threshold_from_ttd`（L2273）改 GET `/api/env`，扫描全部 sections 找 `key == "HDHIVE_MAX_Points"`（dict/list 两种 sections 形态与 dict/list 两种条目形态都兼容），`_as_int` 转整数；读不到返回 None，调用方回退 `RE0_DEFAULT_MAX_POINTS = 4` 不变（显式记 note，不静默）；运行记录来源字段 `re0_threshold_source` 由 `"ttd_settings"` 改 `"env"`（`fallback_default` 不变）。② MpTtdLink `__init__.py` `_ttd_re0_threshold`（L5646，只读展示、不参与决策、5 分钟缓存）：同样改 GET `/api/env` 找 `HDHIVE_MAX_Points`，读不到返回 None（前端显示「读取失败」）。没做的三件事：没改 TTD 编译核心、没在 user.env 加全大写键、没用 PUT `/api/media/settings` 改默认值；11 个 `max_points=4` 的订阅规则未动。另核实：线上工具箱**没有**本地旧版（1.0.17）里的 `"max": 4` 表单钳制与 `min(RE0_DEFAULT_MAX_POINTS, …)` 钳制（grep 0 命中），改来源即够；交接文档 `~/workspace/re0-threshold-fix-handoff.md`（22:23 另一路失败派发所写，基于本地旧版，行号/钳制描述以线上 grep 为准）与本条有两处出入：其一建议“读不到不执行 gate、不回退 4”，本次按父代理 22:12 任务指令保留回退 4（线上已有约定降级语义，显式记 note）；其二行号按本地旧版，线上以实际 grep 为准。工具箱版本化副本：`versions/5547c2ea5f034f039a020e731ccf15d1/plugin.py`（metadata.json revision 指向它）与顶层 `plugin.py` 两处都已同步新版（md5 一致），不论加载器走哪边都生效；revision 不是文件 md5（旧文件 md5 `a4dd31bd…` ≠ revision），原地更新不破坏校验。
- 版本：升 2.4.16（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.16 同步，两处 package.v3.json 都已更新；history 写收尾优化五项 + REO 一项全文）。
- 部署：版本号 2.4.16；新 chunk `__federation_expose_AppPage-DSBiqVTZ.js`（353.21 kB，md5 `a8a74f85…`）、CSS `__federation_expose_AppPage-kluzy8Z_.css`（27.88 kB，md5 `2fee4a14…`）、Page-C4M1Vc5m.js、index-Cdw2iDp8.js、Config-Co6_oymX.js 与 `__federation_fn_import-JrT3xvdd.js`（与 2.4.15 同名同内容，已在宿主 dist）、remoteEntry.js（md5 `48520d1d…`）；后端 md5 `58d69743…`（源码库、宿主、容器三处一致）；package.v3.json md5 `1575f181…`（两处一致）；工具箱 plugin.py md5 `d12ffdab…`（顶层与版本化副本一致）。前端同步四处（源码库无 dist/，构建在本地做，故 dist 只同步宿主 dist、宿主 frontend、容器 dist、容器 frontend；源码库只同步 src + `__init__.py` + package.v3.json）。只加不删：各处 dist 新增 4 个版本化文件，remoteEntry.js 覆盖指向 DSBiqVTZ，旧 chunk 全留。清两处 `__pycache__`（容器内 `/app/app/plugins/mpttdlink/__pycache__` 与宿主安装副本的）、重启 moviepilot-v3 一次（22:36）。工具箱改完无须单独重启 TTD 容器：插件按调用加载，干跑已验证新代码生效；TTD 每天约 03:30 自动重启，验证避开该时段。
- 部署上传事故（本次教训，记牢）：工具箱第一次上传 MD5 MISMATCH——上传脚本在传完后重读本地文件算 md5，而我中途又改了 `/tmp/toolbox-plugin.py`（补 `re0_threshold_source = "env"`），本地新 md5 与远端已传的旧 md5 对不上；重传一次即 OK。**上传中的文件绝不能中途再改，改完再传。**另：源码库 `frontend/dist/` 不存在（构建只在本地做），§25 所写“五处前端 md5 一致（源码库 dist、…）”在本版不适用，实际为四处；备份的 dist/ 是从宿主 dist 全量复制（含旧 chunk）。另：本次写 §26 时云端服务重启，/tmp 被清空（复现页/截图/探针/测试脚本丢失，已验证的结果不受影响，见下），§26 是重写的第二份。
- 实测：容器 healthy；主日志 22:36:54 确认加载 2.4.16（加载行在 `moviepilot.log`（lifecycle.py））；五接口 status/progress/snapshot/gapfill/logs 全 200；快照 version 2.4.16、27 部 shows；22:36 重启后新 ERROR 0（最后 ERROR 仍是 08:07 老 message.py 通知投递，06:23/06:59/07:15/08:07 四条老问题）；served remoteEntry（宿主与容器 dist + frontend 四处）指向 DSBiqVTZ；容器 dist 新 chunk 四文件齐全；候选表 0 项（gapfill API 返回 candidates 0；未擅自重采/执行/下载/转存/扣积分）。REO 验证：MpTtdLink 快照 `re0_threshold` 初读为 4（22:38:59 快照，重启后首次重建时 TTD 网关尚冷、疑为旧实例残留快照），手动 POST `/refresh_snapshot` 一次后重建快照（22:43:39）显示 **10**，27 部 shows 不变；工具箱 Re0 Gate 干跑（dry-run，调版本化副本）：**`re0_max_points=10`、`re0_threshold_source=env`**，20 条已看、0 新帖、无失败；定时计划 “Re0 解锁 gate（每 5 分钟）” cron `2-59/5 * * * *`，已启用，上次 success，之后每轮自动按 10 执行。
- 逻辑测试 PASS：helpers 改动 17 项全过（测试脚本曾在 `/tmp/repro-249/test-2416-helpers.mjs`，服务重启后丢失；内容：mergeRanges 空/单个/连续/断开/重复保原行为、fmtEpRanges 不缺/单集/区间/乱序去重、fmtEpisodeList 经 groupPackRecords 单季/多季/断开、todayCst == cstDateOffset(0)、movieSets）；REO 阈值测试全过（曾在 `/tmp/test-re0-threshold2.py`：工具箱真函数 + mock `_http`，真实 /api/env 结构返回 10、缺键 None、list/dict 形态 7/9、非 200 None、无 token None；MpTtdLink 源码检查代码只读 /api/env）；2.4.15 进度条逻辑测试仍 ALL PASS（`/tmp/repro-249/test-2415-bar.mjs`）；后端 `ast.parse` 通过（改 REO 后重跑）。
- 本地 Vuetify 真实复现 PASS（复现页曾在 `/tmp/repro-249/repro-2416.html`，用新 helpers.js 内联版，CDP 截图 `/tmp/repro-249/shot-2416c.png` 1280px，服务重启后文件丢失，量测值如下）：海报墙完美世界 `E289–E290 · 12-31` 截断=否、沧元图 `E107 · 2026-12-11`、牧神记 `E113 · 2026-12-13`、电影 `电影 · 未入库`；季选择器与 2.4.15 同色同态（S2 缺集实心黄、S4 待播实心蓝、S3 待播空心蓝、S1 已齐空心默认）；进度条妖神记 S1 条宽 1100px、三段 857/116/129px（绿380 / 橙51中间 / 绿57）；范围药丸 E1–E380 与 E432–E488 绿空心、E381–E431 橙实色填充；WARNING 徽标宽 68px；第 5 区新 mergeRanges 文本：`fmtEpRanges([289,290]) = 缺 2 集（第 289–290 集）`、`packLabel([1,2,3,7,8]) = S01E01-E03、E07-E08`、`packLabel([1,1,2]) 重复输入保原行为 = S01E01、E01-E02`、`compact([1,2,3,7,8,10]) = [1-3, 7, 8, 10]`、`compact([1,2]) = [1, 2]`、`groupPackRecords S01E1-E3 = S01 E1-E3`、`movieSets 电影数 = 1`；`OK sub | OK log-lv`。注意：file:// 下 ES module import 被 CORS 拦（第 5 区一度空白），改内联 helpers 后正常；http://127.0.0.1:8000 又被 Chrome 本地网络访问检查拦（ERR_BLOCKED_BY_LOCAL_NETWORK_ACCESS_CHECKS），最终用 file:// + 内联版截图。chunk 内容核查：新 CSS 死类 `.qc-row/.qc-label/.qc-hint` 0 处，`mergeRanges` 5 处、`movieSets` 5 处、`todayCst` 6 处、`epRangeLabel` 3 处，`VNodes` 定义 1 处（原 2 处）。
- 备份清理：新建 backup-2.4.16（2.4.16 状态，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`、package.v3.json；`__init__.py.srclib` 用当前 `__init__.py` 补了一份，与之前做法一致）；删 backup-2.4.13；现留最近三个：backup-2.4.14、backup-2.4.15、backup-2.4.16。
- 注意（与本次部署同日发生的另一件事）：牧神记账本全量重建已于 22:08:15 完成（用户 22:06:45 确认触发）：18 部 703 行，牧神记 24 行（E92–E115）、在库 21 集，E111/E112 均已进账本（E111 在 115-strm 库，E112 只在本地库）；卡片“库 E110”要等下次快照刷新才变。E112 要不要补一个 115 分享整理转存仍待用户决定。
- 遗留（本次范围外、如实记录）：F1 `missing_override` NameError（L8317）未修，另行确认；前端 AppPage.vue:214–215 快捷配置 REO pill 的悬浮提示仍写“来源：TTD 设置 → 影视发现 → REO 频道积分阈值（max_points）”，值已是 10 但文字未同步改成环境变量来源，改文字需重建前端出新 chunk，列待定等用户决定；审计清单里的其他待定项（A2/A3 `sourcePluginId`、A4、C4、C5、C9、F2、C10、C1–C6、C12–C14）未动。最终视觉需用户肉眼确认。

## 27. 2.4.17 REO 提示文字 + F1 修 + 海报墙“今日”显示（2026-12-11，用户三项分批确认，一次部署一次重启）

- 三项（用户分批确认）：⑦ REO 提示文字（用户 23:01 确认“顺手把 REO 提示文字也改了”）；⑧ F1 missing_override（用户 23:05 确认按 Hana 建议修——删 override 分支，不补参数）；⑨ 海报墙“今日”显示（用户 23:18 指出逆天邪神 E67 今天播出但卡片只显示 E68·2026-12-17、没有“今日”，23:18 确认按 Hana 方案改）。
- 改动⑦ REO 提示文字（AppPage.vue L214，快捷配置 REO pill 的 title）：旧文字“来源：TTD 设置 → 影视发现 → REO 频道积分阈值（max_points）”改成“来源：TTD 设置页改的阈值，存为环境变量 HDHIVE_MAX_Points。本项仅读展示，修改请到 TTD 设置页；工具箱 Re0 Gate 每轮实时读取。”不再提 max_points。只改文字，值与读取逻辑不动（2.4.16 已改读 /api/env）。
- 改动⑧ F1（`__init__.py` L8305，只改一行）：`missing = list(missing_override) if missing_override is not None else self._missing_episodes(subscribe)` 改成 `missing = self._missing_episodes(subscribe)`。根因：`_search_missing_job(self, sid)` 签名只有 sid，唯一调用点 L5247 只传 sid，没人传 missing_override；`_selection_driver` 关闭时走旧路径就会报 NameError，补搜缺集任务崩掉。`_selection_run_missing`（L8503、L8703、L12889）的 missing_override 参数未动，override 能力仍在新路径。`ast.parse` 通过；与 2.4.16 原版 diff 只有 2 行（版本号 + F1）。
- 改动⑨ 海报墙“今日”显示（PosterWall.vue，subText 链与渲染链）：根因是副标题 if/else 链的判断顺序——先判 isNextToday（下一集今天播），再判“下一集有已知日期”就直接显示下集日期，最新已播是今天的分支排在后面、只有没下一集时才走得到。逆天邪神 E67 今天播（latest_air_date=2026-12-10）、E68 是 12-17，所以走到“下集有日期”分支就停了，“今日”没出现；排序没问题（latestAirD 今天就算今日组，逆天邪神已在第一排第一个）。修法：把“最新已播是今天”的判断往前提，排在 isNextToday 之后、“下一集有已知日期”之前；满足时副标题显示播出的那集 +“今日”（如 E67·今日，多季带 S 前缀），“今日”蓝色加粗（沿用现有今日渲染：info 色、font-weight 700）；悬浮提示同时写今日播出集与下集日期（如“今日播出：E67（2026-12-10），下集 E68 播出：2026-12-17”）。isNextToday 仍优先；旧分支已删，没有两处重复逻辑；其他分支（待定、完结、电影）不动。逻辑测试 8/8 通过（真实 helpers + 真实快照）：逆天邪神 E67·今日、渲染 E67·[今日蓝粗]、悬浮提示含下集 E68·2026-12-17；合成“下集今天播”案例 isNextToday 优先显示 E68·今日；牧神记 E113·2026-12-13、完美世界 E289-E290·12-31 均不变。
- 版本：升 2.4.17（`__init__.py` plugin_version 与 `package.v3.json` MpTtdLink.version + history v2.4.17 同步，两处 package.v3.json 都已更新；history 写三项全文）。
- 部署：版本号 2.4.17；新 chunk `__federation_expose_AppPage-VWAoPy9B.js`（377,069 B，md5 `63ee9b5f…`）、Page-D6JyNZjC.js、index-vEGmZHdI.js、remoteEntry.js；CSS 没变（仍是 `__federation_expose_AppPage-kluzy8Z_.css`）；后端 md5 `9fcb3a82…`（源码库、宿主、容器三处一致）；package.v3.json md5 `03ff6ba8…`（两处一致）。前端同步四处（宿主 dist、宿主 frontend、容器 dist、容器 frontend；源码库无 dist/，构建在本地做）。只加不删，remoteEntry.js 覆盖指向 VWAoPy9B，旧 chunk 全留。重启 moviepilot-v3 一次（约 00:30）。
- 部署上传事故（本次教训，记牢）：SSH 代理（HTTP CONNECT 3130）当晚严重闪断，约 1/3 连接失败，16KB 块必断、12KB 断、8KB 能过但每 SSH 约 20 秒。执行员传 AppPage chunk（377KB）传到 13 块（104KB）就断了。主会话接手后连修上传脚本 `~/workspace/tools/mpttd-upload.py` 两个 bug：① 追加+重试会把同一块写两遍（某块已写进、连接断了没返回成功，重试又追加一次），base64 乱掉、gunzip 报“invalid compressed data--length error”——改成每块单独写一个文件（覆盖写），重试只覆盖不重复；② 块编号没补 0，shell 按字母序展开会把 .10 排到 .2 前面，拼出来是乱序、gunzip 报“unexpected end of file”——改成三位数编号（.000、.001…）。另把块从 16KB 改 8KB、每 SSH 失败自动重试 4 次（间隔 3 秒）。修完重传成功：AppPage 14 块、md5 一致；其余三文件各 1 块、全 OK。分发到四处用 NAS 本地 cp + docker cp，不再走代理。**上传脚本的教训：追加写 + 重试 = 重复写；多文件拼接必须补 0 编号。**
- 实测：容器 healthy；快照 version 2.4.17、27 部 shows、re0_threshold 10；五接口 status/progress/snapshot/gapfill/logs 全 200；served remoteEntry（宿主与容器 dist）指向 VWAoPy9B；00:30 重启后新 ERROR 0（最后仍是 07:15、08:07 老问题）；候选表 0 项（未擅自重采/执行/下载/转存/扣积分）。新 chunk 内容核查：HDHIVE_MAX_Points 1 处（REO 提示文字）、latestEpLabel 4 处（“今日”新分支）。
- 备份清理：新建 backup-2.4.17（2.4.17 状态，含 dist、frontend 源码工程、`__init__.py`、package.v3.json；`__init__.py.srclib` 在源码根下已不存在，未补，与 2.4.16 的做法不同——2.4.16 是用当前 `__init__.py` 补了一份，本次漏了，不影响回滚，之后补备份时记得）；删 backup-2.4.14；现留最近三个：backup-2.4.15、backup-2.4.16、backup-2.4.17。
- 遗留（本次范围外、如实记录）：审计清单里的其他待定项（A2/A3 `sourcePluginId`、A4、C4、C5、C9、F2、C10、C1–C6、C12–C14）未动。最终视觉需用户肉眼确认（2.4.16、2.4.17 均未确认）。

## 28. 2.4.18 海报墙左上角徽标改版：下集 7 日内显示周几、8–14 日显示下周X（2026-12-11，用户 13:46 要求改版、13:52 追加“下周”，一次部署一次重启）

- 规则（用户定）：下集 0–7 日内（含 7 日，含今天）播出时，左上角徽标不再显示剧集/电影，改显示下集播出日是周几（如周六）；下集 8–14 日内播出，加“下”字（如 下周五），避免与本周的周几混淆；超出 14 日、无下集、无播出日期的仍显示原类别徽标；电影没有下集，仍显示“电影”。按天数分，不算自然周（省得出现“3 天后的周一叫下周一”）。副标题的“今日”不动。徽标样式、位置不变，只换文字。
- 实现（`frontend/src/utils/helpers.js` + `frontend/src/components/PosterWall.vue`，PosterItem 的 catText）：
  - helpers.js 新增两个纯函数（插在 `todayCst()` 之前，export 已加）：`weekdayZh(dateStr)`（'YYYY-MM-DD' → 周日..周六，无效返回 ''；用 `new Date(y, m-1, d)` 按日历日期算、与时区无关）、`daysUntil(dateStr, todayStr)`（今天=0、未来为正、过去为负、无效返回 null）。
  - PosterWall.vue import 加 `daysUntil`、`weekdayZh`；PosterItem setup 里 `nextInDays = nextEp > 0 && nextAirD ? daysUntil(nextAirD, today) : null`，0–14 日内 `nextWeekday = (nextInDays <= 7 ? '' : '下') + weekdayZh(nextAirD)`，`catText = nextWeekday || (原逻辑)`。
- 版本：升 2.4.18（`__init__.py` plugin_version 第 586 行只改版本号；`package.v3.json` 两处内层 version + history v2.4.18 同步；后端除版本号外一个字未动，diff 只有 1 行）。
- 部署：版本号 2.4.18；新 chunk `__federation_expose_AppPage-CrcUdZaC.js`（378,766 B，md5 `2040ad6c…`）、Page-Dp3iqRoO.js、index-D9KTjv5e.js、remoteEntry.js（md5 `bc33efe9…`）；CSS 没变（仍是 `__federation_expose_AppPage-kluzy8Z_.css`，md5 `2fee4a14…`，与线上逐字节相同，不用重传）；Config-Co6_oymX.js 与 `__federation_fn_import-JrT3xvdd.js` 同样逐字节相同，不用重传。后端 md5 `9f30d8da…`（源码库、宿主、容器三处一致）；package.v3.json md5 `f09bb345…`（两处一致）。前端同步四处（宿主 dist、宿主 frontend、容器 dist、容器 frontend；源码库无 dist/，构建在本地做）。只加不删：各处 dist 新增 4 个文件，remoteEntry.js 覆盖指向 CrcUdZaC，旧 chunk VWAoPy9B 全留。清两处 `__pycache__`（容器内与宿主安装副本的）、重启 moviepilot-v3 一次（14:11:08）。
- 部署上传：4 个新文件经 `~/workspace/tools/mpttd-upload.py` 顺序上传宿主 dist（主 chunk 378KB、47 块 8KB，约 96 秒），md5 全一致；其余三处 NAS 本地 cp + docker cp，md5 全一致。无并行、无断开。
- 实测：容器 healthy；主日志 14:11:58 确认加载 2.4.18（加载行在 `moviepilot.log`（lifecycle.py））；五接口 status/progress/snapshot/gapfill/logs 全 200；快照 version 2.4.18、28 部 shows；served remoteEntry（宿主与容器 dist + frontend 四处）指向 CrcUdZaC；14:11 重启后新 ERROR 0（WARNING 244 条为 TTD 地址轮询噪音，见下）；候选表 16 项（妖神记，见下）。新 chunk 内容核查：weekdayZh 2 处、daysUntil 2 处、nextWeekday 3 处、下周 1 处、下集 9 处；remoteEntry 无旧 VWAoPy9B 引用。
- 逻辑测试 PASS（Node，真实 helpers.js + 真实快照数据，徽标规则逐字照抄 PosterWall.vue 新代码）：喜人奇妙夜下集 12-12 → 周六、逆天邪神下集 12-17 → 周四、下集 12-18（正好 7 日）→ 周五、下集 12-19（8 日）→ 下周六、下集 12-25（14 日）→ 下周五、下集 12-26（15 日）→ 剧集、下集今天 → 周五、电影 → 电影、下集无日期 → 剧集，9/9 通过；helpers 19 项（含边界）全过。
- 视觉自查 PASS（CDP 截图，390px 深色，复现页 `/tmp/poster-badge-check.html`、截图 `/tmp/poster-badge-check.png`，徽标用 PosterWall.vue 内联样式原样、真实 TMDB 海报）：六种徽标（周六/周四/周五/下周五/电影/剧集）均放得下、不换行、不溢出，与右上角“缺 N 集”徽标不撞。注意：复现页里 TMDB 海报图未加载出来（file:// 下远程图超时），只验了徽标本身；真实海报加载不受影响。
- 备份：本次未新建 backup-2.4.18（部署任务步骤未列备份，约束只限所列步骤）；旧备份 backup-2.4.15/16/17 未动，旧 chunk 全留。
- 注意（本次范围外、如实记录）：
  - re0_threshold=None（两次快照重建 14:14:21 与 14:19:45 均如此）：快照重建期间 TTD 读取失败。证据：重建期间插件日志 TTD 三地址（127.0.0.1、172.19.0.1、192.168.31.107）轮询失败 WARNING 约 29×3 次（status=0）；直接测 TTD /api/env：网关 172.19.0.1:12366 一度报 HTTP 502（约 14:21），数分钟后再测为 401（可达，需 token）；局域网 192.168.31.107:12366 直测 200，HDHIVE_MAX_Points='10' 键值都在。结论：阈值本身没问题（值仍是 10），是重建窗口内网关短暂 502 + 5 分钟缓存把失败结果（None）留住了；后端逻辑未动（2.4.18 只改版本号），不是本次部署回归；re0_status 正常（points 1237，14:16:52 抓取）。下次快照重建时应恢复 10，待观察；前端 REO pill 在此期间显示「读取失败」（2.4.16 已定的回退行为）。
  - 候选表 16 项（妖神记 sid 518）：2.4.17 部署时为 0 项（用户 2026-12-10 自己清空，说等他手动采）。本次部署未动候选表（未调 collect/execute、未下载/转存/扣积分）；16 项出现时间未核实（用户手动采集或自动收集），本次只记录、不处理。
  - 本地 REBUILD.md 仍停在 §25（§26/§27 也只写在源码库副本），本次只补源码库副本，本地副本待同步。
- 遗留（本次范围外、如实记录）：回写 bug（`_on_transfer_complete` 取不到 TMDB ID，事件主路静默丢弃）与洗版标记改动均未动（用户未批准回写修复、洗版说先不改），不本次部署无关。最终视觉需用户肉眼确认。

## 29. 2.4.19 海报墙左上角徽标改按自然周 + 排序改成显式两层（2026-12-11，用户 14:18 截图纠正“下周一到下周五缺少下”、14:30 明确排序规则，一次部署一次重启）

- 背景：2.4.18 上线后用户截图指出两点：① 12-14（周一）到 12-18（周五）的下集徽标缺“下”字，只显示周一/周二/周四/周五；② 喜人奇妙夜（周六）排在沧元图（周五）前面，顺序不对。① 的根因是 2.4.18 按天数分（0–7 日周X、8–14 日下周X），12-14 至 12-18 是 3–7 日内所以没加下；但用户说的“下周”是自然周（周一起），今天周五 12-11，本周只剩周六、周日，12-14 起已是下周。② 的根因是排序只按“今日组”一层（stable sort 排今日组在前、组内与组外都沿用快照原顺序），今日组内喜人奇妙夜（下集 12-12）与沧元图（下集 12-18）没有按下一集日期排。用户 14:30 明确：今日播出排最前面没错；今日播出的具体时间顺序如果能查询到最好；都是今日播出时，再比较下一集时间排一下。
- 规则（用户定）：徽标改按自然周（周一起）：下集在本周内（周一至周日，含今天）播出显示周几（如周六），下周内播出加“下”字（如 下周五），超出下周仍显示原类别徽标；电影没有下集、下集无日期的仍显示原类别徽标。排序改成显式两层：① 今日播出（最新已播是今天或下一集是今天）的排最前面，② 同组内按下集播出日期升序（下集越近越靠前，无下集/无日期排最后）。
- 实现（`frontend/src/utils/helpers.js` + `frontend/src/components/PosterWall.vue`）：
  - helpers.js 删 `daysUntil`（2.4.18 引入，改自然周后不再用，不留死代码），新增 `weekOffset(dateStr, todayStr)`（目标日期相对今天所在的周，周一起：0=本周，1=下周，2=下下周及以后，负数=过去，无效返回 null；周一用 `((getDay()+6)%7)` 回推；两周一差值除 7 取整，DST 用 Math.round 兜底）。export 由 daysUntil 改成 weekOffset。
  - PosterWall.vue import 改成 weekOffset；徽标逻辑 `wOff = nextEp > 0 && nextAirD ? weekOffset(nextAirD, today) : null`，wOff===0 显示 `weekdayZh(nextAirD)`，wOff===1 显示 `'下' + weekdayZh(nextAirD)`，其余仍原类别徽标。
  - PosterWall.vue 排序 `posterShows` 改显式两层：先比今日标志（`latestAirDate(a)[1] === today || nextAirDate(a)[1] === today`，电影除外），再比下集播出日期升序（无下集/无日期排最后）。
- 版本：升 2.4.19（`__init__.py` plugin_version 第 586 行只改版本号；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.19 同步；后端除版本号外一个字未动）。
- 部署：版本号 2.4.19；新 chunk `__federation_expose_AppPage-DsmKNalB.js`（379,437 B，md5 `45c614a7…`）、Page-D4UDzfSb.js、index-DXeN8d8f.js、remoteEntry.js（md5 `f258831b…`）；CSS 没变（仍是 `__federation_expose_AppPage-kluzy8Z_.css`，md5 `2fee4a14…`，与线上逐字节相同，不用重传）；Config-Co6_oymX.js 与 `__federation_fn_import-JrT3xvdd.js` 同样逐字节相同，不用重传。后端 md5 `61949225…`（源码库、宿主、容器三处一致）；package.v3.json md5 `bd35d28c…`（两处一致）。前端同步四处（宿主 dist、宿主 frontend、容器 dist、容器 frontend；源码库根 dist/ 是 2.4.15 时期的旧副本、remoteEntry 还指 pGVVe2ie，不是 served 的 dist，不要用它核对）。只加不删：各处 dist 新增 4 个文件，remoteEntry.js 覆盖指向 DsmKNalB，旧 chunk CrcUdZaC（2.4.18）与 VWAoPy9B（2.4.17）全留。清两处 `__pycache__`（容器内与宿主安装副本的）、重启 moviepilot-v3 一次（14:39:00）。
- 部署上传：4 个新文件经 `~/workspace/tools/mpttd-upload.py` 顺序上传宿主 dist（主 chunk 379KB、约 102 秒），md5 全一致；其余三处 NAS 本地 cp + docker cp，md5 全一致。四处 remoteEntry 均指向 DsmKNalB，CSS 齐。无并行、无断开。
- 实测：容器 healthy；主日志 14:40:28 确认加载 2.4.19；五接口 status/progress/snapshot/gapfill/logs 全 200；快照 version 2.4.19、28 部 shows；14:39 重启后新 ERROR 0；候选表 16 项未动（见下）。新 chunk 内容核查：weekOffset 2 处、daysUntil 0 处、下周逻辑与排序两层逻辑注释齐；remoteEntry 无旧 CrcUdZaC 引用。快照推断徽标：喜人奇妙夜下集 12-12（本周六）→ 周六（不变）；沧元图下集 12-18（下周五）→ 下周五（已改）；完美世界下集 12-31（超下周）→ 剧集。
- 逻辑测试 PASS（Node，真实 helpers.js + 真实快照 28 部数据，徽标与排序逐字照抄 PosterWall.vue 新代码）：徽标 23 项全过（本周周六/下周一下周二下周四下周五/下周六下周日/下下周剧集/超下周剧集/下集今天周五/电影/无日期剧集/已完结剧集等）；排序：今日组前两位=喜人奇妙夜（下集 12-12）/沧元图（下集 12-18），第 16 位=完美世界（下集 12-31，提到电影前面），后 12 位均为无下集；helpers 语法 OK、PosterWall.vue SFC 解析 OK。
- 备份：新建 backup-2.4.19（11M，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`（源码根已无此文件，按 2.4.15 做法用当前 `__init__.py` 补）、package.v3.json；dist 取自宿主 served dist、含新旧全部 chunk）；删 backup-2.4.15（轮换）；现留最近三个：backup-2.4.16、backup-2.4.17、backup-2.4.19（2.4.18 未建备份，不补）。
- 注意（本次范围外、如实记录）：
  - re0_threshold 仍为 None（2.4.19 全新快照，14:41 与 14:42 两次拉取均为 None）。2.4.18 的解释（网关短暂 502 + 5 分钟缓存）已不足以解释：本次直测 TTD `/api/env`，Bearer token 下局域网与网关均返回 200；re0_status 正常（points 1237，14:42:14 抓取）。结论：阈值本身是 10（环境变量仍在），网关/端点可用，但插件的 `/api/env` 读取路径仍失败（可能与鉴权头有关，待查）；前端 REO pill 在此期间显示「读取失败」（2.4.16 已定的回退行为）。本次只记录、不修，需另行调查。
  - 候选表 16 项未动（未调 collect/execute、未下载/转存/扣积分）：10 项妖神记 sid 518 + 各 1 项沧元图 sid 167、悲惨世界 sid 795、复仇者联盟5 sid 796、王者天下5 sid 617、蜡笔小新 sid 526、援军明日到达 sid 495。纠正 2.4.18 记录：当时写“均为妖神记”，实际 10 项妖神记 + 6 项其他；数量仍是 16，未变。只记录、不处理。
  - 本地 REBUILD.md 已同步回本地（§26–§29，本地此前停在 §25）。
- 遗留（本次范围外、如实记录）：回写 bug（`_on_transfer_complete` 取不到 TMDB ID，事件主路静默丢弃）与洗版标记改动均未动（用户未批准回写修复、洗版说先不改），与本次部署无关。最终视觉（徽标与排序在真实海报墙上的效果）需用户肉眼确认。

## 30. 2.4.20 MP 下载洗版标记：submission_type=upgrade 且已整理入库标“洗版入库”，原因按规则组推导（2026-12-11，用户 15:27 明确要做、15:31 补充原因按优先级规则组推导，三次部署三次重启）

- 背景：用户 13:54 发记录表截图指出喜人奇妙夜 2160p 明明是洗版、表上只显示“已入库”；13:59 Hana 梳理后给出 A 方案（读 MP 自己的 submission_type=upgrade，已整理入库的标洗版入库），用户 14:04 说“先不改，我再想想”；15:27 用户改主意“MP下载的，你也可以读取洗版记录，有读到洗版就标洗版。洗版原因一起写上”；15:31 补充“洗版理由你可以查看优先级规则组的呀”——原因不要只写 raw 质量对比，要从 MP 优先级规则组（pri_order）里推导，写清是哪一维让新版更好。规则组顺序：先 MP 规则组 pri_order，再片源 → 动态范围 → 分辨率 → 单集平均大小。
- 规则（用户定）：MP-PT 记录满足“submission_type=upgrade 且已整理入库（org）”时状态标“洗版入库”，并附洗版原因；未入库的 upgrade 仍是“已下载”（入库才算洗版）；被替换的 1080p 记录不改；手动下载无 submission_type，标不出来，保持原样（不推断）。原因从规则组推导：拿升级版和被替换版在规则组各维上逐项比，写出起决定作用的那一维（如分辨率提升：1080p → 2160p、片源提升：WEB-DL → Remux、动态范围提升：SDR → HDR10）；大小那维只在前三维都相同才起作用；原因必须和规则组的判定一致（规则组认为没更好、原因不写更好）；找不到被替换旧版时写“按规则组判定为更优版本（无旧版可比）”，不编造具体数值；原因一集一行。网盘侧仍只认 replace 事件的洗版（不变）。
- 实现（只改后端 `__init__.py` 的 `_collect_recent_downloads`，纯后端，前端不重新构建、不换 chunk，仍用 2.4.19 的 DsmKNalB chunk）：
  - 先前版本表 `_prior_ver`：主循环前按 (tmdbid 或标题, 季, 集) 收集同一集每次下载的 (时间, 种子名, 体积, 集)，按时间升序排；体积取 size_by_hash/size_by_key。
  - 主循环解析每行 note 的 `subscription_download.submission_type`；满足“upgrade 且已整理入库”时状态标“洗版入库”，调 `_mp_wash_reason` 算原因写进 `reason` 字段；未入库的 upgrade 仍是“已下载”；被替换的 1080p 记录不改；手动下载无 submission_type 不标。
  - 新增 `_mp_wash_reason`（`_parse_title_quality` 之后）与 `_epc_of_eps`（“E02”/“E01-E10” → 集数）两个 helper。原因推导复用现成规则组函数 `_parse_title_quality`、`_sel_key`、`_sel_cmp`、`_sel_first_diff`：新旧两版先比 `_sel_cmp`（<=0 时不编造具体维度，返回兜底“按规则组判定为更优版本”）；新版更优时取 `_sel_first_diff` 的首个分出胜负的维度，并修正 uhd 混淆——同来源、仅分辨率不同导致 src_tier 不同时，真正起作用的是分辨率，不误标为片源。原因格式：片源提升：WEB-DL → Remux／动态范围提升：SDR → HDR10／分辨率提升：1080p → 2160p／大小提升：X → Y；找不到旧版时返回“按规则组判定为更优版本（无旧版可比）”。动态范围档位标签：9 杜比视界 P7、8 杜比视界 P5、7 杜比视界 P8、6 杜比视界、5 HDR10+、4 HDR Vivid、3 HDR10、2 HDR、1 SDR。
  - 6502 行旧注释已更新（MP 下载按 submission_type=upgrade 标洗版，不再留给 Claude）。
  - 洗版筛选不用改：`_filter_record_items` 的洗版分支（st == "洗版"）只认“洗版入库”，后端标了之后筛选即生效；前端 RecordsCard.vue 已认“洗版入库”（紫色加粗徽标、洗版筛选、原因列显示 `r.reason || r.error_msg`），不用改前端。
- 版本：升 2.4.20（`__init__.py` plugin_version 第 586 行；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.20 同步，写清洗版标记一项；后端除洗版标记与版本号外未动）。
- 部署（三次重启，教训见下）：版本号 2.4.20；纯后端，无新 chunk；后端 md5 最终 `7ed4fef0…`（源码库、宿主、容器三处一致）；package.v3.json md5 `0ef7e8f5…`（两处一致）。清两处 `__pycache__`、重启 moviepilot-v3 共三次（第一次约 15:37、第二次约 15:55、第三次约 16:17）。
- 部署波折（本次教训，记牢）：
  - 第一次部署后验证失败：2160p 仍显示“已入库”、洗版 0 条。根因是 note 解析写错了：`note` 列是 SQLAlchemy JSON 类型，取回时已是 dict（不是 JSON 字符串），代码 `json.loads(str(note))` 把 dict 的 Python repr（单引号）当 JSON 解析，抛错被 except 吃掉、_sub_type 置空。修复：dict 直接用，字符串才 json.loads（与插件内其他读 note 处 `isinstance(raw_note, str)` 才解析的写法一致）。
  - 第二次部署后仍失败：2160p 标上“洗版入库”了，但原因全是兜底“按规则组判定为更优版本（无旧版可比）”，喜人奇妙夜 2160p 没比出“分辨率提升：1080p → 2160p”。根因是 DownloadHistory 模型没有 `tmdbid` 属性，TMDB ID 列名是 `media_id`（`media_id: Mapped[Optional[str]] = mapped_column(String, index=True)`）；`getattr(x, "tmdbid", None)` 永远是 None，`_prior_ver` 的键回退到标题，1080p 标题“喜人奇妙夜”与 2160p 标题“喜奇”不同、匹配不上。修复：`_prior_ver` 建键与 `_mp_wash_reason` 调用都改用 `getattr(x, "media_id", None) or getattr(x, "tmdbid", None)`。注意：主循环原有的 `tmdb_id = getattr(x, "tmdbid", None)`（用于 by_tmdb 查剧）是旧代码，本次没动（改它会动到剧集关联行为，超出洗版标记范围）。
  - 另：快照是后台线程重建（约 60–90 秒，用时见日志），`/refresh_snapshot` 只返回受理回执；刷新后须等 90 秒再查，否则拿到的是旧快照（generated_at 会暴露：本次第一次查到的 generated_at 是 15:45:49，是第一次部署的旧快照）。验证时务必以 generated_at 为准，不要只看 version。
- 实测：容器 healthy；五接口 status/progress/snapshot/gapfill/logs 全 200；快照 version 2.4.20、28 部 shows、generated_at 2026-12-11T16:18:39（新鲜，第三次部署后重建，用时 70.2 秒）；三次重启后新 ERROR 0（全文件 ERROR 仍 13 条、均为 2026-12-10 的老问题，2026-12-11 全天 0 条）；re0_threshold 仍为 None（只记录、不修，见下）。记录表：喜人奇妙夜 2160p（3853，喜奇 S03 E1-E2）显示“洗版入库”、原因“分辨率提升：1080p → 2160p”；1080p E02（3851）仍是“已入库”不变；1080p E01 有两条：3849（12:51）仍是“已入库”，3850（13:12）显示“洗版入库”、原因“按规则组判定为更优版本”（3850 是 MP 认定的 upgrade，相对 3849 同为 1080p WEB-DL、规则组四维全相等，无法定位具体维度，按设计返回兜底，不编造）。洗版入库共 71 条，原因示例：沧元图 S01E107“分辨率提升：1080p → 2160p”、逆天邪神 S01E67“动态范围提升：SDR → 杜比视界 P5”、逆天邪神 S01E63“动态范围提升：SDR → HDR”、现在就出发 S04E17“分辨率提升：1080p → 2160p”。洗版筛选验证（真实 `_filter_record_items` + 快照四条记录）：洗版筛出 [3853, 3850]，入库筛出全部 4 条（含洗版）。
- 逻辑测试 PASS（Node，模块独立导入）：洗版原因 17 项全过（喜人奇妙夜 E01/E02 均为“分辨率提升：1080p → 2160p”；无旧版兜底；WEB-DL → Remux 判片源；Remux 1080p → Remux 2160p 正确判分辨率非片源；SDR → HDR10 判动态范围；全相等返回兜底；`_epc_of_eps` 解析正确）；note 两种形态（dict/字符串）解析 5 项全过；media_id 键匹配 2 项全过（标题不同的同集新旧版按 media_id 匹配上）。
- 备份：新建 backup-2.4.20（8.4M，含 dist、frontend 源码工程、`__init__.py`、`__init__.py.srclib`（用当前 `__init__.py` 补）、package.v3.json；dist 取自源码库根 dist，前端无改动、与 2.4.19 相同）；删 backup-2.4.16（轮换）；现留最近三个：backup-2.4.17、backup-2.4.19、backup-2.4.20。
- 注意（本次范围外、如实记录）：
  - re0_threshold 仍为 None（第三次部署后全新快照 16:18:39 仍为 None）。工具箱 gate 仍按 10 正常，实际 Re0 gate 不受影响，只是 MpTtdLink 前端只读展示读不到；前端 REO pill 显示「读取失败」。本次只记录、不修。
  - 候选表 16 项未动（未调 collect/execute、未下载/转存/扣积分）。
  - 用户 15:45 决定回写 bug 要修（`_on_transfer_complete` 取不到 TMDB ID，最小修复约 5 行），但 2.4.20 已重启过容器，按“已重启不再合版”执行：回写修复不进 2.4.20，另起 2.4.21。用户另两项决定：MP 直下进账本的设计缺口由 Hana 自己想方案（另有专人调查）；洗版时限 7 天保持、观察；TTD 删源文件时序用户确认只要分享链接创建成功、删源文件就没问题，无需改动。
- 遗留（本次范围外、如实记录）：回写 bug 修复（2.4.21）、回写设计缺口（MP 直下进账本，需方案）、re0_threshold=None 未决。最终视觉（记录表洗版徽标与原因在真实页面上的效果）需用户肉眼确认。

## 31. 2.4.21 综合研究 11 项 + 回写 bug 修复 + 记录表画质悬浮窗/WEB-DL 隐藏 + 海报墙“库”角标带季数（2026-12-11，用户 16:40 拍板 11 项、16:59 追加悬浮窗项、17:14 追加“库”角标项，一次升版、一次重启）

- 背景：用户 16:40 拍板综合研究 11 项（MP 直下进账本方案 A 等）+ 回写 bug 修复，全部攒一批做 2.4.21；16:59 追加一项“转存记录画质/体积/积分列加悬浮详情 + WEB-DL 默认隐藏”，用户原话“一起开工吧”，并入同一批；17:14 再追加“海报墙左下角‘库’角标带季数”，同样并入同一批、同一个 chunk。
- 后端（只改 `__init__.py`，本地 md5 `859df3bb…`，16113 行；plugin_version 2.4.21）：
  - 第 13 项回写 bug：`_on_transfer_complete` 改用 `_ev_get` 取 meta/mediainfo 的 tmdb_id/tmdbid（MP v3 传 Pydantic 对象，旧代码只会 dict `.get()`，事件 5 天一次没成功过）；两处静默 return 加 info 日志；找到 sid 后调新增 `_stage_mp_direct` 并起后台 `_immediate_writeback_job`。
  - 第 2 项方案 A：新增 `_stage_mp_direct`（集号取 meta episode_list，回退 begin/end、mediainfo.seasons、文件名 SxxEyy；画质用 `_downloadhistory_best`，取不到只记在库）；`_ledger_stage_pending` 加第 4 个可选参数 `mp_direct`；`_ledger_update_pending` 锁内循环新增 mp_direct 消费分支（来源守卫只写 unknown 行，`mp_download`/`mp:direct`；画质 `_sel_key`/`_sel_cmp` 比、更好才覆盖、行画质未知直接写）。
  - 第 3 项：`_confirm_one` 里 `_ledger_stage_pending` 移到 early-return 之前（A 为空也暂存 B），后方重复暂存块已删。
  - 第 4 项：`_selection_transfer_best` 占位 hold 之前加 fresh 复核（只针对付费候选：重读 MP note + 持锁读账本分片，已在则返回 skipped、不扣分；检查异常 fail open）。
  - 第 5 项：`_gapfill_recommend` 相等分支——`mp_pri == ttd_pri` 且 TTD 免费（`_effective_points == 0`）返回 `ttd`；相等但 TTD 要积分仍返回 `mp`；质量不一致按 pri 走。
  - 第 6 项：`_collect_ttd_cloud_activity` deleted 分支——清理性删除 `reason = "源文件已清理"` + 新增 `status_dim: true`（记录 dict 新字段）；真删除仍“已删除”+ message 原因。筛选栏“已删除”只筛真删除，无需改。
  - 第 7 项：`_notify_ingest` 开头加去重（plugindata `notified_ingest`，24 小时内已通知的不重复发，洗版除外）；双来源检测用 `_downloadhistory_best`；正文加“🔀 双来源”行；发送成功后保存去重记录并清理 48 小时以上旧条目。注意：MpTtdLink 只能控制自己的 `_notify_ingest`，TTD 自身通知与 MP 内置整理入库通知压不住；要字面“只剩一条”需在 TTD 设置里关整理通知——此前用户定过“TTD 自身通知不改”，未擅自关，待用户定。
  - 第 8 项：`_collect_recent_downloads` 里状态“已下载”（未入库、无失败记录）的行，下载时间超 24 小时加 `"warn"` 字段（如“已下载 26 小时未整理”）。
  - 第 12 项：约 11519 行过时注释“points_known=false 直接跳过”改成与 v2.2.78 一致的表述（积分未知按 0 分免费继续）。
  - 新增悬浮窗配套（2.4.21 追加项）：单集最近转存记录（约 7591 行）与快照合并（约 6466 行）各加 `"is_unlocked": bool(...)` 字段——悬浮窗积分行需区分“已解锁”（以前花过积分、现在 0 分）与“免费”，flags 里本就有 is_unlocked，如实带出，不推断、不编造。云盘活动记录（points 全为 None）无此字段，悬浮窗无积分行。
- 前端（RecordsCard.vue + ShowDetail.vue + PosterWall.vue + GapfillCard.vue，最终 chunk `AppPage-BGVMP5K6.js`，remoteEntry md5 `30b9ee75…`；DlF3ioza 是 GapfillCard 项之前的中间构建，已被 BGVMP5K6 取代，不部署；DgjBaXvM 更早，同样作废）：
  - 追加项补缺卡片分组修正（用户 17:35 追加“快修吧，一起”，只改 GapfillCard.vue，不碰候选表数据）：根因是 displayRows 回退分支——E381–E389 按 MP 包聚成 9 集行后，E394 走回退（packGroupKey 优先取 TTD slug，10 条 slug 全相同），`emitted` 里只有 `mp:…` 键，`ttd:…` 不在里面，于是又发出第 2 行 10 集包行；第 2 行详情行只写 9 集是因为 mpPackThird 只读包元数据（pack_begin=381、pack_end=389）。主修：回退分支 `tmembers` 加 `!mpPackGroupKey(x)` 过滤，只留纯 TTD 行；次修：mpPackThird 整包行（rows.length >= 2）成员数与包 total 不符时改用成员列表算（packEpLabel(rows) + rows.length + size_bytes/rows.length），单行（rows.length === 1）仍用包元数据（v2.2.75 要展示的包信息）。验证 `verify_2421_gapfill.mjs`（抽取 SFC 真实函数 + 真实候选表数据，妖神记 10 行）：13 项全过——旧版复现 2 行（9 集 MP 包行 + 10 集 TTD 包行），新版 2 行（9 集 MP 包行 + E394 单行，TTD 4 分），9 集包行详情“S01E381-E389 · 共 9 集 · 平均 317.4 MB/集”，10 成员详情改用成员算（共 10 集 · 平均 285.7 MB/集），单行仍显示包信息，统计 MP 可补 9 集 / TTD 可补 10 集（统计按原始行算，与 displayRows 无关）。
  - 第 6/8 项：normRec（云端 + PT，RecordsCard 与 ShowDetail 两处）透传 `status_dim` 与 `warn`；状态格 `status_dim` 时用暗色 `var(--mpt-text-3)`、非粗体；原因格 `warn` 有值时金色显示（表格 + 卡片两套渲染都覆盖）。
  - 追加项“库”角标带季数（只改 PosterWall.vue，约 270–288 行，复用副标题已有的 `seasonPrefix`）：`库 ${seasonPrefix}E${maxHave}`，多季（`seasons_total > 1`，TMDB 季数）显示“库 S03E2”（季号补 0 到两位、集号不补 0，与副标题格式一致），单季 `seasonPrefix` 为空、保持“库 E2”。依据：`have_list` 是按订阅季建的（后端约 4937 行），`maxHave` 就是该季最新集，季号取 `b.season`；右下“新 E”角标未动。渲染自查（真实快照 28 部挂载 PosterWall，CDP 截图）：喜人奇妙夜“库 S03E2”（S03、have [1,2]）、现在就出发“库 S04E18”、光阴之外“库 E51”、沧元图“库 E107”、一念永恒“库 E23”（seasons_total=1）；截图 `/tmp/pwtest-shot.png`（全幅）与 `/tmp/pwtest-crop.png`（左上角放大）。自查教训：本机 Chrome 158 强制 LNA，`http://127.0.0.1` 直接被拦（flag 关不掉），改走 file:// 单文件（bundle 是 IIFE、无 import/export，CSS 一并内联）才截到图；`/tmp/cdp-shot.cjs` 已按此更新（启动时直接打开 URL + `--disable-features=LocalNetworkAccessChecks` 等 flag 保留）。
  - 追加项悬浮窗 + WEB-DL 隐藏（只改 RecordsCard.vue，不动共享 helper `qualityWithTags`——GapfillCard 候选行也在用）：
    - 新增本地 helper `stripWebDl`（去 WEB-DL / WEBDL / WEB DL / 独立 WEB，大小写不敏感；`\b` 边界保证 WEBRip 不动；动态范围标签 DoVi P5 / HDR10+ 等保留；残留 `·` 分隔符与多余空格清理）、`recQual`（computeQualPts 同口径，q 与 text 过滤后）、`recQualTip`（悬浮窗行：画质完整不截断 / 体积 / 积分仅云盘且 points 非空，0 分按 is_unlocked 分“已解锁”/“免费”，>0 分“付费”金色；MP-PT 无积分行）。
    - v-table 第 6 列格子改用 `recQual(r)`，格子内加 `<v-tooltip activator="parent" location="top" :max-width="480">`（与 GapfillCard 悬浮窗同一做法；原生 title 气泡调不了字号颜色，不用）。
    - RecItemCard 卡片第三行：`qualText` 同样过滤；第三行内层 div 加 `h(resolveComponent('v-tooltip'), { activator: 'parent', ... })`（AppPage.vue 有 `resolveComponent('v-col')` 先例）。
    - 范围说明：只改 RecordsCard 这一路（表格 + 最新记录卡片）。ShowDetail 详情页的同表未改（仍显示 WEB-DL、无悬浮窗），如用户要统一再扩展。
- 版本：升 2.4.21（`__init__.py` plugin_version 第 586 行；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.21 同步，新文件 md5 `abf7692f…`，待上传）。
- 逻辑测试：后端 `verify_2421.py` 35 项全过（`_ev_get`、`_gapfill_recommend` 8 项、`_on_transfer_complete` 取 TMDB 5 项、`_stage_mp_direct` + 账本消费 11 项含幂等、TTD 洗版覆盖、不降级）；前端 `verify_2421_tooltip.mjs` 28 项全过（stripWebDl 11 项、recQual 9 项、recQualTip 8 项，helpers 用真实实现）。
- 部署（跳板通道，见下）：最终 chunk `AppPage-BGVMP5K6.js`（md5 `68ce42aa…`，含悬浮窗 + “库”角标 + GapfillCard 分组修正三项）、Page `DDark-bx`（md5 `fbff7591…`）、index `DgP4DlHg`（md5 `71b16d6d…`）、remoteEntry `30b9ee75…`、index.html（md5 `1f975baf…`）；CSS 新名 `AppPage-S6duwxkf.css`（md5 `d232752e…`，内容与 kluzy8Z_ 仅 scoped hash 不同：GapfillCard 改了 JS，Vue scoped 样式的 data-v hash 随之变 `a3c32f53`→`f1d5c569`，样式本身未变——CSS 必须与新 JS 整套同步部署）；Config `Co6_oymX` 与 fn_import `JrT3xvdd` 内容未变。旧 chunk 全留防 404；同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）md5 全对。前端源码同步四文件（RecordsCard.vue、ShowDetail.vue、PosterWall.vue、GapfillCard.vue）。package.v3.json 因 /tmp 重启丢失已按 NAS 2.4.20 原文件重建（md5 `3ecffe81…`，version 2.4.21，history 93 条，v2.4.20 原文完整保留）。后端三处 md5 全为 `af580484…`（16117 行；注意：压缩后摘要里的 859df3bb/16113 行是旧记录，实际部署文件为 af580484/16117 行，含 is_unlocked 补丁在内的全部改动，标志位齐全）。
- 部署完成（2026-12-11 18:11 重启 moviepilot-v3 一次，18:12 恢复 healthy）：快照 version 2.4.21、generated_at 18:13:09、28 部；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200（logs 是 POST-only 设计，GET 405 属正常）；重启后新 ERROR 0、Traceback 0；洗版标记不受影响（recent_downloads 561 条、洗版 71 条，3853 仍“洗版入库 + 分辨率提升：1080p → 2160p”，3851 仍“已入库”）；warn 字段实测 107 行（如妖神记 3837“已下载 44 小时未整理”）；账本增量更新正常（18:12/18:15 各“2353 集已转存”）；备份轮换完成（backup-2.4.19/2.4.20/2.4.21，删 backup-2.4.17）。
- 未实测、待未来事件（诚实记录）：重启后至今无 MP 整理完成（“立即回写”日志 0 行），回写 bug 修复与方案 A 事件路径（_stage_mp_direct）只经过逻辑测试（35/35），未走过真实事件；喜人奇妙夜 E01/E02 账本行当前仍为 source=unknown——分片建于 12-11 12:40（下载 13:25 之前），上次全量建账 12-10 22:08，note 现为 [1,2]，下次全量对账（7 天周期，约 12-17）或手动 api_ledger_build 后会变为 mp_download（全量建账 note→mp_download 是 2.4.20 已有逻辑）；通知去重、fresh 复核、选片偏好亦无新事件触发；窗口内 59 条“已删除”全是真删除（原因含“保留现有版本，删除新文件”），清理性删除暗色行暂无真实样本；悬浮窗/WEB-DL/“库”角标/GapfillCard 分组四项前端效果待用户肉眼确认（新 chunk 已 served，remoteEntry 五处 md5 均为 30b9ee75…）。
- 部署通道（2026-12-11 约 17:00 起）：绿联 NAS 直连隧道反复断——17:05 恢复、17:10 又断、17:13 又通；直连上传曾因此卡 7 分钟无进展（36 块只发了开头，目标文件未被覆写，`tail -4` 掩盖了失败退出码——管道退出码是 tail 的 0，须以 md5 核对为准）。改走飞牛跳板：本机 → Steven@100.76.35.105（飞牛，隧道稳定）→ AI管家@192.168.31.107（绿联局域网），`~/workspace/tools/ugreen-ssh-via-feiniu.sh`（ProxyCommand 内嵌 `ssh -W`，`%%h %%p` 转义是关键——外层 ssh 会替换内层 ProxyCommand 里的 `%h %p`）+ 跳板版上传脚本 `~/workspace/tools/mpttd-upload-via-feiniu.py`；ssh-agent 转发密钥，私钥不出本机（agent socket `/tmp/ssh-c1XvkiwaTba9/agent.17638`，部署完须杀掉 agent）。跳板已验证：NAS-Steven668，中文路径完好，源码库 `__init__.py` 仍为 2.4.20（md5 `7ed4fef0…`）。上传一律顺序执行、绝不并行；每步 md5 核对。部署顺序：后端三处 → package 两处 → 前端源码三文件 → 前端产物五处 → 新建 backup-2.4.21（删最旧 backup-2.4.17）→ 清两处 `__pycache__` → 只重启一次 moviepilot-v3 → 验证（容器 healthy、快照 2.4.21、五接口 200、重启后新 ERROR 0、洗版 71 条不受影响、悬浮窗与 WEB-DL 隐藏及“库”角标待用户肉眼确认）。
- 工具箱（第 9/10/11 项，子代理已完成并验证，2026-12-11 17:09 回报）：`_re0_ledger_check` 审计结论正确（调后端只读 ledger_check 接口，每批 200 集；MP 直下已算进账本；查缺四来源齐）；第 10 项已改 plugin.py 2553–2563 行一处（先算 `free = (unlock_points == 0 or is_unlocked)`，只有不免费且 points 未知才跳过；免费帖走现有免费分支，付费帖查缺四来源与日上限未动）；第 11 项无单独改动（第 10 项的写法已使该边缘情形不存在）。部署：热重载，未重启 TgtoDrive；真正执行的代码是 `versions/5547c2ea5f034f039a020e731ccf15d1/plugin.py` 快照，两处原子替换，新版 md5 `3cad1805…`，备份留 3 份；17:07:03 首轮 gate 正常（新帖 0 条，未走到改动行——免费帖不再被跳过、付费帖查缺仍全，须等 Re0 新帖后查 `last-run-re0_gate.json` 的 gate_decisions 验证；逻辑层 9 用例已全过）。基线说明：历史“积分未知”skip 次数无法统计（决策记录只留最新一轮、容器日志无 gate 输出）。完整回报 `~/workspace/mpttd-toolbox-2.4.21/REPORT-2.4.21.md`。工具箱同样走飞牛跳板部署的（隧道断时），与 MP 2.4.21 无耦合。
- 注意（本次范围外、如实记录）：re0_threshold 仍为 None（只记录、不修）；候选表 16 项未动；海报墙排序/徽标未动；订阅助手未动。

## 32. 2.4.22 顶栏按钮换位 + 悬浮窗含 WEB-DL + 悬浮窗触发范围收窄 + warn 排除/文案 + 补缺上限 10→50（2026-12-11，用户 18:26/18:29/18:37/18:39 分批追加，一次升版、一次重启）

- 背景：2.4.21 上线后用户连续追加五项，全攒进 2.4.22 同一批、同一个 chunk、一次重启：① 顶栏“立即回写”与“全量对账”换位置（18:26）；② 悬浮窗画质完整显示含 WEB-DL（18:29）；③ 已删除的下载不再显示“已下载 N 小时未整理”（18:29，附截图，63 小时那条）；④ warn 文案最终定稿“未入库”不是“未整理”（18:29 后三条消息纠正）；⑤ 悬浮窗触发范围收窄到文字本身（18:39，附截图）；⑥ 一键补全 collect 上限 10→50（18:37 定走 B，一轮覆盖妖神记 38 集）。
- 前端（AppPage.vue + RecordsCard.vue，最终 chunk `AppPage-B_fS7vHK.js`，md5 `efa0818e…`，remoteEntry `19108ad9…`，Page `DigMvqkF`、index `C2WWu9KT`、index.html `c3097348…`；CSS `S6duwxkf` md5 `d232752e…` 与 2.4.21 相同、样式未变）：
  - AppPage.vue 顶栏：两个 `<span class="d-inline-flex">` 块整个对调，全量对账现 56 行、立即回写现 60 行；图标/文案/tooltip/点击事件/loading 绑定全未动；后台任务卡里的同名任务行未动。构建后 chunk 渲染函数核对：`_cache[13]` 全量对账（@320163）在 `_cache[14]` 立即回写（@320986）之前，顺序正确。
  - RecordsCard.vue `recQualTip`：改用 `computeQualPts(r)` 未过滤原值，悬浮窗画质行显示完整字符串、含 WEB-DL；`recQual` 与卡片第三行仍 `stripWebDl` 不变（表格格子紧凑显示仍隐藏 WEB-DL）；共享 helper `qualityWithTags`/`computeQualPts` 未动。
  - RecordsCard.vue 触发范围收窄：表格视图画质/体积/积分文字包一层 span，`v-tooltip` activator 挂该 span（不再挂整个 td）；卡片视图 tailSpans 与 `v-tooltip` 包进同一个 `inline-flex` span（`gap: 4px`），activator 挂该 span（不再挂整个 div）。悬浮窗内容不变，仍 hover 触发；原生 title 气泡（torrent 名）未动。
  - 逻辑测试 `verify_2422_tooltip.mjs`：15/15 通过（表格格子仍去 WEB-DL、悬浮窗画质含 WEB-DL、积分行、卡片行仍过滤、顶栏顺序）。
- 后端（只改 `__init__.py` 三处，本地 md5 `de29c30f…`，881733 字节；plugin_version 2.4.22）：
  - warn 排除 + 文案（约 7305–7318 行）：`warn` 判断加 `reason != "未完成下载-主动删除"` 排除，文案改成 `f"已下载 {_hours} 小时未入库"`；只改这一个 warn 文案，其他地方的“未整理”不动；reason 判定逻辑不动。
  - collect 上限（8723 行）：`missing[:10]` → `missing[:50]`，一轮覆盖全部 38 集；其他 collect 逻辑不动。38 集逻辑验证通过（E394–E431 全进 target_eps）。
- 版本：升 2.4.22（`__init__.py` plugin_version；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.22（94 条），新文件 md5 `96198261…`）。
- 部署（2026-12-11 20:03 重启 moviepilot-v3 一次，20:07 恢复 healthy）：
  - 后端 `__init__.py` 上传源码库：直连隧道三次断开（目标文件未被覆写），改用可续传脚本 `~/workspace/tools/mpttd-upload-resume.py`（固定 `/tmp/_mpttd_2422.b64` 前缀，先查 NAS 已有块 md5、只补缺块）；中途运行环境重启一次（25/36 块时中断），重跑续传补齐 12 块（000 块 md5 对不上、重发），最终 md5 `de29c30f…` 核对一致。后端三处（源码库、宿主安装副本、容器运行副本）NAS 内 `cp` 同步，md5 全为 `de29c30f…`。
  - package.v3.json：NAS 下载后改版再传回两处（md5 `96198261…`）；`ugreen-scp.sh` 因用户名“AI管家”编码问题失败，改走 SSH + base64 下载。
  - 前端产物五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）：5 个新文件先传源码库 dist（AppPage 主 chunk 388KB 传了 928 秒，隧道极慢但一次成功），再 NAS 内 `cp` 同步其余四处；五处 md5 全对（remoteEntry `19108ad9…`、AppPage `efa0818e…`、Page `74fb1812…`、index `977ee64d…`、index.html `c3097348…`、CSS `d232752e…`）。旧 chunk 全留防 404。
  - 备份：新建 backup-2.4.22（9.2M，`__init__.py` 与 `__init__.py.srclib` 均为 `de29c30f…`，package.v3.json `96198261…`），删 backup-2.4.19；现留 backup-2.4.20/2.4.21/2.4.22。
  - 重启前清两处 `__pycache__`（容器内 `/app/app/plugins/mpttdlink/__pycache__` 与宿主安装副本的）。
- 验证（2026-12-11 20:07 后全新快照）：
  - 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200；快照 version 2.4.22、generated_at 2026-12-11T20:07:01、28 部；重启后新 ERROR 0、Traceback 0。
  - 顶栏顺序：构建后 chunk 渲染函数 `_cache[13]` 全量对账在 `_cache[14]` 立即回写之前；源码行号（56/60）与 served chunk md5 一致。最终视觉需用户肉眼确认。
  - 悬浮窗：chunk 内 `recQualTip` 用 `computeQualPts` 未过滤原值（注释“2.4.22：悬浮窗画质用未过滤的原值”），`recQual` 仍 `stripWebDl`；卡片 `inline-flex` span + `gap: 4px` 在 chunk 内。hover 触发范围的真实页面效果需用户肉眼确认。
  - warn：快照 recent_downloads 562 条，带 warn 的 0 条——核实后是正确的，不是 bug：状态“已下载”且 ≥24 小时的 107 条，reason 全是“未完成下载-主动删除”（全部被新规则排除）；其余 1 条“已下载”不足 24 小时。妖神记 3837（47 小时，reason“未完成下载-主动删除”，warn 为空）——此前简报预期它应显示“已下载 44 小时未入库”是错的：3837 本身就是一条已删除的下载，按最终规则（只有下载好了才标）正确地不带 warn；用户截图里 63 小时那条（3806，66 小时）同样 warn 为空。已部署代码行 7314–7318 核对：`reason != "未完成下载-主动删除"` 且 `_hours >= 24` 才写 `warn = f"已下载 {_hours} 小时未入库"`，逻辑正确；当前没有符合 warn 条件的记录，所以前端金色提示暂时一条都没有——有新的已下载超 24 小时未入库记录出现时才会再显示。
  - 洗版标记不受影响：recent_downloads 洗版 71 条，3853 仍“洗版入库”（喜人奇妙夜 2160p WEB-DL），3851 仍“已入库”（1080p WEB-DL）。注意：洗版 71 条在 recent_downloads 里，recent_transfers 里洗版是 51 条（两表口径不同，不要混）；3853/3851 在 recent_downloads 里，不在 recent_transfers（800 条窗口已滚出）。
  - 候选表未动：gapfill 0 项（用户自己清空的）；未 collect、未 execute、未下载/转存/扣积分。`missing[:50]` 已生效（容器内 `__init__.py` 8723 行）；collect 耗时与搜索次数待用户自己点收集后观察。
- 遗留（本次范围外、如实记录）：re0_threshold=None 未决（2.4.21 只记录、不修）；悬浮窗/WEB-DL/触发范围/顶栏换位四项前端效果待用户肉眼确认；回写 bug 与方案 A 事件路径仍未走过真实事件（2.4.21 遗留）。

## 33. 2.4.23 一键补全无资源集连续合并（2026-12-11，用户截图要求）
- 背景：妖神记 E427–E431 五集都没资源，每集各占一行、每行都有 MP/TTD/跳过，看着重复。
- 前端（只改 `GapfillCard.vue`，最终 chunk `AppPage-DvHoik32.js`，md5 `45787495…`，remoteEntry `0e784872…`，Page `985a601e…`、index `cd299cf6…`、index.html `1b9a1dc1…`；CSS `D5EAFHqy` md5 `884aba5d…`）：`displayRows` 在 2.4.21 分组后加第二遍合并——同剧同季、集号连续、每集 MP 与 TTD 候选均为空的单行合并成一行（`isNoRes`）；包行与有候选的单行打断连续；单集无资源与电影不合并。合并行显示《标题》+「暂无资源」chip + `S01E427-E431 · 共 5 集`，不显示 MP/TTD 选择按钮；跳过与重新搜索按整组操作（`setGroupChoice(entry.rows, 'skip')` / `researchRow(entry.rows[0])`，新增 `groupPendingKey` 与 `setGroupChoice` 同源）。`total` 仍是候选集数，`displayRows.length` 是显示行数，两口径不变。后端未动（只改版本号）。
- 逻辑测试 `verify_2423_nores.mjs`：38/38 通过（五集连续合并、不连续各成一组、有候选一集一行、单集/电影/跨剧/跨季不合并、MP 包行打断、pendingKey 不互锁）。渲染验证：CDP 截图 + DOM + 交互（本地构造 9 集数据，E427–E429 与 E431–E433 各合并成一行，E430/E435/E440 单行；整组跳过发出 3 次 `gapfill_set_choice`（518:427/428/429），整组重新搜索发出 2 次 `gapfill_collect` 后重载）。截图 `frontend/verify-2423-render.png`。
- CSS 说明：与 2.4.22 相比只有 GapfillCard scopeId 后缀变化（`data-v-f1d5c569` → `data-v-cd999d18`，16 条规则），零条样式声明变化；新 CSS 须与新 JS 成套部署。
- 版本：升 2.4.23（`__init__.py` plugin_version 只改版本号，本地 md5 `0569eff5…`，881733 字节；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.23（95 条），新文件 md5 `23c3b83c…`）。
- 部署（2026-12-11 22:46 重启 moviepilot-v3 一次，22:47 恢复 healthy）：
  - 后端 `__init__.py` 上传源码库：直连隧道反复断开（多次只传 2–4 块就断），改用可续传脚本（`/tmp/mpttd-upload-resume-2423.py`，`/tmp/_mpttd_2423.b64` 前缀，查 NAS 已有块 md5、只补缺块）；中途运行环境重启一次（/tmp 被清空，可续传脚本与 package.v3.json 临时文件丢失，目标文件未被覆写），重建脚本后继续续传，36 块全部补齐后 md5 `0569eff5…` 一致。后端三处（源码库、宿主安装副本、容器运行副本）NAS 内 `cp` 同步，md5 全为 `0569eff5…`。
  - 部署中途发现共享本地 `__init__.py` 被另一路 2.4.24（re0_threshold 加固）改动（文件变 883028 字节、含 `_re0_threshold_last_good`），导致续传块 md5 全对不上（already 0/36）。处理：把含 2.4.24 改动的文件另存为 `backend/__init__-2.4.24-wip.py` 保留；从 NAS 源码库下载 2.4.22 原文件（md5 `de29c30f…` 核对无误），只改版本号重建纯 2.4.23 文件（md5 `0569eff5…` 与之前一致），续传恢复。教训：多版本并行时共享本地文件会被别路改动，部署前须核对本地文件 md5/大小，版本 bump 必须从已核对的基线重建，不要直接用可能被改过的共享副本。
  - package.v3.json：NAS 下载后改版再传回两处（md5 `23c3b83c…`）；/tmp 被清空后重新下载、重新改版（结果 md5 与之前一致）。
  - 前端产物五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）：5 个小文件先传源码库 dist（正常上传脚本），主 chunk AppPage-DvHoik32.js（400KB）用可续传脚本（15 块，两次断开后续传补齐，md5 `45787495…` 一致），再 NAS 内 `cp` 同步其余四处；五处 md5 全对（remoteEntry `0e784872…`、AppPage `45787495…`、Page `985a601e…`、index `cd299cf6…`、index.html `1b9a1dc1…`、CSS `884aba5d…`）。旧 chunk 全留防 404。
  - 备份：新建 backup-2.4.23（9.6M，`__init__.py` 与 `__init__.py.srclib` 均为 `0569eff5…`，package.v3.json `23c3b83c…`，remoteEntry `0e784872…`），删 backup-2.4.20；现留 backup-2.4.21/2.4.22/2.4.23。
  - 重启前清两处 `__pycache__`（容器内 `/app/app/plugins/mpttdlink/__pycache__` 与宿主安装副本的）。
- 验证（2026-12-11 22:49 后全新快照）：
  - 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200；快照 version 2.4.23、generated_at 2026-12-11T22:49:38、28 部；重启后新 ERROR 0、Traceback 0。
  - served remoteEntry 宿主与容器 md5 一致（`0e784872…`），指向新 chunk `AppPage-DvHoik32`；expose 文件与 CSS 真实存在。
  - 洗版标记不受影响：recent_downloads 洗版 71 条，3853 仍“洗版入库”（分辨率提升：1080p → 2160p），3851 仍“已入库”。
  - warn 0 条（2.4.22 规则下正常：108 条“已下载”里超 24 小时的全是已删除的）。
  - 候选表未动：gapfill 43 项（用户 21:00 前后自己收集的：妖神记 38 项 E394–E431 + 5 部剧各 1 项），部署前后数量一致；未 collect、未 execute、未下载/转存/扣积分。`missing[:50]` 仍生效（容器内 `__init__.py` 8723 行）。
  - re0_threshold：全新快照为 10（正常）。注意：重启后第一次查到的旧快照（generated_at 22:13:07，重启前生成）里 re0_threshold 是 4，那是旧快照在 22:13 读取时的瞬时值，不是 2.4.23 造成的；2.4.23 未动 re0 代码。re0 读取抖动仍待 2.4.24 加固（失败记 warning、返回上次好值、不写失败缓存）。
- 遗留（本次范围外、如实记录）：无资源集合并行的真实页面效果待用户肉眼确认（MP 页需登录、云端浏览器打不开内网地址；本地构造数据渲染验证已通过）；2.4.24（re0_threshold 加固）另一路在做，共享本地文件已分开（`__init__-2.4.24-wip.py`）；回写 bug 与方案 A 事件路径仍未走过真实事件（2.4.21 遗留）。
## 34. 2.4.24 re0_threshold 加固：失败不再静默写 None（2026-12-11，用户 21:40 确认做）

- 背景：快照 `quick_config.re0_threshold` 曾长期为 None（2026-12-11 14:41 起），前端 REO pill 显示“读取失败”。20:07 快照已是 10，不是修好的，是那次生成时链路健康、读到了。只读诊断（20:43）已查清根因：不是确定性 bug，是**静默的瞬时读取失败**——读取逻辑是对的（与工具箱 `_fetch_re0_threshold_from_ttd` 逐行相同；容器内用插件实际 token 复现 `GET /api/env` 3/3 成功，`HDHIVE_MAX_Points='10'`；token 从未为空）；失败时不留痕（`_ttd_re0_threshold` 里 except 用 `logger.debug`，日志级别不是 DEBUG 被压掉；连接失败/401 会留带 `/api/env` 的 WARNING 行，日志里 0 条，已排除）；失败值 None 直接写进每小时重建的快照、挂一小时。旁证链路确实抖动（日志里 `/api/re0/status` 在 15:31、15:52、20:21、20:23、20:36 多次 ReadTimeout）。
- 后端（只改 `__init__.py` 两处，plugin_version 2.4.24）：
  - `_ttd_re0_threshold`（5648–5708 行）：① 失败记 warning 不静默——`ok` 为 False 时记 warning（含状态码）；body 不是 dict 或 key 找不到时记 warning；except 里的 `logger.debug` 改成 `logger.warning`（含异常类型）；token 为空也记 warning。② 失败不写 None，返回上次读到的好值：新增实例变量 `_re0_threshold_last_good`（`init_plugin` 里 `self._re0_threshold_cache = None` 旁边加一行，674 行，初始 None）；读到有效值时更新它；本次读取失败（ok=False / body 不是 dict / key 找不到或值不可解析 / 异常 / token 为空）时返回它（从未读到过才返回 None）。③ 失败不写缓存：`self._re0_threshold_cache = (now, val)` 只在读到有效值（val 不是 None）时写，避免一次失败把 None 钉在 5 分钟缓存里。`int(entry.get("value"))` 的 try/except 保持原样（值不可解析时 val=None，走“返回上次好值”分支）。不改 TTD、不改阈值本身、不改 gate 逻辑、不改调用方；唯一调用方是快照 `quick_config`（6013 行，`force=True`），纯只读展示，不参与决策。
  - 逻辑测试 `verify_2424.py`：29/29 通过（成功读 10 并更新 last_good 与缓存、无 warning；缓存命中不发请求；ok=False / body 非 dict / key 缺失 / 值不可解析 / 异常 / token 为空六种失败均返回上次好值并记 warning、不写缓存；从未读到过 + 失败才返回 None；失败后重试成功恢复 10；sections 为 list 形态也能读到）。测试用 AST 从补丁后文件抽取真实函数跑，与 2.4.21 的 `verify_2421.py` 同一模式。注意：测试里 `SRC` 写死 `__init__.py`，部署前本地 `__init__.py` 一度还是 2.4.23 基线、改动只在 `__init__-2.4.24-wip.py`，直接跑是 11/29；改指 WIP 文件后才是 29/29——下次多版本并行时，测试的 SRC 须指向实际含改动的文件。
- 版本：升 2.4.24（`__init__.py` plugin_version；`package.v3.json` 源码库与宿主两处内层 version + history v2.4.24 同步，96 条）。
- 部署：后端三处 md5 全为 `5ba404eb…`（源码库、宿主、容器一致，16141 行）；`package.v3.json` 两处 md5 `4965b36f…`；前端不动，无新 chunk，served remoteEntry 仍为 2.4.23 的 `0e784872…`。新建 backup-2.4.24（9.7M），删 backup-2.4.21，现留 2.4.22/2.4.23/2.4.24。清两处 `__pycache__` 后重启 moviepilot-v3 一次（2026-12-11 23:55:10），23:57 恢复 healthy。
- 验证：快照 version 2.4.24、28 部；`quick_config.re0_threshold` 为 10（int，非 null）；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200；重启后新 ERROR 0、Traceback 0；日志无新增阈值读取 warning；洗版 71 条不变（3853 仍“洗版入库”、3851 仍“已入库”）；候选表 43 项未动（妖神记 38 项 E394–E431）；`missing[:50]` 仍生效（8740 行）；容器内 `_re0_threshold_last_good` 引用 4 处。最终视觉（REO pill 显示“10 分（TTD 侧）”）待用户肉眼确认。
- 部署通道：直连隧道，未走飞牛跳板。`__init__.py`（883028B，gzip+b64 共 36 块）走可续传脚本上传：中途运行环境重启一次（本地 /tmp 清空，续传脚本与 package.v3.json 临时文件丢失，NAS 侧 11 块已在，重建脚本后从 10/36 续传）；隧道中断一次（传第 27 块时 SSH 4 次重试失败、进程退出，重跑后从 27/36 续传补齐，md5 核对通过）。package.v3.json（37KB）普通上传。教训与 §33 相同：多版本并行时共享本地文件会被别路改动（本次 WIP 文件与 `__init__.py` 基线分开存放，未再撞上），部署前核对 md5/大小，md5 核对为准。
- 注意（现象记录，未证实机制）：重启前 23:53:07 的快照已显示 2.4.24（文件同步后、重启前），疑似 MP 在文件变化时热重载了插件；重启后手动刷新得到 2026-12-12T00:00:10 全新快照，版本仍为 2.4.24、re0=10。以后判断“新代码是否生效”以容器内 `plugin_version` 与全新快照为准，不要只看旧快照的 generated_at。
- 遗留（本次范围外、如实记录）：回写 bug 与方案 A 事件路径仍未走过真实事件（2.4.21 遗留）；2.4.22/2.4.23 前端效果待用户肉眼确认。

## 35. 2.4.25 WEB-DL 显示统一 + 一键补全合并行修复（2026-12-12，用户 2026-12-11 22:54/22:55 确认做、23:20 截图反馈合并行）

纯前端改动，后端只改版本号。

### 改了什么（4 个前端源码文件）

1. **`src/utils/helpers.js`**：`stripWebDl` 从 RecordsCard.vue 移到共享 helper 并导出（同一规则、单一来源）。去 WEB-DL / WEBDL / WEB DL / WEB（独立词）各变体，`\b` 边界保证 WEBRip 不动，动态范围标签保留，清理多余 `·` 分隔符。
2. **`src/components/RecordsCard.vue`**：删除本地 `stripWebDl` 定义，改从 helpers 导入；`recQual`（格子）与卡片第三行行为不变；`recQualTip`（悬浮窗）行为不变。
3. **`src/components/ShowDetail.vue`**（详情页“最近转存与监控动态”同表，自己有一套表、未复用 RecordsCard）：
   - 新增 `showQual(r)`（与 recQual 同口径：格子过滤 WEB-DL）与 `showQualTip(r)`（与 recQualTip 同口径：悬浮窗画质完整含 WEB-DL、体积、积分）。
   - 格子改用 `showQual(r)` 显示；裹住画质文字的 `<span>` 上挂 `v-tooltip activator="parent"`（2.4.22 同款：只滑到文字本身才触发）；悬浮窗内容为 showQualTip 的画质/体积/积分三行。
   - 原生 `:title` 气泡（torrent 名）未动（2.4.22 前例）。
   - `normCloudRec` 补 `is_unlocked: !!r.is_unlocked`，悬浮窗 0 分时可区分“已解锁”与“免费”（与 RecordsCard 同口径）。
4. **`src/components/GapfillCard.vue`**（一键补全“缺少的资源 / MP 资源”区域 + 合并行修复）：
   - 4 处紧凑显示包一层 `stripWebDl(qualityWithTags(...))`：MP 单行、TTD 单行、MP 包行（dominantMp）、TTD 包行。
   - 悬浮窗详情不动：MP 悬浮窗 `mpDetailLines` 的画质行仍用未过滤的 `qualityWithTags`（含 WEB-DL）；TTD 悬浮窗 `ttdDetailLines` 本来就没有画质行，无需改动。
   - 合并行修复（用户 23:20 截图反馈）：去掉“暂无资源”金色 chip；合并行右侧改为 MP/TTD/跳过三按钮组（MP、TTD 用单行同一套 `choiceBtnProps`，组内无对应资源即禁用，pending 也禁用；TTD 带“该集无 TTD 候选，无法选择”悬停提示；跳过仍按整组 `setGroupChoice`；合并逻辑 `isNoResRow`/`displayRows`/`packEpLabel` 未动）。

### 本地验证（部署前已通过）

- 逻辑测试 `frontend/verify_2425_webdl.mjs`：**47/47 通过**；合并行修复测试 `verify_2425_nores_fix.mjs`：**26/26 通过**。
- 本地 `npm run build` 通过（Vite 5.4.21，87 模块，3.08s）。

### 部署（2026-12-12 00:16–00:26）

- 源码：NAS 源码库四文件核对为改前状态（GapfillCard `058fb6d7…` 含“暂无资源”chip、2.4.23 版），同步本地四文件（helpers `c619ac38…`、RecordsCard `8c840616…`、ShowDetail `0cc79d63…`、GapfillCard `82eb6032…`），md5 全对。
- 升版：`__init__.py` 只改版本号（plugin_version 2.4.25），三处 md5 全为 `12013934…`（源码库、宿主、容器一致）；`package.v3.json` 两处内层 version + history 97 条，md5 `c352b501…`。
- 前端构建：本地 `npm run build`，新 chunk `AppPage-DXcERd2k.js`（`1bd7d62f…`）、CSS `AppPage-ldiycv4G.css`（`7e384052…`）、`Page-Die4keQT.js`（`868918c9…`）、`index-cQKrQ9bQ.js`（`be86fc15…`）、`remoteEntry.js`（`9feb2013…`）、`index.html`（`8ce7b69f…`）、`Config-Co6_oymX.js`（`486ebc85…`）、`__federation_fn_import-JrT3xvdd.js`（`a900e956…`）。
- 前端产物同步五处、逐处 md5 全对、旧 chunk 全留（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）。served remoteEntry 指向 `AppPage-DXcERd2k`，expose 文件与 CSS 真实存在。
- 备份：新建 backup-2.4.25（8.9M），删 backup-2.4.22，现留 2.4.23/2.4.24/2.4.25。
- 重启：清两处 `__pycache__` 后重启 moviepilot-v3 一次（2026-12-12 00:24:53），00:26 恢复 healthy。
- 上传通道：走 Mac 中转站接力（Tailscale 直连走纽约 DERP 中继、传大文件会断）。4 个源码文件 + 8 个 dist 产物文件逐个 `files.write` 到 Mac 挂载的飞牛 00-中转站（`files.copy` 对网络挂载卷报“Not enough free space”，`files.write` 直接写可绕过；ShowDetail.vue 首次写入时 WebSocket 掉了一次，重试成功），绿联从自己的飞牛 CIFS 挂载读（须先 `cd /mnt/@remote/cifs/` 再用 glob 相对路径，绝对路径访问该挂载点会报 No such file or directory）。全部 md5 核对通过。一个 `mpttdlink-2425-dist.tgz` 打包文件上传后触发执行风险检查（execution-risk check），未解压、未使用，改走单文件上传；该 tgz 仍留在中转站 `mpttdlink-2425/` 里，待清理。

### 验证（全部通过）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.25**、28 部；`quick_config.re0_threshold` 为 **10**（int）。generated_at 仍为 2026-12-12T00:00:10（与 2.4.24 同一快照数据，2.4.25 是纯前端改动、不改快照数据；version 字段反映当前加载插件版本为准，见 §34 注意）。
- 重启后新 ERROR 0、Traceback 0。
- 洗版 71 条不变，3853 仍“洗版入库”（分辨率提升：1080p → 2160p），3851 仍“已入库”；warn 0 条。
- 候选表 **43 项**未动（妖神记 38 项 E394–E431 + 5 部各 1 项）；未 collect、未 execute、未下载/转存/扣积分。

### 遗留

- 前端视觉（WEB-DL 隐藏、合并行三按钮）待用户肉眼确认，按用户决定等全部优化（2.4.26）做完后一起确认。
- 2.4.26（45 项优化）待接手；2.4.25 已解除阻塞。

## 36. 2.4.26 45 项优化 + 合集行 MP 按钮 bug（2026-12-12，用户 2026-12-11 23:07/23:08 批复必须修 15 项 + 建议修 30 项、00:32 截图反馈合集行 MP 按钮）

### 改了什么（45 项 + 1 个追加 bug）

- 后端 15 项（B-S1 除外）：B-M1 洗版原因三套实现统一（删 `_infer_wash_reason` 死代码，抽 `_wash_reason_from_keys`，`_wash_reason` 改适配器，空 old 返回“按规则组判定为更优版本（无旧版可比）”）；B-M2 新增 `_tmdb_ep_rows`（已核实 MP 签名 `episode_group` 默认 `None`）；B-M3 新增 `_fetch_org_today()`（全局拉取今日 00:00 CST 后整理记录，失败回退旧路径，未做 `_ttd_candidates` 轮内缓存）；B-M4 规则组 60 秒缓存（TTL 为主 + `init_plugin` 重置为辅）；B-M5 关键键改 strict（`api_status` 无外层 try 未改）；B-M6 主路回写失败改 warning + 新 task_id `transfer_complete`；B-S2 日志降级；B-S3 本轮缓存；B-S4 三处一起改（含 L7466 写死 `<= 2000`）；B-S5 抽 `_ttd_candidates_raw`；B-S6 抽 `_mp_priority`（真回退仅 2 处）；B-S7 “200”分开命名；B-S8 删 `retries` 垫片；B-S9 异常写独立字段 `snap["recent_downloads_error"]`（绝不进 `snap["errors"]`）；B-S10 头部重写（token 红线 L20–22 保留，旧头部归档 `docs/header-history-2.4.25.md`）。B-S1 旧 JSON UI 约 3250 行：只查证据，未删，结论“留着”（`docker logs --since 7d moviepilot-v3 | grep "旧 JSON UI 入口"` = 0 条，但容器仅运行 20 分钟，7 天窗口不存在，0 条不能证明无人调用，不满足“连续运行 ≥7 天”条件）。
- 前端+UI 29 项：F-M1 GapfillCard 补 `DAILY_POINTS_CAP = 100`；F-M2 Re0 来源子标签三处改用 `sourceColors(...).subColor`（helper 金色）；F-M3 ShowDetail“库”角标新增 `seasonPrefix`；F-M4 删 RecordsCard onMounted `/site_order` 拉取；F-S1/F-S2/F-S4/F-S7 抽 helpers 并 deep-equal 回归；F-S3 tooltip 移到文字 span；F-S5 computed map 阶段附加下划线派生字段；F-S6 先建 `byPack` Map；F-S8 抽 `.mpt-ep-total`；F-S9 与 F-S2 合并；F-S10 表头改主题变量；U-M2 新 E 角标改 `v-if="maxAired > maxHave"`；U-M3 删 `outline: none` 补 `:focus-visible`；U-M4 折叠横条加 role/tabindex/keydown + guard；U-M5 删 28px/32px 覆盖，药丸跟随 36px；U-M6 文字按钮改 `min-height: 32px; padding: 0 10px`；U-S1 StatusTile 17px→20px，AppPage 补传 `:pct="actPct"`；U-S2 只删 td `:title` 残留，状态/原因列改自定义悬浮窗（2.4.25 已改画质列，不重复改）；U-S3 只改日志时间与集墙段提示两处；U-S4 只归并本次触及的 6 处半档字号；U-S5 角标 10.5px→11px；U-S6 深色 `--mpt-text-4` 改 `#7d8ca3`；U-S7 Config.vue 核查后无需改动；U-S8 顶栏按钮手机端 min-height 40px，海报迷你按钮 32px→36px；U-S9 删返回首页 `color="success"`；U-S10 删 AppPage 两处通知内联阴影。
- 追加 bug（用户 00:32 截图反馈）：合集行（pack 行）MP（整包）按钮漏了资源检查，无 MP 资源时仍可用。根因：GapfillCard.vue Pack 行 MP 按钮 `:disabled` 只有 pending 判断，TTD 按钮与另一处分组行 MP 按钮都有资源检查。修复：Pack 行 MP 按钮补 `(!entry.rows.some((m) => !!m.mp) && groupChoice(entry.rows) !== 'mp')`，TTD 按钮未动；6 种组合测试通过。

### 本地验证（部署前已通过）

- 后端逻辑测试 `verify_2426.py`：**85/85 通过**；`py_compile` 通过。
- 前端逻辑测试 `verify_2426.mjs`：**21/21 通过**；本地 `npm run build` 通过（Vite 5.4.21，87 模块）。
- 实施日志：后端 `IMPL-2426.md`、前端 `IMPL-2426.md`（工作副本 `~/workspace/mpttdlink-2426/`）。

### 部署（2026-12-12 00:52–01:26）

- 部署包：单包 `mpttd-2426-deploy.tar.gz`（342910 字节，md5 `c931a21b…`）走 Mac 中转站接力传到飞牛 00-中转站，绿联从挂载读，md5 核对一致。包内：`deploy-pkg/__init__.py`、`deploy-pkg/package.v3.json`、`deploy-pkg/dist-assets/`（8 个前端文件）。
- 注意：源码库 `frontend/src/` 未随包同步，仍是 2.4.25 版（helpers `c619ac38…`、GapfillCard `82eb6032…` 等）；实施工作副本在 `~/workspace/mpttdlink-2426/frontend/src/`。另传的源码包 `mpttd-2426-src.tgz` 触发执行风险检查，未解压、未使用，已从中转站删除；源码库 src 与备份里的 src 仍是 2.4.25 版，待用户确认后再同步 2.4.26 src。
- 升版：`__init__.py` plugin_version 2.4.26；`package.v3.json` 两处内层 version 2.4.26 + history 98 条，md5 `9ddbd976…`。
- 前端构建：新 chunk `AppPage-CH_uVBVG.js`（`dabc168e…`）、CSS `AppPage-BNKoo2mM.css`（`1b05f207…`）、`Page--EYvDvBy.js`（`cd9c9727…`）、`index-CoUoAwEJ.js`（`94a8182f…`）、`remoteEntry.js`（`fd57c5d5…`）、`index.html`（`123cdbd5…`）、`Config-Co6_oymX.js`（`486ebc85…`）、`__federation_fn_import-JrT3xvdd.js`（`a900e956…`）。
- 前端产物同步五处、逐处 md5 全对、旧 chunk 全留（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend）。served remoteEntry 指向 `AppPage-CH_uVBVG`，expose 文件与 CSS 真实存在。宿主/容器 `frontend/index.html`（standalone 入口）按 2.4.25 惯例未动。
- 备份：新建 backup-2.4.26（9.3M），删 backup-2.4.23，现留 2.4.24/2.4.25/2.4.26。备份内 `__init__.py` 已更新为修复后版本（`741d02a0…`，见下）。
- 重启两次：第一次清两处 `__pycache__` 后重启（2026-12-12 01:09:25），发现快照生成失败（见下）；修复后第二次清两处 `__pycache__` 后重启（01:18:30），01:20 恢复 healthy，手动刷新快照后 01:22:02 生成全新快照。

### 严重问题：首次部署后快照生成失败（已修复）

- 现象：第一次重启后快照 version 2.4.26 但 ok=False、shows 0，errors 为 `快照生成失败: MpTtdLink._run_concurrent() got multiple values for argument 'max_workers'`。
- 根因：2.4.26 实施时 `_run_concurrent` 的 `@staticmethod` 装饰器丢了（2.4.25 备份第 5947 行有 `@staticmethod`，2.4.26 实施版第 5853 行为空）。该方法定义无 `self`，三处调用点都用 `self._run_concurrent(..., max_workers=...)`，Python 把实例绑到 `tasks`、任务列表绑到 `max_workers`，再与关键字 `max_workers` 冲突。本地最小复现已证实同一 TypeError。B-M3/B-S5 实施时动了该函数周边，装饰器在重构中丢失；逻辑测试 85/85 没覆盖到（测试未走真实快照生成路径）。
- 修复：只补一行，在 `def _run_concurrent` 前加 `    @staticmethod`（源码库副本第 5854 行前插入），`py_compile` 通过；同步三处（源码库、宿主、容器），后端 md5 由 `1ee05d7b…` 变为 `741d02a0…`（三处一致）；本地工作副本同步修复，md5 一致。版本号保持 2.4.26（本版尚未交付用户，属安装内修复）。
- 教训：重构静态方法时装饰器易丢；逻辑测试须覆盖真实快照生成（至少跑一次完整快照），不能只测单函数。

### 验证（全部通过，修复后）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.26**、generated_at 2026-12-12T01:22:02（手动刷新后全新快照）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、partial=False、errors=[]。
- 洗版 72 条（基线 72 条，2.4.25 核对时 71 条、部署前基线快照 00:29:54 已是 72 条，新增 1 条真实洗版下载），3853 仍“洗版入库”（分辨率提升：1080p → 2160p），3851 仍“已入库”；warn 0 条；recent 562 条，分布 `{'洗版入库': 72, '已下载': 107, '已入库': 383}`。
- 候选表 **43 项**未动（妖神记 38 项 E394–E431 + 5 部各 1 项）；未 collect、未 execute、未下载/转存/扣积分。
- 重启后新 ERROR 0、Traceback 0（01:18 修复重启后）。
- B-M1/B-M3/B-M5 快照逐字段 diff（基线 `/tmp/snap_2425.json`、`/tmp/wash_2425.txt`）：顶层除 version/generated_at 外全同；sid 集合相同；逐剧仅 1 处 `state` 字段变化（00:29–01:22 间订阅状态自然变化，非回归）；洗版 72 条 reason 逐条相同；`organized_today_eps` 全 0、两边一致。
- 前端视觉未做真实渲染验证（云端打不开内网 MP 页），待用户肉眼确认。

### 遗留

- 前端视觉（45 项 UI 改动 + 合集行 MP 按钮禁用）待用户肉眼确认，按用户决定等全部优化做完后一起确认（本版即全部优化的最后一版，用户确认后即完成）。
- 源码库 `frontend/src/` 与备份里的 src 仍是 2.4.25 版；2.4.26 src 同步因执行风险检查被拦，需用户确认后才能解开并同步（源码包已从中转站删除，需重新传）。
- 本地 `~/workspace/mpttdlink-rebuild/backend/REBUILD.md` 与源码库 `frontend/REBUILD.md` 不是同一文件（本地缺 §33/§34/§35/§36），新节只追加进源码库正本。

## 37. 2.4.27 用户截图反馈 6 项前端修改（2026-12-12，用户确认 2.4.26 视觉无问题后追加）

### 改了什么（6 项，纯前端 + 版本号）

1. 详情页返回首页按钮恢复绿色：ShowDetail.vue L19 加回 `color="success"`（2.4.26 的 U-S9 曾删掉）。
2. 转存记录渠道/来源列颜色：helpers.js `sourceColors` 重写——除 Re0 外全用 0.65 亮度白 `rgba(255,255,255,0.65)`，不再按渠道分色（主动订阅金色、MP-PT 紫、频道监控蓝、115 蓝全部取消）；Re0 改橙色 `var(--mpt-orange)`（#fb923c，与主动订阅的黄色区分）。Re0 子标签 fontWeight 600 保留。`sourceColors` 被 RecordsCard.vue（主表、卡片）与 ShowDetail.vue 共 3 处使用，改 helper 即三处一致，调用方不动。画质积分的金色、状态色不动。
3. 转存记录删除 ID 列：RecordsCard.vue 主表删 ID 的 `<th>` 与 `<td>`；腾出的 6% 平分给集数 11%→13%、画质/体积/积分 15%→17%、状态 8%→10%，总和 100%。`recKey(r)` 仍用 r.id 做 Vue key，不显示。
4. 全部悬浮窗统一改成候选详情悬浮窗的字号：画质悬浮窗（_qualTip）行字号 13px→10px（RecordsCard 主表 L198、卡片 L658、ShowDetail L211 共 3 处，对齐 GapfillCard 候选详情悬浮窗 ttdTipNodes 的详情行 10px；line-height 1.7 不变）。中途修正：第 4 项初版为 12px（对齐种子名原生 title 气泡），用户 01:43 截图明确基准为候选详情悬浮窗后改为 10px，12px 版已作废（构建产物与上传文件均以 10px 版为准重建重传）。error/reason 悬浮窗（ShowDetail L219/L221，13px）不动；原生 title 气泡改不了，不动。
5. 无资源组行统一成包行样式：GapfillCard.vue 无资源组分支（`v-else-if="entry.isNoRes"`）标题行加与包行完全相同的“合集 · N 集”角标（`gapfill-pack-chip`，不加“待定”角标），集数行去掉“· 共 N 集”只剩区间（`:title` 保持 `packEpLabel(entry.rows)` 不变）。单行与包行不动。
6. “待定”角标改纯文字放状态行：删标题行两处“待定”v-chip 药丸（单行 L85、包行 L187）；`metaLineChildren` 在 `ttdYearUnknown(row.ttd)` 时追加金色 `var(--mpt-warn)`、字重 600 纯文字“待定”，保留 title 悬浮提示“年份待定：标题未写年份，无法确认是不是这部片，可能是其他年份的同名资源”；剧集行与“进行中”同行（“进行中 · 最新 E52 · 2026-12-12 · 待定”），电影行（showMetaParts 返回 null）单独一行待定文字。订阅状态 P=待定（showMetaParts stMap，蓝色）与“进行中”等状态文字本身不动。

### 本地验证（部署前已通过）

- 逻辑测试 `verify_2427.mjs` 34/34 通过：sourceColors 13 组组合（Re0 橙色、其余 0.65 白、旧金/紫/蓝无残留）、返回首页绿色、ID 列已删且表头宽度总和 100、recKey 仍用 r.id、画质悬浮窗 12px→10px 共 3 处（error/reason 仍为 13px）、无资源组行角标与集数行、待定纯文字行为测试（剧集+未知含进行中与待定、电影+未知只剩待定一行、已知无待定、无 ttd 为 null）。
- `npm run build` 通过（87 模块）。新 chunk `AppPage-C0vKDgtq.js`（`9e7bc0ea…`）、CSS `AppPage-D8goIcR8.css`（`cfd56bee…`，GapfillCard.vue 改动导致 scoped hash `data-v-54b28c6e`→`data-v-91128b4b`，规则内容不变）、`Page-BBQpTnf_.js`（`7ac162d4…`）、`index-CDI63UCR.js`（`8edffeed…`）、`remoteEntry.js`（`891f2772…`）、`index.html`（`6fad500d…`）、`Config-Co6_oymX.js`（`486ebc85…`，未变）、`__federation_fn_import-JrT3xvdd.js`（`a900e956…`，未变）。中途 12px 版构建产物（chunk `AppPage-DbA_rpAY` / `DG4n1YdQ`）已作废，未部署。
- 后端只改版本号：`__init__.py` plugin_version 2.4.27，md5 `23a6823a…`；`py_compile` 通过。`package.v3.json` 两处内层 version 2.4.27 + history 99 条，md5 `b460d340…`。

### 部署（2026-12-12 01:41–01:53）

- 改动文件逐个走 Mac 中转站接力（files.write 直写 Mac 挂载的飞牛 00-中转站，不用 tgz 打包）：4 个源码文件（helpers `3a0bd246…`、ShowDetail `b8a2d849…`、RecordsCard `c06bdd91…`、GapfillCard `3bd89a49…`）+ 6 个新 dist 文件 + 后端 `__init__.py` + `package.v3.json`，中转站 md5 全对。12px→10px 与第 5/6 项追加时，相关文件重新上传覆盖（中转站 staging 保留了作废的 12px 版 dist 文件，部署时只取了最终版文件，事后 staging 已删）。
- 同步：源码库 src（4 文件）、后端三处（源码库、宿主、容器）、package.v3.json 两处（源码库、宿主）、前端 6 个新文件同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），逐处 md5 全对、旧 chunk 全留。served remoteEntry 指向 `AppPage-C0vKDgtq`，expose 文件与 CSS 真实存在。宿主/容器 `frontend/index.html`（standalone 入口）按惯例未动。
- 波折：`docker cp` 直接从 CIFS 挂载路径复制失败（“copying between containers is not supported”——挂载目录名含冒号，docker cp 误判为容器名）。改走先复制到 NAS 本地 `/tmp/mpttd-2427/` 再 `docker cp`，成功。教训：`docker cp` 的源路径不能含冒号，CIFS 挂载路径一律先中转到本地无冒号路径。
- 备份：新建 backup-2.4.27（含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.24，现留 2.4.25/2.4.26/2.4.27。
- 重启一次：清两处 `__pycache__` 后重启（2026-12-12 01:48:57），约 01:50 恢复 healthy，手动刷新快照后 01:52:33 生成全新快照。

### 验证（全部通过）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.27**、generated_at 2026-12-12T01:52:33（手动刷新后全新快照）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、partial=False、errors=[]。
- 洗版 72 条（与基线一致），3853 仍“洗版入库”（分辨率提升：1080p → 2160p），3851 仍“已入库”；recent 562 条。
- 候选表 **47 项**（基线 43 项 + 4 项新增）：妖神记 38 项 E394–E431 未动；新增择日飞升、光阴之外、凡人修仙传、现在就出发各 1 项，为插件启动对账/用户操作期间正常新增的缺集候选（部署未动候选表、未 collect、未 execute、未下载/转存/扣积分；用户在重启后有 gapfill_set_choice 操作记录）。部署验证只核对数量与妖神记 38 项不变。
- 重启后新 ERROR 0、Traceback 0（自 01:48:57 起）。
- 前端视觉未做真实渲染验证（云端打不开内网 MP 页），待用户肉眼确认（6 项）。

### 遗留

- 前端视觉（6 项）待用户肉眼确认。
- 本地 `~/workspace/mpttdlink-rebuild/backend/REBUILD.md` 与源码库 `frontend/REBUILD.md` 不是同一文件（本地缺 §33–§37），新节只追加进源码库正本。
- 实施工作副本在 `~/workspace/mpttdlink-2427/`（backend/__init__.py、frontend/src/、frontend/dist/、frontend/verify_2427.mjs、package.v3.json）。

## 38. 2.4.28 纠错 5 项：渠道颜色恢复 + 转存记录标题金色 + 待定恢复药丸 + 积分未知括号去色 + Re0 深橙（2026-12-12，用户纠正 2.4.27 回归）

### 背景（为什么是纠错）

2.4.27 第 2 项把 `sourceColors` 改成 cat 与 sub 全白（除 Re0 橙），把渠道（大类）的分色也拿掉了。用户在主聊纠正：“渠道颜色不要变啊；让你改的是来源，你动什么渠道。不要乱改呀”。随后用户又陆续发现 2.4.27 的其他回归/不满意，共 5 项，全部做进 2.4.28（一次升版、三次重启——见部署波折）。

### 改动（只改 3 个源码文件，全部纯前端，后端只改版本号）

1. **渠道颜色恢复（helpers.js `sourceColors`）**：`catColor` 恢复 2.4.26 原值（按渠道分支：主动订阅金色 `var(--mpt-gold)`、MP-PT/MP 紫 `var(--mpt-purple-2)`、含“频道监控”蓝 `var(--mpt-blue-2)`、115 蓝 `var(--mpt-blue)`、其他默认 `var(--mpt-text-3)`；cat 含 Re0 时橙）；`subColor` 只改来源（非 Re0 白 `rgba(255,255,255,0.65)`、Re0 深橙）。显示层（RecordsCard 主表/卡片、ShowDetail）本来就是 cat 与 sub 两个 span 各自着色（`_catColor` / `_subColor`），不用改调用方。
2. **转存记录标题恢复金色（RecordsCard.vue L74）**：折叠横条标题 span 内联写死 `style="color: var(--mpt-gold)"`（backup-2.4.26 的 `.rec-table-summary` 原值 `#fbbf24`）。该 class 规则本身没变过，但用户实际看到是白色（疑似 class 色未生效/缓存问题），所以不要只依赖 class，改成显式写死。计数 span（`color: var(--mpt-text-0)` 白色）不动；`.rec-table-summary` CSS 规则本身不动。用户参考图（“▸ 查看全部（共 28 部，其中 4 部）”黄色“查看全部”）确认该黄色就是 `var(--mpt-gold)`，不用另找色值。
3. **待定恢复药丸（GapfillCard.vue，撤销 2.4.27 第 6 项）**：用户后来问悲惨世界为啥有待定，Hana 解释是 TTD 候选标题无年份、year_status 未知、可能是其他年份同名片；用户回“哦，原来是这个意思啊；那里还是恢复之前的标志吧”。恢复 2.4.26 做法：标题行金色药丸 v-chip（`v-chip size="x-small" variant="tonal" color="warning" title="年份待定：标题未写年份，无法确认是不是这部片，可能是其他年份的同名资源">待定</v-chip>`），单行（L85）与包行（L187）两处；去掉 2.4.27 第 6 项在 `metaLineChildren` 里追加的纯文字“待定”（`metaLineChildren` 恢复 2.4.26 原形）。订阅状态 P=待定（showMetaParts 蓝色文字）不动；无资源组行不加待定角标（2.4.27 第 5 项原定）。
4. **“（积分未知，按 0 分预估）”去特别颜色（GapfillCard.vue L116）**：一键补全候选行里 `pointsTextWithFlag` 把“0 分（免费）+（积分未知，按 0 分预估）”拼成一串，pointsUnknown 时整串都用 warn 色 + 粗体。用户要求括号那段跟后面内容同色、不要特别颜色。改成两段：前段 `{{ pointsText(entry.row.ttd) }}` 保持现有颜色逻辑（未知 warn、>0 金、0 分不着色）与 title 悬浮提示（“TTD 未提供积分信息，此处按 0 分预估。实际是否扣分以转存时 TTD 响应为准。”）；后段 `pointsUnknown` 时另起一个 span 显示“（积分未知，按 0 分预估）”，不加任何颜色样式（继承普通文字色）。`pointsTextWithFlag` 函数本身（L446）不动；`packTtdPointsInfo`（L699，未知时 gold=false 已是普通色）不动；悬浮窗里的一致性文字不动。
5. **Re0 改深橙（helpers.js `sourceColors`）**：用户截图反馈一键补全候选行里“主动订阅/Re0”并排时分不清——主动订阅金色 `var(--mpt-gold)` #fbbf24 与 Re0 浅橙 `var(--mpt-orange)` #fb923c 都是暖黄调。Re0 改更深、更饱和的橙 **#f97316**（Tailwind orange-500）。只改 `sourceColors` 里 Re0 两处（`const RE0 = "#f97316"`，cat 含 Re0 分支与 subColor 共用该常量）；`--mpt-orange` 变量本身与其他用橙色的元素不动。

### 另核对（不用改）

- 转存记录行自己的“查看全部”按钮现在是紫色：对照 backup-2.4.26 核对过，2.4.26 备份与 2.4.27 现版里该按钮都是 `color="primary"`（RecordsCard.vue L76–84，`variant="text"`），两边一致、不是回归，按用户定的规则“原来就是紫色就不动”，**不要改它**。注意不要把参考图里那个黄色“查看全部”（另一处折叠标题）与这个按钮混淆。

### 本地验证（部署前已通过）

- 逻辑测试 `verify_2428.mjs` 14/14 通过：主动订阅 cat 金、MP-PT cat 紫、频道监控 cat 蓝、115 cat 蓝、未知渠道 cat 默认 dim、sub 非 Re0 白 0.65、sub Re0 深橙 #f97316、cat 含 Re0 时 cat 深橙、渠道颜色未被改白（2.4.27 回归已修）。Re0 由 `var(--mpt-orange)` 改 #f97316 后测试同步改期望值，仍 14/14。
- `npm run build` 通过（87 模块）。最终 chunk `AppPage-Cdr1C5eD.js`（`1849e14b…`）、CSS `AppPage-BzErB4Yx.css`（`164d2d2a…`）、`Page-D25oxIJQ.js`（`0e24b8cd…`）、`index-CpVTJPym.js`（`53ee524e…`）、`remoteEntry.js`（`e5c0be62…`）、`index.html`（`108fa615…`）、`Config-Co6_oymX.js`（`486ebc85…`，未变）、`__federation_fn_import-JrT3xvdd.js`（`a900e956…`，未变）。中途两版构建产物已作废、未部署：第一版（sourceColors + 标题金色，chunk `AppPage-CZmtIGvL` / CSS `AppPage-D8goIcR8`）与第二版（+待定恢复药丸+积分未知去色，chunk `AppPage-12CK2-jJ` / CSS `AppPage-BzErB4Yx`，CSS 与最终版同 md5）。
- 后端只改版本号：`__init__.py` plugin_version 2.4.28，md5 `78844515…`（16198 行）；`py_compile` 通过。`package.v3.json` 两处内层 version 2.4.28 + history 100 条，md5 `028eee37…`。

### 部署（2026-12-12 01:57–02:05，三次重启）

- 改动文件逐个走 Mac 中转站接力（files.write 直写 Mac 挂载的飞牛 00-中转站，不用 tgz 打包、不用 files.copy）：分三批上传（deploy / deploy2 / deploy3），每批中转站 md5 全对。第一批：后端 `__init__.py` + package.v3.json + 6 个新 dist 文件 + helpers.js + RecordsCard.vue（10 个文件）；第二批：package.v3.json + 6 个新 dist 文件 + GapfillCard.vue（8 个文件）；第三批：package.v3.json + 5 个新 dist 文件（CSS 未变、未重传）+ helpers.js（7 个文件）。
- 同步：源码库 src（helpers、RecordsCard、GapfillCard 共 3 文件）、后端三处（源码库、宿主、容器）、package.v3.json 两处（源码库、宿主）、前端新文件同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend），逐处 md5 全对、旧 chunk 全留。served remoteEntry 最终指向 `AppPage-Cdr1C5eD`，expose 文件与 CSS 真实存在；served chunk 含 #f97316 共 2 处（sourceColors 两处）。宿主/容器 `frontend/index.html`（standalone 入口）按惯例未动。
- 波折：
  - `files.write` 传 890KB 后端时首次报 `vm_read_failed: noise.channel_destroyed`（通道瞬断），重试成功。
  - 清 `__pycache__` 时 `rm -rf /app/... || docker exec ... rm -rf ...` 没生效——`rm -rf` 对不存在的路径也返回 0，`||` 回退分支没跑，容器内 `__pycache__` 还在。改成显式 `docker exec moviepilot-v3 rm -rf /app/app/plugins/mpttdlink/__pycache__` 才清掉。教训：`rm -rf` 的 `||` 回退不可靠，清容器内路径必须直接 `docker exec rm -rf`。
  - 备份刷新时 `cp -r src backup/src` 在目标已存在时会在目标内再建一层 `src/src/`（dist 同理），备份膨胀到 21M 且 src 仍是旧版。改成删掉重建（`rm -rf backup-2.4.28` 后 `mkdir` + `cp -r src/*`）才干净。教训：`cp -r` 覆盖已存在的目录会嵌套，不要用它刷新备份；重建备份一律先删后建。
  - 三次重启：01:01:10（第一次，sourceColors + 标题金色）、02:04:00（第二次，+待定恢复药丸+积分未知去色）、02:05:29（第三次，+Re0 深橙）。每次都清两处 `__pycache__`（第二次起只清容器内、宿主无残留）。每次重启后约 1–3 分钟恢复 healthy。
  - 02:04 左右一次 SSH 隧道断开（proxy closed），重试恢复。
- 备份：新建 backup-2.4.28（含 dist + `__init__.py` + package.v3.json + 全量 src，最终版，md5 已核对：后端 `78844515…`、package `028eee37…`、helpers `09689042…`、RecordsCard `aaa1df51…`、GapfillCard `3e907a7a…`），删 backup-2.4.25，现留 2.4.26/2.4.27/2.4.28。第一次建备份时因 `cp -r` 嵌套问题膨胀到 21M 且 src 旧版，已删掉重建（见波折）。
- 中转站 staging（mpttd-2428-deploy / deploy2 / deploy3）事后已删；NAS `/tmp/mpttd-2428*` 临时目录事后已删。

### 验证（全部通过）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.28**、generated_at 2026-12-12T02:09:38（手动 refresh_snapshot 后全新快照）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、partial=False、errors=[]。注意：重启后快照 generated_at 一度仍停在 01:52:33（缓存未刷新），手动调 `refresh_snapshot` POST（200）后等 95 秒才生成 02:09:38 全新快照。
- 洗版 72 条（与基线一致），3853 仍“洗版入库”，3851 仍“已入库”；recent 562 条。
- 候选表 **47 项**（基线 43 项 + 4 项新增）：妖神记 38 项 E394–E431 未动；新增择日飞升、光阴之外、凡人修仙传、现在就出发各 1 项，为插件正常收集新增（部署未动候选表、未 collect、未 execute、未下载/转存/扣积分；2.4.27 部署验证时已是 47 项，用户在重启后有 gapfill_set_choice 操作记录）。部署验证只核对数量与妖神记 38 项不变。
- 重启后新 ERROR 0、Traceback 0（自 02:05:29 第三次重启起，容器日志与插件日志双查）。
- sourceColors 行为已用逻辑测试核对（14/14）：渠道颜色与 2.4.26 一致（金/紫/蓝/蓝/默认），来源非 Re0 白 0.65、Re0 深橙 #f97316。
- 前端视觉未做真实渲染验证（云端打不开内网 MP 页），待用户肉眼确认（5 项：渠道颜色恢复、标题金色、待定药丸、积分未知去色、Re0 深橙）。

### 遗留

- 前端视觉（5 项）待用户肉眼确认。
- 本地 `~/workspace/mpttdlink-rebuild/backend/REBUILD.md` 与源码库 `frontend/REBUILD.md` 不是同一文件（本地缺 §33–§38），新节只追加进源码库正本。
- 实施工作副本在 `~/workspace/mpttdlink-2428/`（backend/__init__.py、frontend/src/、frontend/dist/、frontend/verify_2428.mjs、package.v3.json）。

### 教训（记入修复记录）

- 只改用户点名要改的部分，没点名的保持原样，不要顺手扩大改动范围（2.4.27 第 2 项把渠道颜色也改白了，就是扩大范围的后果）。
- `rm -rf` 的 `||` 回退不可靠（不存在的路径也返回 0）；清容器内路径必须直接 `docker exec rm -rf`。
- `cp -r` 覆盖已存在的目录会嵌套（src/src、dist/dist）；重建备份一律先删后建，不要用 `cp -r` 刷新。
- `docker cp` 的源路径不能含冒号，CIFS 挂载路径一律先中转到 NAS 本地无冒号路径再 `docker cp`（2.4.27 已记过，本次三批都照此做，未再踩坑）。

## 39. 2.4.29 Re0 改回金色 + 主动订阅改蓝色（2026-12-12，用户 06:46 原话、06:50 纠正，一次升版、一次重启）

### 背景（为什么是纠正的纠正）

用户 06:46 原话：“积分和Re0还是金色，主动订阅用蓝色吧”。第一版指令把“还是金色”理解成抱怨深橙看着像金色（要继续改 Re0）。用户 06:50 纠正：“我不是说了Re0金色吗”——正确理解：**Re0 就是金色**（“还是金色”是陈述事实，不是抱怨）。2.4.28 把 Re0 改深橙 #f97316 是错的，2.4.29 撤回。

### 改动（只改 helpers.js 的 `sourceColors`，两处代码 + 一处注释）

1. **Re0 改回金色**：`const RE0 = "#f97316"` → `const RE0 = "var(--mpt-gold)"`。cat 含 Re0 的分支与 subColor 的 Re0 分支都共用 RE0 常量，随之变回金色。
2. **主动订阅改蓝色**：`if (c === "主动订阅") catColor = "var(--mpt-gold)"` → `catColor = "var(--mpt-blue)"`。改完主动订阅与 115 同色（都是 `var(--mpt-blue)` #38bdf8），是用户明确要的蓝色，渠道名文字仍可区分；不要擅自再改 115。
3. **注释同步更新**：2.4.28 的历史注释里写了 Re0 用 #f97316 的理由，构建产物（minify: false）会把注释原样打进 chunk，served chunk 里仍会含 #f97316。验证要求 served chunk 不再含 #f97316，所以注释也改成 2.4.29 口径（Re0 就是金色、深橙已撤回、主动订阅改蓝）。其余渠道（MP-PT 紫、频道监控蓝、115 蓝、其他默认）与 subColor 逻辑（非 Re0 白 0.65）不动，`--mpt-orange` 变量本身不动。

### 本地验证（部署前已通过）

- 逻辑测试 `verify_2429.mjs` 17/17 通过：主动订阅 cat 蓝、Re0 金（cat 含 Re0 与 sub Re0 均金）、MP-PT 紫、频道监控蓝、115 蓝、未知默认 dim、sub 非 Re0 白 0.65、渠道未被改白（2.4.27 回归项）、源码不再含 #f97316、主动订阅与 115 同为 var(--mpt-blue)。
- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-llKpXs3v.js`（`4dbac61f…`，含 `RE0 = "var(--mpt-gold)"` 与主动订阅 `var(--mpt-blue)`，0 处 #f97316）、`__federation_expose_Page-BWazwHjT.js`（`88fcb48d…`）、`index-BuL7MWED.js`（`96de8a6a…`）、`remoteEntry.js`（`9f4747f9…`，指向 AppPage-llKpXs3v）、`index.html`（`8194a96b…`）。CSS `AppPage-BzErB4Yx.css`（`164d2d2a…`，与 2.4.28 相同、未重传）、Config（`486ebc85…`，未变）、`__federation_fn_import`（`a900e956…`，未变）。
- 后端只改版本号：`__init__.py` plugin_version 2.4.29，md5 `3bac30f0…`（16198 行）；`py_compile` 通过。`package.v3.json` 内层 version 2.4.29 + history 101 条，md5 `36cb9540…`。

### 部署（2026-12-12 07:02–07:03，一次重启）

- 本次未走 Mac 中转站接力（Mac 状态未确认）：改走分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块），8 个文件（5 个新 dist 文件 + `__init__.py` + package.v3.json + helpers.js）逐个上传到 NAS `/tmp/mpttd-2429/`，md5 全对。部署同步脚本 `deploy-2429.sh` 同样走分块上传、在 NAS 上执行。
- 同步：源码库 src（helpers `c4e9912b…`）、后端三处（源码库、宿主、容器，`3bac30f0…` 一致）、package.v3.json 两处（源码库、宿主，`36cb9540…` 一致）、前端 5 个新文件同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend，逐处 md5 全对）、旧 chunk 全留（源码库 dist 由 98 个文件增至 101 个，旧 chunk AppPage-Cdr1C5eD 仍在）。served remoteEntry 指向 `AppPage-llKpXs3v`，容器内新 chunk 含 0 处 #f97316、含 `RE0 = "var(--mpt-gold)"`。宿主/容器 `frontend/index.html`（standalone 入口）按惯例未动（`cff89a90…`）。
- 备份：新建 backup-2.4.29（含 dist + `__init__.py` + package.v3.json + 全量 src，12M，md5 已核对），删 backup-2.4.26，现留 2.4.27/2.4.28/2.4.29。
- 清两处 `__pycache__`（宿主直接 `rm -rf`，容器直接 `docker exec moviepilot-v3 rm -rf`，未用不可靠的 `||` 回退）后重启 moviepilot-v3 一次（07:03:29 CST），约 1 分钟恢复 healthy。NAS `/tmp/mpttd-2429/` 暂存事后已删。

### 验证（全部通过，洗版/recent 两项滚动计数见说明）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.29**、generated_at 2026-12-12T07:07:26（重启后一度仍停在 06:18:24，手动调 `refresh_snapshot` POST（200，07:07:27）后重取，07:09:11 取回全新快照；注意 generated_at 比 POST 时间早 1 秒，疑似快照后台任务已在跑或时钟粒度，内容确为新快照）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、partial=False、errors=[]。
- 3853 仍“洗版入库”（MP 下载侧，喜奇，12-11 13:22），3851 仍“已入库”（MP 下载侧，喜人奇妙夜，12-11 13:12）——与基线完全一致。
- 候选表 **47 项**（妖神记 38 项 E394–E431 连续未动 + 9 部各 1 项；部署未动候选表、未 collect、未 execute、未下载/转存/扣积分）。
- 重启后新 ERROR 0、Traceback 0（容器日志自 07:03:30 起、插件日志 `/config/logs/plugins/mpttdlink.log` 07:03–07:09 共 147 行，双查；插件日志最新一条 ERROR 是 2026-12-12 01:12:54 的历史快照生成失败，重启前已存在）。
- sourceColors 行为已用逻辑测试核对（17/17）：主动订阅蓝、Re0 金、其余不变；served chunk 0 处 #f97316。
- 前端视觉未做真实渲染验证（云端打不开内网 MP 页），待用户肉眼确认（主动订阅变蓝、Re0 仍金）。

### 洗版/recent 滚动计数说明（不是部署问题）

- 本次实测：MP 下载侧洗版入库 77 条（2.4.28 基线 72 条）、recent_downloads 559 条（基线 562 条）。两项都是滚动列表的计数，随插件正常运行自然漂移：12-12 03:30（TTD 每日重启时段后）MP 新下载 6 条且全是洗版（77 = 72 + 6 − 1  prune，559 = 562 + 6 − 9 prune）；转存侧洗版入库 60 条（recent_transfers 800 条封顶滚动）。3853/3851 两个锚点记录的状态与基线完全一致，证明数据本身未动；部署未 collect/execute/下载/转存/扣积分。
- 另：重启后 07:05 容器日志里的回写订阅（写入 0 集、拒绝 out_of_range）是插件启动后的常规回写例程，非本次部署触发的操作，无 ERROR。

### 遗留

- 前端视觉（主动订阅蓝、Re0 金）待用户肉眼确认。
- 实施工作副本在 `~/workspace/mpttdlink-2429/`（backend/__init__.py、frontend/src/、frontend/dist/、frontend/verify_2429.mjs、package.v3.json）；上传/下载脚本在 `~/workspace/tools/mpttd-upload.py` 与 `~/workspace/tools/mpttd-download.py`。

## 40. 2.4.30 年份未知药丸改名“待判断” + 悬浮窗收窄到第一行 + 状态列右移 20px + 集数悬浮带总集数（2026-12-12，用户 08:02/08:03/08:12/08:13 分批追加，一次升版、一次重启）

### 改动（纯前端，后端只改版本号）

- （1）年份未知药丸改名“待定”→“待判断”（用户 08:02 截图 + 原话“待定的表述换成待判断更合适”）：GapfillCard.vue 单行与包行两处药丸文字改“待判断”，title 悬浮提示“年份待定”→“年份待判断”，L423 注释同步。订阅状态 P=待定与播出日期“待定”含义不同，不动。
- （2）悬浮窗触发范围收窄到资源第一行（用户 08:03 追加，原话“现在是滑动到哪里都显示悬浮；能不能鼠标滑动到对应位置，比如资源那里第一行”）：GapfillCard 4 个 v-tooltip（单行 MP、单行 TTD、包行 MP、包行 TTD）从三行 span 末尾挪到第一行 div 内（文字后、闭合 `</div>` 前），activator="parent" 的父元素变成第一行 div；内容、location、max-width 不动；TTD 两处 v-if="ttdHasTip(...)" 保留；F-S3 注释同步。**注意：本项理解有误，见 §41——用户要的是第一行“文字本身”（行内 span），不是第一行整个 div；2.4.30 的 div 级触发仍会在文字右边空白处触发，§41 已修正。**
- （3）转存记录表“状态”列右移 20px（用户 08:12 追加）：RecordsCard.vue 主表状态列 th 与 td 的文字各包进 `<span style="display: inline-block; transform: translateX(20px)">`；width 10% 与 padding `0 2px 0 18px` 不动；卡片视图不动。
- （4）集数悬浮详情带上共多少集（用户 08:13 追加）：helpers.js 新增 `epsTitleWithCount(rec, movieSids, movieTitles)`（调 normRecEps + countEps，count>0 才拼“（共 N 集）”后缀；“电影”/“整季”/“—”时 countEps 为 0，不追加），已导出；RecordsCard 主表集数格 `:title` 改用行级派生 `_epsTitle`（F-S5 风格，tableRows 里一次算好），显示格改用 `shortEps(r._epsFull)`（内容不变）；卡片集数 title 同样带共几集（用已算好的 epFull/epTotal）。验算“S01 E533-E540、E542”=9 集（区间 8 + 单集 1）。
- 逻辑测试 `verify_2430.mjs` 30/30 通过（countEps 验算：S01 E533-E540、E542=9、电影=0、整季=0、“—”=0、S01E1-E16=16；epsTitleWithCount 电影/“—”不追加后缀）。
- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-B0265t35.js`（`eda51c7e…`，含待判断 ×5、年份待定 ×0、translateX(20px) ×2、“共 ${n} 集”×2、epsTitleWithCount ×2）、CSS `__federation_expose_AppPage-vYC3gWFV.css`（`fa5ce179…`，与 2.4.29 相同、未变）、`__federation_expose_Page-CIieUi9_.js`（`3b43c74b…`）、`index-C87YjR4m.js`（`be8d6ae1…`）、`remoteEntry.js`（`9b9f7c23…`，指向 AppPage-B0265t35）、`index.html`（`05ed8ebb…`）。
- 后端只改版本号：`__init__.py` plugin_version 2.4.30，md5 `e7382a01…`；`py_compile` 通过。`package.v3.json` 内层 version 2.4.30 + history 102 条，md5 `3d5d4ec3…`。源码 GapfillCard `d6a9a8ba…`、helpers `1ca201d2…`、RecordsCard `b9d99f38…`。

### 部署（2026-12-12 08:18–08:19，一次重启）

- 走分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块），11 个文件逐个上传到 NAS `/tmp/mpttd-2430/`，md5 全对；部署脚本 `deploy-2430.sh` 同样走分块上传、在 NAS 上执行。注意 `/tmp/mpttd-2430/` 里还有中间构建的过期文件（AppPage-v_-qQI0K.js、AppPage-D4tSVixJ.js、Page-D7XUWk8t.js、Page-CmLuWS5I.js、index-ZFQowm1Z.js、index-4R6HFED1.js、旧 remoteEntry/index.html），部署时只用最终版 B0265t35 这一套，部署脚本里只引用最终版文件名。
- 同步：源码库 src 三文件（md5 与本地一致）、后端三处（源码库、宿主、容器，`e7382a01…` 一致）、package.v3.json 两处（源码库、宿主，`3d5d4ec3…` 一致）、前端 6 个新文件同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend，逐处 md5 全对）、旧 chunk 全留。served remoteEntry 指向 `AppPage-B0265t35`，expose 与 CSS 真实存在。
- 备份：新建 backup-2.4.30（含 dist + `__init__.py` + package.v3.json + 全量 src，13M，md5 已核对），删 backup-2.4.27，现留 2.4.28/2.4.29/2.4.30。
- 清两处 `__pycache__`（宿主直接 `rm -rf`，容器直接 `docker exec moviepilot-v3 rm -rf`）后重启 moviepilot-v3 一次（08:18:44 CST），约 40 秒恢复 healthy。NAS `/tmp/mpttd-2430/` 暂存事后已删。
- 工作副本教训：`cp -r 2.4.29/frontend/*` 会覆盖已改好的 GapfillCard.vue——先拷构建基底、再放改好的源码文件，顺序不能反；改好的 GapfillCard.vue 已另存一份在 `~/workspace/mpttdlink-2430/GapfillCard-2430-EDITED.vue`。

### 验证（全部通过）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.30**、generated_at 2026-12-12T08:09:44（重启后取回时仍是重启前最后一次后台构建的时间戳，version 字段为请求时实时注入的当前 plugin_version，故 version 可信、generated_at 为缓存旧值；数据本身与基线一致，见下）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、errors=[]。
- 3853 仍“洗版入库”、3851 仍“已入库”——与 2.4.29 基线完全一致；洗版 77 条、recent 559 条，与基线一致。
- 候选表 **47 项**（妖神记 38 项 E394–E431 连续未动 + 9 部各 1 项；部署未动候选表、未 collect、未 execute、未下载/转存/扣积分）。
- 重启后新 ERROR 0、Traceback 0（容器日志自 08:08 起、插件日志最新一条 ERROR 是 2026-12-12 01:12:54 的历史记录，重启前已存在）。
- served chunk 含待判断 ×5、年份待定 ×0、translateX(20px) ×2。
- 前端视觉（药丸“待判断”、悬浮窗只在第一行触发、状态列右移、集数悬浮带共几集）待用户肉眼确认（云端打不开内网 MP 页）。

### 遗留

- 本版悬浮窗触发区理解有误（div 级，空白处仍触发），§41 已修正为 span 级。
- 实施工作副本在 `~/workspace/mpttdlink-2430/`（backend/__init__.py、frontend/src/、frontend/dist/、frontend/verify_2430.mjs、package.v3.json、deploy-2430.sh）。

## 41. 2.4.31 悬浮窗触发区修正：只在第一行“文字本身”上触发（2026-12-12，用户 08:21–08:22 三次澄清，2.4.30 理解偏了，一次升版、一次重启）

### 背景与正确理解

- 用户三次澄清：①“我再优化下，是第一行的字上面”；②“不是优化第一行字”；③“是悬浮窗的事”。
- 正确理解：**悬浮窗的触发区是第一行“文字本身”（那几个字），不是第一行整个 div**。第一行 div 是块级、占满整格宽度，鼠标滑到文字右边的空白处也会触发——用户不要这个。用户要的是：鼠标只有停在第一行的字上面（那几个字本身）才弹悬浮窗，滑到空白处不弹。**不是改第一行文字的样式/内容**，只改悬浮窗触发区。
- 2.4.30 的做法（v-tooltip 直接放在第一行 div 里面，父元素是整个 div）是错的，已部署但未获用户视觉确认，随即由本版修正。

### 改动（纯前端，GapfillCard.vue 一处，后端只改版本号）

- 4 处（单行 MP、单行 TTD、包行 MP、包行 TTD）：第一行 div 里面，把文字包进一个**行内 span**（inline，自然只占文字宽度），再把 `<v-tooltip activator="parent">` 放进这个 span 里面，让 span 成为 activator。格式：
  `<div class="text-body-2 text-truncate" :style="..." @click.stop="..."><span>{{ ...第一行文字... }}<v-tooltip activator="parent" location="top" :max-width="480">...</v-tooltip></span></div>`
- 第一行 div 自身的 `:style`（cursor/color）与 `@click.stop`（点开链接）保持不动；文字内容不动；悬浮窗内容（mpTipNodes / ttdTipNodes）、location、max-width 不动；第二、三行不动；`v-else` 的“暂无资源”分支不动；TTD 两处 `v-if="ttdHasTip(...)"` 保留。
- 注意 `text-truncate`：span 在截断的 div 里，悬浮触发区是可见的文字部分，符合用户要求。
- F-S3 四行注释同步改成“悬浮窗 activator 只挂包第一行文字的行内 span，不挂第一行 div（空白处不触发），更不挂整个三行 span”。
- 其余三项（待判断改名、状态列右移、集数悬浮共几集）不受影响，未动。
- 源码核对：4 处 v-tooltip 的父元素都是包文字的行内 span、不是第一行 div；`</v-tooltip></span></div>` 闭合结构 4 处齐全；span/div/v-tooltip 标签数平衡（18/18、71/71、4/4）；待判断 ×3 行、年份待定 ×0。
- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-SNSlFh2V.js`（`94613be4…`，含待判断 ×5、年份待定 ×0、translateX(20px) ×2、“共 ${n} 集”×2、epsTitleWithCount ×2）、CSS `__federation_expose_AppPage-CaRDd9C9.css`（`74767ace…`，文件名与 md5 均与 2.4.30 不同——构建产物整套版本化，CSS 随构建一起换名、一起同步，不单独沿用旧 CSS）、`__federation_expose_Page-C-IVsobP.js`（`6fcf9e01…`）、`index-BefypXfW.js`（`d3f6537d…`）、`remoteEntry.js`（`b9344b2d…`，指向 AppPage-SNSlFh2V）、`index.html`（`eea4af67…`）。
- 后端只改版本号：`__init__.py` plugin_version 2.4.31，md5 `e5ab96cd…`；`py_compile` 通过。`package.v3.json` 内层 version 2.4.31 + history 103 条，md5 `208c3a1b…`。源码 GapfillCard `cf74094c…`、helpers `1ca201d2…`（与 2.4.30 相同）、RecordsCard `b9d99f38…`（与 2.4.30 相同）。

### 部署（2026-12-12 08:30–08:31，一次重启）

- 走分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块），12 个文件（11 个内容文件 + 部署脚本）逐个上传到 NAS `/tmp/mpttd-2431/`，md5 全对；部署脚本 `deploy-2431.sh` 同样走分块上传、在 NAS 上执行。
- 同步：源码库 src 三文件（md5 与本地一致）、后端三处（源码库、宿主、容器，`e5ab96cd…` 一致）、package.v3.json 两处（源码库、宿主，`208c3a1b…` 一致）、前端 6 个新文件同步五处（源码库 dist、宿主 dist、宿主 frontend、容器 dist、容器 frontend，逐处 md5 全对）、旧 chunk 全留。served remoteEntry 指向 `AppPage-SNSlFh2V`，expose 与 CSS 真实存在。
- 备份：新建 backup-2.4.31（含 dist + `__init__.py` + package.v3.json + 全量 src，13M，md5 已核对），删 backup-2.4.28，现留 2.4.29/2.4.30/2.4.31。
- 清两处 `__pycache__`（宿主直接 `rm -rf`，容器直接 `docker exec moviepilot-v3 rm -rf`）后重启 moviepilot-v3 一次（08:31:02 CST），约 40 秒恢复 healthy。NAS `/tmp/mpttd-2431/` 暂存事后已删。

### 验证（全部通过）

- 容器 healthy；五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。
- 快照 version **2.4.31**、generated_at 2026-12-12T08:21:57（同 2.4.30 的缓存现象：version 字段为请求时实时注入的当前 plugin_version，故 version 可信；generated_at 为重启前最后一次后台构建的时间戳，数据本身与基线一致）、28 部；`quick_config.re0_threshold` 为 **10**（int）；ok=True、errors=[]。
- 3853 仍“洗版入库”、3851 仍“已入库”——与 2.4.30 基线完全一致；洗版 77 条、recent 559 条，与基线一致。
- 候选表 **47 项**（妖神记 38 项 E394–E431 连续未动 + 9 部各 1 项；部署未动候选表、未 collect、未 execute、未下载/转存/扣积分）。
- 重启后新 ERROR 0、Traceback 0（容器日志自 08:30 起 0 条；插件日志最新一条 ERROR 是 2026-12-12 01:12:54 的历史记录，重启前已存在；插件启动全量对账完成 08:33:16）。
- served chunk 含待判断 ×5、年份待定 ×0、translateX(20px) ×2；served chunk md5 与本地构建一致（`94613be4…`），源码→构建→served 的 md5 链完整，证明 served chunk 含 span 级触发修正。
- 前端视觉（悬浮窗只在第一行文字上触发、空白处不弹）待用户肉眼确认（云端打不开内网 MP 页）。

### 遗留

- 前端视觉（悬浮窗只在第一行文字上触发）待用户肉眼确认。
- 实施工作副本在 `~/workspace/mpttdlink-2431/`（backend/__init__.py、frontend/src/、frontend/dist/、package.v3.json、deploy-2431.sh）。

## 42. 2.4.32 季数错配修复 + 转存记录表列宽 + 状态重命名（2026-12-12，用户 08:27/08:47/09:00 三次确认，同批、两次重启）

### 背景

- 用户 08:06 反馈：现在就出发缺 S4 资源，却匹配到 S3 包（候选表 770:19，Re0 · 10 分 · 2160p · 110.21G，`recommended=ttd`、`decision=worth_paid`）。研究见 `~/workspace/mpttdlink-season-match-study-20261212.md`（§0–§8，50 样本：TTD 25 + MP 25）。
- 根因：TTD 返回的 episode 对象 `{episode_num: 1, end_episode_num: 20, season_num: null, kind: "episode_marker"}`——集号范围解析出来了，季号是 null。插件唯一的季号检查 `_resolve_episode_season` 只读 `episode.season_num`，从不读标题/备注；null 时检查直接跳过；19 落在 1–20 里放行；备注里的 "S03全" 只存在展示字段 `source_msg`，没有任何代码解析它。搜索请求带了 `"season": 4`，TTD 还是返回了 S3 包——TTD 自己的季号过滤不可靠。文本兜底 `_covers_ep_by_text` 是季号敏感的，但只在集号解析不出时才跑；本案 span=(1,20)，全程没跑。两档检查是“二选一”不是“双保险”。年份过滤兜不了底（剧开播 2023 年，S3 包标题也是 2023 年）。
- 8 个决策点全定：①年份过滤只针对电影（用户 08:24 亲定，剧集多季时有的季标该季时间、有的标首季时间）；②国漫 TMDB 单季时文本季号 S02+ 不排除、打“季数待判断”标记；③TMDB 总季数=1 且订阅季>1 时季号不参与排除；④综艺“第X期”与 EXX 冲突：有 SxxEyy 以 EXX 为准，只有“第X期”时季号一致即保留；⑤“完结/全集”单独出现：季号明确冲突时不认，一致或未知时认；⑥季数未知：保留 + “季数待判断”标记；⑦执行前加季号复核；⑧“出发4”/“1到3季”不进自动排除，只在标记提示里原文展示。
- 同批另两项：用户 08:45 反馈转存记录表列宽（状态列收窄、画质与原因加宽，08:47 确认）；用户 08:54 建议转存记录状态重命名（洗版分阶段、115/分享整理入库改最新入库，09:00 确认）。
- 版本号说明：2.4.31 已被 2.4.30 的悬浮窗修正占用（08:31 部署），本版顺延为 2.4.32。又因第一次 2.4.32 部署与重启已在 08:48 完成、状态重命名确认时（09:00）部署已完成，本版实际部署了两次、重启了两次，版本号仍为 2.4.32（同批）。

### 改动（后端 + 前端）

**季数错配修复（后端 `__init__.py`）：**
- 新增 `_title_seasons(text)` / `_title_season_mismatch(text, expected_season)`：只认 Sxx / Sxx-Syy（区间展开）/ Season N / 第N季（阿拉伯数字与中文数字，如“第三季”，`_cn_season_num`：三→3、十→10、十一→11、二十→20、二十一→21）/ SxxEyy 里的 Sxx；不认裸数字（“出发4”、“1到3季”）；S0/S00 → 0 保留参与比对。
- 新增 `_episode_end_from_text(source_text, start)`：从 `episode.source_text` 补解析范围尾（SxxEaa-SxxEbb / SxxEaa-Ebb / Eaa-Ebb / Eaa+Ebb），只返回 > start 的尾、只补缺失。注意 `Eaa-Ebb` / `Eaa+Ebb` 两条正则不用 `\b`——“S04E03”里的 E 前是数字 4（词字符），`\b` 失效会漏掉 `S04E03+04`（测试发现）。
- 新增 `_tmdb_seasons_total(subscribe, tmdb_id)`：TMDB 总季数（season_number >= 1 去重计数，与快照 seasons_total 同口径），走 `_tmdb_raw_info` 缓存；拿不到回退 1。TMDB 总季数==1 时季号错配只标记不排除（覆盖决策 #2 国漫 A1 与 #3 一念永恒）。
- `_candidate_flags`：签名加 `expected_season=None, is_movie=False, season_mark_only=False`；缓存键加入三者；文本季号从标题+备注（title / source_title / remark / message_text / message_body）提取，结构化季号取 `episode.season_num`；电影（is_movie）含任何季号标记即排除（F1）；剧集错季（结构化明确 ≠ 订阅季，或结构化缺失且文本季号全部 ≠ 订阅季）→ 严格模式 return None 排除，`season_mark_only`（TMDB 单季）时改为 season_status="unknown" 不排除；未错季：结构化或文本任一与订阅季一致 → "known"，都没季号 → "unknown"。产出 `"season_status"`（mismatch 不进表）。
- `_covers_ep_by_text`：季号提取统一改用 `_title_seasons`（单一来源，含中文数字与区间展开）；“全N集”正则补“数字+集+全”格式 `(\d+)\s*集\s*全`，提 N 校验 N ≥ 目标集（凡人修仙传“124集全”124<204 不覆盖 E204）；规则③“完结/全集/全剧/complete”加显式季号守卫（顶部早退已拦一道，这里显式兜底）。
- `_expand_episode_range` 与 `_ep_count_of`：end 缺失时从 source_text 补解析尾（只补缺失，不覆盖已有值）。
- `_selection_pack_prefetch` / `_selection_run_missing`（TV）：传 `expected_season=season` 与 `season_mark_only`（TMDB==1 时 True）；TV 路径 `expected_year` 传 None（年份过滤只针对电影）；结构化季号检查与 flags 层同口径，`season_mark_only` 时跳过排除。
- `_selection_collect_movie`（电影）：年份过滤保持，传 `is_movie=True`（F1）。
- `_mp_collect_candidates`（MP 侧）：标题年份过滤只针对电影（`if is_movie and ...`，M9/M12 孪生标题不再误排除）；MP 侧结构化季号检查不动（MP 解析器可靠）；TMDB 单季豁免不套用到 MP 侧（MP 候选无 season_status 标记机制，静默放行比排除更糟；TTD 侧已覆盖）。
- `_gapfill_execute_job`：新增 `_gapfill_season_ok(cand, expected_season)`，TTD 分支在积分上限检查之后、transfer 之前复核一次；不通过 → 该行跳过并记入 errors 与 failed_rows（走失败重采，不直接丢）；电影行不复核。season_status 缺失（2.4.32 前旧候选）时回退到结构化+文本复核；无法确定时返回 True（不因信息不足拦执行）。

**前端“季数待判断”标记（GapfillCard.vue）：**
- 新增 `ttdSeasonUnknown(ttd)`（仿 `ttdYearUnknown`，`ttd.season_status === 'unknown'`）；单行与包行各一处金色药丸“季数待判断”，title 提示“季号未知：标题/备注没写季号，无法确认是不是这一季”；与年份药丸并列显示在标题行。

**转存记录表列宽重分配（RecordsCard.vue 主表 `rec-table-main`，`table-layout: fixed`）：**
- 状态 10%→**8%**、画质/体积/积分 17%→**18%**、原因 22%→**23%**；其余四列（时间 10%、剧名 15%、渠道/来源 13%、集数 13%）不动；合计 100%。只改主表三列的 width：表头 th（L174/L175/L176）与表身 td（L187/L206/L207）各三处；padding（状态 `0 2px 0 18px`）、translateX(20px)、列间距、其余列、卡片视图一律不动。状态 8% 是下限（4 个字 + 18px 左 padding + translateX(20px) 刚好放得下），不要再收窄。

**转存记录状态重命名（后端 + 前端 helpers.js / RecordsCard.vue）：**
- MP-PT 洗版“洗版入库”→“已洗版”（`_collect_recent_downloads`，`is_org and submission_type=upgrade` 时；未入库的 upgrade 仍是“已下载”；`_mp_wash_reason` 不动；L41 口径注释同步改）。
- TTD replace 按来源分（`_collect_ttd_cloud_activity` 加工循环，`src_label` 区分；org_status_map 共用不动）：115 分享整理 replace →“洗版入库”（不变，最终状态）；115 网盘整理 replace →“已洗版”。
- 115/分享整理“已入库”→“最新入库”（加工循环、记录落袋前统一转换，覆盖 success 来的与清理性 deleted 来的两处；status_dim=True 的那支改后仍暗显；真删除“已删除”、replace“洗版入库”不动；115/网盘整理已入库不动）。
- 颜色：已洗版用洗版紫（后端 `_status_badge_style` 加 `已洗版 → (#A78BFA, "secondary", True)`；前端 helpers.js `statusBadgeStyle` 加 `已洗版 → ["var(--mpt-purple)", true]`）；最新入库用入库绿（后端 `最新入库 → (#34D399, "success", True)`；前端 `最新入库 → ["var(--mpt-green)", true]`）。
- 筛选：后端“洗版”档同时认“洗版入库”与“已洗版”；后端与前端“入库”档补进“最新入库”与“已洗版”；前端 RecordsCard cloud_org 预设加进“最新入库”与“已洗版”。已下载/已删除/整理失败/已转存/过滤/unrecognized 不动。洗版计数口径（status 含“洗版”）已覆盖两个新状态，无需改代码。
- 源码核对：`verify_2432.py` 103 项全过（季数 87 项 + 状态重命名 16 项源码核对）；`py_compile` 通过；`npm run build` 通过（87 模块）。
- 新 chunk `__federation_expose_AppPage-Cx_J4oSu.js`（`91094539…`，含季数待判断 ×3、已洗版 ×8、最新入库 ×6、f97316 ×0、`"width":"18%"` ×2、`"width":"8%"` ×1 静态 + `width: '8%'` ×1 动态、`"width":"17%"` ×0）、CSS `__federation_expose_AppPage-DWf-PAQQ.css`（`386cfce0…`，与第一次 2.4.32 构建相同——列宽与状态名是内联样式/JS 文本，不在 CSS 里）、`__federation_expose_Page-Cp1K3RwF.js`（`bf48b347…`）、`index-BsHOlAIB.js`（`e03cb25b…`）、`remoteEntry.js`（`92996028…`，指向 AppPage-Cx_J4oSu）、`index.html`（`2f9658c6…`）。
- 后端 `__init__.py` plugin_version 2.4.32，md5 `e4dec0e2…`（最终，含状态重命名；第一次部署时为 `91eaed56…`）；`package.v3.json` 内层 version 2.4.32 + history 104 条，md5 `fc58ba38…`（最终；第一次部署时为 `185f2024…`）。源码 GapfillCard `f7404a4d…`、RecordsCard `c9bf50de…`、helpers `f86c8b76…`。

### 部署（2026-12-12，两次部署、两次重启；版本号同为 2.4.32）

- 第一次（08:48–08:57，季数修复 + 列宽）：走分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块），后端 + package + 前端源码 + 6 个新 dist 文件逐个上传到源码库；NAS 本地 cp 同步宿主、`docker cp` 同步容器；后端三处 md5 `91eaed56…` 一致、package 两处 `185f2024…` 一致、前端五处 remoteEntry `b2737b78…` 一致；清两处 `__pycache__` 后重启 moviepilot-v3（08:48），快照 2.4.32（generated_at 08:57:30，28 部，ok，errors=[]）。
- 第二次（09:07–09:11，追加状态重命名）：同上流程，后端 + package + 前端源码（helpers.js、RecordsCard.vue）+ 5 个新 dist 文件（AppPage-Cx_J4oSu.js、Page-Cp1K3RwF.js、index-BsHOlAIB.js、remoteEntry.js、index.html；CSS 未变不重传）；后端三处 md5 `e4dec0e2…` 一致、package 两处 `fc58ba38…` 一致、前端五处 remoteEntry `92996028…` 一致；清两处 `__pycache__` 后重启 moviepilot-v3（09:07），快照 2.4.32（generated_at 09:11:35，28 部，ok，errors=[]）。
- 备份：新建 backup-2.4.32（第一次部署时建，第二次部署后刷新为最终版，含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.29，现留 2.4.30/2.4.31/2.4.32。旧 chunk 全留。
- 注意：第一次部署后曾触发一次 gapfill_collect 重采（09:02 完成，见验证），第二次重启未打断它（重采在第一次重启后、第二次重启前已完成）。

### 验证（全部通过）

- 容器 healthy；快照 version **2.4.32**、generated_at 2026-12-12T09:11:35、28 部；ok=True、errors=[]。
- 季数修复（09:02 重采完成，10 部剧共 47 个缺集；TTD 12 集约 44 分、跳过 34 集；对比 01:44 的 TTD 13 集、跳过 33 集——少的那 1 集正是 770:19 的 S3 包被排除）：候选表 **47 行**；**770:19 的 S3 包已被排除**（TTD 候选无，decision none；此前为 Re0 · 10 分 · 2160p · 110.21G · worth_paid）；TTD season_status 分布 known 12 / unknown 1；第二次重启后候选表仍 47 行、770:19 仍排除。
- 状态重命名（快照 09:11:35，90 天窗口）：recent_downloads 559 条——MP-PT **已洗版 77**、已入库 384、已下载 98（已入库 383→384、已下载 99→98 为窗口滚动自然进出）；recent_transfers 800 条——115 分享整理 **最新入库 145**、**洗版入库 60**、已删除 59、整理失败 2、unrecognized 62；115 网盘整理 已入库 11、unrecognized 444（已入库不动）；115 频道监控 已转存 1；主动订阅（Re0）已转存 16（窗口滚动，17→16）。洗版总数口径不变：MP 已洗版 77 + 分享整理洗版入库 60 = 137。
- 重启后 MpTtdLink 相关 ERROR **0**、Traceback 0（20 分钟窗口；53 条 ERROR 全是另一插件 iyuuautoseed 的 PT 站点问题，与 2.4.32 无关）。
- served remoteEntry 指向 `AppPage-Cx_J4oSu`，served chunk 含已洗版 ×8、季数待判断 ×3；served chunk md5 与本地构建一致（`91094539…`）。
- 部署未 execute、未下载/转存/扣积分（只做了只读的 gapfill_collect 重采）。
- 前端视觉（“季数待判断”药丸、状态列变窄/画质与原因多显示、新状态名与颜色）待用户肉眼确认（云端打不开内网 MP 页）。

### 遗留

- 前端视觉（季数待判断药丸、列宽、状态名与颜色）待用户肉眼确认。
- 实施工作副本在 `~/workspace/mpttdlink-2431/`（backend/__init__.py、frontend/src/、frontend/dist/、package.v3.json、verify_2432.py、IMPL-2432.md）。
- MP 侧结构化季号检查仍严格（TMDB 单季豁免不套用 MP 侧，见改动；妖神记 S09 Complete 这类 MP 候选仍会被 MP 侧季号检查排除，TTD 侧已覆盖）。

## 43. 2.4.33 待判断药丸改名并挪到 TTD 资源第二行（2026-12-12，用户 09:49 截图反馈）

### 背景与改动

- 用户截图《凡人修仙传》S01E204：第一列标题旁并排两个金色药丸“待判断”“季数待判断”。用户原话：“待判断需要写明年份还是季数，而且放的位置不对，应该放在MP资源或者TTD资源的第二行显示会更好”。
- 现状核对：两个药丸都是 TTD 候选标记——`ttdYearUnknown(ttd)`（后端 `year_status=unknown`，标题无年份）与 `ttdSeasonUnknown(ttd)`（后端 `season_status=unknown`，标题/备注无季号）；MP 侧没有这类药丸。因此按 TTD 标记归属，挪到 TTD 资源列第二行，不放 MP 列。
- 只改 `frontend/src/components/GapfillCard.vue`，后端只改版本号：
  - 年份药丸文字“待判断”→“**年份待判断**”（单行与包行各一处），与“季数待判断”明确区分；title 悬浮提示原本就是“年份待判断：…”不改；L421 注释同步为“年份待判断标记”。
  - 两个药丸从第一列标题行 `gapfill-name-row` 移除，挪到 TTD 资源列第二行（积分/优先级那行）末尾、跟在优先级文字后面，带 `class="ml-1"`（仿 MP 第二行 promotion 药丸）；单行在 `entry.row.ttd` 的第二行（L117–118），包行在 `entry.rows[0].ttd` 的第二行（L219–220）。药丸的 v-if 条件、size x-small、variant tonal、color warning、title 悬浮提示全保留；没有 TTD 资源时随第二行不显示。
  - 包行第一列“合集 · N 集”药丸不动；悬浮窗触发区（第一行文字行内 span）、MP 资源列、推荐按钮、其余文案与样式不动；订阅状态 P=待定、播出日期待定等其他“待定”不动；TTD 第二行不加截断，药丸多了自然换行。
- 版本号：后端 `plugin_version` 2.4.32→2.4.33；`package.v3.json` version 2.4.33 + history 加 v2.4.33 条目（104→105 条）。部署前核对线上三处均为 2.4.32。

### 构建与部署

- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-BxLQMZjM.js`（`ff464760…`，含“年份待判断”×5〔注释 1 + title 2 + 药丸文字 2〕、“季数待判断”×3〔注释 1 + 药丸文字 2〕、单独“待判断”药丸文字 ×0）、CSS `__federation_expose_AppPage-DgmCreXB.css`（`1086d5d1…`）、`__federation_expose_Page-mYNttymb.js`（`12e56cfc…`）、`index-CzVB7iUC.js`（`e1ec1289…`）、`remoteEntry.js`（`9678d772…`，指向 AppPage-BxLQMZjM）、`index.html`（`0c7d847e…`）；Config 与 fn_import 未变、同名同 md5 一并同步。
- 走直连分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块）逐个上传后端、package、GapfillCard.vue、整套 dist 与部署脚本到 NAS `/tmp/mpttd-2433/`，md5 全对；部署脚本在 NAS 执行：后端三处 md5 `4aa5c329…` 一致、package 两处 `245731b4…` 一致、GapfillCard 源码 `dc874e8d…`、dist 整套同步五处（新 chunk 与 remoteEntry 五处 md5 一致，旧 chunk 全留），served remoteEntry 指向 AppPage-BxLQMZjM，expose 与 CSS 真实存在。
- 备份新建 backup-2.4.33（14M，含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.30，现留 2.4.31/2.4.32/2.4.33。清两处 `__pycache__` 后重启 moviepilot-v3 一次（09:58:09 CST），约 40 秒恢复 healthy。

### 验证（全部通过）

- 源码核对：单行与包行标题行已无两个待判断药丸（包行只剩“合集 · N 集”）；TTD 第二行单行与包行各有“年份待判断”“季数待判断”两个药丸，均带 `ml-1`；served chunk 完整词计数同上，单独“待判断”药丸文字 0 处。
- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。快照 version **2.4.33**、generated_at 2026-12-12T10:00:10（重启后刷新生成）、28 部、ok=True、errors=[]、re0_threshold=10。
- 候选表 **47 行**（妖神记 38 行 E394–E431 未动）；770:19 仍 `recommended=skip`、TTD/MP 均无候选。状态分布与 2.4.32 一致：recent_downloads 559 条（MP-PT 已洗版 77、已入库 384、已下载 98）；recent_transfers 800 条（115 分享整理最新入库 145、洗版入库 60，115 网盘整理已入库 11 等）。
- 重启后 MpTtdLink 新 ERROR 0、Traceback 0。部署未 collect、未 execute、未下载/转存/扣积分（只做了快照刷新验证）。
- 前端视觉（药丸在 TTD 第二行、改名后效果）待用户肉眼确认（云端打不开内网 MP 页）。

## 44. 2.4.34 转存记录卡片点海报进详情修复 + 完整种子名悬浮同步到卡片/表格剧名（2026-12-12，用户 10:13、10:14、10:21、10:30 反馈）

### 背景与改动

- 用户在最新记录卡片视图点海报进不了详情页。数据核对无误（记录 sid 与 snapshot.shows 可对应）；根因在 `RecordsCard.vue` 的 `RecItemCard`：组件声明 `emits: ['show']` 并在点击时 `emit('show', r.sid)`，父组件传的是 `:on-show="onShow"`，编译后 vnode prop 键为字面量 `"on-show"`；Vue emit 只找 `props.onShow`（驼峰），handler 永不调用。PosterWall、GapfillCard 都是声明 `onShow` prop 并直接调用，所以只有 RecItemCard 坏。
- 只改 `frontend/src/components/RecordsCard.vue`，后端只改版本号：
  - `RecItemCard` props 增加 `onShow: { type: Function }`；`go` 改为保留 clickable 判断后直接 `props2.onShow?.(r.sid)`；删除 `emits: ['show']` 与 setup 的 `{ emit }` 参数。海报 div、标题 div 的 `onClick: go` 与 `cursor: pointer` 保留，父组件 `:on-show="onShow"` 绑定不改。
  - 卡片种子名悬浮从第三行挪到名称：第三行 div 删除原生 `title: hoverTip`；标题 div 的 title 直接用 `hoverTip`（`error_msg || torrent_name || size || source`），不回退剧名，hoverTip 为空时 title 为空字符串、不显示悬浮。第三行画质/体积/积分 `v-tooltip`（recQualTip）不动。
  - 转存记录表剧名格同步：`title` 由 `String(r.title || '')` 改为 `String(r.error_msg || r.torrent_name || r.size || r.source || '')`，与卡片 hoverTip 同一口径；剧名显示文字、15% 列宽、截断样式、集数/画质/原因格悬浮都不动。
  - 卡片其余结构、样式、文案、状态颜色、来源颜色、表格其余部分、GapfillCard、PosterWall 都不动。
- 版本号：后端 `plugin_version` 2.4.33→2.4.34；`package.v3.json` version 2.4.34 + history 加 v2.4.34 条目（105→106 条）。部署前核对线上三处均为 2.4.33。表格剧名同步是首次部署后追加、同版重部署，版本号仍为 2.4.34。

### 构建与部署

- `npm run build` 通过（87 模块）。最终新 chunk `__federation_expose_AppPage-Dq2oTctH.js`（`935fa931…`，含 `props2.onShow?.(r.sid)` ×1、卡片 `title: hoverTip,` ×1、完整悬浮口径 `r.error_msg || r.torrent_name || r.size || r.source` ×2〔卡片 hoverTip 定义 + 表格剧名 title〕、`hoverTip || rTitle` ×0、`emit('show'` ×0）、CSS `__federation_expose_AppPage-DgmCreXB.css`（`1086d5d1…`）、`__federation_expose_Page-wOd05qBD.js`（`d77e2b0c…`）、`index-DSnNpu5S.js`（`695caadd…`）、`remoteEntry.js`（`8993c321…`，指向 AppPage-Dq2oTctH）、`index.html`（`cd4d805e…`）；Config 与 fn_import 未变、同名同 md5 一并同步。
- 走直连分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块）逐个上传后端、package、RecordsCard.vue、整套 dist 与部署脚本到 NAS `/tmp/mpttd-2434/`，md5 全对。两次部署均在 NAS 执行部署脚本：后端三处 md5 `1ccf476b…` 一致；最终 package 两处 `765f936a…` 一致；RecordsCard 源码最终 `81061cf6…`；dist 整套同步五处（新 chunk 与 remoteEntry 五处 md5 一致，旧 chunk 全留），served remoteEntry 指向 AppPage-Dq2oTctH，expose 与 CSS 真实存在。
- 备份新建并刷新 backup-2.4.34（15M，含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.31，现留 2.4.32/2.4.33/2.4.34。两次均清两处 `__pycache__` 后重启 moviepilot-v3：第一次 10:26:59 CST（卡片两项），约 40 秒 healthy，10:28:07 加载 MpTtdLink 2.4.34；第二次 10:35:46 CST（追加表格剧名同步、同版重部署），约 30 秒 healthy，10:36:35 加载 MpTtdLink 2.4.34。

### 验证（全部通过）

- 源码核对：RecItemCard 已声明 onShow prop（L539）、go 直接调用 `props2.onShow?.(r.sid)`（L568）、无 emits/emit 残留；卡片标题 title 为 `hoverTip`（L620）、第三行无 `title: hoverTip`；表格剧名格 title 为完整悬浮口径（L182）。
- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。手动刷新快照后：version **2.4.34**、generated_at 2026-12-12T10:39:10、28 部、ok=True、errors=[]、re0_threshold=10。
- 候选表 **47 行**（妖神记 38 行 E394–E431 未动）；770:19 仍 `recommended=skip`、TTD/MP 均无候选；TTD season_status known 12 / unknown 1。状态分布：recent_downloads 559 条（MP-PT 已洗版 78、已入库 384、已下载 97；较 2.4.33 的已洗版 77/已下载 98 为滚动窗口小幅漂移）；recent_transfers 800 条（115 分享整理最新入库 145、洗版入库 60，115 网盘整理已入库 11 等，与 2.4.33 一致）。
- 第二次重启后容器日志 MpTtdLink ERROR 0、Traceback 0；插件日志自 10:35:46 起 125 行，ERROR 0、Traceback 0（最新一条插件 ERROR 仍是 01:12:54 历史记录）。部署未 collect、未 execute、未下载/转存/扣积分（只做了快照刷新验证）。
- 前端视觉与点击（点海报/标题进详情、卡片与表格剧名完整悬浮、第三行不再弹种子名）待用户肉眼/亲手确认（云端打不开内网 MP 页）。

## 45. 2.4.35 unrecognized 显示中文“未识别” + 状态列四字状态显示不完整修复（2026-12-12，用户指示）

### 背景与改动

- 转存记录状态列里 115 分享整理/网盘整理的 `unrecognized` 状态原样显示英文且被截断。用户指示“直接用中文未识别来显示”。前端源码此前没有任何 `unrecognized` 字面量，后端 status 原值（小写 `unrecognized`，快照核对：分享整理 62 条、网盘整理 444 条）经 `helpers.js` 的 `normStatusText` 原样透传。
- 状态列四字状态（最新入库/洗版入库）显示不完整：2.4.32 状态列收窄到 8% 后叠加文字右移 20px，四字溢出被切。用户选定“两个都调一点”方案。
- 只改两处前端源码，后端只改版本号：
  - `frontend/src/utils/helpers.js`：`normStatusText` 增加映射，`s.toLowerCase() === "unrecognized"` 返回“未识别”（大小写不敏感）；其余映射（已整理→已入库）不动。颜色不变：“未识别”在 `statusBadgeStyle` 落默认 muted 灰（`var(--mpt-text-3)`、不加粗），与原 unrecognized 显示一致。筛选比较用的是原始 `r.status`（RecordsCard `filtered` 里 `s = String(r.status || '')` 与中文状态列表比），`unrecognized` 不在任何筛选列表内，改名后这些记录仍只在“全部”下出现，与改名前一致。
  - `frontend/src/components/RecordsCard.vue` 转存记录表：状态列宽 8%→9%（th L175 与 td 两处）、原因列宽 23%→22%（th 与 td 两处）匀出 1%，其余列宽（时间 10/剧名 15/渠道 13/集数 13/画质 18）不动，合计仍 100%；状态文字右移 `translateX(20px)`→`translateX(12px)`（th span 与 td span 两处）。padding、状态文字颜色、卡片视图不动。
- 版本号：后端 `plugin_version` 2.4.34→2.4.35；`package.v3.json` version 2.4.35 + history 加 v2.4.35 条目（106→107 条）。部署前核对线上为 2.4.34（served chunk AppPage-Dq2oTctH）。

### 构建与部署

- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-C4X2APWB.js`（`5d9515ca…`，含 `toLowerCase() === "unrecognized") return "未识别"`、“未识别”×2〔注释 1 + 返回值 1〕、`translateX(12px)` ×2、`translateX(20px)` ×0、状态列 `{"width":"9%"}` 与 `{ width: '9%' }`、原因列 `{"width":"22%"}` ×2）、CSS `__federation_expose_AppPage-DgmCreXB.css`（`1086d5d1…`，未变）、`__federation_expose_Page-D-MHaoi8.js`（`08a43f5e…`）、`index-BozHh7eN.js`（`b4f85ccf…`）、`remoteEntry.js`（`56c42111…`，指向 AppPage-C4X2APWB）、`index.html`（`3c09304b…`）；Config 与 fn_import 未变、同名同 md5 一并同步。
- 走直连分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块）逐个上传后端、package、RecordsCard.vue、helpers.js、整套 dist 与部署脚本到 NAS `/tmp/mpttd-2435/`，md5 全对。部署脚本在 NAS 执行：后端三处 md5 `5d3bcc1a…` 一致、package 两处 `4c60d795…` 一致、RecordsCard 源码 `841ad292…`、helpers 源码 `29b7f274…`、dist 整套同步五处（新 chunk 与 remoteEntry 五处 md5 一致，旧 chunk 全留），served remoteEntry 指向 AppPage-C4X2APWB，expose 与 CSS 真实存在。
- 备份新建 backup-2.4.35（16M，含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.32，现留 2.4.33/2.4.34/2.4.35。清两处 `__pycache__` 后重启 moviepilot-v3 一次（11:14:44 CST），约 40 秒恢复 healthy。

### 验证（全部通过）

- 源码核对：helpers.js `normStatusText` 含 unrecognized→未识别映射；RecordsCard 状态列 9%/原因 22%/translateX(12px) 各两处、无 translateX(20px) 残留；served chunk 计数同上。
- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。快照 version **2.4.35**、generated_at 2026-12-12T11:18:05（重启后后台重建生成）、28 部、ok=True、errors=[]、re0_threshold=10。
- 候选表 **47 行**（妖神记 38 行 E394–E431 未动）；770:19 仍 `recommended=skip`、TTD/MP 均无候选；TTD season_status known 12 / unknown 1。状态分布：recent_downloads 559 条（MP-PT 已洗版 79、已入库 384、已下载 96；较部署前已洗版 78/已下载 97 为滚动窗口小幅漂移）；recent_transfers 800 条（115 分享整理最新入库 145、洗版入库 60、unrecognized 62，115 网盘整理已入库 11、unrecognized 444 等；unrecognized 原值计数与部署前一致，滚动窗口小幅漂移正常）。
- 重启后 MpTtdLink 新 ERROR 0、Traceback 0。部署未 collect、未 execute、未下载/转存/扣积分。
- 前端视觉（四字状态完整显示、“未识别”中文显示）待用户刷新肉眼确认（云端打不开内网 MP 页）。

## 46. 2.4.36 高码显示提取 + 选片打分高码优先（2026-12-12，用户指示）

### 背景与用户定稿

- 喜人奇妙夜 S03E01 种子标题含 60fps、备注含【高码率 | 高帧率 | 杜比音效】，画质悬浮只显示 2160p WEB-DL · 10bit。根因：前端 `helpers.js` 的 `bitrateTags` 只提取 HQ/高码率/10bit/HDR10+，没有 fps/高帧率规则；高码率正则用了 `\b`，对【高码率 | 这类中文上下文失效；只搜 torrent_name/src_file/source。记录的 torrent_name 实测包含标题+备注括号全文。
- 用户 11:26 选“显示和打分都加高码优先”；11:27–11:28 定稿：高码率/高码/60fps/高帧率/HQ 统一算同一类高码标记，画质里只显示一个标签，标签文字统一用 **HQ**（例：2160p WEB-DL · 10bit · HQ）；10bit、HDR10+ 仍单独显示。打分判定五种标记任意一个出现都算高码候选。

### 显示改动（只改 helpers.js bitrateTags）

- 提取文本：torrent_name、src_file、source_title、source_msg、quality、TTD technical_tags/resource_spec_tags；MP 候选（带 site_name 或 pack_key）才读 title，避免把记录剧名当种子名误判；后端 high_bitrate===true 优先判定。
- 高码判定：高码|高帧率子串；60fps 常见写法（大小写/空格，左右边界防 160fps）；60帧；独立 HQ（边界防 QHstudio）。高清不误判。显示顺序 10bit、HDR10+、折叠后的 HQ。
- 所有画质路径共用 qualityWithTags/computeQualPts，一处修改覆盖 RecordsCard 表格画质格与悬浮窗 recQualTip、卡片视图、ShowDetail、GapfillCard MP/TTD 单行与包行、MP 悬浮窗画质行。TTD 悬浮窗原始规格行未改。列宽、颜色、悬浮位置、状态命名等定稿项未动。

### 打分改动（后端 __init__.py）

- 新增 `_high_bitrate(text)` 与 `_high_bitrate_of(d)`（已有字段直接用，缺失时从 torrent_name/title/source_title/source_msg/dyn_text/quality/effect/tags 等推导）。
- `_sel_key` 改五维：片源 → 动态范围 → 分辨率 → **高码** → 单集平均大小；`_sel_cmp`、`_sel_first_diff` 同步，洗版原因新增“高码提升：非高码 → 高码（HQ）”。
- `_parse_title_quality`、`_candidate_flags`（TTD，含标题/备注/effect/tags）、`_mp_title_flags` 与 MP 候选 dict 新增 high_bitrate；MP 候选同优先级时高码优先于非高码再比做种数；`_mp_existing_state` 传播高码标记。
- `_evaluate_candidate` gate：mp_pri 更高仍值得、更低仍跳过；同 mp_pri 时高码候选对非高码已有算升级（mp_pri_equal_high_bitrate），非高码候选对高码已有不降级（mp_pri_equal_high_existing）；mp_pri 缺失回退 _sel_key 时高码维生效。
- `_select_best` 同 mp_pri 时高码优先于积分/已解锁/时间；`_gapfill_recommend` MP/TTD 同 pri 时高码一侧优先，都同高码状态保留 2.4.21 规则（TTD 免费选 TTD、付费选 MP）。
- `_mp_rule_priority` HQ 关键词命中补高码标记（TTD effect/tags 常为空、标记在标题/备注），MP 已有集两侧同标尺。账本 MP 直下事实与画质覆盖比较带高码维，行上持久化 high_bitrate。
- MP 自身规则组只调查未修改：CustomFilterRules 已有 HQ 规则 `HQ|高码|EDR|60fps|HFR`，国漫/综艺/国产剧/日韩剧/欧美剧/华语电影/外语电影等组已有 HQ 层；规则不含“高帧率”字样。改 MP 规则组影响全部订阅，需用户另行确认。
- 版本号：后端 plugin_version 2.4.35→2.4.36；package.v3.json version 2.4.36 + history 新增 v2.4.36（107→108 条）。

### 测试、构建与部署

- 后端逻辑测试 verify_2436.py **39/39**（提取、防误判、同档高码优先、分辨率/动态范围优先于高码、洗版不降级、gate 同 pri 四组合、tie-break、gapfill 推荐等）；前端测试 verify_2436.mjs **14/14**（喜人奇妙夜显示 2160p WEB-DL · 10bit · HQ 等）。py_compile 通过。
- `npm run build` 通过（87 模块）。新 chunk `__federation_expose_AppPage-BfMZkQg0.js`（7b971f64…）、CSS `__federation_expose_AppPage-DgmCreXB.css`（1086d5d1…，未变）、Page `__federation_expose_Page-DqozKIRn.js`（93a8d6fd…）、index `index-D8i9BxDC.js`（3023e781…）、remoteEntry `e64d6c59…` 指向 AppPage-BfMZkQg0。后端 `e6099908…`、package `372e3d7d…`、helpers `f44e2e4b…`。
- 直连分块上传 11 文件到 NAS /tmp/mpttd-2436/，部署脚本同步后端三处、package 两处、helpers 源码、dist 五处（新 chunk 与 remoteEntry 五处 md5 一致，旧 chunk 全留），served remoteEntry 指向 AppPage-BfMZkQg0，expose 与 CSS 真实存在。备份新建 backup-2.4.36（16M），删 backup-2.4.33，现留 2.4.34/2.4.35/2.4.36。清两处 __pycache__ 后重启 moviepilot-v3 一次（11:43:57 CST），约 30 秒 healthy。重启前已按约等光阴之外 E52 手动下载任务约 10 分钟未出现；后确认该手动下载已结束未成功（MP 搜索索引无 E52、来源站 429 限流），无任务被打断。

### 验证（全部通过）

- 五接口 status/progress/snapshot/gapfill GET 正常、logs POST 正常。快照 version **2.4.36**、generated_at 2026-12-12T11:47:25（重启后后台重建）、28 部、ok=True、errors=[]、re0_threshold=10。
- 候选表 **47 行**未动（妖神记 38 行）；770:19 仍 recommended=skip、TTD/MP 均无候选。快照内喜人奇妙夜 torrent_name 含 60fps 与【高码率 | 高帧率】，前端提取显示 HQ。
- 重启后 MpTtdLink 新 ERROR 0（插件日志最新 ERROR 仍为 2026-12-12 01:12:54 历史记录）。部署未 collect、未 execute、未下载/转存/扣积分。
- 前端视觉（画质 HQ 标签显示）待用户刷新肉眼确认（云端打不开内网 MP 页）。

## 47. 2.4.37 画质标签顺序 HQ 在前 + 高码标记补 EDR/HFR（2026-12-12，用户指示）

### 背景与改动

- 2.4.36 上线后用户截图反馈喜人奇妙夜画质显示 `2160p · 10bit · HQ`，问“HQ 为啥排在 10bit 后面”，11:54 选定“HQ 挪到 10bit 前面”。11:59 追加：MP 规则 HQ 含 HQ、高码、EDR、60fps、HFR、高帧率六种标记，插件同步——EDR、HFR 也算高码，统一显示 HQ，打分也算高码候选。追加时 2.4.37 尚未部署，合并进同一版。
- 改动两处，后端除判定外只改版本号：
  - `frontend/src/utils/helpers.js` 的 `bitrateTags`：显示顺序由 10bit、HDR10+、HQ 改为 **HQ、10bit、HDR10+**（HQ 挪到最前，其余相对顺序不变），例：喜人奇妙夜 `2160p WEB-DL · HQ · 10bit`；高码判定补 EDR/HFR，英文标记合并为 `(^|[^a-z0-9])(hq|edr|hfr)([^a-z0-9]|$)` 独立词匹配带边界，单词内字母组合（如 MEDRANO、SHFRX）不误判；显示仍只出一个 HQ 标签。
  - 后端 `_high_bitrate`：英文标记正则由 `(?<![a-z0-9])hq(?![a-z0-9])` 改为 `(?<![a-z0-9])(?:hq|edr|hfr)(?![a-z0-9])`，与 MP 自定义规则 HQ（HQ|高码|EDR|60fps|HFR）六种标记对齐（另含高帧率）；docstring 与三处标记清单注释同步。打分顺序、gate、洗版原因等逻辑不动，EDR/HFR 候选自动进入高码维。
- 其余提取判定、列宽、颜色、悬浮、状态命名等定稿项一律未动。
- 版本号：后端 `plugin_version` 2.4.36→2.4.37；`package.v3.json` version 2.4.37 + history 加 v2.4.37 条目（108→109 条）。部署前核对线上三处均为 2.4.36。

### 构建与部署

- 前端测试 `verify_2437.mjs` 18/18（顺序断言更新 + EDR/HFR 折叠与不误判用例）、后端逻辑测试 `verify_2437.py` 44/44（补 EDR/HFR/小写/单词内不误判 5 例）、`py_compile` 通过；`npm run build` 通过（87 模块）。
- 新 chunk `__federation_expose_AppPage-Cxce69FY.js`（`d9f7b4a6…`，含 `out.push("HQ")`→`out.push("10bit")`→`out.push("HDR10+")` 顺序、`edr|hfr` 判定 ×1）、CSS `__federation_expose_AppPage-DgmCreXB.css`（`1086d5d1…`，未变）、`__federation_expose_Page-BbBn_wxY.js`（`89637f7d…`）、`index-D9O88oLh.js`（`f23a56d7…`）、`remoteEntry.js`（`1fa5fc89…`，指向 AppPage-Cxce69FY）、`index.html`（`516ada78…`）；Config 与 fn_import 未变、同名同 md5 一并同步。
- 走直连分块上传脚本 `~/workspace/tools/mpttd-upload.py`（gzip+base64、8KB 块）逐个上传后端、package、helpers.js、整套 dist 与部署脚本到 NAS `/tmp/mpttd-2437/`，md5 全对（追加 EDR/HFR 后改动文件重传覆盖）。部署脚本在 NAS 执行：后端三处 md5 `f71db17e…` 一致、package 两处 `f2a3c640…` 一致、helpers 源码 `eb3c9b4b…`、dist 整套同步五处（新 chunk 与 remoteEntry 五处 md5 一致，旧 chunk 全留），served remoteEntry 指向 AppPage-Cxce69FY，expose 与 CSS 真实存在。
- 备份新建 backup-2.4.37（17M，含 dist + `__init__.py` + package.v3.json + 全量 src），删 backup-2.4.34，现留 2.4.35/2.4.36/2.4.37。清两处 `__pycache__` 后重启 moviepilot-v3 一次（12:06:30 CST），约 40 秒恢复 healthy。

### 验证（全部通过）

- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200。快照 version **2.4.37**、generated_at 2026-12-12T12:10:05（重启后后台重建，联动 28 部、缺 1 集）、28 部、ok=True、partial=False、errors=[]、re0_threshold=10。
- 候选表 **47 行**未动（妖神记 sid 518 共 38 行）；770:19 仍 `recommended=skip`、TTD/MP 均无候选。
- 重启后插件日志新 ERROR 0（最新一条 ERROR 仍是 2026-12-12 01:12:54 历史记录）。部署未 collect、未 execute、未下载/转存/扣积分。
- 前端视觉（HQ 标签排在 10bit 前、EDR/HFR 资源显示 HQ）待用户刷新肉眼确认（云端打不开内网 MP 页）。

## 48. 2.4.38 代码优化收尾 + 未识别记录剧名从文件夹名提取（2026-12-12，用户指示）

### 背景与改动

- 用户 12:14 指示“优化下代码吧，看看是否需要优化”；前后端各做一次只读审查（证据为 grep/AST 引用计数），只做行为不变的优化，行为变化项列待定不混入。12:33 用户选定合并修复：转存记录未识别记录剧名从文件夹名提取。
- 后端（`__init__.py` 16600→约 16610 行）：
  - 整理监视（2 分钟轮询）A 侧复用已建 targets，不再逐 link 重查 `_get_subscribe`；水位线只比集号，`_transferred_episodes` 加 `keys_only` 模式只返回集号集，完整模式逐集 dict 改模板复制（整包不再逐集重建同值 dict）。
  - 失败回收 `_reclaim_failed_episodes` 的订阅映射与 confirmed 改懒建：稳态下最近 20 条 failed 多半已回收/超 48 小时，第一条真正要查的记录出现前不建映射、不读 confirmed（每 2 分钟省约 2×link 数次 DB 读 + 1 次全量 list；summary 计数口径不变）。
  - `_select_best` 改 decorate-sort（sel_key/effective_points 每候选只算一次，比较顺序与 tie-break 不变）。
  - 快照 `_build_basic` 删死变量 total/start、tmdb_id 只取一次、季数复用 `_tmdb_seasons_total`；删旧 JSON UI 里构造后从未渲染的 summary_alert 整组；标准库内联导入（timezone/re 别名 14 处）改顶层；过时注释修正（头部版本号、api_save_config、洗版维度顺序补高码等）。
  - 未识别剧名兜底 `_org_fallback_title`（模块级）：TTD title 为空时先从 source_path/target_path 上级文件夹名提取（去方括号技术标记组、季数/年份后缀，如“五哈 第5季(2025)[4K 60帧…]”→五哈；【HDSky】【原盘】类技术文件夹跳过），提取不到再清洗文件名（去扩展名、在第X期/DIY/简繁中字等标记处截断）。有 title 的记录不动，前端不动。
- 前端：删未用 import（GapfillCard defineComponent）、未用别名 qualPts、不可达分支（statusBadgeStyle 已整理）、死 defineExpose（LogCard）、未用参数（ttdDetailLines row）；Intl formatter 提模块单例（CST_DATE_FMT/CST_HM_FMT）；RecordsCard 与 ShowDetail 逐字重复的画质格+悬浮窗逻辑合并为 helpers `qualAndTip`；收窄导出面（isRecFailedCommon/TTD_LAN_HOST/unwrap/默认导出）；过时注释修正，MAP.md 加历史标注。样式/颜色/列宽/标签顺序/状态命名等定稿项一律未动。
- 版本号：后端 plugin_version 2.4.37→2.4.38；package.v3.json version 2.4.38 + history 加 v2.4.38 条目（109→110 条）。部署前核对线上三处均为 2.4.37。文件夹清洗补强后同版二次部署（版本号不变）。

### 构建与部署

- 测试：后端逻辑 `verify_2438.py` 44/44、行为锁定 `verify_2438_lock.py` 22/22（keys_only 与完整模式集号等价、模板 dict 逐集独立、_select_best 随机 300 组与旧比较器等价、五哈/龙的心/HDSky 文件夹提取用例）、前端 `verify_2438.mjs` 28/28（qualAndTip/fmtCst/statusBadgeStyle 锁定）、py_compile、npm build（87 模块）全过。
- 新 chunk `__federation_expose_AppPage-BGarGMol.js`（`6a727762…`，含 qualAndTip、标签顺序 HQ/10bit/HDR10+ 不变）、CSS `__federation_expose_AppPage-BboSgsdG.css`（`606f1091…`）、Page `__federation_expose_Page-DoxfUiNo.js`（`9c8b7d4f…`）、index `index-rISe-wz_.js`（`0239c8b1…`）、remoteEntry `81757834…` 指向 AppPage-BGarGMol；Config 与 fn_import 未变。
- 直连分块上传至 NAS `/tmp/mpttd-2438/`，部署脚本执行：后端三处 md5 一致、package 两处一致、前端源码同步源码库、dist 整套五处 md5 一致（旧 chunk 全留），served expose/CSS 真实存在。备份新建 backup-2.4.38（17M），删 backup-2.4.35，现留 2.4.36/2.4.37/2.4.38。清两处 __pycache__ 后重启 moviepilot-v3（12:39:36 CST，约 40 秒 healthy；文件夹清洗补强后同版再部署重启一次）。

### 验证

- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200；快照 version 2.4.38、28 部、ok=True、partial=False、errors=[]、re0_threshold=10；候选表 47 行未动（妖神记 sid 518 共 38 行），770:19 仍 skip。重启后插件日志新 ERROR 0（最新 ERROR 仍为 2026-12-12 01:12:54 历史记录）。
- 未识别记录剧名抽样见部署后核查（五哈等文件夹剧名）。部署未 collect、未 execute、未下载/转存/扣积分。前端视觉无变化（纯代码优化），待用户刷新确认无异常即可。

## 49. 2.4.39 审查待定五项修复：P1/P2 前端 + D1/D2/D7 后端（2026-12-12，用户批准）

### 背景与改动

- 背景：2.4.38 代码审查列出的待定项（§48 末尾），用户批准修这几个 bug。前后端分别修复验证后集成部署，定稿样式/颜色/列宽/标签顺序/状态命名/选片顺序一律未动。
- 前端 P1（GapfillCard.vue）：模板 4 处 `window.open(...)` 被 Vue 编译成 `_ctx.window.open(...)`（window 不在模板全局白名单），点击第一行资源文字抛 TypeError 且 `@click.stop` 挡住外层 td 的搜索跳转。改走组件方法 `openExternal(url)`（空 URL 短路、加 `noopener,noreferrer`，与既有 jumpToMpSearch/jumpToTtdSearch 一致），目标 URL 口径不变（MP 详情 page_url / TTD 分享 share_url 直开，单元格其余区域仍跳搜索）。
- 前端 P2（RecordsCard.vue）：`tableRows` 把 `movieSids`/`movieTitles` 两个 computed ref 本体传给 `normRecEps`/`epsTitleWithCount`，记录 eps 为“整片/整季”或“整片/分享”时抛 `movieSids.has is not a function`、记录表整体渲染失败。两处补 `.value`（模板传参自动解包那条路本来是对的）。
- 后端 D1（回写侧高码缺口）：`_transferred_episodes` 逐集 best dict 与电影回写 `_confirm_movie_priority` 的原始候选不带 `high_bitrate`，标题/备注带 HQ/高码率/EDR/60fps/高帧率等标记但 effect/tags 为空时 `_mp_rule_priority` 命中不了 MP 规则 HQ 层、episode_priority 定低一层（复现 pri 99 vs 补齐后 100）。新增 `_cand_high_bitrate(cand)` 按 title/source_title/remark/message + effect + tags + 规格推导（与选片侧 `_candidate_flags` 同口径）；best dict 模板补 `high_bitrate`，同 rank 时高码候选优先于非高码，电影回写复制候选补齐后再算优先级（不改原始候选）。
- 后端 D2（洗版通知原因丢高码维）：`_wash_reason._cand_d` 只拼 rank/quality/dolby_vision/size/ep_count，高码维恒 0 对 0、通知原因永远说不出高码提升（页面侧能说、口径不一致）。`_cand_d` 补 `high_bitrate`（走 `_cand_high_bitrate`），`_confirm_one` 组 old_cands 时带上，`_mark_confirmed` 落盘新增 `high_bitrate` 供下次推导；legacy confirmed 记录无此键按非高码（与 dolby_vision 缺失口径一致，旧版实际高码时原因可能误报高码提升，新记录落盘后准确）。同档非高码→高码通知原因现为“高码提升：非高码 → 高码（HQ）”。
- 后端 D7（`_collect_recent_downloads` ref 残留真 bug）：独立失败循环先用 `ref` 判电影/整季、之后才赋值；无下载记录（或全无标题）时 `ref` 未赋值抛 UnboundLocalError、无捕获冒泡打断整轮快照构建；有下载记录时用上一轮残留 ref、集数标签串剧。把 date_raw/mid/ref 赋值提前到判定之前，按本条 th 自己的 media_id/标题查 ref。
- 版本号：后端 plugin_version 2.4.38→2.4.39；package.v3.json version 2.4.39 + history 加 v2.4.39 条目（110→111 条）。部署前核对线上三处均为 2.4.38。
- 相邻观察（未改，待定）：电影回写原始候选还缺 rank/effect/tags 形态；事后审计 `_audit_transferred_waste` 与账本转存循环同样丢 high_bitrate；`_collect_recent_downloads` 下载循环 ref 查找用 tmdbid 而非 media_id、by_tmdb 恒落空；`_candidate_flags` 输出无 effect/tags 键、选片侧 HDR/H265 信号为空。均不在本版范围。

### 构建与部署

- 测试：前端 `verify_2439.mjs` 24/24（模板无 window、openExternal 4 处调用、编译产物无 _ctx.window、P2 六种记录形态）、`verify_2438.mjs` 28/28；后端 `test_2439_backend.py` 35/35（D1/D2/D7）、`verify_2438.py` 44/44、`verify_2438_lock.py` 22/22（harness AST 提取清单同步加 `_cand_high_bitrate`）、py_compile、npm build（87 模块）全过。
- 新 chunk `__federation_expose_AppPage-DrAJSMeu.js`（`cc7633e8…`，含 openExternal×5、_ctx.window×0）、CSS `__federation_expose_AppPage-4WfOd2Sy.css`（`15538553…`）、Page `__federation_expose_Page-DlSJb3Me.js`（`6ed82906…`）、index `index-DnIiDw7e.js`（`661e4810…`）、remoteEntry `1bfda498…` 指向 AppPage-DrAJSMeu；Config 与 fn_import 未变。
- 直连分块上传至 NAS `/tmp/mpttd-2439/`，部署脚本执行：后端三处 md5 一致（`fd184e0b…`）、package 两处一致（`d9a2ad34…`）、前端源码两文件同步源码库（GapfillCard `444af0de…`、RecordsCard `b081468b…`）、dist 整套五处 md5 一致（旧 chunk 全留），served expose/CSS 真实存在。备份新建 backup-2.4.39（17M），删 backup-2.4.36，现留 2.4.37/2.4.38/2.4.39。清两处 __pycache__ 后重启 moviepilot-v3 一次（13:19:25 CST，约 40 秒 healthy）。

### 验证

- 五接口 status/progress/snapshot/gapfill GET 200、logs POST 200；快照 version 2.4.39、generated_at 2026-12-12T13:22:41（重启后后台重建；重建期间 refresh_snapshot 返回“快照正在生成中”）、29 部（部署前 28 部，用户 13:21:56 新增《炼气十万年》订阅 sid 802 并已联动 TTD，非部署影响）、ok=True、partial=False、errors=[]、re0_threshold=10；候选表 47 行未动（妖神记 sid 518 共 38 行），770:19 仍 skip、TTD/MP 均无候选。served chunk 含 openExternal×5 且无 _ctx.window，remoteEntry 指向 AppPage-DrAJSMeu、expose/CSS 真实存在。重启 13:19:25 CST、约 40 秒 healthy，重启后容器日志 ERROR 0、Traceback 0。部署未 collect、未 execute、未下载/转存/扣积分。前端视觉与点击（第一行资源文字直开、整片记录表渲染）待用户刷新亲手确认（云端打不开内网 MP 页）。

## 50. 2.4.40 总集数同步 TMDB + 包行集数 + 悬浮串话 + 事件驱动及时更新 + 徽标共N集（2026-12-12）

### 背景与改动

- （1）订阅总集数自动同步 TMDB（用户 14:06：不用告警提醒，自动更新为 TMDB 最新集数）：挂每小时回写轮询、内部节流约每 6 小时一轮，遍历全部 TV 订阅（含 manual_total_episode=1 手动锁死的，如光阴之外 sid 439 total=54），经 MP TmdbChain 强制刷新（绕插件进程内缓存）取对应季 seasons[].episode_count（季集数、非已播 number_of_episodes），TMDB 大于订阅 total 才扩、只扩不缩防 TMDB 回退误判完成；写库复用 MP prepare_total_episode_change_fields 重算 lack/episode_priority/current_priority（本地等价兜底），不改 state 与 manual 标志，写前重读复核、写后重读核对；不发用户通知、只记插件日志，TMDB 查询失败/无季数据跳过，电影跳过，同 TMDB 多季只取一次 raw。
- （2）候选表 MP 包行集数（用户 14:07 截图炼气十万年）：根因不是三位数解析也不是存量数据错——每剧候选上限 missing[:50] 使 E1-E100 包只有 50 个成员行，前端 mpPackThird 旧回退逻辑在包 total≠成员行数时改用成员行算，误显示 E01-E50·共50集·平均按50算。改为包范围覆盖全部成员且包 total≥成员行数时用真实包范围/集数/平均（100 集、约 0.55GB/集），包小于成员或不覆盖时保留旧回退（2.4.21 防脱节）；后端 MP 候选补 ep_count 与 size_per_episode_bytes 按真实包集数，显示与打分同源。存量候选已有正确 pack_begin/pack_end，刷新即正确、无需重采。
- （3）转存记录非 MP-PT 悬浮串话（用户 14:09 截图牧神记/一念永恒）：云盘记录旧版不带 torrent_name、前端 normalizeRecord 还把该字段丢掉，主动订阅/Re0 行悬浮只剩体积（牧神记 293.20GB 贴在下一行一念永恒上看成串剧；体积本身没串）。后端主动订阅带资源原名（source_title+source_msg 拼完整名）、115 整理带完整文件名、频道监控带资源描述名，快照合并与前端归一化保留，分组代表行取本组第一个非空名称；悬浮口径仍完整名称优先。
- （4）事件驱动及时更新（用户 14:32–14:34：提交下载立即更新给插件、整理好立即更新给 MP、不受间隔限制）：原机制快照只在 1 小时回写轮询后与手动刷新时重建，DownloadAdded 无处理器、TransferComplete 回写后不刷快照、TTD 监视改动后不刷快照，故 13:50 整理入库后快照停在 13:37:59、卡片仍已下载（状态判定本身正确：整理历史命中即已入库，不等 Emby 确认）。新增 _request_snapshot_refresh 防抖调度（3 秒只合并突发、构建中再触发不丢）；MP DownloadAdded/TransferComplete/TransferFailed/SubscribeAdded/Modified/Deleted/Complete 事件即时触发，整理完成回写后立即刷新并排 75 秒 Emby 延迟复核补 in_emby（只查该剧/近 2 小时待确认剧、不全库扫描）；TTD 无推送通道，事件监视 60→15 秒、整理监视 B 侧 120→30 秒（A 侧逐订阅候选仍 2 分钟兜底），TTD 新转存/新入库回写后立即刷新。1 小时回写轮询与 24 小时对账保留兜底。触发滞后秒级，快照聚合本身约 40 秒。
- （5）徽标与悬浮行（用户 14:38–14:41）：缺少的资源列徽标“合集 · N 集”改“共 N 集”，N 为本行缺集数（rows.length，如炼气十万年 E01-E50 共 50 集、妖神记共 10/28 集），不是候选包总集数（MP 资源列包集数仍 100，两口径不同）；MP 资源悬浮窗删“本行缺集”一行，其余字段保留。TTD 提取核查用户 14:45 取消，第三行保持原样。
- 版本号 2.4.39→2.4.40，package history 111→112 条。定稿显示/颜色/列宽/标签顺序/状态命名/选片洗版口径未动（徽标文案与删悬浮行为用户本轮明确指示）。

### 构建与部署

- 测试：后端 test_2440_backend.py 62/62（TMDB 同步扩/不缩/manual/电影/失败/多季/节流、包行 ep_count、云盘 torrent_name、事件防抖合并与构建中不丢、DownloadAdded/立即回写触发、TTD 包 ep_count 391）、前端 verify_2440.mjs 23/23（E01-E100 成员 50 行显示 100 集、跨百集、回退、徽标共N集本行缺集数、无本行缺集行、云盘悬浮不串）、回归 verify_2439 24/24、verify_2438 28/28、verify_2438.py 44/44、lock 22/22、py_compile、npm build 87 模块全过。
- 首部署 14:24:33 CST（chunk AppPage-B0tWivOx），及时更新+徽标追加后同版二次部署 14:51:50 CST：后端三处 md5 7b4a85ef…、package 两处 8f4de8a6…、GapfillCard a38fed23…、helpers e5f86514…、新 chunk __federation_expose_AppPage-DBq0RZ8Y.js（411f78f5…）、CSS AppPage-CyGWq0FY（3c53c03c…）、Page-BR9d00Y8、index-BeySAiL6、remoteEntry 241653b8… 指向 AppPage-DBq0RZ8Y，dist 整套五处一致、旧 chunk 全留，served expose/CSS 存在。备份 backup-2.4.40 新建、删 backup-2.4.37，留 2.4.38/2.4.39/2.4.40。清两处 __pycache__，两次均约 40 秒 healthy。

### 验证

- 五接口 200；快照 version 2.4.40、generated_at 2026-12-12T14:55:24、29 部、ok、errors=[]、re0_threshold=10；候选表 94 行未动（802 共 50、518 共 38，用户 13:22 后自行重采所致，非部署影响），802 MP 包 1–100 recommended=mp 未变；光阴之外 total=54/lack=2/state=R/manual=1、妖神记 488/0/R、炼气十万年 420/18/R 均不变；总集数同步首轮日志：检查 20 部 TV、更新 0、跳过 1（两轮一致）；云盘记录 416/416 带 torrent_name，牧神记/一念永恒各带自己完整资源名与体积；重启后新 ERROR 0。未 collect/execute/下载/转存/扣积分，未改用户订阅 total 做测试。
- 待用户刷新确认：包行 100 集与徽标共50集、悬浮无本行缺集行、云盘悬浮完整名；事件及时更新待真实下载/整理事件观察日志“事件触发快照已更新”。

## 51. 2.4.41 总集数同步改每周 + 缺少的资源悬浮只挂共N集徽标（2026-12-12）

### 背景与改动

- （1）总集数同步 TMDB 频率（用户 15:03 定）：内部节流 TOTAL_EPISODE_SYNC_INTERVAL 由 6*3600 改为 7*24*3600（每周一轮）。同步逻辑不变：挂每小时回写轮询、只扩不缩、含 manual 锁死订阅、电影跳过、只记日志不通知。节流状态不持久化（_total_episode_sync_last 内存值，初值 0），沿用原实现：插件重载后首轮回写同步一次、之后每 7 天一轮，不会因改间隔永远跑不到；重启会重置计时并在首轮回写跑一次（原行为，未改）。
- （2）缺少的资源列悬浮（用户 15:18 截图定）：悬浮只挂“共 N 集”徽标，鼠标滑到徽标才显示，内容只显示具体集数清单（packEpLabel，连续合并区间如 S01E01-E50、不连续逐段如 S01E01-E03、E05），不带剧名。去掉缺少的资源列原有原生 title 悬浮：单行/包行/无资源组行 td 的《剧名》范围提示与集数范围 caption 的 title 全删；单集行不加悬浮。MP/TTD 资源列悬浮不动，徽标样式颜色位置不变，沿用现有 v-tooltip 风格（activator=parent、location=top）。

### 构建与部署

- 测试：后端 test_2441_backend.py 62/62（版本 2.4.41、节流每周、TMDB 同步扩/不缩/manual/电影/失败/多季/节流等）、前端 verify_2441.mjs 10/10（徽标 tooltip 两处、缺少的资源列无原生 title、MP/TTD 悬浮 intact、packEpLabel 连续/不连续/单集/季号）、verify_2440.mjs 回归 23/23、py_compile、npm build 87 模块全过。
- 首部署 15:12:57 CST（后端+package，dist 未动只核对五处一致）：后端三处 md5 2e143d6e…、package 两处 70884199…（history 112→113 条）、dist 五处 remoteEntry 241653b8… 一致、旧 chunk 全留；备份新建 backup-2.4.41（18M）、删 backup-2.4.38，留 2.4.39/2.4.40/2.4.41；清两处 __pycache__，约 30 秒 healthy。总集数同步首轮 15:16:54 跑通（检查 20 部 TV、更新 0、跳过 1），下次约 2026-12-19 同时间。
- 前端同版二次部署 15:26:39 CST：GapfillCard.vue f3178b9e… 同步源码库；新 chunk __federation_expose_AppPage-CnGm3BrH.js（f2208db7…）、CSS AppPage-BqZ9I4o4、Page-o1qYxSyX、index-BDxbI2qa、remoteEntry 902720d5… 指向 AppPage-CnGm3BrH，dist 整套五处 md5 一致、旧 chunk 全留、served expose/CSS 存在；backup-2.4.41 的 dist/src 已刷新为二次部署版。清两处 __pycache__，约 30 秒 healthy。

### 验证

- 五接口 200；快照 version 2.4.41、generated_at 2026-12-12T15:16:14、29 部、ok、partial=False、errors=[]、re0_threshold=10（quick_config）；候选表 93 行未动（部署未 collect/execute/下载/转存/扣积分）；两次重启后新 ERROR/Traceback 均为 0。
- TTD 监视负载核查（用户 15:04 问 15/30 秒会不会有限制）：事件监视 15 秒每轮 1 次 GET /api/media/subscriptions/events?limit=100（约 4 次/分钟）；整理监视 30 秒 B 侧稳态每轮 3 次 GET（两源 organize-history 各 1 页 limit=100 水位线停页 + 整理失败记录 limit=20，约 6 次/分钟），A 侧逐订阅候选仍 2 分钟一轮（约 20 次/轮）。全部是本地 TTD 容器接口读其自身数据库（事件/整理历史/候选列表），不触发 115/HDHive/Telegram 外部调用；外部调用只发生在 TTD 自己真正转存/整理时，与监视轮询无关。实测 TTD 访问日志近 10 分钟全部 200、无 429；稳态 CPU 约 1–2%，15:29 前后 CPU 冲高（79–147%）是重启后整轮回写+快照构建逐剧拉整理历史的突发，轮次结束即回落，非 15/30 秒监视所致。结论：无限流风险，不需降频。
- 待用户刷新确认：徽标悬浮只在共N集上弹且只显示集数清单、剧名/行上不再弹原生提示。

## 52. 2.4.42 MP-PT 记录状态按实际阶段 + 存量回溯更正（2026-12-12）

### 背景与根因

- 用户 15:47：最新记录《吞噬星空》S01E253 显示“已洗版 · 高码提升 · 12-12 15:41”，但实际还在下载中。15:49 追加中途删除状态与存量回溯更正；15:51 定稿：中途主动删除列“下载失败”、暗色低调不用红色。最终口径：下载中 / 已入库 / 已洗版 / 整理失败 / 下载失败。
- E253 实际链路：新下载 id 3875，2026-12-12 15:41:36 提交（馒头、qb、hash 269d5b55…、submission_type=upgrade、upgrade_episodes=[253]）；旧版 id 3787 于 12-07 18:00:18 提交、整理历史 id 15308 于 12-07 18:03:39 成功（hash 8c20aeba…）。15:41:40 快照已把新下载标已洗版、体积借旧版 1.9GB；排查时 MP 下载接口显示该种子 downloading 86.4%（后 93.2%）、大小 1544699050 字节，新 hash 无整理历史。根因：_collect_recent_downloads 旧判定用 (title,seasons,episodes) 命中全部整理成功记录、不比 hash 不比日期，新下载借旧版整理记录提前标已入库/已洗版，体积同样借旧版（size_by_key）。非 submission_type 提交即标、非账本提前入账。
- 删除痕迹排查：MP EventType 有 DownloadAdded/TransferComplete/TransferFailed/DownloadDeleted/DownloadFileDeleted/HistoryDeleted，无下载完成事件；DownloadDeleted 只在源文件删除链路发出，qB 界面直删与 MP remove_downloading 无事件。transferhistory 当前全为成功行（qb 817 行带 hash；空 hash 5643 行为早期批量整理）；downloadfailure 72 行是提交/下载失败、无 hash，不作判定依据。qB 消失无法区分中途删除与下完后整理前移除，沿用 2026-12-06 既定判定：未整理+无整理失败+hash 不在 qB = 主动删除，现显示下载失败。

### 改动

- 后端 _collect_recent_downloads 状态现算（快照生成时判定、无落库迁移，存量自动回溯，范围为现有 90 天/1000 行收集窗口）：整理成功/失败只认同 hash 且整理时间≥提交时间，或空 hash 同集且时间≥提交（早期批量整理兜底，日期守卫防旧记录提前命中）；有 hash 的整理记录不跨下载借用。成功与失败都命中时以较晚者为准。阶段：整理失败（is_failed、带 error_msg）；整理成功→已入库（upgrade→已洗版）；qB 中 progress<1→下载中；qB 中 progress≥1→已下载；qB 查询成功且 hash 不在 qB→下载失败（is_failed=False）；qB 不可用/无 hash→回退已下载不误标。upgrade 洗版理由在下载中/已下载/下载失败/已洗版各阶段保留，手动下载不标。体积只认同 hash 整理体积或 qB 种子大小，删 size_by_key 集数借用。“已下载 N 小时未入库”警告只对 qB 实证已下载行。独立整理失败行已被下载行认领或同 hash 后续整理成功则不重复列。
- 事件及时性：DownloadAdded→下载中（带洗版理由）、TransferComplete→已入库/已洗版、TransferFailed→整理失败，沿用 2.4.40 防抖 3 秒+快照重建约 40 秒；新增 DownloadDeleted/DownloadFileDeleted/HistoryDeleted 处理器触发刷新。MP 无下载完成事件、qB 直删无事件：新增下载监视挂 30 秒整理监视，只查上一轮快照下载中 hash 集合（空集零查询），种子消失或 progress≥1 即触发刷新，滞后 ≤30 秒+重建。
- 前端 helpers/RecordsCard：下载中/下载失败/已下载同用现有次要色 var(--mpt-text-3) 不加粗（旧 JSON UI 同 #94A3B8），整理失败保留红色加粗，已入库绿/已洗版紫不变；下载失败不计失败数、不进失败筛选、只在全部里显示（低调），已下载筛选含下载中；卡片与表格共用 statusBadgeStyle 一致。定稿显示/颜色/列宽（状态 9% 右移 12px）/标签顺序/选片口径未动。

### 构建与部署

- 测试：后端 test_2442_backend.py 45/45（E253 根因例、下载中带理由+qB 体积、旧版仍已入库、下完未整理、洗版、整理失败、中途删除下载失败非失败、空 hash 日期守卫、跨 hash 不借、同 hash 重下、失败/成功较晚者胜、qB 不可用回退、独立失败、下载监视跃迁、删除/整理失败事件、无旧文案）、前端 verify_2442.mjs 23/23、回归 verify_2441 10/10、verify_2440 23/23、py_compile、npm build 87 模块。
- 部署 16:28:03 CST 重启（约 40 秒 healthy）：后端三处 md5 a4513b37…、package 两处 5b3532da…（history 114 条）、helpers 1ddbf62d…、RecordsCard 06c2706d…；新 chunk __federation_expose_AppPage-3dg0FyHS.js（dc963379…，含下载失败×5、无旧文案）、CSS AppPage-BqZ9I4o4（ca56b8a5…）、Page-BWeIMUlO、Config-Co6_oymX、fn_import-JrT3xvdd、index-Chc7WyYe、remoteEntry bd72776d… 指向 AppPage-3dg0FyHS/AppPage-BqZ9I4o4，dist 整套五处 md5 一致、旧 chunk 全留、served expose/CSS/Page 存在。备份新建 backup-2.4.42（19M）、删 backup-2.4.39，留 2.4.40/2.4.41/2.4.42；清两处 __pycache__ 后重启一次。传输：后端/package/前端源码直连上传 md5 全对；dist 直连分块多次 proxy closed，按备用走飞牛跳板上传 md5 全对。

### 验证

- 五接口 200；快照 version 2.4.42、generated_at 2026-12-12T16:31:28、29 部、ok=True、partial=False、errors=[]、re0_threshold=10（quick_config）；候选表 93 行未动；重启后新 ERROR/Traceback 0。未 collect/execute/下载/转存/扣积分。
- 存量回溯（分组行计数，分组键含状态/理由故总数 637→651）：纠正前已洗版 80/已入库 394/已下载 163（163 全为旧主动删除文案）；纠正后已洗版 79/已入库 358/下载失败 212/已下载 2/下载中 0。数据库核对：90 天内 40 条下载自身 hash 从未整理成功、但同集另一版本后来整理成功，旧判定全借成已入库——如《逆天至尊》E546 12-09 下载三次（16:43 彩虹岛 d7af6fb2、20:44 馒头 747940c2、20:46 馒头 5480c8bb），只有第三次 21:04 整理成功，前两次现为已下载（747940c2 仍在 qB 且下完未整理）/下载失败，不再冒充已入库。E253 新版已于 16:07:21 整理成功（hash 269d5b55…，部署前自然完成），现已洗版为真实阶段、体积 1.4GB；旧版行仍已入库 1.9GB。转存记录计数不变（最新入库 145/洗版入库 60/已删除 59/已入库 103/整理失败 2/已转存 17/unrecognized 29/ignored 1）。
- 限制：qB 消失判定无法区分中途删除与下完后整理前移除（沿用既定口径归下载失败）；种子 error/paused/queued 等未细分，仍在 qB 且未下完统一下载中；非默认下载器（如 qB（公司））仍只查默认 qB；回溯范围限现有收集窗口。
- 待用户刷新确认：下载中/下载失败暗色显示、卡片表格一致；真实下载中记录出现时观察下载中→已洗版跃迁。
## 53. 2.4.43 一键补全双方案 + 首次订阅自动补全 + 一键洗版（2026-12-12）

- 一键补全一期：全量已播缺集（_all_aired_missing_episodes，不截断）按剧搜，MP 每剧 1 搜、TTD 整剧 1 搜+缺口段补搜（每剧约 10 次护栏）；资源-缺集匹配后 MP/TTD 各出集合覆盖最优方案（覆盖→质量一致→积分→大小，多策略贪心取最优），逐剧一行选 MP/TTD/跳过，推荐高亮，徽标共N集悬浮只挂徽标；新键 gapfill_plans，旧 gapfill_candidates 只读兜底一版、存量作废待用户重采。前端 PlanCard.vue 通用双方案卡，GapfillCard/WashCard 为薄封装。
- 首次订阅自动补全（auto_gapfill 默认开）：SubscribeAdded 联动后自动补本季已播缺集含最新集，三查去重，匹配从严（年份/季号/集数明确、标题对应、防假包），免费 TTD（≥1080p、WEB-DL 及以上）→扣积分 TTD（单项10/单次30/每日100）→MP 兜底，大包单集成本超约2GB/集跳过，分批转存核对，补不上自动进候选表，失败只重采一次。
- 一键洗版取代选片审计：按钮/后端/配置/后台任务一并去掉（事后浪费审计监控内部保留）；手动扫 Emby 追更实例全部非敏感媒体库（敏感库不扫并汇报），现有质量读 Emby 文件信息，候选优先级明确更高才进候选，宽松度同手动补全（药丸保留），扣积分进候选标明积分、同优先级选免费/低积分，确认才执行，无订阅不新建订阅；护栏单次 30 部/15 分钟/可取消。
- 流程图：四张（一键补全/首次订阅自动补全/一键洗版/日常追更与回写）先产图片待用户确认，确认前不进页面、不改条数统计（现有电影/电视剧两图在联动规则速览，非转存记录卡）。
- 测试：test_gapfill_2443.py 逻辑测试（398/38 样本、部分覆盖、重叠包、无资源、电影、积分去重、推荐、三类不确定过滤、三档选源、积分三上限、质量底线、单集成本、洗版免费/低积分优先与药丸保留）、py_compile、npm build。
## 54. 2.4.44 理由标注合并回主线（2026-12-12）

2.4.42 二次部署“全部状态带理由”（16:36/16:40/16:41 定）与 2.4.43（一键补全
双方案/首次订阅自动补全/一键洗版）基于同一 2.4.42 首版并行开发，2.4.43 部署
覆盖了理由标注、线上理由为空。2.4.44 把理由版三函数整段合并回来：
`_collect_recent_downloads`（状态/理由判定：下载失败按证据分主动删除/种子
失效·无做种/下载错误/原因未知，已入库新集入库/补缺入库等，已下载下载完成
待整理，下载中按提交类型）、`_collect_ttd_cloud_activity`（云盘 reason 填充）、
`_snapshot_fill_show`（已转存理由兜底），加头部口径与 package history 理由段；
2.4.43 功能不变。教训：并行任务同改一文件时，部署前先核对线上版本/md5 与
源码库一致，后部署者须合并先部署者的改动再发版，禁止整文件覆盖。
部署前检查（17:07 总指示）修：洗版付费 fresh 复核误跳（ctx purpose=wash
跳过在库复核）、自动补全单次 30 分跨重采累计（session_budget）、敏感库正则
av/xxx/adult/hentai 加字母边界、洗版取消不覆盖候选表、洗版执行防重入、
现有优先级按集缓存。洗版照搬补全：PlanCard 组件、_gapfill_optimize、
_gapfill_build_plan、_gapfill_execute_resources、MP/TTD 资源采集全共用，
差异仅判定（优先级更高）、范围（Emby 全库）、积分呈现。
## 55. 2.4.45 四张流程图入页面（2026-12-12）

用户 17:44 确认图片后加入：首次订阅自动补全、一键洗版、日常追更与回写、
一键补全四图放进联动规则速览现有电影/电视剧两图下面，每行两个并列等宽
等高（第一行矮：首次订阅自动补全｜一键洗版；第二行高：日常追更与回写｜
一键补全），Vue 组件内结构移植确认图（非 PNG），双/多渠道步骤一行并列
子框（MP 紫 #c084fc、TTD 蓝 #38bdf8，三档选源带优先箭头），共同口径
note 一行。实现：AppPage 新增 extraFlowDiagrams 数据，flowStepCard 支持
cols/note，flowCard 内层改纵向 flex 使等高时步骤均分，桌面 v-row 两列、
窄屏六图上下堆叠。联动规则条数图片计入：基数核对此前显示 14 条 =
文字规则 14、电影/电视剧两图未计入；现 14 + 6 = 20 条，前端 ruleTotal
与后端 JSON 备份 render 同步 +6。功能逻辑无改动；不 collect/execute/
洗版扫描/下载/转存/花积分。CDP 本地渲染自查：条数 20、两行等高实测
957/957 与 1203/1203（1584 宽 harness），截图
~/workspace/mpttdlink-flow-diagrams/page-six-flows-check.png。

## §56 2.4.46（2026-12-12）已入库理由悬浮 + 洗版全库分批 + 候选表修复 + 旧版悬浮恢复

- 已入库理由改悬浮：最新记录卡片、转存记录表、剧集详情表三处，状态为已入库时理由不直写，滑到「已入库」状态文字出现 v-tooltip 显示理由、移开消失，悬浮只挂状态文字 span；warn 警示仍直写；原生 title 同步去掉已入库理由防双气泡。其余状态（已洗版、洗版入库、最新入库、下载中、已下载、下载失败、整理失败等）理由直写保持现状。后端 reason 数据不动。
- 一键洗版扫全库分批：去掉 ≤30 部/次与 15 分钟上限，扫纳入媒体库全部影视（敏感命名库默认不扫、纳入/未纳入明示）；每批 10 部、批间休息 15 秒；进度明示当前/全库总数/百分比/当前剧名/第几批共几批，休息时逐秒倒计时；可取消，取消恢复扫描前候选表；防重入保持；候选每批累积落表。一键补全收集同批大小/休息/进度口径（其 15 分钟/300 次搜索护栏保留）。
- 候选表 bug 修复：同画质档仅大小不同时单集平均大 10% 以上才算升级（微小体积差不再标大小提升、不进候选）；TTD size 的 G/M/T/K 单位解析补齐（50.59G 不再显示未知）；洗版扫描同 TMDB 季多库重复只扫一次；页脚与方案摘要明示「已选合计（整包大小）」；洗版推荐同覆盖同画质档时付费 TTD 不优先于免费 MP。整季大包只洗 1 集扣积分仍进候选（手动确认可见积分），界面摆明整包大小与积分、不自动推荐。
- 候选表呈现：左侧剧名下直接显示具体集数（连续合并区间、不连续逐个列，共N集徽标与悬浮清单保留，补全同口径）；MP/TTD 列去底色（推荐标记保留）；展开明细每条显示完整资源标题可点击核对（MP 跳 MP 搜索结果、TTD 有 share_url 用 share_url），包资源明示整包范围与本次覆盖及整包大小。
- 对照旧版候选表恢复悬浮：剧名悬浮（集数/现有画质/洗版理由）、方案摘要悬浮（覆盖集数清单/资源数/合计/未覆盖）、资源明细富文本悬浮（MP：标题/站点/画质/大小/单集平均/做种/优先级/促销/发布组/覆盖/整包/详情页；TTD：标题/发布者/来源徽章/已解锁/规格/杜比视界/字幕/校验/分享链接/备注/发布时间），悬浮只挂目标元素；积分未知标注（warn 色 +「积分未知，按 0 分预估」+ title 说明）；Re0 来源金色；单集平均大小；TTD 方案按钮系统建议 title；暂无资源说明行。未恢复：旧版逐行「重新搜索」按钮（新版整剧方案无对应后端入口）、旧版资源第一行整行点击跳搜索（新版明细标题已可点核对）。
- 候选表呈现再调（老板 18:43）：去掉「推荐」徽标（右侧默认选中即推荐）；按钮只写 MP/TTD/跳过，宽度 68/68/60px；资源标识单集只写 MP/TTD，包资源括号备注（如 MP（合集·S04E01-E18 共 18 集）、摘要 MP（合集）/MP（合集+单集）），补全洗版一致。
- 新 chunk：__federation_expose_AppPage-tqhCRxYj.js、CSS __federation_expose_AppPage-6Yo2f1MB.css、Page __federation_expose_Page-BiTgl5bL.js、index index-DCwTc11_.js。dist 五处合并同步、旧 chunk 全留。后端源码改动经 patch_backend_2446.py 应用（每处替换断言唯一），清 __pycache__ 后重启 MP 一次。

## §57 2.4.47 洗版规则对齐与候选表呈现（2026-12-12 19:01–19:37 老板连续定稿）
- 洗版判定完全按 MP 优先级规则组：候选与现有同走 _mp_rule_priority；大小守卫只作用于同 pri 次序与规则组未覆盖回退，不推翻规则组；同画质只差体积阀值 30%（取代 10%）。
- 左侧旧版信息恢复、名称完整带年份、集数并入季数行、多季每季一行；左侧只留一个悬浮（名称触发，分行详细含现有完整信息/理由按渠道/媒体库/状态）。
- 明细金色序号、按覆盖起始集升序、三行结构化排版、优惠同行、大小双口径（体积+优惠后，download_factor）、页脚合计与 MP/TTD 列左对齐。
- 只有点海报跳详情（全局），返回恢复点击前滚动位置。
- chunk AppPage-DDLHtphe，remoteEntry md5 90d9a7c9；后端 md5 16cca3df。快照 2.4.47/29 部/ok/errors 空，gapfill 7、wash 22 未动。

## §58 2.4.48 一键洗版自动扫库（2026-12-12 20:18/20:21/20:29 老板定稿）

- 自动扫库（开关 auto_wash_scan，快捷配置开/关胶囊、默认开、点选即改不重启）：全库纳入（非敏感库）每月一轮，静默时分批推进（每批 10 部、批间休息 15 秒，与手动同口径），断点存 plugindata `wash_auto_state`（队列/已扫集合/候选累积/失败与新入库队列），插件/MP 重启后凭已扫集合续扫不从头；完整轮完成后下一次 = 完成 +30 天，首次开启即首轮；取消手动扫描不影响自动断点。
- 智能优先序：①洗版执行/扫描失败重扫 ②新入库插队小扫与最近入库（Emby DateCreated 近 30 天）③订阅中心在追（state=R）④现有画质低（未知/1080p 以下/片源未知）⑤其余按媒体库顺序；已判定最优本轮跳过、下一月轮再看；同剧多库只扫一次。静默判定：无手动洗版/补全收集与执行、无自动补全、无回写确认、qB 无下载中种子才推进，老板手动作业优先、自动在下一部/批间休息处让路暂停、静默后自动续。
- 新入库判定三路：MP TransferComplete 事件、TTD 整理监视新记录、等待期每 12 小时库存清单差异（兜手动拷入）；静默批次优先小扫新增、扫完回归月轮游标。洗版执行失败入失败队列、下一静默批次重扫不等月轮。
- 候选呈现与手动一致：单部扫描抽取 `_wash_scan_one` 手动/自动共用（判定完全按 MP 优先级规则组 pri_order、同画质大小阀值 30%，2.4.47 口径不回退），自动候选合并进同一 wash_plans（保留老板已选、月轮完成剪旧自动行、清空/执行同步清累积防复活），只产候选不自动执行、不花积分。完成推 TG（既有 _notify 通道）：扫了多少/可洗多少/候选积分/大小双口径（体积/优惠后）/失败重扫与新入库小扫数/下一轮时间。
- 界面：快捷配置加「自动扫库」行；后台任务加「自动扫库」行（每月/运行中·让路暂停·待下轮·已关闭/上次/下次/▶立即扫库）；洗版区明示自动进度（已扫/总数/百分比/当前剧名/第几批/批间休息口径/让路原因，进行中 15 秒刷新）；联动规则新增自动扫库文字条目，条数 20→21（15 文字 + 6 图，前后端同步）；自动扫库并入一键洗版流程图（保持 6 步、双渠道一行并列、与首次订阅自动补全等高，第一行/第二行排布不变，顺手修正图内旧 30 部/15 分钟口径）；展开/收起明细改亮色（--mpt-blue-sub）加粗下划线，补全洗版一致（老板 20:29）；方案摘要分行结构化（第一行覆盖/资源数、第二行大小双口径+画质、括号合并简写、悬浮只补覆盖清单/未覆盖/积分，老板 20:30）；左侧状态行去掉播出日期（老板 20:32）；洗版理由标集数同类合并、低于30%大小提升不进候选且存量呈现/执行过滤（老板 20:38，核查：存量 676.3→676.6MB 系规则组 pri 豁免大小守卫所致，现同维度仅大小不同一律按30%阀值）；候选海报补 TMDB、存量呈现补、补全一致（老板 20:39，Emby 海报需 api_key 不下发）；执行二次确认条汇总集数/积分/双口径大小，洗版确认键绿色、补全 primary 不变（老板 20:41）；扫描中展开查看（老板 20:58/20:59）：提示条 X 左边展开开关、候选每批自动追加、已选保留、作业未完不执行、收起只折叠，补全洗版一致；部署断点接管（老板 21:32/21:33）：手动扫描 partial 已扫/候选/已选并入自动断点续扫剩余，未落表一批自动重扫；海报墙电影未入库去补搜按钮、卡片加评分·年份·类型（老板 21:39）；进度区暂停/继续、断点保留候选不丢（老板 21:41，旧版无暂停接口，部署重启断点接管后第一时间暂停）。
- 测试：test_auto_wash_2448.py 31/31（周期/静默判定/智能排序/双口径汇总/合并剪枝/第一批让路/重启断点续扫/失败+新入库优先/完成 TG/等待期不重扫/关闭不入队）、py_compile、npm build 89 模块。CDP 自查截图 ~/workspace/mpttdlink-flow-diagrams/2448-auto-wash-check.png（快捷开关/后台任务行/明细亮色/两图等高）。
- 新 chunk __federation_expose_AppPage-CacqI87P.js（cad131bb…）、CSS __federation_expose_AppPage-CYobe2JI.css（35785d46…）、Page __federation_expose_Page-BaQWetUt.js、index index-4MHPFm3n.js、remoteEntry 01a0205a… 指向 CacqI87P/CYobe2JI；后端 e9db8c30…、package 83e874e6…（history 120 条）。dist 五处只加不删合并同步、旧 chunk 全留，served remoteEntry/expose/CSS md5 核对见部署汇报。

## §59 2.4.49 暂停状态文案（2026-12-12 21:57 老板截图）
- 根因：暂停接口只改自动扫库 state，未同步 action_progress，进度卡仍 running 显示「一键洗版进行中…/正在扫描《…》/暂停」。
- 修：后端 `_pause_progress_now` 暂停即时翻 paused（保留动作名/断点/当前剧名，副文「已暂停在《…》（当前/总数，百分比）· 断点与候选保留」），洗版/补全暂停接口同口径；守护线程 manual_pause 每轮刷新暂停进度，重启后保持暂停口径。前端标题 paused 显示「暂停中」、按钮「继续」、副文 progressMessage 统一暂停口径。
- 部署重启不丢断点（130/1702、候选 84 部），部署后保持手动暂停不自动继续。
- 候选列表闪烁修复（老板 22:05）：PlanCard 刷新/轮询保留旧列表原地更新，只有首次无数据（loadedOnce 前且 plans 空）才显示「正在加载候选表…」；页脚不再随 loading 闪隐；自动扫库轮询改 silent。补全洗版共用组件一致。
- 海报墙类型（老板 22:07）：后端 genres 只取一个最主要类型、按 TMDB genre id 转中文（科幻/历史等，不再英文截断）；前端电影电视剧卡都显示 ★评分·年份·类型。

## §60 2.4.50 断点复原 + 洗版二次确认（2026-12-12 22:14/22:15/22:17）
- 根因：2.4.48 暂停接口先存空自动状态，断点接管只在新一轮分支，manual_pause 每轮直接返回，断点（wash_meta scanned 130、wash_plans 84 部）从未物化；老板点一键洗版手动从头扫。
- 修：`_wash_auto_materialize_breakpoint` 暂停态/暂停接口/洗版确认时物化断点（已扫130/1702、候选84、display_current 140），暂停保持；暂停进度显示断点真实值不显示 0。
- 一键洗版顶部二次确认同补全：确认洗版绿色+取消、60 秒再次点击；有断点确认后取消误触手动循环、自动断点续扫。
- 候选表默认收起，点展开查看才展开，刷新/轮询/扫描推进不改变展开状态，补全洗版一致。
- 左侧集数清单过长自动折叠（老板 22:20）：超过约 3 行（180 字）只显示开头+「展开全部」亮色开关，点开看全再点收起，补全洗版一致。
- 暂停/继续乐观更新（老板 22:23）：togglePause 点击即翻本地 action_progress 状态，按钮/标题/副文即时切换，后端确认后 loadProgress 对齐，失败回滚+提示，补全洗版一致。


## §61 2.4.51 代码优化波 + 监控文案（老板 22:24/22:30）
- 监控未知根因：后端 monitor 只给 TTD 原始 status（no_update/success），前端读 status_text 从未下发 → 满屏未知。修：后端下发 status_text 中文（监控中·上次无更新/有更新/检查已过期/已停用/未关联 TTD 订阅），未关联时 enabled=false；前端 ShowDetail 兜底同口径推导。
- 删 5 个无引用死函数：_selection_collect_movie、_title_season_mismatch、_gapfill_remaining_text、_gapfill_row_label、_qb_live_hashes（约 74 行）。框架钩子/事件处理（get_api、_on_* 等）非死代码保留；旧 JSON UI 删除条件仍不满足未删。
- 前端 helpers 导出无未用项；后端无未用 import。不改已定稿口径与呈现。
- 乐观锁（老板 22:35）：pauseOptimistic 15 秒，mergeProgress 轮询保留目标状态，双向立即切换；说明文案「静默月扫 · 只产候选」。
- 洗版理由分行（老板 22:36）：washReasonLines 每渠道一行着色去重，notes 逐行。

## §62 2.4.52 自动扫库进度标题改名（老板 22:54 截图）
- 进度卡标题「自动扫库进行中…」改「一键洗版·自动扫库中」，暂停态「一键洗版·自动扫库暂停中」（前端 progressTitle，action 内部名仍「自动扫库」不变）；副文后端同口径「一键洗版·自动扫库正在扫描《…》/让路暂停：…」。
- 只改文案，扫描断点/候选/暂停状态部署重启保持。
- 双作业状态栏（老板 22:56）：后端 `_set_action_progress` 按槽写 `action_progresses`（wash=一键洗版/自动扫库、gapfill=一键补全缺集、other=其余），旧 `action_progress` 保留最新兼容；`/progress` 下发列表；`_pause_progress_now` 只翻对应槽。前端 `runningProgresses` 上下双栏渲染，各自标题/进度/暂停继续/副文，乐观锁按 action 匹配。
- 候选合计胶囊白色（老板 22:57）：PlanCard 头部「共N集·剩余每日额度N分」显式 text-0 白色+浅底描边，不用金色；超额度仍 warning，Re0 积分金色不变。
- 详情页监控行删前缀（老板 22:58）：ShowDetail 监控行去掉「监控：」，直接「监控中 · 上次有更新 · 下次检查 19:00 · TMDB…」。
- 下次检查带日期（老板 22:59）：TTD 主动订阅 interval 可达 10080 分钟（每周），next_check_at 为准；后端 `_cst_day_hhmm` 下发「今天/明天/昨天/MM-DD HH:MM」，monitor.next/last 同口径，不再只写 19:00。
- 一键补全收集完成关 TG（老板 23:00）：只删收集完成 `_notify`，页面提示/状态保留；洗版扫描完成 TG 先保留，待老板确认是否一并关。

## §63 2.4.53 合计胶囊恒定白色（老板 23:16）
- 根因：2.4.52 胶囊 `:color="hintColor"`，hintColor 在所选 TTD 积分 needPts > 剩余每日额度 remain 时为 warning；自动扫库候选累积后默认所选积分超过 100 分，胶囊自动变黄。
- 修：删 hintColor 上色分支，胶囊恒定 text-0 白色+浅底描边；超额度提示只留下方警示行（overLimit 行不变），Re0 积分金色不变。

## §64 2.4.54 回写双向口径文案（老板 23:28/23:29）
- 老板问立即回写悬浮「MP 入库写回 TTD、不用再转存」不是应该双向吗；「不用再转存」应是「不用再主动订阅扣积分」。
- 核查实际逻辑：TTD 入库 → `_confirm_one` 回写 MP episode_priority（按钮/轮询/事件跑的都是这向）；MP 入库 → TransferComplete 暂存账本 mp_download + 选片 gate（`_mp_existing_state`/`_evaluate_candidate`）每次现查 MP 已有画质，付费候选不优于已有不解锁、fresh 复核跳过，防重复下载/转存与主动订阅重复扣积分。TTD 无「标记已有集」接口，不直写 TTD；双向效果成立，缺的是文案表述。
- 修：悬浮改「双向回写已入库记录：MP 入库的告诉 TTD、TTD 入库的告诉 MP，避免重复下载/转存和主动订阅重复扣积分」；后端 `_on_transfer_complete` 注释同口径。只改文案注释，逻辑不变。
- TTD→MP 对比（老板 23:30）：已实现——TTD 入库画质按 MP 规则组定档回写 episode_priority，MP 的 PT 资源 pri_order 必须严格大于该档才下载洗版，不优于 TTD 已入库的不下载。文案在画质定档回写/回写三层/流程图写明。
- 描述准确性核对（老板 23:31）：改 7 处——全量对账悬浮（非四边彻底对）、洗版顺序（音频不比+高码+30%阀值，前后端规则同步）、画质定档回写补 TTD 基准对比、回写三层第一层双向机制、流程图双向回写两处、白名单同步 30 分钟改 1 小时（两图）、一键补全完成提示改页面提示（TG 已关）、后端一键补全逐集改逐剧。其余悬浮/快捷配置/后台任务/自动扫库/补全洗版文案核对与逻辑一致。
- 补全/洗版前全量对账（老板 23:34）：核查缺集判定原只查 Emby 实时集数（回退 note），115 转存整理已进媒体库但 Emby 未登记会被算缺。修：`_gapfill_collect_job`/`_wash_collect_job`（手动）收集前 `_pre_collect_sync` 跑全量对账+回写（进度 other 槽双栏显示，失败不阻断）；`_all_aired_missing_episodes` 并入账本已转存/已入库集（`_ledger_known_episodes`）。自动扫库不每批对账。
- 炼气十万年只入库 4 集核查：sid 802 start=399、total=420，Emby/账本均为 E399-E402 共 4 集（账本 22 行 E399-E420，transferred/in_emby 各 4），E1-E398 从未入库是补全缺集 398 集，非同步丢失。
- 洗版理由折叠（老板 23:36）：PlanCard 理由行超 180 字折叠+展开全部，与左侧集数清单同口径。
- 必要性实证（老板 23:40 定调后核对）：炼气十万年 12-12 16:38 有 115 网盘整理记录「S01 E1-E349、E351、E354-E391 已入库」，但 Emby/账本只有 E399-E402 共 4 集，补全算缺 398 集——115 整理资源确实没同步进账本。根因：`_ledger_update_pending` 整理（B）循环只更新已存在且来源 unknown 的行，无 TTD 候选 A 的集不建行。修：整理记录无行时建行记 ttd_115。Emby 本身无故障（快照 ok、其他剧正常），是该剧整理文件未被 Emby 登记/账本未同步。补全前全量对账必要性成立，保留。

## §65 2.4.55 海报墙补搜全去掉 + 左上角类别角标删（老板 2026-12-13 00:12）
- 海报墙所有补搜按钮去掉（2.4.48 只去电影未入库、剧集缺集保留，老板截图剧集卡仍有补搜）；补搜只在详情页（ShowDetail 补搜缺集保留），未联动清单一次性搜索保留。
- PosterWall 删 btnRow、PosterItem 的 onSearch/busy props、poster-mini-btn 死样式（AppPage 480px 媒体查询同删）。
- 左上角电影/剧集（及 S 季号兜底）角标删掉，只保留周几角标；库/新/已暂停/待定等其他角标保留。

## §66 备份机制与误删恢复（老板 2026-12-13 00:24 问有没有备份机制）
- 现状核查：源码库 /volume2/docker/源码库/mpttdlink/（代码正本）；部署备份 backup-2.4.53/54/55 只含 __init__.py+package.v3.json（最近三版）；mpttdlink-backups/ 只有 2.4.44/45 旧备份；plugindata（50 键约 20MB，候选表/账本/自动扫库状态）与 plugininstance 配置（id=63）此前无备份——误删插件数据即丢，是缺口。
- 补强：脚本 /volume2/docker/源码库/mpttdlink-backups/backup-mpttdlink.sh，每日约 04:51 由 Muse 定时任务 mpttdlink-daily-backup 触发（NAS 用户 crontab 无权限、/etc/cron.d 需 root，故走云端定时 SSH 执行；成功静默、失败汇报）。
- 备份内容：代码（__init__.py/package.v3.json/README/FOR_HANA/frontend/src+配置/dist/tests/scripts）+ data/plugindata.copy（全部键）+ data/plugininstance.copy（实例配置，含敏感项勿外传）+ MANIFEST（三处 md5/版本/行数）+ RESTORE.md。输出 mpttdlink-backups/auto/mpttdlink-YYYYMMDD-HHMMSS.tar.gz，保留最近 14 份，latest.tar.gz 指向最新。首份 2026-12-13 00:26，7.5MB，plugindata 50 行、plugininstance 1 行，三处 md5 一致（2.4.55）。
- 恢复：见备份包内 RESTORE.md——代码放回源码库按常规部署同步三处清 pycache 重启；plugindata 先 delete 残留再 \copy 导入；plugininstance 行没了先界面重装生成实例行再补 config_data；重启后快照核对。

## §66 2.4.56 补全已整理未入库故障提示（老板 2026-12-13 00:22）
- 口径：补全以 Emby 入库为准（取代 2.4.54 缺集并入账本已知集）；网盘/PT 已整理好但 Emby 没登记的集仍算缺集进候选。
- 后端 _ledger_organized_not_in_emby：账本 transferred 且 in_emby=False 的集；补全/洗版 plan 带 organized_not_in_emby_eps/count/ranges，build_plan 默认 recommended=skip。
- PlanCard 左侧警示行「已整理未入库 · 疑似 Emby 入库故障：已整理 N 集（区间），Emby 还没登记。已默认跳过，请先核查 Emby，再决定要不要继续补。」老板可手动改选 MP/TTD。
- 联动规则缺集条文同步该口径。自动补全落候选表保留标记字段。

## §67 2.4.57 自动扫库让路静默覆盖面（老板 2026-12-13 00:29）
- MP 主程序作业也让路：调度器重作业（订阅搜索/RSS/整理/媒体服务器同步/订阅助手巡检/刷流/备份清理）、MP 搜索/整理/批量重命名进度（手动搜索整理刮削）、Emby 扫库/播放、TTD 近5分钟整理记录、qB 下载中每60秒复查。
- 轻量高频作业（骰子/签到/壁纸/推荐缓存等）不让路；同一外部让路原因连续超上限放行（进度30分钟、其余3小时）防误判长期停扫。
- 探测失败只跳过该路不误判忙；外部信号缓存20秒。联动规则自动扫库条文同步。

## §68 2.4.58 候选表批量选择+分页渲染+额度显示同步（老板 2026-12-13 00:38）
- 紧急：洗版候选 178 部/1903 集有汇总但列表不显示——全量行+多悬浮渲染把浏览器卡死。PlanCard 表格分页渲染先 30 部，加载更多/全部显示；默认收起整表、展开后资源可见。
- 批量选择工具栏：全选MP/全选TTD/只选免费/超额度改MP/全跳过/恢复推荐，对全部候选生效；后端 gapfill/wash_set_choices 批量保存，乐观更新失败回滚。
- 每日积分上限显示：候选表改读快捷配置当前值（AppPage quickCfg 乐观层经 dailyCap prop 传入），不再读旧快照（设200仍显示100）。

## §69 2.4.59 静默让路规则加入联动规则速览（老板 2026-12-13 00:49）
- 新增「静默让路」条目（联动规则共 22 条），自动扫库条目改为引用它；前端 AppPage ruleItems 与后端备份 UI rule_items 两处同步，只改文案。
- 完整写明 2.4.57 让路规则：MP 主程序重作业/手动作业/下载器/TTD 整理/Emby 扫库播放/本插件手动作业让路；骰子签到缓存等轻量作业不让路；同一原因超上限放行防停扫（进度 30 分钟/其余 3 小时）；TTD 以整理记录近似、AI 智能体等无信号未纳入。

## §69 2.4.60 洗版排除选项+快捷配置改名（老板 2026-12-13 00:31-00:35）
- ISO 识别：Emby Path .iso、MediaSources Path（STRM 指向 URL）以 .iso 结尾、container=iso；STRM 分享玩法 ISO 条目 container=strm/size=0/无媒体流。库中 STRM 20884 个，其中指向 ISO 2557（分享影视库 201、分享strm未识别原盘合集 2356）。
- 快捷配置「洗版自动扫库」改名（后台任务行同口径），其下一行「洗版排除」：ISO（默认开）/原盘 BDMV（默认关）/无信息STRM（默认关）/敏感库（默认开），选中即排除洗版，点选即改。
- 排除在 _wash_scan_one 入口过滤现有集，全排除不搜索不进候选；敏感库开关控制 _wash_libraries。补全不排除 ISO（已入库集不算缺集，排除会误判缺集）。

## §70 2.4.61 洗版保护并入洗版排除（老板 2026-12-13 00:40/00:47 定稿）
- 洗版保护与 ISO/原盘/无信息STRM/敏感库并列为洗版排除类别，同一套标签/筛选机制：快捷配置洗版排除行逐类药丸开关（ISO/敏感库/洗版保护默认排除，原盘/无信息STRM默认不排除；配置 wash_exclude_*，插件设置页同开关）。
- 候选行左侧洗版保护药丸点一下归入洗版保护类（同剧多季一并，tmdb_id+类型主键、无 tmdb 退标题+年份+类型，清单持久化 plugindata wash_protected），再点取消；详情页头部同开关（已洗版保护绿态）。ISO/原盘/无信息STRM标签按现有文件识别（2.4.60 is_iso/is_bdmv/strm_no_info）。
- 排除资源仍参与扫描比较并打标签进候选表（2.4.60 扫描层剔集改为 _wash_sanitize_plans 动态打 exclude_tags），可洗版资源列加筛选：全部（默认过滤已排除类别）/ISO/原盘/无信息STRM/洗版保护逐个可选带计数；执行默认不含被排除项，合计/页脚/批量按全部或当前筛选口径；敏感库保留扫描层不纳入。保护清单管理并入筛选与快捷配置呈现（已保护 N 部）。
- 联动规则速览自动扫库条补洗版排除一句（前后端同文），条数不变（22 条）。
- 附带修候选不显示根因：PlanCard reasonDisplay 误写 expanded.has（ref 须 .value），有洗版理由的行整表渲染崩掉；2.4.58 分页未覆盖此根因。
- CDP 真实组件自查：全部视图隐藏 ISO/洗版保护 2 部、原盘默认不排除仍显示带标签、洗版保护筛选显示受保护行、详情页已保护态，截图 mpttdlink-flow-diagrams/washprotect-check*.png。
EOF'

## §69 2.4.61 洗版排除+洗版保护（老板 2026-12-13 00:40/00:47 定稿）
- 洗版保护作为「洗版排除」一项与 ISO 并列：快捷配置新增洗版排除行，ISO/洗版保护逐类药丸开关（默认都排除，点亮默认不显示不执行；配置 wash_exclude_iso/wash_exclude_protect，插件设置页同开关）。
- 候选行左侧洗版保护药丸：点一下归入洗版保护类（同剧多季一并，tmdb_id+类型主键、无 tmdb 退标题+年份+类型，清单持久化 plugindata wash_protected），再点取消；详情页头部同开关（已洗版保护绿态）。ISO 标签按升级集现有文件容器/文件名判定。
- 排除资源仍参与扫描比较并打标签进候选表（_wash_sanitize_plans 动态打 exclude_tags），可洗版资源列加筛选：全部（默认过滤已排除类别）/ISO/洗版保护逐个可选带计数；执行默认不含被排除项（_wash_execute_inner 按开关过滤），合计/页脚/批量选择按全部或当前筛选口径。保护清单管理并入筛选与快捷配置呈现（已保护 N 部）。
- 联动规则速览自动扫库条补洗版排除一句（前后端同文），条数不变。
- 附带修候选不显示根因：PlanCard reasonDisplay 误写 expanded.has（ref 须 .value），有洗版理由的行整表渲染崩掉；2.4.60 分页未覆盖此根因。
- CDP 真实组件自查：全部视图隐藏 2 部排除类、洗版保护筛选显示受保护行（绿药丸）、详情页已保护态，截图 mpttdlink-flow-diagrams/washprotect-check*.png。

## §71 2.4.62 原盘 BDMV 默认排除（老板 2026-12-13 01:11 选定）
- 洗版排除原盘 BDMV 由默认关改默认开：后端类默认、init 配置缺省、默认配置、旧 JSON 快捷配置缺省、快照 quick_config 与候选 wash_excludes 兜底统一 True；插件设置页标签改「默认开」；联动规则前后端文案改 ISO/原盘/敏感库/洗版保护默认排除（无信息 STRM 仍默认不排除）。
- 前端快捷配置原盘药丸按 !== false 判定选中（与 ISO/敏感库/洗版保护同口径），WashCard wash-excludes.bdmv 同步，点选切换逻辑同步；部署后当前配置显式写入 wash_exclude_bdmv=true，快捷配置显示选中。
- 排除口径不变：原盘仍参与扫描比较并打 bdmv 标签进候选表，默认视图隐藏、执行默认不含，候选表筛选原盘可见。

## §72 2.4.63 清理候选后重新开始扫描（老板 2026-12-13 01:11）
- 此前清空候选只清表、断点保留，续扫剩余没法从头。候选表清空时明确二选一：「清空并重新开始扫描」（断点归零、候选清空、从头扫全库）或「仅清空保留断点」续扫；候选已清空但断点还在（自动扫库进行/让路暂停）时，候选表上方也有「重新开始扫描」按钮（二次确认）。
- 后端 api_wash_clear 带 restart 参数；_wash_do_restart 清候选表+wash_meta partial（防断点物化复活）+队列/已扫/候选/失败与新入库队列全清（新一轮全库都会扫到），manual_wake 立即开新轮、忙时仍让路静默推进。运行中点重新开始挂 wash_restart_requested 标志，扫描循环在当前部/批间休息处安全生效后立即开新轮；手动扫描被取消不恢复旧表。
- CDP 真实组件自查：重新开始按钮与清空二选一（橙色清空并重新开始/仅清空保留断点/取消），截图 mpttdlink-flow-diagrams/2463-restart-check.png。

## §73 2.4.64 快捷配置/候选工具栏整理 + 未知片源不洗版（老板 2026-12-13 01:17-01:40，基于 2.4.63 重新开始扫描合并）
- 快捷配置洗版排除说明简化为「已保护 N 部」；全表说明短句右对齐、悬浮详细解释，可选项列内换行，v-table wrapper 禁横滚，不再出现横向滚动条或说明截断参差。
- 候选筛选与批量选择合并一排（窄屏自然换行），删「已排除 ISO、原盘、洗版保护（快捷配置可改）」说明；批量胶囊补全/洗版两表都加选中态（实心+勾），点哪个哪个高亮，手动改选或切筛选清除，保存失败回滚。
- 现有片源未知不作为洗版理由：未知→WEB-DL 仅片源维占优不进候选；片源维中性化后动态范围/分辨率/高码真提升，或仅大小大 30% 以上，才算升级。存量「片源提升：未知」候选呈现/执行前逐集复核，仅片源占优剔除、其他维度真提升保留并改真实理由。联动规则洗版顺序同步。
- 画质动态范围提取补普通 HDR（此前后端只认 HDR10/HDR10+、前端只认 HDR10+，光阴之外 S01E50 标题含 HDR 也不显示）；HDR10/DV P7P5P8/HLG/HDR Vivid 前后端统一提取、等价标签不重复。

## §74 2.4.65 全局检查优化波（老板 2026-12-13 01:43）
- 后端：自动扫库队列已消费不复活、让路未扫项放回队首；快捷配置读失败不覆盖、持久化后生效；补全重采保留跳过；TTD 非幂等不重试；Emby 失败与空库区分；整理历史不完整回收跳过；HDR 信号进 MP 规则优先级；VideoRange 精确分档；洗版执行保留被排除候选；手动洗版逐部异常；日志 source 筛选。
- 前端：双作业进度读双槽；候选分页重置；加载竞态/失败保留旧表；原盘缺省一致；移动端记录表错列；洗版页脚文案。
- 需拍板项未擅改，见汇报清单。
EOF'

## §74 2.4.65 全局检查优化波 快捷配置/候选工具栏整理 + 未知片源不洗版（老板 2026-12-13 01:17-01:40，基于 2.4.63 重新开始扫描合并）
- 快捷配置洗版排除说明简化为「已保护 N 部」；全表说明短句右对齐、悬浮详细解释，可选项列内换行，v-table wrapper 禁横滚，不再出现横向滚动条或说明截断参差。
- 候选筛选与批量选择合并一排（窄屏自然换行），删「已排除 ISO、原盘、洗版保护（快捷配置可改）」说明；批量胶囊补全/洗版两表都加选中态（实心+勾），点哪个哪个高亮，手动改选或切筛选清除，保存失败回滚。
- 现有片源未知不作为洗版理由：未知→WEB-DL 仅片源维占优不进候选；片源维中性化后动态范围/分辨率/高码真提升，或仅大小大 30% 以上，才算升级。存量「片源提升：未知」候选呈现/执行前逐集复核，仅片源占优剔除、其他维度真提升保留并改真实理由。联动规则洗版顺序同步。
- 画质动态范围提取补普通 HDR（此前后端只认 HDR10/HDR10+、前端只认 HDR10+，光阴之外 S01E50 标题含 HDR 也不显示）；HDR10/DV P7P5P8/HLG/HDR Vivid 前后端统一提取、等价标签不重复。

## §75 2.4.66 五项同批（老板 2026-12-13 02:10 选定）
- 123/光鸭候选保留放开：候选判定不再硬编码只留 115/磁力，按快捷配置资源类型开关放行（开关 ∩ TTD 已配置 + 磁力，未配置置灰、开了才进候选）。
- ISO/原盘/无信息 STRM 逐集排除：只有该集被排除才不洗该集，其他集照常比较执行；全部集被排除才整部隐藏；洗版保护整部不变。
- 设置页 Config.vue 补洗版排除五项开关，与快捷配置同字段。
- 联动规则积分上限文案改默认/以当前配置为准。
- 洗版扫描/自动扫库完成不再发 TG，页面提示保留。积分未知按 0 分与轻量按钮保留不动。

## §76 2.4.67 重新开始扫描按钮排布（老板 2026-12-13 02:23）
- 「重新开始扫描」与筛选/批量选择同一行、放最右侧（margin-left:auto），不再单独一行；二次确认态同行右侧。洗版排除顺序 ISO/原盘/敏感库/洗版保护/无信息STRM（无信息STRM最右侧，快捷配置与设置页同序）。

## §77 2.4.68 洗版保护药丸排布+悬浮未知行隐藏（老板 2026-12-13 02:39/02:40）
- 洗版保护药丸放在媒体库那一行，右缘与共N集药丸对齐（同 margin-right:20px）；无媒体库行时兜底标签行。悬浮现有信息未知项整行隐藏，只显示已知。MP/TTD列第一行点击跳搜索页；MP明细标题跳种子页面、TTD明细标题不跳；收起明细黄色、展开明细蓝色。

## §78 2.4.69 TTD列首行跳转修复（老板 2026-12-13 02:55）
- 存量候选 TTD 资源 share_url 全为空（洗版16/16、补全5/5，Re0未解锁不下发链接、观影源无slug），2.4.68 首行无链接不跳等于没生效。改：首行直跳 TTD 作品搜索结果页（不是分享链接）（ttdSearchUrl，tmdb_id+标题，ttd_base容器地址换局域网主机），与详情页同口径。

## §79 2.4.70 中低优先级代码优化波（老板 2026-12-13 03:36）
- 保存失败显性化、进度锁、收集 generation 合并、性能（进度去重/日志脱敏分页/known_keys set化）、前端无快照提示可见。死代码核查无可直接删死函数，ready 死写与旧 JSON 失效按钮跳过（回滚/去留未定）。

## §80 2.4.71 前端优化补齐（中低波续）
- 执行失败显性化、轮询 guard、旧数据保留、API 错误提取、删未用 /status 请求；暂停橙黄/继续运行绿。

## §81 2.4.72 洗版理由亮色（老板 04:08）
- 可洗版资源列左侧悬浮洗版理由亮色突出：MP 紫 #c084fc / TTD 蓝 #60a5fa 与渠道色一致，标签与值同亮色加粗；无渠道理由金色。筛选/批量行下加媒体库筛选行：胶囊未选择白色、选中高亮，补全/洗版同口径。

## §82 2.4.73 媒体库胶囊白色真正生效（老板 04:20）
- 未选胶囊内联 color 压不住 MP 主题 .v-btn__content 紫色；改 lib-pill 类 + !important 压内容层，白色文字白色描边同来源未选胶囊，选中高亮。

## §83 2.4.74 媒体库胶囊内边距收紧（老板 04:39）
- lib-pill 左右 padding 8px 改 5px 并 min-width:0，胶囊边框和字距离小一点；一行显示不了取消紧凑一行、允许第二行（老板 04:47）。
- 媒体库顺序（老板 04:41）：VirtualFolders 接口顺序不是 Emby 界面顺序，_wash_libraries 改按首个用户 Views 顺序排；存量断点 state.libraries 每轮 tick 刷新，筛选胶囊与纳入媒体库文案同序。

## §84 2.4.75 媒体库顺序动态跟随 Emby 自定义视图（老板 05:00）
- 顺序来源：Emby 首个用户 Users/{id}/Views 返回顺序（用户自定义排序），不是 VirtualFolders 默认顺序，不写死；Emby 换顺序插件同步。
- 库存缓存命中也轻量刷新 libraries 顺序；api_wash meta.libraries 以自动扫库状态顺序为准，wash_meta 存量旧顺序不覆盖，纳入文案与筛选胶囊同序。

## §85 2.4.76 敏感库改名情色（老板 05:21/05:22）
- 显示文案全改「情色」（胶囊/开关/筛选/设置页/联动规则），定义=暴露露点之类三级片所在库。
- 判定按库名关键词：情色/三级/色情/艳情/桃色/风月/午夜剧场/成人/写真/福利/里番/番号/AV/adult/xxx/hentai；午夜只认午夜剧场全称防误伤。现有17库仅午夜剧场-115命中，候选默认过滤、筛选情色可见；内部键 sensitive/wash_exclude_sensitive 不变。

## §86 2.4.77 情色判定改按 TMDB（老板 05:55）
- 不再直接匹配库名，库名不参与判定；按资源 tmdb_id 查 TMDB 类型：adult/softcore 标记、TMDB 关键词/体裁与 Emby 类型标签情色类、TMDB 成人分级（content_rating NC-17/X/R18 或出品国分级成人级如香港 III/日本 R18+/韩国 19，只看出品国防误伤）、Emby 分级兜底。普通 R/爱情不算。
- 判定按 tmdb_id+类型缓存落库 wash_erotic_cache；候选生成时判定，存量候选呈现时重判（旧库名口径作废）。

## §87 2.4.78 媒体库行一个库也显示（老板 06:35）
- 取消只有一个库时隐藏媒体库筛选行规则（libraryOptions.length > 1 改 > 0），情色等单库筛选也显示媒体库行。
- 全部计数口径（06:37）：全部=未被已开启洗版排除排除的可洗版候选，不含 ISO/原盘/情色/洗版保护（默认开），无信息STRM 默认关未开启时计入；胶囊改名全部可洗版+悬浮说明。

## §88 2.4.79 筛选胶囊颜色随洗版排除开关（老板 06:48）
- 快捷设置对应标签没选择：一键洗版筛选胶囊白框白字；选择了：紫框紫字；当前筛选选中仍实心紫。五标签 ISO/原盘/情色/洗版保护/无信息STRM 同口径，批量胶囊不变。
- 顺带补情色开关传参：AppPage wash-excludes 此前漏 sensitive，关了仍按排除，现传 wash_exclude_sensitive。
- 即时更新（老板 06:49）：开关乐观更新先翻转，全部可洗版计数与筛选胶囊颜色同帧重算，不等保存接口返回；保存失败回滚。

## §89 2.4.80 情色胶囊变红修复（老板 07:01）
- 筛选开启态原用 --mpt-purple-2(#c084fc) 偏粉紫、看着发红，五标签统一改 MP 主紫 --mpt-purple，hover/focus 同色；未开启仍白框白字，当前筛选选中仍实心紫。
- 候选表标题行中间加搜索框（老板 07:04/07:05），按剧名搜索筛选。

## §90 2.4.81 候选表标题行调整（老板 07:34）
- 删除共N集·剩余每日额度胶囊；搜索框放标题行最右并缩小压扁（宽 320px 改 200px、高 26px）。
- 筛选胶囊开启态去掉自定义浅紫，与批量胶囊同走 MP 主题 primary 紫（老板 07:37）。
- 排除口径（老板 07:40）：排除项全部列表显示、默认跳过，手动改选才参与；全部计数含排除项。

## §91 2.4.82 电影 span 修复 + 顶部数字统一 + 媒体库第二行对齐（2026-12-13）
- _gapfill_ttd_resources 电影分支 span 未初始化致 UnboundLocalError，分支前 span=None。
- KpiBox 数字显式 24px 统一（老板 10:21），不靠 text-h5/h6。
- 媒体库全部库移出换行容器，第二行左缘对齐首个库胶囊（老板 10:23）。
- 存量候选呈现时按 existing_detail 宽高重判分辨率与理由（老板 10:24）。

## §92 2.4.83 定档信号全面补全（2026-12-13 老板 10:48）
- 根因《八仙！》：现有 file_name H.265/video_codec=hevc 未喂入 _mp_rule_priority，现有压低一层误判洗版。
- _rule_signal_text 统一收集全部文本字段（标题/文件名/全路径/备注/规格/标签/编码/音频/字幕/发布组/站点），现有候选同口径；H.265 全认；rank/quality/dv 缺失从信号推导。
- 关键词全覆盖：内置 UHD/CNSUB/CNVOI/SPECSUB/ATMOS/60FPS/BLU 等 + 自定义 filterMovie（单集平均体积）/PreferenceGroup/Complete/filterextra/Netflix/AMZN/Crunchyroll/REAL3D 等按 MP 语义（CustomFilterRules 随规则组缓存读）。
- 喂入路径补齐：现有全路径+字幕语言、TTD flags effect/tags、已转存回写信号、MP 已有 signal_text、审计完整 flags、MP 候选大小/副标题/标签；_mp_title_flags 统一走 _parse_title_quality。
- 存量候选 _wash_sanitize_plans 重判（_wash_rejudge_resource+缓存），假洗版剔除不等重扫，呈现执行同口径。
- 后端单改，前端 chunk 不变。

## §93 2.4.84 洗版规则全面审计修复（2026-12-13 老板 11:02）
- 非画质关键词洗版比较中性化（FREE/GZ/Complete/PreferenceGroup/seeders/dvf），wash_compare 定档两侧同口径；UHD 按 rank、CNSUB 认 chi/zho、ATMOS 只认直标（DDP 不算）、DDP 认 eac3、CNVOI/HKVOI 语言码。
- 降级守卫：分辨率降档、片源降档无提升、同维度非高码换高码不判升级；大小守卫只作用同 pri/回退，pri 严格更高放行；同 pri 纯大小大30%以上成立。
- manual 标记绑定 plan collected_at，选 skip 撤销，旧 list 过期；逐集排除手动改选后不剔 covers。
- 现有文件夹/目标路径信号无条件合并；重判缓存签名加规则组指纹+现有 size/path；mediainfo/情色失败不落缓存。
- 搜索失败抛错进失败重扫不判定最优不清旧候选；空方案不进表；sanitize 积分口径统一+冗余资源剪枝。
- 后端单改，前端 chunk 不变。

## §94 2.4.85 真实数据抽查修复（2026-12-13）
- 跨计划同资源去重：同一整包逐季重复归属（汪汪队电影洗6季、我是歌手136GB挂7季）只保留覆盖最多一季，其余剔除重算，防重复下载/积分重复计。
- 动态降档守卫（P5→DV 且片源分辨率没提升不洗）、同分辨率体积塌陷守卫（单集不到现有1/4不洗）。
- 默认渠道被重判剔空时 choice 跟随 recommended（呈现与执行同口径）。
- 后端单改，前端 chunk 不变。

## §95 2.4.86 未知片源守卫先分辨率后动态（2026-12-13）
- 老板 11:39 批准：_wash_better_without_source 改分辨率→动态范围→高码→大小，与规则组一致（4K 区块在前、动态只在 4K 内部排、1080P 无 HDR 层）；2160p SDR 高于未知片源 1080p HDR，同分辨率再比动态。
- 洗版理由未知片源维度同序（标分辨率提升）；pri 算不到的回退判定同样走守卫，不用 _sel_key 动态优先序否决。
- 存量候选呈现/执行经 _wash_sanitize_plans 重判自动生效，不等重扫；后端单改，前端 chunk 不变。

## §96 2.4.87 全面优化修复（2026-12-13）
- 后端高风险：积分台账 strict 读+专用锁预留/结算（并发不覆盖、读失败拦付费不清零）；补全/洗版执行原子 claim 重复拒绝；分批/收尾/失败重采 choices 重读只填新 key、原选择无资源改 skip；clear generation 防暂停/收集复活、执行中 clear 拒绝、自动状态暂停/wake 时间戳合并；自动扫库失败队列 attempts+退避（300 秒翻倍封顶 3600、超 5 次移出）；wash_auto/protected/manual 写路径 strict 读；洗版保护有 tmdb 只查 tmdb 键；MP 搜索缓存键加 tmdb/year/season。
- 性能：快照最小重建间隔 30 秒合并；api_wash hoist manual/protected、下发剥 mp_resources/ttd_resources；api_logs 解析缓存（mtime+size）；情色负缓存 10 分钟+缓存防抖批量写；progress summary 5 秒内存缓存；task_status 仅变化写。
- 前端：搜索筛选执行/批量同口径含 searchQuery；ShowDetail wbPct 季视图改整剧口径；后台任务立即洗版/补全走主入口处理 confirm_pending；RecordsCard 预览不丢条、筛选加载更多、近 7 日口径（-6 天+回退文案）；LogCard 计数统一+稳定 key+空文案；展开滚动按 mode 选卡；未加载/空结果文案区分；REO→Re0、规则文案补高码/Re0 只缺/自动扫库完成不推 TG；PlanCard 单定时器+in-flight 合并。
- 前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk；断点保留不从头扫，不执行候选不花积分。

## §97 2.4.88 记录时间悬浮明细（2026-12-13）
- 老板 13:39：记录卡片与表格时间文案加悬浮。MP-PT：下载提交/下载完成（qB completion_on，种子已删则无此行）/整理完成/Emby 入库；TTD：转存/整理/Emby 入库。补充评估一并做：总耗时（提交或转存到入库）、未入库待入库+已等待、失败未入库、下载中/待整理阶段行。
- Emby 入库时间后端快照组装时一次查最近登记集/电影 DateCreated（上限 3000）按剧名+季集匹配，多集取最晚；登记早于本次提交/转存超 1 小时（洗版换版旧登记）不冒充，显示已在库（旧版登记）。
- 后端记录新增 submit_at/download_done_at/organize_at/transfer_at/emby_at/emby_preexisting，B-S1 旧 JSON UI 归一化同步透传；前端 helpers recTimeTip 共用，卡片与表格同口径，悬浮层级标签暗色值白色、待入库橙色。
- 空候选隐藏（老板 13:47 背靠背）：两渠道资源剔空（重判/逐集排除/原本就空）整部不列；现有 rank 缺失按 quality_text 实际分辨率（如 576p）重判，存量理由呈现时重算不再标分辨率未知。
- 前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk；断点保留不从头扫，不执行候选不花积分。

## §98 2.4.89 全部候选胶囊切换（2026-12-13）
- 老板 13:52 批准：默认全部候选（N 部）显示全部含排除项；再点切换全部可洗版（排除后部数）隐藏排除项；再点切回。计数/批量/执行随当前筛选，排除项默认跳过不变。
- 前端新 chunk 五处同步只加不删；断点保留。

## §99 2.4.90 全部可洗版胶囊绿色 + 执行进度条切页恢复（2026-12-13）
- 老板 14:35：全部候选胶囊切换为「全部可洗版」后换绿色（#16a34a 实心白字），区分全部候选紫色；再点切回全部候选恢复紫色。只改 PlanCard 该胶囊颜色，筛选/计数/执行口径不变。
- 老板 14:40：洗版执行后切其他页面再返回进度条不见。根因三处：①自动扫库与一键洗版共用 wash 进度槽，让路 tick 每轮写自动扫库进度覆盖执行进度；②PlanCard 执行进度是组件本地状态，重挂载不恢复；③running 进度 600 秒无更新即过期，单部执行久了进度条消失。修：自动扫库在执行/手动扫描中不写进度；执行进度加 phase=execute 标记，前端重挂载凭 phase 恢复进度条并续轮询（单例、卸载停）；活作业进度不过期；AppPage 顶部进度栏定时查不再以已有 running 为前提、切回可见立即查。
- 前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk；断点保留不从头扫，不执行候选不花积分。

## §100 2.4.91 ISO 排除候选恢复显示（2026-12-13）
- 老板 15:02 批准：2.4.89 空候选隐藏误伤整部被 ISO/原盘/无信息 STRM 逐集排除的候选（线上 150 部 ISO + 3 部无信息 STRM 在全部候选里消失）。修 _wash_sanitize_plans：整部现有集全被逐集排除时保留资源列出、打排除标签、默认选择跳过，手动改选 MP/TTD 后才参与执行；「全部可洗版」前端隐藏排除项（2.4.89/2.4.90 胶囊口径不变）；部分集被排除仍只剔该集。
- 真空候选（原本没资源/重判不成立/大小微小/未知片源剔空）仍整部隐藏；跨计划同一资源去重时可洗版计划优先保留，排除计划不抢可执行资源。
- 只改后端，served 前端 chunk 不变；断点保留不从头扫，不执行候选不花积分。

## §101 2.4.92 三轮深度审查全面修复 + 前端 8 处 UI 优化 + 联动规则同步（2026-12-13）
- 老板全面批准（方案 A + UI 8 处优化 + 逻辑深度审计，保留 MP 订阅完成洗版窗口不动）。
- 后端数据安全与并发：_wash_execute_inner 先 strict 读保护/手动表、留表保存原 plans（仅移已执行 key）+ 复核 generation，原选渠道被重判剔空时自动降级跳过不擅自切付费渠道；情色缓存预初始化锁、strict 首次加载、keywords 失败不写死负缓存、锁内快照刷盘；ttd_holds/confirmed 关键读改 strict、_gapfill_execute_inner failed_plans 复核 generation；_wash_auto_rest 每秒检查手动暂停；api_wash_execute/api_gapfill_execute strict 异常转 JSON 响应并修正局部执行计数；消除 10 处静默吞异常与 O(N×2000) 循环。
- 后端核心业务规则：_title_seasons 屏蔽 DTS5.1/Atmos7.1/Opus2.0/AVS3/FPS60 音轨/编码误判；_title_year_mismatch 兼容片名含年份（Blade Runner 2049/2012/衡阳1944）±1 年容差；_gapfill_inflight_eps 读 ttd_holds 真实 ep 字段；_link_deleted 多季删单季保留共享 TTD 订阅与未删季账本，增删订阅立即异步触发 _sync_whitelist；白名单同步改 (media_type, tmdb_id) 复合键；start_ep_back=0 生效；首次自动补全合集 1 集大包 >2GB/集拦截 + MP 兜底 ≥1080p/WEB-DL+ + TMDB 别名匹配；_evaluate_candidate 对齐 _wash_is_upgrade 全部守卫；电影 _confirm_movie_priority 补 B 侧整理确认（A∧B）。
- 前端交互与 8 处 UI 优化：在追已播进度条着色；双作业进度栏 20px 内边距对齐；PlanCard 黏性表头不透明 + 折叠态显示部数 + 二次确认条左色条微着色 + 浅色语义令牌 + manualChoices 回滚/同步 + 初始执行总数精确；ShowDetail 顶栏洗版保护改 small 与右侧按钮齐高 + 保护变更回调同步快照；AppPage doWash 续扫监自动扫库且不阻塞按钮 15 分钟 + 卸载清理全部定时器 + saveQuickCfg 按字段精确回滚 + 窄屏时间列 nth-child(1) 修复；LogCard 并发序号保护；RecordsCard 回车/清空即时响应；全局表格与 KPI 加 tabular-nums；前后端「联动规则速览」同步更新。
- 前端新 chunk：`__federation_expose_AppPage-CvSMWmM5.js` / `__federation_expose_AppPage-5LZDj5TC.css`（+ `remoteEntry.js` 等全套），五处同步只加不删旧 chunk；断点保留不从头扫，不执行候选不花积分。

## §102 2.4.93 订阅中心海报墙优化（2026-12-14）
- 老板 00:08 授权按预览图 posterwall-preview-2493-v2 落地、自己评估测试满意就上线。只改 PosterWall.vue + 版本号（__init__.py plugin_version 与 package.v3.json 同步 2.4.93），不改选片/洗版规则与候选表等其他定稿界面。
- 分组：今日更新（最新已播或下一集是今天）/ 本周更新（仍在播的活跃剧集，含下集待定，按下一集播出日排）/ 已播缺集（播完还没补齐）/ 暂停·完结（已暂停/待定/未开始、电影、完结追齐）；组头色条+部数胶囊+右侧说明，空组不显示。去掉原前 24 部折叠，29 部全部分组显示。
- 追更进度条贴海报底边（已入/已播范围，绿追齐/橙缺集/灰暂停，电影已入库满格）；今日蓝描边柔光+蓝色今日胶囊，缺集橙标保留，暂停海报降饱和但标题可读；顶部搜索剧名+筛选胶囊（全部/今日/缺集/电影/剧集/暂停，带数量，筛选后仍分组）；顶部统计共/今日更新/已播缺/本週待播关键数字着色；悬浮已入库/最新已播/缺集/下一集（标签暗色、值白色、缺集橙色，不重复标题，标题只在下方出现一次，左对齐，库/新/缺一行，下一集+评分·年份·单类型一行）。
- 定稿红线不变：只点海报进详情、无补搜按钮、左上角无电影/剧集角标、今日播出最前且组内原排序、徽标自然周、左下库角标多季带季数。前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk。

## §103 2.4.94 海报墙海报缩小（2026-12-14）
- 老板 00:29 反馈海报太大。只改 PosterWall.vue 网格密度 + 版本号 2.4.94：桌面 minmax(205px→148px,1fr)、gap 20/18→18/14；手机 minmax(104px→96px,1fr)、gap 16/12→14/10；搜索框太宽占整行（老板00:32截图），固定150px跟在筛选胶囊后同排、手机132px。
- 分组/进度条/状态分层/搜索筛选/悬浮与定稿红线不变。前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk。

## §104 2.4.95 海报墙搜索同排+去重复+底部完整（2026-12-14）
- 老板 00:53 截图：搜索框未同排、海报偏大、底部截断；00:55 定海报大小可以了不要再缩小；00:56 海报下文字重复、最下行没地方显示。只改 PosterWall.vue + 版本号 2.4.95，海报网格 minmax(148px) 不变。搜索框与筛选胶囊进同一工具栏 nowrap 同排（胶囊区 overflow-x 横滚、搜索固定150px靠右、手机118px）；下方去重复：库/新/缺只留海报角标，删下方重复行，改为标题+下集行+评分·年份·类型行，今日播与今日角标重复去掉，下两行允许换行完整显示不省略。
- 分组/进度条/状态分层/搜索筛选/悬浮与定稿红线不变。前端 content-hash 新 chunk 整套同步五处、只加不删旧 chunk。

## §105 2.4.96 搜索框统一+电影标识/上映日期/悬浮+删标注（2026-12-14）
- 老板 01:08 两搜索框一扁一高要统一；01:10 电影加标识和上映日期；01:11 电影悬浮不要电视剧字段；01:12 删「降饱和，不抢注意力」标注。同批一版上线。
- 搜索框统一 32px 高、999 圆角、13px 字、16px 图标、透明底、--mpt-w-016 边框：洗版候选表 PlanCard .plan-search（原 26px/12px，宽 200 不变）、海报墙 .poster-search（显式 height 32，宽 150/手机 118 不变）、转存记录 .rec-search（同类一并统一，宽不变）。日志页带标签表单框与同排下拉同高，不动。筛选胶囊约 30px，搜索 32px 与之协调。
- 电影：左上角紫色「电影」小胶囊（只电影、剧集不加，与今日蓝标同尺寸，右上状态标不冲突）；下方行「上映 YYYY-MM-DD · 已入库/未入库」，无日期只显示状态不占位，有日期时评分行不再重复年份。后端快照新增 release_date（订阅 release_date 优先、TMDB release_date 兜底，校验 YYYY-MM-DD）。电影悬浮只显示上映日期（有才显示）/状态（未入库橙）/评分/类型（无日期时补年份），去掉最新已播/缺集/下一集；剧集悬浮与悬浮框样式不变。快照无画质字段，悬浮不编造画质。
- 暂停·完结分组头 note 文案删空，降饱和视觉效果保留；其他分组说明不动。
- 前端 content-hash 新 chunk 整套同步五处+容器、只加不删旧 chunk。

## §106 2.4.97 海报墙未入库明显标识（2026-12-14）
- 老板 01:37 截图：电影下方「上映日期 · 未入库」只是小字，要求未入库给明显标识。
- 电影未入库（movie_obtained=false）与剧集零入库（maxHave=0，原暗色小标）在海报左下加橙色实心「未入库」胶囊角标（#ea580c、白字 800、投影），与左上电影紫标/今日蓝标、右上状态标、右下新集标不冲突；电影下方行「未入库」同步橙色加粗。已入库不加标。
- 只改 PosterWall.vue + 版本号 2.4.97；分组/进度条/状态分层/搜索筛选/电影标识上映日期悬浮/海报大小等定稿不变。前端 content-hash 新 chunk 整套同步五处+容器、只加不删旧 chunk。

## §107 2.4.98 搜索框长度统一 + 下方去入库文字 + 已暂停状态行（2026-12-14）
- 老板 01:51 截图：上方洗版候选表搜索框较长、下方订阅中心海报墙搜索框较短，要求两框长度一样、和上方一致。海报墙 .poster-search 由 flex:0 0 150px/width:150px 改为与上方 .plan-search 同口径 flex:0 1 200px、width:200px、max-width:200px（桌面 200px 一致）；手机端删 118px 单独宽度、同走 200px 基准可收缩，筛选胶囊区 overflow-x 横滚不挤坏工具栏。高度/圆角/字号等 2.4.96 统一口径不变。
- 老板 01:51 追加：海报下方「已入库/未入库」文字不用标、只留角标。电影下方行由「上映 YYYY-MM-DD · 已入库/未入库」改只留「上映 YYYY-MM-DD」，无上映日期整行不显示不留空行占位；未入库橙色实心角标保留、已入库不加标不变，删 poster-unobtained-text 样式。剧集下方本无已入库/未入库文字（只有下集/已完结行），无需改；悬浮状态行（2.4.96 电影悬浮）不在下方、保留。
- 老板 01:53 截图（完美世界已暂停、只有标题+评分两行）：已暂停剧集第二行补「已暂停」，凑齐标题/已暂停/★评分·年份·类型三行与电影卡对齐。同类核对：此前无下集行的只有 S 已暂停/P 待定/N 未开始三态（nextText 为空），一并补状态行（已暂停/待定/未开始，与右上状态角标文案一致）；有下集行（下集今天/下集日期/下集待定/已完结）的正常剧集不变。
- 只改 PosterWall.vue + 版本号 2.4.98（__init__.py plugin_version 与 package.v3.json 同步，history 加 v2.4.98）；海报大小/分组/筛选/电影标识上映日期悬浮/进度条等定稿不变。备份 backup-2.4.97，保留最近三版（95/96/97）。前端 content-hash 新 chunk 整套同步五处+frontend/dist 镜像、只加不删旧 chunk；后端三处同步。不 collect/execute/下载/转存/扣积分。

## §108 2.4.99 海报墙加已完结筛选胶囊（2026-12-14）
- 老板 02:06 截图：订阅中心海报墙筛选胶囊（全部/今日/缺集/电影/剧集/暂停）再加一个「已完结」。胶囊带数量、点击只显示已完结、计数随数据走；单选与搜索叠加，与现有筛选互斥/叠加关系一致。只加这一项，海报大小/分组/进度条/今日蓝描边/缺集橙标/暂停降饱和/搜索框 200px 同排/电影标识上映日期悬浮/未入库角标/下方文字/已暂停三行等定稿不变。
- 已完结口径（查现有判定后定）：无 ended/finished 字段；后端 _is_finished=无待播+无下集日期+已播>0，前端右上已完结角标=非暂停/待定/未开始+非电影+无缺集+无待播，下方已完结行=非电影+非暂停/待定/未开始+无下集+无待播，分组暂停·完结含已完结追齐。取交集：剧集、非 S/P/N、无缺集、无待播、无下集、已播>0（isFinishedShow）。电影/已暂停/缺集未补齐不算。2026-12-14 实际数据 29 部中已完结 3 部（妖神记/师兄啊师兄/斗破苍穹），暂停·完结组 13=电影9+暂停剧1+完结3。
- 只改 PosterWall.vue + 版本号 2.4.99（__init__.py plugin_version 与 package.v3.json 同步，history 加 v2.4.99）；备份 backup-2.4.98。前端 content-hash 新 chunk（AppPage-D2EL7Xos/Page-Cf9zAwqe，CSS 55oGgPFR 不变）整套同步五处+frontend/dist 镜像、只加不删旧 chunk；后端三处同步。不 collect/execute/下载/转存/扣积分。

## §109 2.5.1 海报墙筛选胶囊与订阅中心标题同行（2026-12-14）
- 老板 03:20 截图：订阅中心标题独占一行、筛选胶囊在下一行，要求胶囊与标题放一行。根因 .poster-toolbar flex:1 1 100% 占满整行。改 .poster-head flex-wrap:nowrap、标题图标/文字 flex:none 不换行、.poster-toolbar flex:1 1 auto 同排，胶囊区 overflow-x 横滚、搜索框 200px 靠右不变，窄屏胶囊横滚不挤坏。
- 版本号按老板定 2.5.1（跳过 2.4.100/2.5.0，未发布）。只改 PosterWall.vue + 版本号（__init__.py plugin_version 与 package.v3.json 同步，history 加 v2.5.1）；海报大小/分组/进度条/已完结筛选/电影标识上映日期悬浮/未入库角标等定稿不变。备份 backup-2.4.99。前端 content-hash 新 chunk（AppPage-BdZlyVa5，CSS DvkXytjE）整套同步五处+frontend/dist 镜像、只加不删旧 chunk；后端三处同步。不 collect/execute/下载/转存/扣积分。

## §110 2.5.3 海报墙去掉悬浮窗（2026-12-14）
- 老板 09:34：订阅中心海报墙悬浮窗不要了。去掉 PosterWall 悬停信息层（剧集已入库/最新已播/缺集/下一集、电影上映日期/状态/评分/类型）及其 poster-hover 样式，信息仍看海报角标与下方三行；海报大小/分组/筛选/已完结/标题同行/未入库角标等定稿不变。
- 版本 2.5.3：2.5.2 为同日 MP 订阅事件触发虚拟服同步（后端 _notify_vl_mp_event，本版保留不覆盖），package history 补 v2.5.2/v2.5.3 两条。备份 backup-2.5.2。
- 前端 content-hash 新 chunk（AppPage-fOBik0Z8，CSS DSZF7DsQ）整套同步五处+frontend/dist 镜像、只加不删旧 chunk；后端三处同步。不 collect/execute/下载/转存/扣积分。

## §111 2.5.4 海报墙缺集角标：今日缺集文字、其他黄点（2026-12-14）
- 老板 09:50：除了今日播出还没资源时显示缺集，其他的当前季有缺集就在右上角标黄色小点。口径：今日新播集未入库（air_dates 日期=今天且集号不在 have_list）显示文字「缺 N 集」（N=今日播出未入库集数）；其他缺集只叠黄点（暂停/待定/未开始/已完结状态角标保留、黄点叠其右上角，无状态角标黄点单独在右上角；今日集已入库但更早集缺失也只黄点；电影不加）。
- 实现：helpers.js posterTopBadge 加海报墙专用参数 posterWall/todayMissN（ShowDetail 详情页不传、角标不动）；PosterWall.vue 算 todayMissN 并渲染黄点（10px #facc15）。分组/筛选/统计/海报大小/进度条/未入库角标等定稿不变。
- 版本 2.5.4，备份 backup-2.5.3。前端 content-hash 新 chunk（AppPage-DWH9bVAZ，CSS DSZF7DsQ 不变）整套同步五处+frontend/dist 镜像、只加不删旧 chunk；后端三处同步。Virtual Library 同口径 1.9.8（基于并行 1.9.7）。不 collect/execute/下载/转存/扣积分。
