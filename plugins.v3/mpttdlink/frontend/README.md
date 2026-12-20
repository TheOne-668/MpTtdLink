# MpTtdLink 前端工程骨架

MoviePilot × TgtoDrive 联动插件 **MpTtdLink** 的前端源码工程（源码重建第一阶段：工程骨架与构建配置）。

> 状态：骨架已搭好并用临时 stub 验证过构建管线。**业务 `.vue` 组件由另一位专人反推，与本骨架共用同一本地目录**（`~/workspace/mpttdlink-rebuild/frontend/`）：截至 2026-12-10 14:40，`src/AppPage.vue`、`src/Config.vue`、`src/components/` 全部 7 个组件、`src/api/client.js`、`src/utils/helpers.js`、`src/styles/theme.css` 已全部到位。真实组件构建已试跑（见“验证记录”）：因 `GapfillCard.vue:783` 一处反推笔误导致构建失败，该行修正后其余全部通过；修正属于组件作者，骨架不代改。本次同步到 NAS 的只是骨架文件（见“同步范围”），反推组件由其作者另行同步。

## 技术栈

| 依赖 | 版本 | 说明 |
| --- | --- | --- |
| Vue | ^3.5.0 | 联邦共享单例，宿主提供，不打包 |
| Vuetify | ^3.10.0 | 联邦共享单例，宿主提供，不打包；本地仅用于开发预览与组件编写 |
| Vite | ^5.4.0 | 构建工具 |
| @vitejs/plugin-vue | ^5.2.0 | SFC 编译 |
| @originjs/vite-plugin-federation | ^1.4.1 | Module Federation（与原产物同款插件；原 remoteEntry.js 的 `dynamicLoadingCss` / `__federation_import` / `__federation_fn_import-*.js` 结构即出自它） |
| @mdi/font | ^7.4.0 | 仅开发预览用（见 main.js 注释）；不打包进 remote |

版本选择说明：

- 联邦插件选 `@originjs/vite-plugin-federation` 而不用 `@module-federation/vite`，因为原产物的 remoteEntry.js / expose 文件 / fn_import 文件结构与 @originjs 1.x 的生成物逐项对得上（`css__MpTtdLink__` key、空 `moduleMap`、顶层 await 的 expose 文件）。
- Vuetify 用 3.x 而不用最新的 4.x：宿主 MoviePilot 提供的是 Vuetify 3，remote 不打包 Vuetify，本地版本只影响开发预览与组件编写；用 3.x 避免组件作者用到宿主没有的 4.x 新 API。**宿主实际 Vuetify/Vue 版本尚未核实**，验收时须确认宿主提供 Vue 3.x 与 Vuetify 3.x（remote 无本地 fallback，宿主缺了会在运行时报错）。
- Vite 5（不用 6/7/8）：@originjs 1.4.1 在 Vite 5 上已验证跑通；Vite 6 未测，不冒充可用。

## 目录

```
frontend/
├── package.json          依赖与 scripts（dev / build / preview）
├── vite.config.js        联邦配置（name / exposes / shared / 输出布局）
├── index.html            调试图入口（仅本地开发）
├── jsconfig.json         @/* → src/* 别名
├── .gitignore            node_modules / dist / *.local
├── README.md             本文件
└── src/
    ├── main.js           调试图入口：createApp(AppPage, {api:{}, pluginId:'MpTtdLink'}).use(vuetify).mount('#app')
    ├── AppPage.vue       ✅ 反推专人已补（不在本次骨架同步范围内）
    ├── Page.vue          联邦入口薄 wrapper（骨架自带，见文件头注释）
    ├── Config.vue        ✅ 反推专人已补（与骨架共用目录，不在本次骨架同步范围内）
    ├── components/       ✅ 反推专人已补 7 个组件（不在本次骨架同步范围内）
    ├── api/              ✅ 反推专人已补 client.js（不在本次骨架同步范围内）
    ├── utils/            ✅ 反推专人已补 helpers.js（不在本次骨架同步范围内）
    └── styles/           ✅ 反推专人已补 theme.css（不在本次骨架同步范围内；目前未被任何文件 import，AppPage.vue 到位时须确认是否由它引入）
```

### 同步范围（骨架 → NAS）

本次骨架搭建同步到 NAS `/volume2/docker/源码库/mpttdlink/frontend/` 的只有骨架文件：`package.json`、`package-lock.json`、`vite.config.js`、`index.html`、`jsconfig.json`、`.gitignore`、`README.md`、`src/main.js`、`src/Page.vue`、`src/*/.gitkeep`。**不同步** `node_modules/`、`dist/`（`.gitignore` 已排除）；**不同步**反推专人的组件文件（`AppPage.vue`、`Config.vue`、`components/*.vue`、`api/client.js`、`utils/helpers.js`、`styles/theme.css`），由其作者完成时另行同步，避免同步到一半的版本。

## 联邦配置（vite.config.js）

- **name**: `MpTtdLink`（与原 remoteEntry.js 的 `css__MpTtdLink__` key 一致）
- **filename**: `remoteEntry.js`
- **exposes**:
  - `./AppPage` → `./src/AppPage.vue`
  - `./Page` → `./src/Page.vue`（薄 wrapper，转 props 给 AppPage；不要直接指到 AppPage.vue——@originjs 1.4.1 在两个 expose 同指一源文件时，remoteEntry.js 里 `./Page` 的 import 路径会残留未替换占位符 `${__federation_expose_./Page}`，实测已证实；原产物同样用独立 wrapper 文件）
  - `./Config` → `./src/Config.vue`
- **shared**: `vue`、`vuetify`，均为 `{ singleton: true, import: false, generate: false }`（只用宿主的，不打包本地副本、不写 moduleMap；与原产物 `__federation_fn_import-*.js` 里 `moduleMap = {}` 且 dist 里无 `__federation_shared_*.js` 一致）
- **输出**：`outDir: 'dist/assets'` + `assetsDir: ''`，产物全部平铺在 `dist/assets/`（remoteEntry.js 也在其中），与 MP 插件 `get_render_mode` 返回的 `("vue", "dist/assets")` 对齐
- **target**: `esnext`（remoteEntry.js 的 `import.meta.url` 须保留；联邦 expose 文件含顶层 await）
- **minify / cssMinify**: 均为 `false`——原产物未压缩（chunk 与 CSS 均保留完整格式与中文注释，“产物即源码”维护方式依赖这一点）；新构建同样关闭压缩，产物大小与可读性与原产物可比，也便于验收做行为等价核对

### 原产物里确认的组件接口（反推组件时照此实现）

- **AppPage** props：`api: Object = {}`、`pluginId: String = 'MpTtdLink'`、`sourcePluginId: String = ''`、`navKey: String = ''`
- **Page**（原 wrapper）props：`api`、`pluginId`、`sourcePluginId`（无 navKey）
- **Config** props：`initialConfig: Object = {}`、`api`、`pluginId`、`sourcePluginId`；emits：`save` / `close` / `switch`
- **Vuetify 组件**（原产物以 kebab-case 运行时解析，来自宿主全局注册）：v-icon、v-chip、v-spacer、v-card、v-card-title、v-card-text、v-card-actions、v-btn、v-table、v-alert、v-row、v-col、v-tooltip、v-text-field、v-progress-linear、v-progress-circular、v-divider、v-switch、v-select
- **图标**：`mdi-` 前缀（mdi-history、mdi-refresh、mdi-magnify、mdi-check-circle-outline 等 40+ 个）；Vuetify 图标集配置为默认 `mdi`（main.js 里显式写出，与原产物 `createVuetify()` 无参行为一致）
- **样式约定**：组件内用 CSS 变量 `--mpt-*`（如 `--mpt-w-0028` 背景、`--mpt-text-1b` 文字色）与 Vuetify 主题变量 `--v-theme-primary`；原产物 CSS 只有组件 scoped 样式（26KB），Vuetify 框架样式由宿主提供

## 构建与部署

```bash
npm install
npm run build        # 产物输出到 dist/assets/（remoteEntry.js + expose + chunk + CSS，全为 content-hash 文件名）
```

**手动 vXXX 版本化命名已退役**：旧方案靠改文件名后缀（v221→v252）破缓存，每次升级必须整套新建 chunk + expose + CSS + remoteEntry，2.3.43 曾因此漏文件导致“组件加载错误”。新方案用 Vite 默认 content-hash 文件名，内容一变文件名即变，天然破缓存；remoteEntry.js 内容变化也会改变 MP 服务端的 bundle_hash（sha256(remoteEntry.js)[:12]）。部署时不再手工改名，只需把 `dist/assets/` 同步到四处并校验 md5。

部署四处（沿用现有流程，见源码库 `scripts/deploy.sh`，本次骨架搭建不部署、不重启 MP）：

1. 源码库 `dist/assets/`
2. 宿主插件根 `dist/assets/`（`/volume2/docker/moviepilot/config/local-plugins/MpTtdLink/plugins.v3/mpttdlink/dist/assets/`）
3. 宿主 `frontend/assets/`
4. 容器内 `dist/assets/`（`/app/app/plugins/mpttdlink/dist/assets/`，须 `docker cp`）

## 本地开发

```bash
npm run dev          # 调试图：http://localhost:5173，独立挂载 AppPage
```

注意：调试图的 Vuetify 样式由宿主提供，本地 dev 预览无宿主样式、仅结构可用；如需带样式预览，可临时在本地 `src/main.js` 加 `import 'vuetify/styles'` 与 `import '@mdi/font/css/materialdesignicons.css'`，构建/提交前去掉（原产物 dist 里没有 Vuetify 框架 CSS）。

## 验证记录（骨架阶段，2026-12-10）

- `npm install`：通过（见汇报里的实际解析版本）
- `vite.config.js` 加载：通过（node 直接 import 配置，插件可加载）
- stub 构建：用临时最小 stub `AppPage.vue` / `Config.vue` 跑通 `vite build`，产物结构与原产物逐项对上（remoteEntry.js 三项 moduleMap、`__federation_expose_*.js`、`__federation_fn_import-*.js` 且 moduleMap 为空、无 `__federation_shared_*.js`、index 入口 `importShared('vue')` + `importShared('vuetify')`、expose chunk 不含 vuetify 代码）；**stub 只存在于 /tmp 临时目录，从未进工程，已删除**，工程里不留假组件。构建中发现并修复两处：① `./Page` 不能直指 `AppPage.vue`（@originjs 1.4.1 会留下未替换占位符，见 vite.config.js 注释），改回原产物同款 `src/Page.vue` 薄 wrapper；② shared 须加 `generate: false` 才会不产生本地共享 chunk（缺省会多出 `__federation_shared_vue/vuetify-*.js`，原产物没有）
- 真实组件构建（2026-12-10 14:40，骨架验收前试跑，非正式验收）：**直接跑失败**，唯一原因是 `src/components/GapfillCard.vue:783` 反推笔误——`m = msg.match(/]{2,30}字幕组)】/)` 缺了正则开头，Rollup 解析报 `Invalid regular expression: /]{2,30}字幕组)】/: Unmatched ')'`；备份原文（v252 chunk 第 3688 行）是 `m = msg.match(/【([^】]{2,30}字幕组)】/);`。**该行是组件作者的反推内容，骨架不代改**，待作者修正后由验收专人重跑。为确认其余部分无问题，在 /tmp 副本里只改这一行后重建：**通过**，产物与原产物高度一致——`__federation_fn_import-JrT3xvdd.js` 与原产物同名同大小（13.71 kB，content-hash 相同即内容逐字节相同）、remoteEntry.js 3.96 kB（原 3.91 kB）、AppPage chunk 349.61 kB（原 359.00 kB）、Config 19.78 kB（原 23.46 kB）、AppPage CSS 16.12 kB（原 26.29 kB，见未解决第 2 条）；expose chunk 均不含 vuetify 代码；三项 expose 路径真实；fn_import moduleMap 为空。另有一次偶发 esbuild 服务报错（同输入重跑即通过，此后连续 3 次成功），暂判为偶发，未复现。
- 完整构建：待组件作者修正上述笔误后，由验收专人用真实组件正式跑，本骨架不代称“构建通过”

## 未解决 / 待验收确认

1. **GapfillCard.vue:783 正则笔误（阻塞真实构建）**：`m = msg.match(/]{2,30}字幕组)】/)` 缺正则开头，应为备份原文 `m = msg.match(/【([^】]{2,30}字幕组)】/);`。组件作者修正。
2. **`src/styles/theme.css` 目前未被任何文件 import**：它定义 `:root` 下全部 `--mpt-*` 设计令牌（头注释称“由 main.js / 联邦入口全局引入一次”），但 AppPage.vue 与 main.js 均未引入；实测重建的 AppPage CSS 16.12 kB（原 26.29 kB），无 `:root` 定义，只有 `var(--mpt-*)` 引用。注意：main.js 里 import 也无用——main.js 只进调试入口 `index-*.js`，宿主加载 remote 时不走它；令牌须进 expose 图（由 `AppPage.vue` 或其 import 链引入）才会出现在 remote 加载的 AppPage CSS 里。由组件作者/验收决定引入位置。
3. 宿主 MoviePilot 实际提供的 Vue / Vuetify 版本未核实（remote 无本地 fallback；若宿主 Vue 不是 3.x 或缺 Vuetify，运行时 importShared 报错）。
4. 重建产物与原产物大小仍有差距（Config 19.78 vs 23.46 kB、AppPage CSS 16.12 vs 26.29 kB），除第 2 条的令牌缺失外，其余差额待验收做行为等价核对时确认是否缺内容。
5. 未测 Vite 6 + @originjs 1.4.1；未测 `vite preview` 之外的生产服务方式。
6. `src/api/` 的 createApi 细节（超时/重试/unwrap 信封）以原产物为准，待组件反推时一并还原。
