# MpTtdLink 前端源码重建 — 第二阶段优化记录（OPTIMIZATION.md）

> 日期：2026-12-10。范围：只优化重建出的 `.vue` 源码（`frontend/src/`），不改编译产物、不动线上 2.3.54/v252、不动 `backup-2.3.54`、不重启 moviepilot-v3、不调任何写接口、不部署、不改线上版本。
> 本文件由第二阶段优化专人编写；REBUILD.md 未动（另一位专人并行改后端年份过滤也在写 REBUILD.md，为避免冲突，本清单由协调员事后合并进 REBUILD.md）。
> 优化前基准：本地与 NAS 源码 md5 一致（RecordsCard.vue 747 行、`79c6317c…`，B-1 修复后状态）。

## 0. 结论

- **构建：通过。** 本地 `npm run build` 通过（vite 5.4.21，2.68s，86 modules）。
- **等价核对：通过（有 3 处已解释的预期变化，见 §7）。** 关键函数、中文文案、CSS 规则（RecordsCard 相关 diff 仍为零）、产物结构均已复验；`__federation_fn_import` 与备份逐字节相同（md5 `a900e956…`）。
- **优化 5 项全部完成；bug 修复 1 处完成；未改动项 T-1 / T-2 按要求保留。**
- **未做浏览器实测**（与第一阶段相同原因：云端浏览器打不开内网 MP，且本次不部署）。切流前仍需宿主环境实测（见 §8）。

## 1. 合并 packTtdPoints 三函数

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

## 2. 统一按钮颜色逻辑

**改了什么**（`src/components/GapfillCard.vue`）：

- 新增共用 helper `choiceBtnProps(current, target, width)`，返回 `{ color, variant, style }`：
  选中（`current === target`）→ `color: 'primary'`、`variant: 'tonal'`、`style: { ...SEL_ON_STYLE, width }`；
  未选中 → `color: 'var(--mpt-text-1b)'`、`variant: 'text'`、`style: { width }`。
- 单行 3 个按钮（`choiceOf(entry.row)`）与包行 3 个按钮（`groupChoice(entry.rows)`）的 `:color` / `:variant` / `:style` 三元全部改为 `v-bind="choiceBtnProps(…, 'mp'/'ttd'/'skip', '96px'/'60px')"` 展开；其余属性（`:disabled`、`:title`、`@click.stop`）未动。

**为什么**：原来两处各写一套三元（6 组共 18 个内联表达式），改一处易漏另一处；与第 1 项是同一类分裂问题。

**改前/改后行为一致**：`groupChoice` 返回 `null`（包内选择不一致）时，`null === 'mp'` 为 `false`，按未选中算，与改前 `groupChoice(...) === 'mp'` 为 `false` 的行为一致；其余 `current` 取值（`'mp'` / `'ttd'` / `'skip'`）下 helper 返回值与旧三元逐项相同。

**怎么验证**：同一差分测试脚本：`current ∈ {mp, ttd, skip, null} × target ∈ {mp, ttd, skip} × width ∈ {96px, 60px}` 共 24 组，helper 返回对象与旧三元逐字节（JSON）比对，**24/24 通过**；构建产物核对：6 处调用均编译为 `_mergeProps({ size: "small" }, …, choiceBtnProps(…), { disabled: … })`，即 helper 的 `color` / `variant` / `style` 正确并入 `v-btn` props，`disabled` / `title` / 点击处理未受影响。

**验证结果**：24/24 通过；产物里 `choiceBtnProps` 定义 1 处、调用 6 处。

## 3. 清掉快速连打补丁留下的重复代码与死代码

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

## 4. tooltip 的 patchFlag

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

## 5. 其余发现的重复、绕路写法

本次除上述 4 项外，未再发现可安全清理的重复/绕路写法。以下两处看过、**决定不动**（不确定的不硬改）：

- `GapfillCard` 模板里 `dominantMp(entry.rows)` / `metaLineChildren(entry.row)` 每行多次求值：是重复计算（性能），不是行为重复；改成 computed 缓存要动模板结构，收益小、风险不明，**不动**。
- `needPts` / `sumMpRes` / `sumTtdRes` 三个 computed 各自循环去重求和：结构相似但求和口径不同（TTD 按链接键去重计积分、MP 按包键去重计资源数与体积），不是同一逻辑，**不合并**。

## 6. Bug 修复（单列，不是优化）

**`GapfillCard.vue` `researchRow` 的 `err.value`（REBUILD.md §8 第 20 项 / MAP.md §7 第 1 项）**

- **改前**：`researchRow` 的 `catch (e)` 里写 `err.value = String(e && e.message || e)`，但整个 setup 里从未定义 `err`（全文件唯一一处）。仅在双次 `/gapfill_collect` 的 catch 路径触发：先抛 `ReferenceError`（`err` 未定义），用户看不到失败原因。
- **改后**：改为 `notice.value = { type: 'error', text: String(e && e.message || e) }`。
- **为什么选 notice 而不是定义 `err` ref**：两者都是一行改动；定义 `err` ref 会留一个只写不读的死 ref（与第 3 项清理方向相反），且错误仍对用户不可见；改用 `notice` 与本文件 `setChoice` / `execute` / `clearAll` 的 catch 完全一致（同一 `v-alert` 展示），失败原因直接显示给用户。验收建议的两个选项中选了改动最小且呈现一致的这一个。
- **改前/改后行为**：成功路径（两次 `/gapfill_collect` + `load()`）完全未动；失败路径改前抛 `ReferenceError`（未处理 rejection、无提示），改后在页面顶部显示错误 `notice`。
- **验证**：构建通过；构建产物里 `researchRow` 的 catch 为 `notice.value = { type: 'error', … }`，`err.value` 的代码引用 0 处（仅剩注释里对原句的说明）；其余 catch 块未动。

## 7. 等价核对（优化后重建 vs 备份 v252）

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

## 8. 未改动项（留给 parent 决定）

- **T-1**：`AppPage` flowCard 步骤卡片多一个 `flex:1`（`AppPage.vue` 内 `TODO-verify` 注释仍在），**未动**，需移动端实测截图核对。
- **T-2**：KpiBox `pct` 残留（“在追已播进度”卡不传 `:pct`），**未动**，照原样不传。
- **T-3**：运行时实测未做（云端浏览器打不开内网 MP，且本次不部署）。切流前需在宿主环境实测：页面加载、快照、候选表（重点：包行积分四态、MP/TTD/跳过按钮选中态）、悬浮窗、执行补全全链路。
- **REBUILD.md 未动**（见文件头；由协调员合并）。

## 9. 改动文件清单（本地与 NAS 已同步，md5 一致）

| 文件 | 行数 | md5 |
|---|---|---|
| `src/components/GapfillCard.vue` | 1249（优化前 1272） | `173f0278…` |
| `src/AppPage.vue` | 1385（优化前 1401） | `5b38749e…` |
| `src/components/LogCard.vue` | 221（优化前 227） | `70b71715…` |
| `src/Config.vue` | 292（优化前 291） | `8af8f1e5…` |
| `src/MAP.md` | 226（行数不变，内容已同步更新） | `ccdd1f30…` |
| `OPTIMIZATION.md`（本文件，`frontend/` 下） | — | — |

未动：`src/components/RecordsCard.vue`（747 行、`79c6317c…`，B-1 修复状态保持）、`backup-2.3.54`、线上宿主/容器、moviepilot-v3（未重启）、任何写接口（未调用）。
