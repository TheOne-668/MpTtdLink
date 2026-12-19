<!-- AppPage —— 反推自备份 v252（AppPage.vue_vue_type_style_index_0_lang-v252.js:4929-6530）。
     联邦暴露 ./AppPage 与 ./Page 都指本组件。无 scopeId（样式为全局，见下方非 scoped <style>）。
     推断还原点（见 MAP.md）：
     1. “在追已播进度”KpiBox：备份 render 的动态 prop 清单含 "pct"，但 props 对象里实际没有传 pct
        （只传了 label/value/sub），故运行时该卡无进度条。2.4.26（U-S1）已补传 :pct="actPct"，与详情页同款卡一致。
     2. 联动规则 <details> 里的 <style>.flow-desk/.flow-mob</style> 元素：备份 render 直接输出一个
        <style> 元素；SFC 模板内嵌 <style> 元素不可靠，此处把这两条规则移到下方全局 <style>，
        渲染效果相同（本就是全局规则）。
     3. richSpans / flowCard / flowStepCard / flowGridAligned 在备份里是 render 内用
        createElementVNode 写的渲染辅助函数；此处用 h()/createElementVNode 在 setup 内实现，
        经 VNodes 组件（props.nodes → 返回该数组）在模板里渲染，效果一致。
     4. RecordsCard 只收到 snapshot 与 on-show，不传 api（2.4.26 已删其 onMounted 拉取）。
     5. 备份里 _hoisted_25 不存在（编号跳号，编译器产物常态），无遗漏。 -->
<template>
  <div class="mpttd-page">
    <v-card class="mb-4 plugin-card">
      <div class="site-header">
        <div class="d-flex flex-wrap align-center ga-3">
          <div class="d-flex align-center justify-center rounded-lg site-logo">
            <v-icon size="20" style="color: var(--mpt-gold)">mdi-television-play</v-icon>
          </div>
          <div>
            <div class="d-flex align-center ga-2">
              <span style="font-size: 17px; font-weight: 700; color: var(--mpt-text-1); letter-spacing: 0.01em">MP-TTD联动控制台</span>
              <span v-if="pluginVersion" class="version-badge">v{{ pluginVersion }}</span>
            </div>
            <div class="d-flex flex-wrap align-center ga-2 mt-1">
              <span style="font-size: 12px; color: var(--mpt-text-3)">MpTtdLink 插件（MP-TTD联动）× ttd-toolbox（MP-TTD联动工具箱）</span>
              <span v-if="snapshot" class="hdr-badge" :style="{ color: hdrDotColor }">
                <span class="hdr-dot" :style="{ background: hdrDotColor }"></span>
                {{ connVal }}
              </span>
              <span v-if="snapshot" style="font-size: 12px; color: var(--mpt-text-4)">截至 {{ genDateTime }}</span>
            </div>
          </div>
        </div>
        <div class="d-flex flex-wrap align-center" style="gap: 8px">
          <span class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-lan-connect" :loading="busy.test" @click="doTestConnection">测试连接</v-btn>
            <v-tooltip activator="parent" text="测一下到 MP、TTD、Emby、115 这些服务的连接通不通。" />
          </span>
          <template v-if="washConfirmPending">
            <v-btn size="small" variant="elevated" color="success" rounded="lg" class="text-no-wrap" prepend-icon="mdi-auto-fix" style="background: #16a34a; color: #fff; font-weight: 700" :loading="busy.wash" @click="doWash">确认洗版</v-btn>
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" @click="doCancelWashConfirm">取消</v-btn>
          </template>
          <span v-else class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-auto-fix" :loading="busy.wash" @click="doWash">一键洗版</v-btn>
            <v-tooltip activator="parent" text="扫描 Emby 全库已有资源，找出优先级明确更高的升级候选，逐剧确认后执行；扣积分资源会标明积分。" />
          </span>
          <template v-if="gapfillConfirmPending">
            <v-btn size="small" variant="elevated" color="warning" rounded="lg" class="text-no-wrap" prepend-icon="mdi-playlist-check" :loading="busy.gapfill" @click="doGapfillCollect">确认补全</v-btn>
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" @click="doCancelGapfill">取消</v-btn>
          </template>
          <span v-else class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-playlist-plus" :loading="busy.gapfill" @click="doGapfillCollect">一键补全</v-btn>
            <v-tooltip activator="parent" text="统计全部已播缺集，按剧搜 MP 与 TTD 各出一个最优方案，逐剧二选一确认后执行。" />
          </span>
          <span class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-scale-balance" :loading="busy.reconcile" @click="doReconcile">全量对账</v-btn>
            <v-tooltip activator="parent" text="补齐 MP 订阅与 TTD 的联动映射并回写一轮已入库记录；平时 24 小时自动跑一次，点这个手动立即跑一次。" />
          </span>
          <span class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-check-all" :loading="busy.confirm" @click="doConfirmTransferred">立即回写</v-btn>
            <v-tooltip activator="parent" text="双向回写已入库记录：MP 入库的告诉 TTD、TTD 入库的告诉 MP，避免重复下载/转存和主动订阅重复扣积分。" />
          </span>
          <span class="d-inline-flex">
            <v-btn size="small" variant="outlined" rounded="lg" class="text-no-wrap" prepend-icon="mdi-refresh" :loading="busy.refresh" @click="doRefreshSnapshot">刷新快照</v-btn>
            <v-tooltip activator="parent" text="重新算一遍显示快照（约 10–30 秒），让数字、状态、记录更新到最新。" />
          </span>
        </div>
      </div>
      <!-- 2.4.52（老板 22:56）：双作业状态栏，洗版与补全同时进行时上下两栏都显示。2.4.92：左右 20px 内边距与卡片内容对齐。 -->
      <div v-if="runningProgresses.length" style="padding: 12px 20px 0">
        <v-card v-for="rp in runningProgresses" :key="'901-' + rp.action" class="mb-3 pa-3" variant="outlined">
          <div class="d-flex justify-space-between align-center mb-2">
            <span :style="`font-size: 13px; font-weight: 700; color: ${rp.paused ? 'var(--mpt-orange)' : 'var(--mpt-green)'}`">{{ rp.title }}</span>
            <span class="d-flex align-center ga-2">
              <v-btn v-if="['一键洗版', '自动扫库', '一键补全缺集'].includes(rp.action)" size="small" variant="outlined" rounded="lg" :color="rp.paused ? 'success' : 'warning'" :prepend-icon="rp.paused ? 'mdi-play' : 'mdi-pause'" @click="togglePause(rp)">{{ rp.paused ? '继续' : '暂停' }}</v-btn>
              <span :style="`font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; color: ${rp.paused ? 'var(--mpt-orange)' : 'var(--mpt-green)'}`">{{ rp.total > 0 ? rp.current + '/' + rp.total + '（' + rp.pct + '%）' : '进行中' }}</span>
            </span>
          </div>
          <v-progress-linear :model-value="rp.pct" :indeterminate="rp.total <= 0" :color="rp.paused ? 'warning' : 'success'" height="8" rounded striped />
          <div class="text-caption text-medium-emphasis mt-2">{{ rp.msg }}</div>
        </v-card>
      </div>
      <!-- 2.4.70：无快照时操作失败提示也要可见（此前 notice 只在有快照时渲染）。 -->
      <div v-if="!snapshot && notice" style="padding: 16px 20px 0">
        <v-alert :type="notice.state === 'running' ? 'info' : (notice.state === 'warning' ? 'warning' : (notice.ok ? 'success' : 'error'))" variant="elevated" density="compact" closable class="mb-3" @click:close="notice = null">{{ notice.text }}</v-alert>
      </div>
      <div v-if="snapshot && !selectedSid" style="padding: 16px 20px">
        <v-alert v-if="notice" :type="notice.state === 'running' ? 'info' : (notice.state === 'warning' ? 'warning' : (notice.ok ? 'success' : 'error'))" variant="elevated" density="compact" closable class="mb-3" @click:close="notice = null">{{ notice.text }}<template v-if="notice.state === 'running'" #append><v-btn size="small" variant="text" :prepend-icon="candidatesExpanded ? 'mdi-chevron-up' : 'mdi-chevron-down'" @click.stop="toggleCandidates">{{ candidatesExpanded ? '收起查看' : '展开查看' }}</v-btn></template></v-alert>
        <v-row>
          <v-col cols="6" sm="6" md="3">
            <KpiBox label="在追已播缺集（R 总体）" :value="`${actMissEps} 集`" :sub="missSub" :accent="actMissEps ? 'rgb(var(--v-theme-warning))' : null" :val-color="actMissEps ? 'var(--mpt-gold)' : 'var(--mpt-green)'" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <KpiBox label="在追已播进度（R 总体）" :value="`${actPct}%`" :sub="`在追已入库 ${actHaveEps} / 已播 ${actRangeEps} 集`" :pct="actPct" :accent="actPct >= 100 ? 'var(--mpt-green)' : 'rgb(var(--v-theme-primary))'" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <KpiBox label="联动与监控（全部订阅）" :value="`${monEn}/${monTot} 监控`" :sub="`过期 ${overdueN} 条 · 未联动 ${unlN} 部`" :accent="overdueN === 0 ? null : 'rgb(var(--v-theme-warning))'" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <KpiBox label="今日动态（全部订阅）" :value="`今日整理 ${orgToday} 集`" :sub="`今日转存 ${trToday} 集 · 今日回写 ${wbRounds} 轮（${wbWritten} 集）`" />
          </v-col>
        </v-row>
        <v-row class="mt-2">
          <v-col cols="6" sm="6" md="3">
            <StatusTile icon="mdi-star-circle-outline" label="积分总数" :value="ptsVal" :sub="`HDHive / Re0 余额 · 截至 ${genDateTime}`" val-color="var(--mpt-text-1)" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <StatusTile icon="mdi-fire" label="今日消耗积分" :value="`${todaySpent} 分`" :sub="`日限 ${Number(quickCfg.daily_points_cap) || 100} 分（TTD + 选片）`" :val-color="todaySpent >= (Number(quickCfg.daily_points_cap) || 100) * 0.8 ? 'var(--mpt-orange)' : 'var(--mpt-text-1)'" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <StatusTile :icon="chkIcon" label="今日赚取积分" :value="chkVal" :sub="chkSub" :accent="checkedIn === true ? null : 'var(--mpt-gold)'" :val-color="checkedIn === true ? 'var(--mpt-text-1)' : checkedIn === false ? 'var(--mpt-gold)' : 'var(--mpt-text-3)'" />
          </v-col>
          <v-col cols="6" sm="6" md="3">
            <StatusTile :icon="connIcon" label="连接状态" :value="connVal" :sub="connSub" :sub-html="connSubHtml" :sub-title="connSubFull" :accent="(ttdLiveOk && embyOk) ? null : connAccent" :val-color="connAccent" />
          </v-col>
        </v-row>
        <v-alert v-if="snapshotWarn" :type="snapshot.partial || snapshot.ok === true ? 'warning' : 'error'" variant="tonal" density="compact" class="mt-2">{{ snapshotWarn }}</v-alert>
        <div class="d-flex align-center ga-2 mt-3 px-3 py-2 rounded-lg last-status-row">
          <v-icon size="small" style="color: var(--mpt-text-3)">mdi-history</v-icon>
          <span class="text-body-2 text-medium-emphasis" style="line-height: 1.5">最近一次回写：{{ snapshot.last_status || '—' }}</span>
        </div>
        <v-alert v-for="err in (snapshot.errors || []).slice(0, 2)" :key="err" type="warning" variant="tonal" density="compact" class="mt-2"> 快照异常：{{ err }}</v-alert>
      </div>
    </v-card>

    <v-card v-if="!snapshot && !loading" class="mb-4 plugin-card">
      <v-card-text class="pa-6 text-center">
        <div class="text-h6 font-weight-bold mb-2">{{ snapshotMissing ? '快照生成中' : snapshotLoadFailed ? '快照加载失败' : '快照接口待后端补齐' }}</div>
        <div class="text-body-2 text-medium-emphasis mb-4">{{ snapshotMissing ? '显示快照尚未生成，点手动生成一次（约 10–30 秒），或稍后重新打开本页。' : snapshotLoadFailed ? '快照请求失败（网络超时或后端异常），点下方“刷新快照”重试，或稍后重新打开本页。' : 'Vue 前端需要后端提供 GET /snapshot 接口才能渲染页面主体（详见 BACKEND-CONTRACT.md）。' }}</div>
        <v-btn color="primary" variant="elevated" prepend-icon="mdi-refresh" :loading="busy.refresh" @click="doRefreshSnapshot">刷新快照</v-btn>
      </v-card-text>
    </v-card>

    <v-card v-if="loading" class="mb-4 plugin-card">
      <v-card-text class="pa-6 text-center">
        <v-progress-circular indeterminate color="primary" />
        <div class="text-body-2 text-medium-emphasis mt-3">正在加载联动数据…</div>
      </v-card-text>
    </v-card>

    <v-alert v-if="snapshot && selectedShow && notice" :type="notice.state === 'running' ? 'info' : (notice.state === 'warning' ? 'warning' : (notice.ok ? 'success' : 'error'))" variant="elevated" density="compact" closable class="mb-3" @click:close="notice = null">{{ notice.text }}<template v-if="notice.state === 'running'" #append><v-btn size="small" variant="text" :prepend-icon="candidatesExpanded ? 'mdi-chevron-up' : 'mdi-chevron-down'" @click.stop="toggleCandidates">{{ candidatesExpanded ? '收起查看' : '展开查看' }}</v-btn></template></v-alert>

    <ShowDetail v-if="snapshot && selectedShow" :show="selectedShow" :snapshot="snapshot" :api="mptApi" :on-back="goOverview" :on-notice="showNotice" :on-action-start="showActionStart" :on-refresh="pollSnapshotUntilFresh" :on-protect-change="onProtectChange" />

    <template v-if="snapshot && !selectedSid">
      <GapfillCard ref="gapfillCardRef" :api="apiProp" :plugin-id="pluginId" :today-spent="todaySpent" :daily-cap="Number(quickCfg.daily_points_cap) || 100" :snapshot="snapshot" :on-show="goDetail" />
      <WashCard ref="washCardRef" :api="apiProp" :plugin-id="pluginId" :today-spent="todaySpent" :daily-cap="Number(quickCfg.daily_points_cap) || 100" :wash-excludes="{ iso: quickCfg.wash_exclude_iso !== false, bdmv: quickCfg.wash_exclude_bdmv !== false, strm_no_info: !!quickCfg.wash_exclude_strm_no_info, wash_protect: quickCfg.wash_exclude_protect !== false, sensitive: quickCfg.wash_exclude_sensitive !== false }" :snapshot="snapshot" :on-show="goDetail" />
      <PosterWall :snapshot="snapshot" :api="mptApi" :on-show="goDetail" :on-notice="showNotice" :on-refresh="pollSnapshotUntilFresh" />
      <RecordsCard :snapshot="snapshot" :on-show="goDetail" />
      <v-row class="mb-4">
        <v-col cols="12" lg="6" class="d-flex align-stretch">
          <v-card class="plugin-card" style="flex: 1 1 auto; width: 100%; margin-bottom: 0">
            <v-card-title class="d-flex align-center">
              <v-icon size="18" class="mr-2 card-title-icon">mdi-cog-outline</v-icon>
              <span class="card-title-text">快捷配置</span>
              <span class="text-caption text-medium-emphasis ml-2">点选即改 · 立即生效 · 不重启</span>
            </v-card-title>
            <v-card-text>
              <v-table class="qc-vtable" hover density="compact" style="width: 100%; table-layout: fixed">
                <thead>
                  <tr>
                    <th class="text-start text-no-wrap" style="width: 104px; padding: 0 6px 0 20px">配置项</th>
                    <th class="text-start text-no-wrap" style="padding: 0 6px">可选项</th>
                    <th class="text-end text-no-wrap" style="width: 116px; padding: 0 20px 0 6px">说明</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">资源类型</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <span
                        v-for="pv in qcProviders"
                        :key="pv.key"
                        :class="pv.ok ? (pv.on ? 'qc-pill qc-pill--on' : 'qc-pill') : 'qc-pill qc-pill--off'"
                        :title="pv.ok ? (pv.on ? `已启用，点击弃用「${pv.label}」` : `未启用，点击启用「${pv.label}」`) : `TTD 未配置「${pv.label}」，无法启用`"
                        role="button"
                        :tabindex="pv.ok ? '0' : '-1'"
                        @click="toggleProvider(pv)"
                        @keydown="pv.ok && ($event.key === 'Enter' || $event.key === ' ') && ($event.preventDefault(), toggleProvider(pv))"
                      >{{ pv.ok ? pv.label : pv.label + '·未配置' }}</span>
                    </td>
                    <td class="qc-td-note" title="仅 TTD 已配置的网盘类型可选；未配置的置灰，网盘账号在 TTD 侧维护。">未配置置灰</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">单项积分上限</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <v-btn
                        v-for="v in [5, 10]"
                        :key="v"
                        size="x-small"
                        variant="outlined"
                        :class="Number(quickCfg.max_sel_points) === v ? 'qc-pill qc-pill--on' : 'qc-pill'"
                        :loading="qcSavingKey === 'max_sel_points'"
                        @click="saveQuickCfg({ max_sel_points: v }, `单项积分上限 ${v} 分`)"
                      >{{ v }} 分</v-btn>
                    </td>
                    <td class="qc-td-note" title="默认 10 分。单集所需积分超过上限时不转存，避免单项扣分过高。">默认 10 分 · 超限不转存</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">每日积分上限</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <v-btn
                        v-for="v in [100, 200, 500]"
                        :key="v"
                        size="x-small"
                        variant="outlined"
                        :class="Number(quickCfg.daily_points_cap) === v ? 'qc-pill qc-pill--on' : 'qc-pill'"
                        :loading="qcSavingKey === 'daily_points_cap'"
                        @click="saveQuickCfg({ daily_points_cap: v }, `每日积分上限 ${v} 分`)"
                      >{{ v }} 分</v-btn>
                    </td>
                    <td class="qc-td-note" title="默认 100 分。当日累计积分不超过此值；达到上限后不再解锁付费资源。">默认 100 分 · 当日不超限</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">整包兜底</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.pack_text_fallback ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'pack_text_fallback'" @click="saveQuickCfg({ pack_text_fallback: true }, '整包兜底 开')">开</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="!quickCfg.pack_text_fallback ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'pack_text_fallback'" @click="saveQuickCfg({ pack_text_fallback: false }, '整包兜底 关')">关</v-btn>
                    </td>
                    <td class="qc-td-note" title="默认开。资源没有明确集号时，按标题或备注文本匹配覆盖集数。">默认开 · 文本匹配</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">洗版自动扫库</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.auto_wash_scan ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'auto_wash_scan'" @click="saveQuickCfg({ auto_wash_scan: true }, '洗版自动扫库 开')">开</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="!quickCfg.auto_wash_scan ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'auto_wash_scan'" @click="saveQuickCfg({ auto_wash_scan: false }, '洗版自动扫库 关')">关</v-btn>
                    </td>
                    <td class="qc-td-note" title="默认开。静默时每月扫一轮，只生成洗版候选，不自动执行、不花积分。">默认开 · 静默月扫</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">洗版排除</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.wash_exclude_iso !== false ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'wash_exclude_iso'" title="点亮=排除：现有文件为 ISO 的资源全部列表显示、默认跳过，候选表筛选 ISO 可见" @click="saveQuickCfg({ wash_exclude_iso: quickCfg.wash_exclude_iso === false }, quickCfg.wash_exclude_iso === false ? '洗版排除ISO 开' : '洗版排除ISO 关')">ISO</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.wash_exclude_bdmv !== false ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'wash_exclude_bdmv'" title="点亮=排除：原盘 BDMV 全部列表显示、默认跳过，候选表筛选原盘可见" @click="saveQuickCfg({ wash_exclude_bdmv: quickCfg.wash_exclude_bdmv === false }, quickCfg.wash_exclude_bdmv === false ? '洗版排除原盘 开' : '洗版排除原盘 关')">原盘</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.wash_exclude_sensitive !== false ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'wash_exclude_sensitive'" title="点亮=排除：情色纳入扫描产候选，全部列表显示、默认跳过，候选表筛选情色可见" @click="saveQuickCfg({ wash_exclude_sensitive: quickCfg.wash_exclude_sensitive === false }, quickCfg.wash_exclude_sensitive === false ? '洗版排除情色 开' : '洗版排除情色 关')">情色</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.wash_exclude_protect !== false ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'wash_exclude_protect'" title="点亮=排除：点了洗版保护的资源全部列表显示、默认跳过，候选表筛选洗版保护可查看/取消" @click="saveQuickCfg({ wash_exclude_protect: quickCfg.wash_exclude_protect === false }, quickCfg.wash_exclude_protect === false ? '洗版排除洗版保护 开' : '洗版排除洗版保护 关')">洗版保护</v-btn>
                      <v-btn size="x-small" variant="outlined" :class="quickCfg.wash_exclude_strm_no_info ? 'qc-pill qc-pill--on' : 'qc-pill'" :loading="qcSavingKey === 'wash_exclude_strm_no_info'" title="点亮=排除：信息缺失的 STRM 全部列表显示、默认跳过，候选表筛选无信息STRM可见" @click="saveQuickCfg({ wash_exclude_strm_no_info: !quickCfg.wash_exclude_strm_no_info }, quickCfg.wash_exclude_strm_no_info ? '洗版排除无信息STRM 关' : '洗版排除无信息STRM 开')">无信息STRM</v-btn>
                    </td>
                    <td class="qc-td-note" :title="`点亮的类别默认隐藏且不执行洗版；候选表可按标签筛选查看。已保护 ${(snapshot && snapshot.wash_protected || []).length} 部。`">已保护 {{ (snapshot && snapshot.wash_protected || []).length }} 部</td>
                  </tr>
                  <tr>
                    <td class="qc-td-name" style="width: 104px; padding: 0 6px 0 20px">Re0 积分阈值</td>
                    <td class="qc-td-opts" style="padding: 0 6px">
                      <span :class="quickCfg.re0_threshold == null ? 'qc-pill qc-pill--off' : 'qc-pill qc-pill--ro'" title="来源：TTD 设置「REO 频道积分阈值」（TTD 设置项原名，REO 为原名拼写），存为环境变量 HDHIVE_MAX_Points。
本项仅读展示，修改请到 TTD 设置页；ttd-toolbox 的 Re0 gate（解锁门控）每轮实时读取。">{{ quickCfg.re0_threshold == null ? '读取失败' : quickCfg.re0_threshold + ' 分（TTD 侧）' }}</span>
                    </td>
                    <td class="qc-td-note" title="单条资源所需积分超过阈值时不解锁；阈值在 TTD 侧维护。">超限不解锁</td>
                  </tr>
                </tbody>
              </v-table>
              <div class="qc-note">网盘账号与 Re0 积分阈值均在 TTD 侧维护；其余高级参数（9 项）在插件配置页「高级参数」区。</div>
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="6" class="d-flex align-stretch">
          <v-card class="plugin-card" style="flex: 1 1 auto; width: 100%; margin-bottom: 0">
            <v-card-title class="d-flex align-center">
              <v-icon size="18" class="mr-2 card-title-icon">mdi-clock-outline</v-icon>
              <span class="card-title-text">后台任务</span>
              <v-spacer />
              <v-chip size="small" variant="tonal">点 ▶ 立即触发</v-chip>
            </v-card-title>
            <v-card-text>
              <v-table v-if="progressLoaded" hover density="compact" style="width: 100%; table-layout: fixed">
                <thead>
                  <tr>
                    <th class="text-start text-no-wrap" style="width: 20%; padding: 0 6px 0 26px">任务</th>
                    <th class="text-center text-no-wrap" style="width: 12%; padding: 0 6px">周期</th>
                    <th class="text-center text-no-wrap" style="width: 12%; padding: 0 6px">状态</th>
                    <th class="text-center text-no-wrap" style="width: 16%; padding: 0 6px">上次运行</th>
                    <th class="text-center text-no-wrap" style="width: 16%; padding: 0 6px">下次运行</th>
                    <th class="text-center text-no-wrap" style="width: 24%; padding: 0 6px">操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="t in bgTasks" :key="t.id">
                    <td class="font-weight-medium text-no-wrap" style="width: 20%; padding: 0 6px 0 26px">{{ t.name }}</td>
                    <td class="text-center text-no-wrap text-medium-emphasis" style="width: 12%; padding: 0 6px">{{ t.cycle }}</td>
                    <td :class="bgStatus(t.id).cls" :title="bgStatus(t.id).err" style="width: 12%; padding: 0 6px">{{ bgStatus(t.id).text }}</td>
                    <td class="text-center text-no-wrap" style="width: 16%; padding: 0 6px">{{ bgLast(t) }}</td>
                    <td class="text-center text-no-wrap text-medium-emphasis" style="width: 16%; padding: 0 6px">{{ bgNext(t) }}</td>
                    <td class="text-center text-no-wrap" style="width: 24%; padding: 0 6px">
                      <v-btn size="small" density="compact" variant="outlined" color="primary" :loading="busy['bg_' + t.id]" :disabled="busy['bg_' + t.id]" @click="runBgTask(t)">▶ {{ t.btn }}</v-btn>
                    </td>
                  </tr>
                </tbody>
              </v-table>
              <v-alert v-else type="warning" variant="tonal" density="compact"> 后台任务状态加载失败，请刷新页面重试；仍可点 ▶ 立即触发，状态列暂不可用。 </v-alert>
              <div class="text-caption text-medium-emphasis mt-3">点 ▶ 立即触发一次；状态、上下次运行来自最近一次自动或手动执行。</div>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
      <v-card class="mb-4 plugin-card" style="margin-bottom: 84px">
        <v-card-title class="d-flex align-center">
          <v-icon size="18" class="mr-2 card-title-icon">mdi-information-outline</v-icon>
          <span class="card-title-text">联动规则速览</span>
        </v-card-title>
        <v-card-text>
          <details class="fold-box" @toggle="onRulesToggle">
            <summary class="fold-summary" style="font-size: 13.5px">{{ (rulesOpen ? ' ▾ 点击收起联动规则（共 ' : ' ▸ 点击展开查看联动规则（共 ') + ruleTotal + ' 条） ' }}</summary>
            <div style="width: 100%; padding: 12px 14px; border-top: 1px solid var(--mpt-w-006)">
              <v-row class="mb-4">
                <div class="flow-desk" style="width: 100%"><VNodes :nodes="[flowGridAligned()]" /></div>
                <div class="flow-mob" style="width: 100%"><VNodes :nodes="flowDiagrams.concat(extraFlowDiagrams).map((f) => flowCard(f))" /></div>
              </v-row>
              <div class="flow-desk">
                <v-row class="mb-4">
                  <VNodes :nodes="extraFlowDiagrams.map((f) => flowCard(f))" />
                </v-row>
              </div>
              <v-row>
                <v-col v-for="r in ruleItems" :key="r.title" cols="12" md="6">
                  <div class="pa-4 rounded-lg" style="height: 100%; background: var(--mpt-w-0025); border: 1px solid var(--mpt-w-007)">
                    <div class="d-flex align-center mb-2">
                      <v-icon size="small" class="mr-2" :style="{ color: r.accent, opacity: 0.9 }">{{ r.icon }}</v-icon>
                      <span style="font-size: 15px; font-weight: 600; color: var(--mpt-text-1b); letter-spacing: 0.01em">{{ r.title }}</span>
                    </div>
                    <div v-for="(p, pi) in r.pts" :key="pi" style="display: flex; line-height: 1.65; margin-bottom: 6px">
                      <span :style="{ color: r.accent, 'margin-right': '6px', 'flex-shrink': '0' }">·</span>
                      <div style="flex: 1; min-width: 0; color: var(--mpt-text-2); font-size: 13.5px"><VNodes :nodes="richSpans(p, r.accent)" /></div>
                    </div>
                  </div>
                </v-col>
              </v-row>
            </div>
          </details>
        </v-card-text>
      </v-card>
      <LogCard :api="apiProp" :plugin-id="pluginId" />
    </template>
  </div>
</template>

<script>
import './styles/theme.css' // 设计令牌（--mpt-*，:root 定义）：必须由联邦入口 AppPage.vue 直接引入。
// main.js 只进调试入口 index-*.js，宿主加载 remote 时不走它，在 main.js 里 import 无用；
// 不引这里，重建的 AppPage CSS 只有 var(--mpt-*) 引用、没有 :root 定义，令牌全部失效。
import { computed, createElementVNode, createTextVNode, defineComponent, h, onMounted, onUnmounted, ref, resolveComponent } from 'vue'
import { createApi } from './api/client.js'
import { todayCst, fmtCstDate, fmtCstHm } from './utils/helpers.js'
import KpiBox from './components/KpiBox.vue'
import StatusTile from './components/StatusTile.vue'
import PosterWall from './components/PosterWall.vue'
import RecordsCard from './components/RecordsCard.vue'
import ShowDetail from './components/ShowDetail.vue'
import GapfillCard from './components/GapfillCard.vue'
import WashCard from './components/WashCard.vue'
import LogCard from './components/LogCard.vue'
import VNodes from './components/VNodes.vue'

// 承载 richSpans / flowCard / flowGridAligned 的 VNode 数组输出（VNodes 见 ./components/VNodes.vue）。
export default defineComponent({
  name: 'AppPage',
  components: { KpiBox, StatusTile, PosterWall, RecordsCard, ShowDetail, GapfillCard, WashCard, LogCard, VNodes },
  props: {
    api: { type: Object, default: () => ({}) },
    pluginId: { type: String, default: 'MpTtdLink' },
    sourcePluginId: { type: String, default: '' }
  },
  setup(props) {
    const mptApi = createApi(props.api, props.pluginId)
    const apiProp = computed(() => props.api)
    const loading = ref(true)
    const snapshot = ref(null)
    const snapshotMissing = ref(false)
    const snapshotLoadFailed = ref(false)
    const pluginVersion = computed(() => String(snapshot.value?.version || ''))
    const progressInfo = ref(null)
    // 2.4.51（老板 22:35）：暂停/继续乐观锁——点继续后后端要等下一批 tick 才翻
    // running，期间轮询拿到的旧 paused 会把界面打回「继续」。锁定期内（15 秒）
    // 轮询结果保留目标状态，后端对齐或到期自动释放；双向一致。
    let pauseOptimistic = null
    function mergeProgress(p) {
      // 2.4.52：乐观锁按作业匹配，双栏时只锁点过的那一栏。
      if (pauseOptimistic && p) {
        const list = Array.isArray(p.action_progresses) ? p.action_progresses : (p.action_progress ? [p.action_progress] : [])
        const hit = list.find(x => String(x?.action || '') === pauseOptimistic.action)
        if (!hit || hit.status === pauseOptimistic.status || Date.now() > pauseOptimistic.until) {
          pauseOptimistic = null
        } else if (['running', 'paused'].includes(hit.status)) {
          const fix = x => String(x?.action || '') === pauseOptimistic.action ? { ...x, status: pauseOptimistic.status } : x
          return { ...p, action_progress: p.action_progress ? fix(p.action_progress) : p.action_progress, action_progresses: list.map(fix) }
        }
      }
      return p
    }
    const progressLoaded = ref(false)
    const notice = ref(null)
    const selectedSid = ref(null)
    // 折叠指示符（P2-26）：联动规则 <details> 展开时 summary 文字同步变 ▾。
    const rulesOpen = ref(false)
    function onRulesToggle(e) {
      rulesOpen.value = e.target.open
    }
    const gapfillConfirmUntil = ref(0)
    const washConfirmUntil = ref(0)
    const gapfillCardRef = ref(null)
    const washCardRef = ref(null)
    // 2.4.48（老板 20:58/20:59）：扫描/收集运行时提示条 X 左边「展开查看」，
    // 展开下方候选表看已累积候选（每批自动追加），扫描继续不受影响；
    // 收起只折叠。补全洗版一致（按当前作业选卡）。
    const candidatesExpanded = ref(false)
    async function toggleCandidates() {
      const action = String(runningProgress.value?.action || watchedAction.value || '')
      const card = action.includes('补全') ? gapfillCardRef.value : washCardRef.value
      candidatesExpanded.value = !candidatesExpanded.value
      if (card?.setCollapsed) card.setCollapsed(!candidatesExpanded.value)
      if (candidatesExpanded.value) {
        await card?.reload()
        const el = document.querySelector(
          action.includes('补全') ? '.plan-card-gapfill' : '.plan-card-wash')
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    }
    const busy = ref({})
    let noticeTimer = null
    let progressTimer = null
    let gapfillTimer = null
    let washTimer = null
    let actionWatchTimer = null
    let actionWatchTimeout = null
    let actionWatchInFlight = false
    const watchedAction = ref(null)
    // v2.3.20：状态栏三态——进行中（蓝色，不自动消失）/ 完成（绿色，8 秒后消失）/ 出错（红色，8 秒后消失）。
    // 进行中的动作用 action_progress 驱动：每 3 秒查一次 /progress，翻到 done/error 就把栏变绿/变红。
    function showNotice(message, ok, state) {
      const st = state || (ok ? 'success' : 'error')
      notice.value = { text: message, ok, state: st }
      if (noticeTimer) clearTimeout(noticeTimer)
      if (st !== 'running') {
        noticeTimer = setTimeout(() => {
          notice.value = null
        }, 8e3)
      }
    }
    function stopActionWatch() {
      if (actionWatchTimer) { clearInterval(actionWatchTimer); actionWatchTimer = null }
      if (actionWatchTimeout) { clearTimeout(actionWatchTimeout); actionWatchTimeout = null }
      watchedAction.value = null
    }
    async function watchActionProgress() {
      if (!watchedAction.value || actionWatchInFlight || document.hidden) return
      actionWatchInFlight = true
      try {
        const p = await mptApi.get('/progress')
        progressInfo.value = mergeProgress(p)
        const ap = (Array.isArray(p?.action_progresses) ? p.action_progresses : [p?.action_progress]).find(x => String(x?.action || '') === watchedAction.value)
        if (!ap) return
        if (ap.status === 'done') {
          stopActionWatch()
          showNotice(String(ap.message || '操作完成'), true, 'success')
        } else if (ap.status === 'error') {
          stopActionWatch()
          showNotice(String(ap.message || '操作出错'), false, 'error')
        }
      } catch { /* 下轮重试 */ } finally { actionWatchInFlight = false }
    }
    function showActionStart(action, message) {
      stopActionWatch()
      watchedAction.value = String(action || '')
      showNotice(message, true, 'running')
      actionWatchTimer = setInterval(() => { watchActionProgress() }, 3e3)
      actionWatchTimeout = setTimeout(() => {
        stopActionWatch()
        showNotice('操作状态未知（等待超时），请刷新页面确认结果', false)
      }, 10 * 60 * 1e3)
    }
    async function loadSnapshot() {
      try {
        const snap = await mptApi.get('/snapshot', { timeoutMs: 240000 })
        if (snap && typeof snap === 'object' && snap.totals) {
          snapshot.value = snap
          snapshotMissing.value = false
          snapshotLoadFailed.value = false
          return true
        }
        snapshotMissing.value = true
        snapshotLoadFailed.value = false
        return false
      } catch {
        snapshotMissing.value = false
        snapshotLoadFailed.value = true
        return false
      }
    }
    async function loadProgress() {
      try {
        const p = await mptApi.get('/progress')
        progressInfo.value = mergeProgress(p)
        progressLoaded.value = true
      } catch {
        // 已有进度数据时保留旧表，不因一次失败整表消失。
        if (!progressInfo.value) progressLoaded.value = false
      }
    }
    async function loadAll() {
      loading.value = true
      await Promise.all([loadSnapshot(), loadProgress()])
      loading.value = false
    }
    let snapPollDead = false
    let snapPolling = false
    async function pollSnapshotUntilFresh() {
      if (snapPolling) return
      snapPolling = true
      try {
        const before = snapshot.value?.generated_at || ''
        const deadline = Date.now() + 3e5 // 2.5.9：快照后端预算240秒，轮询60秒必误报超时
        while (!snapPollDead && Date.now() < deadline) {
          await new Promise((r) => setTimeout(r, 5e3))
          if (snapPollDead) return
          const ok = await loadSnapshot()
          if (snapPollDead) return
          if (ok && snapshot.value && snapshot.value.generated_at !== before) return
          await loadProgress()
        }
        if (!snapPollDead) showNotice('快照生成超时，请稍后点重试', false)
      } finally {
        snapPolling = false
      }
    }
    onMounted(() => {
      loadAll()
      document.addEventListener('visibilitychange', onVisChange)
      // 2.4.90（老板 14:40）：切页回来进度条恢复——定时查进度不再以
      // 已有 running 为前提，首次加载失败/执行后返回都能补上进度栏。
      progressTimer = setInterval(() => {
        if (!document.hidden) loadProgress()
      }, 1e4)
    })
    onUnmounted(() => {
      snapPollDead = true
      document.removeEventListener('visibilitychange', onVisChange)
      if (progressTimer) clearInterval(progressTimer)
      if (noticeTimer) clearTimeout(noticeTimer)
      if (gapfillTimer) clearTimeout(gapfillTimer)
      if (washTimer) clearTimeout(washTimer)
      stopActionWatch()
    })
    // v2.2.84：快捷配置（前端渲染——插件是 Vue 联邦模式，get_page() 的 JSON 不显示）。
    // v2.2.94：乐观更新。点击后立即翻转药丸，不等接口返回；
    // 成功后清除覆盖层并刷新快照，失败则回滚。
    // 修复前必须等 POST + GET /snapshot 全部完成才有视觉反应，中间任一步慢就表现为「点了没反应」。
    const qcLocal = ref({})
    const quickCfg = computed(() => ({
      auto_wash_scan: true,
      ...((snapshot.value && snapshot.value.quick_config) || {}),
      ...qcLocal.value
    }))
    const qcSavingKey = ref('')
    function _qcApplyOptimistic(payload) {
      const next = { ...qcLocal.value }
      if ('max_sel_points' in payload) next.max_sel_points = Number(payload.max_sel_points)
      if ('daily_points_cap' in payload) next.daily_points_cap = Number(payload.daily_points_cap)
      if ('pack_text_fallback' in payload) next.pack_text_fallback = !!payload.pack_text_fallback
      if ('auto_wash_scan' in payload) next.auto_wash_scan = !!payload.auto_wash_scan
      if ('wash_exclude_iso' in payload) next.wash_exclude_iso = !!payload.wash_exclude_iso
      if ('wash_exclude_bdmv' in payload) next.wash_exclude_bdmv = !!payload.wash_exclude_bdmv
      if ('wash_exclude_strm_no_info' in payload) next.wash_exclude_strm_no_info = !!payload.wash_exclude_strm_no_info
      if ('wash_exclude_sensitive' in payload) next.wash_exclude_sensitive = !!payload.wash_exclude_sensitive
      if ('wash_exclude_protect' in payload) next.wash_exclude_protect = !!payload.wash_exclude_protect
      const base = String(next.allowed_providers != null ? next.allowed_providers : ((snapshot.value && snapshot.value.quick_config) || {}).allowed_providers || '115,offline')
      let touched = false
      const cur = new Set(base.split(',').map((x) => x.trim().toLowerCase()).filter(Boolean))
      for (const k of ['use_115', 'use_123', 'use_guangya', 'use_offline']) {
        if (k in payload) {
          touched = true
          const prov = k.replace('use_', '')
          if (payload[k]) cur.add(prov); else cur.delete(prov)
        }
      }
      if (touched) next.allowed_providers = Array.from(cur).sort().join(',')
      qcLocal.value = next
    }
    const qcProviders = computed(() => {
      const allow = String(quickCfg.value.allowed_providers || '115,offline').split(',').map((x) => x.trim().toLowerCase()).filter(Boolean)
      const conf = (quickCfg.value.ttd_configured || []).map((x) => String(x).toLowerCase())
      return [
        { key: '115', label: '115', on: allow.includes('115'), ok: conf.includes('115') },
        { key: '123', label: '123', on: allow.includes('123'), ok: conf.includes('123') },
        { key: 'guangya', label: '光鸭', on: allow.includes('guangya'), ok: conf.includes('guangya') },
        { key: 'offline', label: '磁力', on: allow.includes('offline'), ok: true }
      ]
    })
    async function saveQuickCfg(payload, label) {
      const prevLocal = { ...qcLocal.value }
      _qcApplyOptimistic(payload)
      const touchedKeys = Object.keys(payload || {})
      const hasProv = touchedKeys.some((k) => ['use_115', 'use_123', 'use_guangya', 'use_offline'].includes(k))
      const saveKey = touchedKeys[0] || ''
      qcSavingKey.value = saveKey
      try {
        await mptApi.post('/save_config', payload)
        showNotice(`已保存：${label}（即时生效，无需重启）`, true)
        await loadSnapshot()
      } catch (e) {
        const next = { ...qcLocal.value }
        for (const k of touchedKeys) {
          if (k in prevLocal) next[k] = prevLocal[k]
          else delete next[k]
        }
        if (hasProv) {
          if ('allowed_providers' in prevLocal) next.allowed_providers = prevLocal.allowed_providers
          else delete next.allowed_providers
        }
        qcLocal.value = next
        showNotice(e instanceof Error ? e.message : '保存失败', false)
      } finally {
        qcSavingKey.value = ''
      }
    }
    function toggleProvider(p) {
      if (!p.ok) return
      saveQuickCfg({ ['use_' + p.key]: !p.on }, `${p.label} ${p.on ? '弃用' : '启用'}`)
    }
    // v2.2.86：四行统一为同一套药丸样式。
    // 选中 = 有框 + 主色 + 加粗；未选中 = 白字无框；未配置 = 置灰禁点。
    async function doReconcile() {
      busy.value.reconcile = true
      try {
        await mptApi.post('/reconcile', {})
        showActionStart('全量对账', '已开始全量对账（后台执行），完成后发通知')
        loadProgress()
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '全量对账失败', false)
      } finally {
        busy.value.reconcile = false
      }
    }
    async function doConfirmTransferred() {
      busy.value.confirm = true
      try {
        await mptApi.post('/confirm_transferred', { subscribe_id: '' })
        showActionStart('确认回写', '已开始确认回写（后台执行），完成后发通知')
        loadProgress()
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '确认回写失败', false)
      } finally {
        busy.value.confirm = false
      }
    }
    const washConfirmPending = computed(() => washConfirmUntil.value > Date.now())
    async function doCancelWashConfirm() {
      try {
        await mptApi.post('/cancel_wash_confirm', {})
        washConfirmUntil.value = 0
        showNotice('已取消一键洗版确认', true)
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '取消失败', false)
      }
    }
    async function waitWashDoneAndReload(watchAction) {
      const deadline = Date.now() + 15 * 60 * 1e3
      while (!snapPollDead && Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 5e3))
        if (snapPollDead) return
        try {
          const p = await mptApi.get('/progress')
          if (snapPollDead) return
          const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
            ? p.action_progresses : [p?.action_progress]
          const ap = list.find((x) => x && String(x.action || '') === watchAction)
          if (!ap || ap.status !== 'running') break
        } catch { break }
      }
      if (snapPollDead) return
      await washCardRef.value?.reload()
      await loadProgress()
    }
    async function doWash() {
      busy.value.wash = true
      try {
        const data = await mptApi.post('/wash_collect', {})
        if (data.confirm_pending) {
          washConfirmUntil.value = Date.now() + 6e4
          if (washTimer) clearTimeout(washTimer)
          washTimer = setTimeout(() => { washConfirmUntil.value = 0 }, 6e4)
          showNotice(data.message || '一键洗版将扫描 Emby 全库已有资源、找出优先级明确更高的升级候选（只读收集，暂不下载/扣分），请在 60 秒内再次点击确认', true)
          return
        }
        washConfirmUntil.value = 0
        const watchAction = data.resumed ? '自动扫库' : '一键洗版'
        showActionStart(watchAction, data.resumed ? '已从断点继续一键洗版扫描（候选保留，只读收集，暂不下载/扣分），完成后发通知' : '已开始一键洗版扫描（只读收集，暂不下载/扣分），完成后发通知')
        loadProgress()
        void waitWashDoneAndReload(watchAction)
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '一键洗版失败', false)
      } finally {
        busy.value.wash = false
      }
    }
    async function doTestConnection() {
      busy.value.test = true
      try {
        await mptApi.post('/test_connection', {})
        showNotice('连接测试完成', true)
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '连接测试失败', false)
      } finally {
        busy.value.test = false
      }
    }
    const gapfillConfirmPending = computed(() => gapfillConfirmUntil.value > Date.now())
    async function waitGapfillDoneAndReload() {
      const deadline = Date.now() + 10 * 60 * 1e3
      while (!snapPollDead && Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 5e3))
        if (snapPollDead) return
        try {
          const p = await mptApi.get('/progress')
          if (snapPollDead) return
          const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
            ? p.action_progresses : [p?.action_progress]
          const stillRunning = list.some((ap) => ap && ap.status === 'running'
            && String(ap.action || '').includes('补全'))
          if (!stillRunning) break
        } catch {
          break
        }
      }
      if (snapPollDead) return
      await gapfillCardRef.value?.reload()
      await loadProgress()
    }
    async function doGapfillCollect() {
      busy.value.gapfill = true
      try {
        const data = await mptApi.post('/gapfill_collect', {})
        if (data.confirm_pending) {
          gapfillConfirmUntil.value = Date.now() + 6e4
          if (gapfillTimer) clearTimeout(gapfillTimer)
          gapfillTimer = setTimeout(() => {
            gapfillConfirmUntil.value = 0
          }, 6e4)
          showNotice('一键补全将统计全部已播缺集、按剧并行搜索 MP 与 TTD 并各出一个最优方案（只读收集，暂不下载/扣分），请在 60 秒内再次点击确认', true)
        } else if (data.started) {
          gapfillConfirmUntil.value = 0
          showNotice('已开始收集一键补全双方案候选表（后台按剧搜索 MP 与 TTD），完成后在页面提示', true)
          loadProgress()
          void waitGapfillDoneAndReload()
        }
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '一键补全失败', false)
      } finally {
        busy.value.gapfill = false
      }
    }
    async function doCancelGapfill() {
      try {
        await mptApi.post('/cancel_gapfill', {})
        gapfillConfirmUntil.value = 0
        showNotice('已取消一键补全确认', true)
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '取消失败', false)
      }
    }
    async function doRefreshSnapshot() {
      busy.value.refresh = true
      try {
        await mptApi.post('/refresh_snapshot', {}, { timeoutMs: 120000 })
        showActionStart('刷新快照', '已开始刷新显示快照（后台聚合，约 40–60 秒完成），稍后自动更新')
        await pollSnapshotUntilFresh()
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '刷新快照失败', false)
      } finally {
        busy.value.refresh = false
      }
    }
    const selectedShow = computed(() => {
      if (selectedSid.value === null || !snapshot.value) return null
      return (snapshot.value.shows || []).find((s) => String(s.sid) === String(selectedSid.value)) || null
    })
    // 2.4.47（老板 19:28/19:29）：详情返回回到点击前位置（全局所有入口一致，
    // 含订阅中心海报墙/候选表/记录卡片），不再回订阅中心顶部。
    // 进详情前记滚动位置（window 与实际滚动容器都记），返回时恢复；
    // 列表重渲染高度变化时多次重试对齐。
    let savedScroll = null
    function captureScroll() {
      const els = []
      document.querySelectorAll('*').forEach((el) => {
        if (el.scrollTop > 0 && el.scrollHeight > el.clientHeight + 4) els.push(el)
      })
      savedScroll = { y: window.scrollY || 0, els: els.map((el) => ({ el, top: el.scrollTop })) }
    }
    function restoreScroll() {
      if (!savedScroll) return
      const { y, els } = savedScroll
      const apply = () => {
        window.scrollTo({ top: y })
        els.forEach(({ el, top }) => { if (el.isConnected) el.scrollTop = top })
      }
      apply()
      ;[50, 150, 350, 700].forEach((ms) => setTimeout(apply, ms))
    }
    async function goDetail(sid) {
      captureScroll()
      selectedSid.value = sid
      try {
        await mptApi.post('/select_show', { subscribe_id: String(sid) })
      } catch {
      }
      window.scrollTo({ top: 0 })
    }
    async function goOverview() {
      selectedSid.value = null
      try {
        await mptApi.post('/select_show', { subscribe_id: '' })
      } catch {
      }
      setTimeout(restoreScroll, 80)
    }
    function onProtectChange(list) {
      if (snapshot.value && Array.isArray(list)) {
        snapshot.value = { ...snapshot.value, wash_protected: list }
      }
    }
    const totals = computed(() => snapshot.value?.totals || {})
    const shows = computed(() => snapshot.value?.shows || [])
    const activeShows = computed(() => shows.value.filter((b) => b.state === 'R'))
    const pausedShows = computed(() => shows.value.filter((b) => b.state !== 'R'))
    const actRangeEps = computed(() => Number(totals.value.active_range_eps ?? activeShows.value.reduce((s, b) => s + Number(b.range_eps || 0), 0)))
    const actHaveEps = computed(() => Number(totals.value.active_have_eps ?? activeShows.value.reduce((s, b) => s + Number(b.have_eps || 0), 0)))
    const actMissEps = computed(() => Number(totals.value.active_missing_eps ?? activeShows.value.reduce((s, b) => s + Number(b.missing_eps || 0), 0)))
    const actMissSubs = computed(() => Number(totals.value.active_missing_subs ?? activeShows.value.filter((b) => Number(b.missing_eps || 0) > 0).length))
    const actUnairedEps = computed(() => Number(totals.value.active_unaired_eps ?? activeShows.value.reduce((s, b) => s + Number(b.unaired_eps || 0), 0)))
    const pausedMissEps = computed(() => Number(totals.value.paused_missing_eps ?? pausedShows.value.reduce((s, b) => s + Number(b.missing_eps || 0), 0)))
    const actPct = computed(
      () => actRangeEps.value > 0 ? Math.max(0, Math.min(actMissEps.value > 0 ? 99 : 100, Math.floor(actHaveEps.value * 100 / actRangeEps.value))) : 100
    )
    const missSub = computed(() => {
      let s = actMissEps.value ? `${actMissSubs.value} 部有已播缺集` : `${activeShows.value.length} 部已播全部追齐`
      if (actUnairedEps.value) s += ` · 待播 ${actUnairedEps.value} 集`
      if (pausedMissEps.value) s += ` · 非在追缺 ${pausedMissEps.value} 集`
      return s
    })
    const monEn = computed(() => Number(totals.value.monitor_enabled || 0))
    const monTot = computed(() => Number(totals.value.mp_total || totals.value.monitor_total || 0))
    const overdueN = computed(() => Number(totals.value.monitor_overdue || 0))
    const unlN = computed(() => Number(totals.value.unlinked || 0))
    const orgToday = computed(() => Number(totals.value.organized_today_eps || 0))
    const trToday = computed(() => Number(totals.value.transferred_today_eps || 0))
    const wbRounds = computed(() => Number(snapshot.value?.writeback_daily?.rounds || 0))
    const wbWritten = computed(() => Number(snapshot.value?.writeback_daily?.written || 0))
    const re0 = computed(() => snapshot.value?.re0_status || {})
    const ptsVal = computed(() => {
      const p = re0.value.points
      return p !== null && p !== void 0 ? `${p} 分` : '余额未知'
    })
    const todaySpent = computed(() => Number(totals.value.today_points_spent || 0))
    const checkedIn = computed(() => re0.value.checked_in_today)
    const signinDays = computed(() => re0.value.signin_days_total)
    const chkVal = computed(() => {
      if (checkedIn.value === true) {
        const earned = re0.value.today_earned_points
        return earned !== null && earned !== void 0 ? `已签到（+${earned} 分）` : '已签到'
      }
      if (checkedIn.value === false) return '未签到'
      return '签到状态未知'
    })
    const chkIcon = computed(
      () => checkedIn.value === true ? 'mdi-calendar-check-outline' : checkedIn.value === false ? 'mdi-calendar-alert' : 'mdi-calendar-question'
    )
    const chkSub = computed(() => `累计签到 ${signinDays.value !== null && signinDays.value !== void 0 ? String(signinDays.value) : '—'} 天`)
    const ttdLiveOk = computed(() => !!re0.value.ok)
    const embyOk = computed(() => !!snapshot.value?.emby_ok)
    const connVal = computed(() => ttdLiveOk.value && embyOk.value ? '连接正常' : ttdLiveOk.value || embyOk.value ? '部分异常' : '连接异常')
    const connIcon = computed(
      () => ttdLiveOk.value && embyOk.value ? 'mdi-lan-connect' : ttdLiveOk.value || embyOk.value ? 'mdi-lan-pending' : 'mdi-lan-disconnect'
    )
    const connAccent = computed(
      () => ttdLiveOk.value && embyOk.value ? 'var(--mpt-green)' : ttdLiveOk.value || embyOk.value ? 'var(--mpt-orange)' : 'var(--mpt-red)'
    )
    const embyReason = computed(() => String(snapshot.value?.emby_error || ''))
    const ttdReason = computed(() => String(snapshot.value?.re0_status?.error || ''))
    const escHtml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
    const connSub = computed(() => {
      const t = ttdLiveOk.value ? '正常' : `异常：${(ttdReason.value || '原因未知').slice(0, 18)}`
      const e = embyOk.value ? '正常' : `异常：${(embyReason.value || '原因未知').slice(0, 18)}`
      return `TTD ${t} · Emby ${e}`
    })
    const connSubHtml = computed(() => {
      const ttdWord = ttdLiveOk.value ? `<span style="color:var(--mpt-green)">正常</span>` : `<span style="color:var(--mpt-red)">异常：${escHtml((ttdReason.value || '原因未知').slice(0, 18))}</span>`
      const embyWord = embyOk.value ? `<span style="color:var(--mpt-green)">正常</span>` : `<span style="color:var(--mpt-red)">异常：${escHtml((embyReason.value || '原因未知').slice(0, 18))}</span>`
      return `TTD ${ttdWord} · Emby ${embyWord}`
    })
    const connSubFull = computed(() => {
      const ttdDetail = ttdLiveOk.value ? 'TTD 正常（HTTP 200）' : `TTD 异常：${ttdReason.value || '原因未知'}`
      const embyDetail = embyOk.value ? 'Emby 正常' : `Emby 异常：${embyReason.value || '原因未知'}`
      return `${ttdDetail} · ${embyDetail}`
    })
    const hdrDotColor = computed(() => connAccent.value)
    const genHhmm = computed(() => {
      const g = snapshot.value?.generated_at || ''
      const m = g.match(/T(\d{2}):(\d{2})/)
      return m ? `${m[1]}:${m[2]}` : ''
    })
    const genDateTime = computed(() => {
      const g = snapshot.value?.generated_at || ''
      const m = g.match(/(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/)
      return m ? `${m[2]}-${m[3]} ${m[4]}:${m[5]}` : '时间未知'
    })
    const snapshotAgeMin = computed(() => {
      const g = snapshot.value?.generated_at || ''
      if (!g) return null
      const t = new Date(g).getTime()
      if (Number.isNaN(t)) return null
      return (Date.now() - t) / 6e4
    })
    const snapshotWarn = computed(() => {
      if (!snapshot.value) return ''
      const parts = []
      if (snapshot.value.ok !== true) parts.push(snapshot.value.partial ? '快照部分失败' : '快照生成失败')
      if (snapshotAgeMin.value !== null && snapshotAgeMin.value > 60) parts.push(`快照已过期 ${Math.floor(snapshotAgeMin.value)} 分钟`)
      return parts.join(' · ')
    })
    // P1-11（a）：切回页面时，若快照已过期（generated_at 超过 SNAP_STALE_MIN 分钟）
    // 才重新加载快照；不轮询、不新增指纹接口。只调 GET /snapshot（读已建好的快照，
    // 不触发后端重建）。loading / snapVisRefreshing / snapPolling 三重 guard 防止
    // 与初始加载、手动刷新重建、重复触发互相干扰；visibilitychange 只在可见切换时
    // 触发一次，重载本身不产生新的 visibility 事件，不会形成刷新循环。
    const SNAP_STALE_MIN = 5
    let snapVisRefreshing = false
    async function onVisChange() {
      if (document.hidden) return
      void loadProgress() // 2.4.90：切回页面立即恢复进度条，不等定时器
      if (loading.value || snapVisRefreshing || snapPolling) return
      const age = snapshotAgeMin.value
      if (snapshot.value && age === null) return
      if (snapshot.value && age !== null && age <= SNAP_STALE_MIN) return
      snapVisRefreshing = true
      try {
        await loadSnapshot()
      } finally {
        snapVisRefreshing = false
      }
    }
    // 2.4.52（老板 22:56）：双作业状态栏——洗版/补全各一栏，标题/进度/暂停继续/副文各自独立。
    const runningProgresses = computed(() => {
      const raw = progressInfo.value?.action_progresses
      const list = Array.isArray(raw) && raw.length ? raw : (progressInfo.value?.action_progress ? [progressInfo.value.action_progress] : [])
      return list
        .filter(p => p && typeof p === 'object' && (p.status === 'running' || p.status === 'paused'))
        .map(p => {
          const action = String(p.action || '操作')
          const current = Number(p.current || 0)
          const total = Number(p.total || 0)
          const message = String(p.message || '')
          const paused = p.status === 'paused'
          const pct = total > 0 ? Math.round(current * 100 / total) : 0
          // 2.4.52（老板 22:54）：自动扫库标题「一键洗版·自动扫库中」，暂停态同口径。
          const title = action === '自动扫库'
            ? (paused ? '一键洗版·自动扫库暂停中' : '一键洗版·自动扫库中')
            : action + (paused ? '暂停中' : '进行中…')
          // 2.4.49（老板 21:57）：暂停后副文改暂停中口径，不再显示「正在扫描」。
          let msg = message || '正在处理，点更新进度'
          if (paused) {
            const t = (message.match(/《([^》]+)》/) || [])[1]
            msg = `${t ? `已暂停在《${t}》` : '已暂停'}（${current}/${total}，${pct}%）· 断点与候选保留`
          }
          return { action, current, total, message, paused, pct, title, msg }
        })
    })
    const runningProgress = computed(() => runningProgresses.value[0] || null)
    // 2.4.48（老板 21:41）：进度区暂停/继续，断点保留候选不丢，补全洗版一致。
    async function togglePause(p) {
      if (!p) p = runningProgress.value
      if (!p) return
      const base = p.action.includes('补全') ? '/gapfill' : '/wash'
      // 2.4.50（老板 22:23）：点击立即乐观更新（按钮/标题/副文即时切换），
      // 后端确认后 loadProgress 对齐，失败回滚并提示。补全洗版一致。
      const prev = progressInfo.value
      pauseOptimistic = { action: p.action, status: p.paused ? 'running' : 'paused', until: Date.now() + 15000 }
      if (prev) {
        const fix = x => String(x?.action || '') === p.action ? { ...x, status: p.paused ? 'running' : 'paused' } : x
        progressInfo.value = {
          ...prev,
          action_progress: prev.action_progress ? fix(prev.action_progress) : prev.action_progress,
          action_progresses: Array.isArray(prev.action_progresses) ? prev.action_progresses.map(fix) : prev.action_progresses
        }
      }
      showNotice(p.paused ? '已继续（从断点续扫）' : '已暂停（断点与候选保留）', p.paused, p.paused ? 'success' : 'warning')
      try {
        await mptApi.post(base + (p.paused ? '_resume' : '_pause'), {})
        await loadProgress()
      } catch (e) {
        pauseOptimistic = null
        progressInfo.value = prev
        showNotice(e instanceof Error ? e.message : '暂停/继续失败', false)
      }
    }
    const bgTaskDefs = [
      { id: 'wash', name: '一键洗版', cycle: '手动', interval: null, api: '/wash_collect', btn: '立即洗版', params: {} },
      { id: 'wash_auto', name: '洗版自动扫库', cycle: '每月', interval: null, api: '/wash_auto_trigger', btn: '立即扫库', params: {} },
      { id: 'gapfill', name: '一键补全', cycle: '手动', interval: null, api: '/gapfill_collect', btn: '立即补全', params: {} },
      { id: 'writeback_now', name: '立即回写', cycle: '手动', interval: null, api: '/confirm_transferred', btn: '立即回写', params: {} },
      { id: 'writeback', name: '回写轮询', cycle: '1 小时', interval: 3600, api: '/confirm_transferred', btn: '立即回写', params: {} },
      { id: 'reconcile', name: '全量对账', cycle: '24 小时', interval: 86400, api: '/reconcile', btn: '立即对账', params: {} },
      { id: 'snapshot', name: '刷新', cycle: '每轮回写', interval: 3600, api: '/refresh_snapshot', btn: '立即刷新', params: {} }
    ]
    const bgTasks = computed(() => bgTaskDefs)
    const progTaskId = computed(() => {
      const p = runningProgress.value
      if (!p) return null
      const map = { 确认回写: 'writeback', 全量对账: 'reconcile', 一键洗版: 'wash', 一键补全缺集: 'gapfill', 自动扫库: 'wash_auto' }
      return map[p.action] || null
    })
    // 2.4.26（F-S7）：上海日期/时间走 helpers fmtCstDate/fmtCstHm（与 RecordsCard isTodayRec 同一入口）。
    function fmtBgTime(ts) {
      if (!ts) return '—'
      try {
        const d = new Date(ts * 1e3)
        const today = todayCst()
        const ds = fmtCstDate(d)
        const hm = fmtCstHm(d)
        if (ds === today) return hm
        return `${ds.slice(5, 7)}-${ds.slice(8, 10)} ${hm}`
      } catch {
        return '—'
      }
    }
    function bgRec(id) {
      if (id === 'writeback_now') id = 'writeback'
      const ts = progressInfo.value?.task_status
      if (ts && typeof ts === 'object') {
        const rec = ts[id]
        if (rec && typeof rec === 'object') return rec
      }
      return null
    }
    function bgStatus(id) {
      if (id === 'wash_auto') {
        const aw = progressInfo.value?.wash_auto
        if (aw && aw.enabled === false) return { text: '已关闭', cls: 'text-center text-no-wrap text-medium-emphasis', err: '' }
        if (aw && aw.status === 'running') return { text: '运行中', cls: 'text-center text-no-wrap text-info font-weight-bold', err: '' }
        if (aw && aw.status === 'paused') return { text: '让路暂停', cls: 'text-center text-no-wrap text-warning', err: String(aw.pause_reason || '') }
        if (aw && aw.status === 'waiting') return { text: '待下轮', cls: 'text-center text-no-wrap text-success', err: '' }
      }
      const rec = bgRec(id)
      const lastResult = rec?.result ? String(rec.result) : ''
      const lastErr = rec?.error ? String(rec.error) : ''
      if (progTaskId.value === id || (id === 'writeback_now' && progTaskId.value === 'writeback')) return { text: '运行中', cls: 'text-center text-no-wrap text-info font-weight-bold', err: '' }
      if (lastResult === 'ok') return { text: '正常', cls: 'text-center text-no-wrap text-success', err: lastErr }
      if (lastResult === 'error') return { text: '异常', cls: 'text-center text-no-wrap text-error font-weight-bold', err: lastErr }
      return { text: '未运行', cls: 'text-center text-no-wrap text-medium-emphasis', err: '' }
    }
    function bgLast(t) {
      const rec = bgRec(t.id)
      const last = rec?.last_at ? Number(rec.last_at) : null
      return fmtBgTime(last)
    }
    function bgNext(t) {
      if (t.id === 'wash_auto') {
        const aw = progressInfo.value?.wash_auto
        if (aw && aw.next_due_at) return fmtBgTime(Number(aw.next_due_at))
        return '静默时推进'
      }
      const rec = bgRec(t.id)
      const last = rec?.last_at ? Number(rec.last_at) : null
      if (t.interval && last) return fmtBgTime(last + t.interval)
      if (t.id === 'gapfill' || t.id === 'wash' || t.id === 'writeback_now') return '手动触发'
      return '—'
    }
    async function runBgTask(t) {
      if (busy.value['bg_' + t.id]) return
      // 2.4.87：立即洗版/补全走主按钮同一入口，处理 confirm_pending
      // 二次确认，不再把「待确认」误报成「已开始」。
      if (t.id === 'wash') return doWash()
      if (t.id === 'gapfill') return doGapfillCollect()
      busy.value['bg_' + t.id] = true
      try {
        const data = await mptApi.post(t.api, t.params)
        if (data?.confirm_pending) {
          showNotice(data.message || `${t.name}需要再次点击确认`, true)
          return
        }
        showNotice(`已开始${t.name}（后台执行），完成后发通知`, true)
        loadProgress()
      } catch (e) {
        showNotice(e instanceof Error ? e.message : `${t.name}失败`, false)
      } finally {
        busy.value['bg_' + t.id] = false
      }
    }
    const ruleItems = [
      { title: '监控与主动搜索', pts: ['监控只剩频道监控（推）：115 免费线和 Re0 线（免费直接转、付费按缺集解锁），频道一有新帖就推过来，不用轮询。', '主动搜索（拉）只有三种触发：新订阅添加时搜一次、手动点补搜、每周定时缺集搜索（每 **10080 分钟**一次）。', '推负责实时上新，拉负责补缺，分工明确。'], icon: 'mdi-access-point', accent: 'var(--mpt-pink)' },
      { title: '115 整包照转', pts: ['115 频道监控免费：白名单命中即整包照转，不挑集、不比画质，先整包拿下来。', '洗版不在转存时做，留到整理侧做：按片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小的顺序比，只保留更好的。', '整包照转保证不漏集，洗版保证不占多余空间。'], icon: 'mdi-package-variant', accent: 'var(--mpt-blue)' },
      { title: '主动补搜与选片', pts: ['选片按 MP 规则组 pri_order 评分，与 PT 种子用同一标尺打分，网盘资源和 PT 种子可比。', '与洗版共用同一升级守卫：严禁画质/动态范围/分辨率降级，同档仅差体积须大 **30%** 以上，现有片源未知→WEB-DL 不算提升；持平或更差的不转。', '已解锁的 **0 分**候选优先（不花积分）；要花积分的，单集上限默认 **10 分**（以当前配置为准），超过直接跳过。'], icon: 'mdi-magnify', accent: 'var(--mpt-purple)' },
      { title: '洗版顺序', pts: ['洗版按固定顺序比：片源 → 动态范围（杜比视界 / HDR10 / SDR）→ 分辨率 → 高码（HQ 等标记）→ 单集平均大小。', '音频不比（Atmos/DDP 不影响判断）；同画质只差体积须大 **30%** 以上才算大小提升；现有片源未知不作为洗版理由，未知→WEB-DL 不算片源提升。', '只比库里已有的更好才换——“更好才换、不要瞎换”，持平不换。'], icon: 'mdi-swap-horizontal-bold', accent: 'var(--mpt-pink)' },
      { title: '画质定档回写', pts: ['已转存且已整理入库的集，按 MP 洗版规则组定档，回写 episode_priority（**0–100**）。', '用 MP 自己的过滤器算优先级，与 PT 种子的 pri_order 同标尺，网盘和 PT 的画质定档可比。', '过滤器算不到时回退旧映射：2160p 原盘→**100**、WEB-DL→**96**、1080p WEB-DL→**91**、720p→**86**。', '回写后以 TTD 已入库画质为基准：MP 的 PT 资源 pri_order 严格高于它才下载洗版替换，不优于 TTD 的不下载。'], icon: 'mdi-check-decagram-outline', accent: 'var(--mpt-green)' },
      { title: '网盘入库 MP 完成标记', pts: ['网盘已主动搜索并整理入库（A∧B 确认）后，立即按 MP 规则组 pri_order 与 MP 站点资源比对：MP 没有资源、或没有比网盘已入库严格更好且有做种的资源，MP 订阅自动标记完成并清理联动，不再等 pri_order=100 或洗版窗口到期。', 'MP 仍有更好资源时不完成，触发 MP 重搜下载更好版本；同一已入库档位 **24 小时**内不重复搜站比对，网盘档位提升后立即重比。', '转存完成但整理未入库（未识别等）不标记完成，仍按入库口径等整理成功；暂停/待定订阅不自动完成，剧集未播完被订阅助手否决时恢复原档位继续追更。'], icon: 'mdi-check-circle', accent: 'var(--mpt-green)' },
      { title: '一键补全', pts: ['全量已播缺集统计（E1~最新已播 − Emby 在库，不截断），按剧搜 MP 与 TTD（整剧搜 + 缺口段补搜，绝不逐集搜），各出一个集合覆盖最优方案。', '一部剧一行：选 MP 方案、TTD 方案或跳过整剧；覆盖相同比质量，质量相同 TTD 免费优先、要积分 MP 优先，推荐方案高亮。', '年份/季数不确定资源保留并打“年份待判断/季数待判断”药丸，由你判断；执行前明示总大小总积分，付费 fresh 复核、单项上限默认 **10 分**（以当前配置为准）。', '首次订阅自动补全（默认开）：联动后自动补本季全部已播缺集含最新集，匹配从严（年份/季号/集数明确、兼容 TMDB 英文/原名，合集大包哪怕只补 1 集单集成本超 **2GB/集**也拦截），免费 TTD → 扣积分 TTD（单次上限 **30 分**）→ MP 兜底均要求 ≥1080p、WEB-DL 及以上，补不上的自动进候选表。', '一键洗版（手动）：扫 Emby 全库已有资源，候选优先级明确更高才进候选，宽松度同手动补全，扣积分资源进候选并标明积分、同优先级选免费/低积分；执行前按最新规则重检，原选渠道被剔空时自动降级跳过，不擅自切付费渠道。', '执行失败只重采一次；**60 秒**内重复点不会重复收集。'], icon: 'mdi-playlist-check', accent: 'var(--mpt-blue)' },
      { title: '回写三层', pts: ['回写分三层兜底，双向：MP 下载入库与 TTD 转存入库都及时回写；电影与剧集同样遵循 A∧B 确认，必须整理进媒体库目录才算入库。', '第一层立即回写：事件监视每 **15 秒**查新转存，整理监视每 **30 秒**扫增量（A 侧逐订阅兜底每 **2 分钟**），确认入库后回写 MP 账本与订阅优先级；MP 整理入库事件立即记账本，选片现查 MP 已有画质防重复扣积分。', '第二层 **1 小时**间隔回写：每小时兜底扫一轮，补上第一层漏掉的。', '第三层 **24 小时**对账：每天深查一次，把账本、Emby、TTD 三边对齐，并补一轮回写。', '以成功入库为准：下载/转存完成不算，必须整理进媒体库目录才算入库。'], icon: 'mdi-history', accent: 'var(--mpt-green)' },
      { title: '白名单单向同步', pts: ['白名单由 MP 订阅单向同步给 TTD：新增/删除 MP 订阅时立即异步触发同步，回写轮询每 **1 小时**兜底；同剧多季只删一季时保留共享 TTD 订阅与未删季账本。', '电影与剧集按类型 + TMDB 分键隔离，避免同 TMDB 编号互相覆盖；MP 订阅完成后仍保留洗版窗口，不立即移出白名单。', 'TTD 里手动加的、MP 里没有的，下次同步自动删除——MP 是唯一事实来源；想加白名单，在 MP 里加订阅即可。'], icon: 'mdi-format-list-checks', accent: 'var(--mpt-purple)' },
      { title: '状态同步与未联动', pts: ['在 MP 订阅里改状态（R 进行中 / S 已暂停 / P 待定）会自动同步到 TTD，不用两边各改一次。', '全部状态与全部类型（电视剧/电影）都在 TTD 建启用态，一样做主动搜索和监控，不会因为停了就漏掉。', '停用/暂停的订阅也回写、也参与补齐——暂停只是不追新集，已有的缺集照样补。'], icon: 'mdi-sync', accent: 'var(--mpt-blue)' },
      { title: 'Re0 监控解锁', pts: ['ttd-toolbox（MP-TTD联动工具箱）每 **5 分钟**拉取 Re0 频道新帖，gate（解锁门控）按固定顺序判断：', '① 拉新帖提取链接 → ② 认剧（未订阅不认，P/R/S 都认）→ ③ 查积分是否免费。', '④ 免费/0 分直接转存（不看状态/已有/下载转存中，同链接也转）。', '⑤ 付费仅没资源+没下载+没转存中+最先到才解锁（P 不付费），绝不为洗版花积分。', '⑥ 付费上限（单条/每日/积压）→ ⑦ 转存记账整理。单条阈值跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名），每日与订阅共享上限（默认 **100 分**，以当前配置为准），超了当天不再解锁。', '页面上显示的阈值是快照生成时从 TTD 读的，带 **5 分钟**缓存，可能滞后；真正解锁判断以 TTD 侧实时值为准。'], icon: 'mdi-radar', accent: 'var(--mpt-gold)' },
      { title: '积分红线', pts: ['单集上限默认 **10 分**（以当前配置为准），超过上限的资源直接跳过不解锁。', '每日上限默认 **100 分**、以当前配置为准（订阅 + Re0 监控共享），当天花满上限就停用全部订阅并 TG 通知，次日自动恢复。', '主动订阅花积分前先判值不值：TTD 的资源必须严格好于 MP 已有那集才值得花，同等或更差的不花；Re0 免费/0 分直接转存，付费只在确实缺集时解锁、绝不为洗版花积分。', '今日剩余额度在状态区可见；余额和今日花费在 TTD 工具箱里看。'], icon: 'mdi-coins', accent: 'var(--mpt-gold)' },
      { title: '删除≠失败', pts: ['115/分享整理显示“已删除”多数是已入库成功：文件整理进媒体库后，115 网盘里的源文件被清理掉，系统记为“已删除”，其实是成功。', '只有库里已有更好版本、洗版被刷下来的才是真删除，理由会显示在记录卡上（比如“保留现有版本，删除新文件：动态范围优先级(HDR10>SDR)”）。', '看到“已删除”先看理由，别当成失败。'], icon: 'mdi-check-circle-outline', accent: 'var(--mpt-green)' },
      { title: '来源两级显示', pts: ['来源拆两级显示：大类 / 具体来源。', '大类只有三种：115频道监控、主动订阅、MP-PT。', '具体来源：主动订阅取括号里的站点（Re0 / 观影 / SeedHub），115 频道监控取频道名，MP-PT 取 PT 站名；取不到时具体来源为空。', '来源颜色定稿：Re0 金色、主动订阅蓝色，其余暗色；115/分享整理为最终状态，悬停显示最初来源。'], icon: 'mdi-tag', accent: 'var(--mpt-purple)' },
      { title: '自动扫库', pts: ['开关在快捷配置（默认开）：全库纳入（含情色）**每月一轮**，完整扫完后下一次 = 完成 +**30 天**，首次开启即开始首轮。', '静默时才推进（让路规则见下条「静默让路」）：分批扫（每批 **10 部**、批间休息 **15 秒**），断点持久化、重启后续扫不从头。', '智能优先序：失败重扫 → 新入库插队小扫/最近入库 → 在追剧集 → 现有画质低 → 其余；已判定最优本轮跳过，下一月轮再看；同剧多库只扫一次。', '洗版执行失败下一静默批次重扫，不等月轮；新入库静默时插队小扫，只扫新增。', '自动扫只产候选进同一候选表，不自动执行、不花积分，执行仍由你确认；本轮完成在页面提示汇总（扫了多少、可洗多少、积分与大小双口径、失败重扫数），不推 TG。', '洗版排除：快捷配置逐类开关（ISO、原盘、情色、洗版保护、无信息 STRM；ISO/原盘/情色/洗版保护默认排除）；排除资源（含整部 ISO/原盘/无信息 STRM）仍保留在候选表并打标签，默认跳过不执行，点「全部候选」可切绿色「全部可洗版」隐藏排除项，手动改选 MP/TTD 后才参与。候选行或详情页点「洗版保护」药丸即归入洗版保护类（同剧多季一并），再点取消。'], icon: 'mdi-auto-fix', accent: 'var(--mpt-green)' },
      { title: '静默让路', pts: ['自动扫库优先级最低：MP 主程序资源订阅与老板手动作业优先，忙时让路暂停、断点保留，静默后自动续扫，不从头、不影响主程序订阅。', 'MP 主程序重作业让路：订阅搜索补全、新增订阅搜索、搜索队列、RSS 订阅刷新、下载文件整理、同步媒体服务器、订阅元数据更新、订阅刷新/关注、站点数据刷新、数据库备份、数据表清理、订阅助手巡检（下载检查/通用巡检/元数据检查/洗版检查/自动纠错）、刷流、自动备份——调度器里正在运行就让路。', 'MP 手动作业让路：手动搜索资源、手动整理入库、批量重命名/刮削改名，按搜索/整理/重命名进度信号探测。', '下载转存让路：qB 有下载中种子（每 **60 秒**复查，批内也覆盖）；TTD 近 **5 分钟**有整理记录视为转存整理中（频道监控内部队列无接口，以整理记录新近程度近似）。', 'Emby 让路：扫库任务运行中、有人播放中（不分直放/转码）。', '本插件手动作业让路：手动一键洗版扫描、洗版执行、一键补全收集/执行、首次订阅自动补全、回写确认。', '轻量作业不让路：骰子、站点签到、壁纸/推荐缓存、CookieCloud 同步、插件市场、更新检查、内存回收等高频小作业不挡扫库，否则扫库长期停摆。', '防停扫：同一外部让路原因连续超上限放行推进并记日志（进度信号 **30 分钟**、其余 **3 小时**），只放行扫库、不打断对方作业；某一路探测失败只跳过该路、不误判忙。MP AI 智能体、工作流、单条手动刮削无可靠信号，未纳入让路。'], icon: 'mdi-volume-off', accent: 'var(--mpt-green)' },
      { title: '缺集判定口径', pts: ['缺集以 Emby 追更库为准，不以磁盘文件为准：文件已整理入库、但 Emby 还没登记上，仍算缺集（比如斗破 E208，文件在库里、Emby 没登记，候选表照样列它）。', 'Emby 重复条目按 TMDB 并集：只要 Emby 库里确实有，就不算缺集。', 'Emby 账本逐集记录在库状态（一行一集），是缺集判定的依据；Emby 查不到时回退到订阅范围口径。', '电影只看整部是否入库（“已入库 / 未入库”），不按集算；电视剧按集算。'], icon: 'mdi-database-search', accent: 'var(--mpt-pink)' }
    ]
    const richSpans = (text, accent) => {
      const out = []
      text.split('**').forEach((seg, i) => {
        if (!seg) return
        if (i % 2 === 1) {
          out.push(createElementVNode('span', { style: { 'font-weight': '700', color: accent } }, seg))
        } else {
          out.push(createTextVNode(seg))
        }
      })
      return out
    }
    const flowDiagrams = [
      { title: '电影添加流程', sub: '含时间间隔', desc: '从播放器添加电影的完整链路', icon: 'mdi-movie', accent: 'var(--mpt-purple)', steps: [
        { t: '播放器添加电影', d: '你在播放器里点添加，生成一条电影订阅。MP 是唯一的事实来源。', time: '⏱ **立即** · 你点添加就生成', tag: '播放器' },
        { t: 'MP → TTD 白名单同步', d: '订阅单向同步给 TTD 白名单（电影/剧集分键隔离）。新增/删除订阅立即异步同步，MP 订阅完成后保留洗版窗口不立刻移出。', time: '⏱ 新增/删除**立即**同步 · 回写轮询每 **1 小时**顺带更新', tag: 'MP → TTD' },
        { t: '新订阅触发主动搜索', d: '新订阅添加时，TTD 主动搜一次这部电影。另两种触发：手动补搜、每周定时缺集搜索（每 **10080 分钟**）。', time: '⏱ 新订阅**立即**触发 · 每周定时 **10080 分钟**（7 天）', tag: 'TTD' },
        { t: '找资源、选片', d: '来源分两级，大类只有三种：115频道监控（免费）· 主动订阅：Re0（花积分）· 观影 · SeedHub · MP-PT。打分：片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小。电影整部算，不按集。', time: '⏱ 随搜索同步进行 · 无额外等待', tag: 'TTD' },
        { t: '转存 / 下载', d: '115：白名单命中整包照转，先拿下来，洗版留到整理侧。MP-PT：MP 下载。Re0：免费/0 分直接转存；付费仅确实缺集才解锁，单条上限跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名）。TTD 先拿到时 **2 分钟内**回写 MP，MP 看到已有且够好就不下载，不够好才用 PT 洗版替换；**2 分钟**窗口内 MP 已开始下载的可能撞上。', time: '⏱ 115 转存几分钟 · MP-PT 下载看种子速度', tag: 'TTD' },
        { t: '整理入库', d: '资源整理进媒体库目录，才算入库。下载 / 转存完成不算。', time: '⏱ 转存/下载完成后**立即**整理', tag: '整理' },
        { t: '双向回写', d: 'TTD 整理入库（电影同需 A∧B 确认）→ 回写 MP 优先级，MP 资源不优于已入库的不下载、优于才洗版。MP 入库 → 记账本，选片现查已有画质防重复扣积分。', time: '⏱ 事件监视每 **15 秒** · 整理监视每 **30 秒**（A 侧兜底 **2 分钟**）· **1 小时**轮询 · **24 小时**对账', tag: '回写' },
        { t: 'Emby 扫库、上架、通知', d: 'Emby 扫到新文件，电影上架；你收到“已入库”通知。', time: '⏱ 看 Emby 扫库设置；入库事件会触发 Emby 刷新', tag: 'Emby' }
      ] },
      { title: '电视剧添加流程', sub: '含时间间隔', desc: '以 100 多集、现更新到 80 集为例，从播放器添加订阅的完整链路', icon: 'mdi-television', accent: 'var(--mpt-pink)', steps: [
        { t: '播放器添加订阅', d: '你在播放器里点添加，生成一条电视剧订阅。MP 是唯一的事实来源。', time: '⏱ **立即**', tag: '播放器' },
        { t: '定起始集：MP 端按规则来，TTD 端不受限制', d: 'MP 端：start_episode = 最新已播 − **3**。现播到 80 集，联动从 **77 集**开始追（77–80 集是这次要拿的）。TTD 端：**不受 start_episode 限制**。TTD 可以拿 77 集之前的集（比如 1–76 集），不被这个起始集约束。· 想补 1–76 集，TTD 可以拿，或者用一键补全手动选。', time: '⏱ 订阅创建时立即确定', tag: '关键' },
        { t: 'MP → TTD 白名单同步', d: '订阅单向同步给 TTD 白名单（电影/剧集分键隔离；多季删单季保留共享订阅）。MP 是唯一事实来源。', time: '⏱ 新增/删除**立即**同步 · 回写轮询每 **1 小时**顺带更新', tag: 'MP → TTD' },
        { t: '新订阅触发主动搜索 · 逐集找', d: '新订阅添加时，TTD 主动搜 77–80 集（以及 Emby 里缺的集）。另两种触发：手动补搜、每周定时缺集搜索（每 **10080 分钟**）。来源分两级，大类只有三种：115频道监控（免费）· 主动订阅（Re0 / 观影 / SeedHub）· MP-PT。', time: '⏱ 新订阅**立即**触发 · 每周定时 **10080 分钟**（7 天）', tag: 'TTD' },
        { t: '逐集选片', d: '每集单独按 pri_order 打分：片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小。Re0 免费/0 分直接转存；付费仅某集确实缺才解锁，单条上限跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名）。', time: '⏱ 现状：逐集顺序调 TTD，**20 集约 8 分钟**，80 集全缺要**半小时以上** · 优化：先搜包再补单集', tag: 'TTD' },
        { t: '逐集转存 / 下载、逐集整理入库', d: '每集独立；115 整包照转；MP-PT 下载；TTD 先拿到某集时 **2 分钟内**回写 MP，MP 看到已有且够好就不下载，不够好才用 PT 洗版替换。', time: '⏱ 115 转存几分钟 · MP-PT 下载看种子速度', tag: 'TTD' },
        { t: '逐集双向回写', d: 'TTD 入库 → 回写 MP 优先级，MP 资源不优于 TTD 已入库的不下载、优于才洗版。MP 入库 → 记账本，选片现查已有画质防主动订阅重复扣积分。', time: '⏱ 事件监视每 **15 秒** · 整理监视每 **30 秒**（A 侧兜底 **2 分钟**）· **1 小时**轮询 · **24 小时**对账', tag: '回写' },
        { t: '持续追更', d: '81、82、83 集播出即推；每周 **10080 分钟**扫一次漏集；缺的集进一键补全候选表。', time: '⏱ 新集播出即推 · 每周 **10080 分钟**扫漏集', tag: '追更' },
        { t: 'Emby 扫库、上架、通知', d: 'Emby 扫到新文件，剧集上架；缺集判定以 Emby 为准。', time: '⏱ 看 Emby 扫库设置；入库事件会触发 Emby 刷新', tag: 'Emby' }
      ] }
    ]
    // 2.4.45 新增四张流程图（用户 2026-12-12 确认图片后入页面）：排在电影/电视剧
    // 两图下面，每行两个并列等高——第一行（矮）首次订阅自动补全｜一键洗版，
    // 第二行（高）日常追更与回写｜一键补全。双/多渠道步骤用 cols 一行并列子框
    // （MP 紫 #c084fc、TTD 蓝 #38bdf8，沿用渠道色），共同口径放 note 一行。
    const extraFlowDiagrams = [
      { title: '首次订阅自动补全', sub: '添加即补 · 匹配从严', desc: '不用等确认，补不上自动进候选表', icon: 'mdi-playlist-plus', accent: 'var(--mpt-blue)', steps: [
        { t: '订阅添加触发', d: 'SubscribeAdded 联动建 TTD 订阅后，只补本季已播缺集含最新集，未播不补；电影未入库同理。', time: '⏱ 添加当时自动跑', tag: '触发' },
        { t: '执行前三查去重', d: '账本已得、Emby 在库、在途下载/转存任一命中跳过；MP 起始集在下的不重复拿。', time: '⏱ 执行前逐集核对', tag: '去重' },
        { t: '匹配从严', d: '年份（含片名自带年份容差）、季号（屏蔽 DTS5.1 等音轨误判）、集数范围三项明确匹配，标题兼容 TMDB 英文/原名，疑似假包过滤；任一不确定进候选表。', time: '⏱ 不确定的绝不自动拿', tag: '从严' },
        { t: '三档选源', d: '', colsArrow: true, cols: [
          { label: '① 免费 TTD', text: '**≥1080p**、WEB-DL 及以上。', color: '#38bdf8' },
          { label: '② 扣积分 TTD', text: '同底线。', color: '#fbbf24' },
          { label: '③ MP 兜底', text: '同底线，前两档没有才用。', color: '#c084fc' }
        ], note: '免费 1080p 与付费 2160p 并存选免费。', time: '⏱ 先补齐，洗版后升级', tag: '选源' },
        { t: '积分护栏与分批执行', d: '单项默认 **10 分**、单次自动补全总计 **30 分**、每日默认 **100 分**（以当前配置为准）；合集大包哪怕只补 1 集，单集成本超 **2GB/集**同样跳过；转存分批核对入库。', time: '⏱ 超限进候选表', tag: '护栏' },
        { t: '补不上进候选表', d: '未补上缺集自动进候选表双方案，不用手动收集；失败分类记录，只重采一次。开关默认开。', time: '⏱ 结果记日志与记录', tag: '衔接' }
      ] },
      { title: '一键洗版流程', sub: '手动 + 自动扫库 · 扫全库', desc: '补全看缺不缺，洗版看优先级是不是更高', icon: 'mdi-swap-horizontal-bold', accent: 'var(--mpt-purple)', steps: [
        { t: '触发：手动 / 自动扫库', d: '扫描 Emby 追更实例全部媒体库（含情色，候选全部列表显示、默认跳过、筛选可见），同剧多库只扫一次。', cols: [
          { label: '手动一键洗版', text: '点一次扫全库，分批、进度可见、可取消。', color: '#c084fc' },
          { label: '自动扫库（默认开）', text: '**每月一轮**，静默时分批推进、断点续扫；新入库插队小扫、失败下一静默批次重扫。', color: '#34d399' }
        ], note: '每批 **10 部**、批间休息 **15 秒**；老板手动作业优先，自动扫让路暂停。', time: '⏱ 自动轮完成 +**30 天**下一轮，首次开启即首轮', tag: '扫描' },
        { t: '读现有质量', d: '逐部/逐集从 Emby 文件信息读分辨率、编码、大小、动态范围；读不到不臆测。', time: '⏱ 以库里实际文件为准', tag: '现有' },
        { t: '双渠道搜资源', d: '', cols: [
          { label: 'MP 渠道', text: '每部 **1 搜**；无订阅的用 TMDB ID / 剧名搜。', color: '#c084fc' },
          { label: 'TTD 渠道', text: '整剧/缺口段搜；无订阅的用 TMDB ID / 剧名搜。', color: '#38bdf8' }
        ], note: '宽松度同手动补全，不确定打药丸保留。', time: '⏱ 每部 MP **1 搜** + TTD 整剧/缺口段搜', tag: '双渠道' },
        { t: '比优先级找升级', d: '完全按 MP 优先级规则组 pri_order 比，候选明确高于现有才进候选；同画质只差体积须大 **30%** 以上。智能优先序：失败重扫 → 新入库/最近入库 → 在追 → 现有画质低 → 其余。', time: '⏱ 已判定最优本轮跳过，下一月轮再看', tag: '判定' },
        { t: '用户确认执行', d: '自动扫只产候选进同一候选表，点「全部候选」可切绿色「全部可洗版」隐藏排除项；扣积分 TTD 标明积分、同优先级选免费/低积分；执行前按最新规则复检，原选渠道被剔空时自动降级跳过，不擅自切付费渠道。', time: '⏱ 执行仍由你确认', tag: '确认' },
        { t: '替换并记录', d: '', cols: [
          { label: 'MP 下载', text: '下载后整理替换。', color: '#c084fc' },
          { label: 'TTD 转存', text: '转存后整理替换。', color: '#38bdf8' }
        ], note: '记录已洗版/洗版入库带原因；无订阅不新建订阅，只替换文件更新记录。执行失败下一静默批次自动重扫；自动轮完成在页面提示汇总，不推 TG。', time: '⏱ 失败不等月轮', tag: '执行' }
      ] },
      { title: '日常追更与回写', sub: '双渠道盯 · 自动升级', desc: '新集播出到入库回写的日常链路', icon: 'mdi-sync', accent: 'var(--mpt-green)', steps: [
        { t: '新集播出', d: '新集一播出就进入追更范围，缺集判定以 Emby 在库为准。', time: '⏱ 播出即盯', tag: '追更' },
        { t: 'MP / TTD 双渠道盯', d: '', cols: [
          { label: 'MP-PT 渠道', text: 'MP-PT 找资源。', color: '#c084fc' },
          { label: 'TTD 网盘渠道', text: '115 频道监控推、主动搜索拉。', color: '#38bdf8' }
        ], note: '双渠道并行找资源。', time: '⏱ 推负责实时，拉负责补缺', tag: '双渠道' },
        { t: '选片打分', d: '片源 → 动态范围 → 分辨率 → 高码 → 单集大小，同档免费优先。', time: '⏱ 与 PT 种子同一标尺', tag: '选片' },
        { t: '守卫校验', d: '季数、集数、年份对不上不下；已得不重复，只缺才解锁。', time: '⏱ 单项上限默认 **10 分**（以当前配置为准）、每日上限默认 **100 分**（以当前配置为准）', tag: '守卫' },
        { t: '提交下载 / 转存', d: '', cols: [
          { label: 'MP 下载', text: '提交下载。', color: '#c084fc' },
          { label: 'TTD 转存', text: '提交转存。', color: '#38bdf8' }
        ], note: '下载中事件同步状态。', time: '⏱ 状态按阶段显示', tag: '提交' },
        { t: '整理入库', d: '整理进媒体库目录才算已入库；整理失败单独标记。', time: '⏱ 下载完成不算入库', tag: '入库' },
        { t: '回写账本与 MP', d: '回写账本与 MP 优先级，Emby 确认在库后才算数。', time: '⏱ 立即回写 + 轮询兜底', tag: '回写' },
        { t: '洗版窗口自动升级', d: '窗口内比质量自动升级，已洗版写明原因；日常自动洗版不花积分。', time: '⏱ 更好才换，持平不换', tag: '洗版' }
      ] },
      { title: '一键补全流程', sub: '手动触发 · 双方案', desc: '全量缺集统计 → 双渠道搜 → 双方案 → 确认执行', icon: 'mdi-playlist-check', accent: 'var(--mpt-blue)', steps: [
        { t: '全量缺集统计', d: 'E1~最新已播 − Emby 在库，不截断；炼气十万年缺 **398 集**也全量算。', time: '⏱ 点一键补全、二次确认后开始', tag: '缺集' },
        { t: 'MP / TTD 分别按剧搜', d: '', cols: [
          { label: 'MP 渠道', text: '每剧搜 **1 次**。', color: '#c084fc' },
          { label: 'TTD 渠道', text: '整剧搜 **1 次** + 缺口段补搜（每剧上限约 **10 次**），绝不逐集搜。', color: '#38bdf8' }
        ], time: '⏱ 只读收集，暂不下载、不扣分', tag: '双渠道' },
        { t: '资源-缺集匹配', d: '每资源算覆盖缺集数、质量分（pri_order→片源→动态范围→分辨率→高码→单集大小）与积分成本；年份/季数不确定保留打药丸。', time: '⏱ 随搜索同步分析', tag: '匹配' },
        { t: '双方案优选', d: '', cols: [
          { label: 'MP 方案', text: '集合覆盖最优方案。', color: '#c084fc' },
          { label: 'TTD 方案', text: '集合覆盖最优方案。', color: '#38bdf8' }
        ], note: 'MP 与 TTD 各出一个：覆盖最多 → 质量档位一致 → 总积分最少 → 总大小最小。', time: '⏱ 方案含资源清单、覆盖/未覆盖、总积分、总大小', tag: '方案' },
        { t: '用户逐剧确认', d: '', cols: [
          { label: '选 MP 方案', text: '按 MP 方案执行。', color: '#c084fc' },
          { label: '选 TTD 方案', text: '按 TTD 方案执行。', color: '#38bdf8' },
          { label: '跳过整剧', text: '本剧不补。', color: '#94a3b8' }
        ], note: '一部剧一行，共 N 集徽标悬浮看缺集清单，推荐方案高亮。', time: '⏱ 覆盖相同比质量；质量相同 TTD 免费优先、要积分 MP 优先', tag: '确认' },
        { t: '执行补全', d: '', cols: [
          { label: 'MP 下载', text: '按方案逐个下载。', color: '#c084fc' },
          { label: 'TTD 转存', text: '按方案逐个转存。', color: '#38bdf8' }
        ], note: '去重、付费 fresh 复核、单项上限默认 **10 分**（以当前配置为准）、每日上限不变；失败只重采一次。', time: '⏱ 执行前明示总大小总积分', tag: '执行' }
      ] }
    ]
    // 联动规则条数（2.4.45 用户定图片计入）：文字规则 + 流程图（电影/电视剧 2 张
    // + 新增 4 张）。2.4.48 新增自动扫库文字条目：15 + 6 = 21 条。
    // 后端 JSON 备份 render 同步同一口径（len(rule_items) + 6）。
    const ruleTotal = ruleItems.length + flowDiagrams.length + extraFlowDiagrams.length
    // 备份里 flowCard / flowStepCard / flowGridAligned 定义在 render 函数内；
    // 此处移到 setup 内，用 h()/createElementVNode 实现，经 VNodes 组件在模板里渲染。
    const flowPalette = [
      { bg: 'rgba(167,139,250,0.12)', border: 'rgba(167,139,250,0.45)', solid: '#a78bfa' },
      { bg: 'rgba(251,191,36,0.10)', border: 'rgba(251,191,36,0.45)', solid: '#fbbf24' },
      { bg: 'rgba(96,165,250,0.12)', border: 'rgba(96,165,250,0.45)', solid: '#60a5fa' },
      { bg: 'rgba(244,114,182,0.12)', border: 'rgba(244,114,182,0.45)', solid: '#f472b6' }
    ]
    function flowStepCard(s, i) {
      const c = flowPalette[i % 4]
      const kids = [
        createElementVNode('div', { style: { display: 'flex', 'align-items': 'center', 'justify-content': 'space-between' } }, [
          createElementVNode('div', { style: { display: 'flex', 'align-items': 'center', 'min-width': '0' } }, [
            createElementVNode('span', { style: { width: '24px', height: '24px', 'border-radius': '50%', background: c.solid, color: '#1c1c1e', 'font-size': '13px', 'font-weight': '700', display: 'flex', 'align-items': 'center', 'justify-content': 'center', 'flex-shrink': '0', 'margin-right': '8px' } }, String(i + 1)),
            createElementVNode('span', { style: { 'font-size': '15px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, s.t)
          ]),
          createElementVNode('span', { style: { 'font-size': '12px', color: c.solid, border: '1px solid ' + c.solid, 'border-radius': '999px', padding: '2px 8px', 'flex-shrink': '0', 'margin-left': '8px' } }, s.tag)
        ])
      ]
      if (s.d) kids.push(createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '6px' } }, richSpans(s.d, c.solid)))
      // 双/多渠道并列子框（2.4.45）：一行排开等宽，框间可选优先箭头（三档选源）。
      if (s.cols && s.cols.length) {
        const boxes = []
        s.cols.forEach((col, ci) => {
          if (ci > 0 && s.colsArrow) boxes.push(createElementVNode('div', { style: { 'align-self': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'flex-shrink': '0' } }, '→'))
          boxes.push(createElementVNode('div', { style: { flex: '1', 'min-width': '0', background: 'var(--mpt-w-0045)', border: '1px solid ' + col.color, 'border-radius': '10px', padding: '10px 12px' } }, [
            createElementVNode('div', { style: { 'font-size': '13px', 'font-weight': '700', color: col.color } }, col.label),
            createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '4px' } }, richSpans(col.text, col.color))
          ]))
        })
        kids.push(createElementVNode('div', { style: { display: 'flex', gap: '10px', 'margin-top': '8px', 'align-items': 'stretch' } }, boxes))
      }
      if (s.note) kids.push(createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '8px' } }, richSpans(s.note, c.solid)))
      kids.push(createElementVNode('div', { style: { 'font-size': '12px', color: c.solid, 'line-height': '1.6', 'margin-top': '4px' } }, richSpans(s.time, c.solid)))
      return createElementVNode('div', { style: { background: c.bg, border: '1px solid ' + c.border, 'border-radius': '12px', padding: '12px 14px', flex: '1' } }, kids)
    }
    function flowCard(f) {
      const kids = [
        createElementVNode('div', { style: { 'font-size': '16px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, f.title + ' · ' + f.sub),
        createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'margin-top': '2px', 'margin-bottom': '12px' } }, f.desc)
      ]
      f.steps.forEach((s, i) => {
        kids.push(flowStepCard(s, i))
        if (i < f.steps.length - 1) kids.push(createElementVNode('div', { style: { 'text-align': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'line-height': '1.6' } }, '↓'))
      })
      // 步骤卡片复用 flowStepCard（外层多一个 flex:1，在块级上下堆叠布局中无视觉差异，用户 2.4.15 已确认视觉）。
      // 2.4.45：内层卡片改纵向 flex，并列等高时多余高度由步骤框均分（与确认图一致）；
      // 窄屏上下堆叠时卡片高度随内容，flex 分布无视觉差异。
      return h(resolveComponent('v-col'), { key: f.title, class: 'd-flex', cols: '12', md: '6', style: { 'box-sizing': 'border-box' } }, {
        default: () => [
          createElementVNode('div', { class: 'pa-4 rounded-lg', style: { height: '100%', width: '100%', 'box-sizing': 'border-box', display: 'flex', 'flex-direction': 'column', background: 'var(--mpt-w-0025)', border: '1px solid var(--mpt-w-007)' } }, kids)
        ]
      })
    }
    // 桌面端左右对齐版流程图（v2.3.13）：电影/电视剧第 i 步同行等高、箭头对齐；
    // 窄屏（<=960px）仍用 flowCard 上下堆叠（.flow-desk/.flow-mob 切换）。
    function flowGridAligned() {
      const maxSteps = Math.max.apply(null, flowDiagrams.map((f) => f.steps.length))
      const cells = []
      flowDiagrams.forEach((f) => {
        cells.push(createElementVNode('div', { style: { 'padding-bottom': '12px' } }, [
          createElementVNode('div', { style: { 'font-size': '16px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, f.title + ' · ' + f.sub),
          createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'margin-top': '2px' } }, f.desc)
        ]))
      })
      for (let i = 0; i < maxSteps; i++) {
        flowDiagrams.forEach((f) => {
          const s = f.steps[i]
          if (!s) { cells.push(createElementVNode('div', null, null)); return }
          const hasNext = i < f.steps.length - 1
          cells.push(createElementVNode('div', { style: { display: 'flex', 'flex-direction': 'column' } }, [
            flowStepCard(s, i),
            createElementVNode('div', { style: { 'text-align': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'line-height': '1.6', visibility: hasNext ? 'visible' : 'hidden' } }, '↓')
          ]))
        })
      }
      return createElementVNode('div', { class: 'pa-4 rounded-lg', style: { display: 'grid', 'grid-template-columns': '1fr 1fr', gap: '0 12px', background: 'var(--mpt-w-0025)', border: '1px solid var(--mpt-w-007)' } }, cells)
    }

    return {
      mptApi, apiProp, loading, snapshot, snapshotMissing, snapshotLoadFailed, pluginVersion,
      progressLoaded, notice, selectedSid, selectedShow,
      rulesOpen, onRulesToggle, gapfillConfirmPending, washConfirmPending, doCancelWashConfirm, gapfillCardRef, washCardRef, busy, candidatesExpanded, toggleCandidates,
      showNotice, showActionStart, pollSnapshotUntilFresh,
      quickCfg, qcSavingKey, qcProviders, saveQuickCfg, toggleProvider,
      doReconcile, doConfirmTransferred, doWash, doTestConnection, doGapfillCollect, doCancelGapfill, doRefreshSnapshot,
      goDetail, goOverview, onProtectChange,
      actRangeEps, actHaveEps, actMissEps, actPct, missSub,
      monEn, monTot, overdueN, unlN, orgToday, trToday, wbRounds, wbWritten, ptsVal,
      todaySpent, checkedIn, chkVal, chkIcon, chkSub,
      ttdLiveOk, embyOk, connVal, connIcon, connAccent,
      connSub, connSubHtml, connSubFull, hdrDotColor, genHhmm, genDateTime, snapshotWarn,
      runningProgress, runningProgresses, togglePause,
      bgTasks, bgStatus, bgLast, bgNext, runBgTask,
      ruleItems, richSpans, flowDiagrams, extraFlowDiagrams, ruleTotal, flowCard, flowGridAligned
    }
  }
})
</script>

<style>
/* AppPage 全局样式 —— 逐字取自备份 AppPage-v252.css 中未带 scope 的部分
   （css-fragments/global.css：第 1–71 行页面/卡片/标题栏，第 422–650 行日志区与快捷配置；
   设计令牌 :root/dark/light 块已在 styles/theme.css，此处不重复；
   PosterWall / ShowDetail / RecordsCard 各自的全局规则已在各自 .vue 里，此处不重复；
   .rec-reason-full / .mpt-latest-t2 的桌面默认态已在 RecordsCard.vue，此处不重复；
   480px 媒体查询整块取自 data-v-95330a85 片段（原带 [data-v-95330a85] 的 .gapfill-header
   已去 scope 后缀——新构建的 scope 哈希不会复现，写成普通 .gapfill-header 仍只匹配
   GapfillCard 的唯一头部；其余规则本来就是全局的）；
   .flow-desk/.flow-mob 原是联动规则 <details> 里一个 <style> 元素的内容，此处移到全局样式，
   渲染效果相同（本就是全局规则）。 */
/* 一键补全缺集候选表卡片 */
/* 全局共享样式（AppPage & Page 通用） */
.mpttd-page {
  width: 100%;
}
.mpttd-page .v-table td {
  font-variant-numeric: tabular-nums;
}
.plugin-card {
  width: 100%;
  max-width: 100%;
  flex: 1 1 100%;
  border-radius: 14px !important;
  overflow: hidden;
  background: var(--mpt-w-0016) !important;
  border: 1px solid var(--mpt-w-008) !important;
}
.plugin-card > .v-card-title {
  padding: 13px 20px !important;
  min-height: 52px;
  background: var(--mpt-w-0022);
  border-bottom: 1px solid var(--mpt-w-006);
}
.plugin-card > .v-card-text {
  padding: 16px 20px !important;
}
.card-title-icon {
  color: var(--mpt-text-3) !important;
}
.card-title-text {
  font-size: 16px;
  font-weight: 600;
  color: var(--mpt-text-1);
  letter-spacing: 0.01em;
}
.site-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 16px 20px;
  background: linear-gradient(90deg, rgba(251, 191, 36, 0.08) 0%, var(--mpt-w-002) 55%, rgba(192, 132, 252, 0.05) 100%);
  border-bottom: 1px solid var(--mpt-w-008);
}
.site-logo {
  width: 38px;
  height: 38px;
  background: rgba(251, 191, 36, 0.14);
  border: 1px solid rgba(251, 191, 36, 0.28);
}
.version-badge {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--mpt-w-008);
  color: var(--mpt-text-2c);
  font-weight: 500;
}
.hdr-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
}
.hdr-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.last-status-row {
  background: var(--mpt-w-0024);
  border: 1px solid var(--mpt-w-007);
}
/* 2.4.26（F-S8）：“共 N 集”统一样式（RecordsCard 卡片与 ShowDetail 表格共用），透明度 0.65。 */
.mpt-ep-total {
  opacity: 0.65;
}

/* ---- 运行日志筛选栏（v2.2.75 重排：筛选组在左、操作组在右，不再挤在一起） ---- */
.log-filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
  padding: 14px 16px;
  border: 1px solid var(--mpt-w-008);
  border-radius: 12px;
  background: var(--mpt-w-0025);
}
.log-filter-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  flex: 1 1 520px;
  min-width: 0;
}
.log-filter-item { flex: 0 0 auto; }
.log-filter-group .log-filter-select { flex: 3 1 0; min-width: 0; }
.log-filter-group .log-filter-keyword { flex: 4 1 0; min-width: 0; }
.log-filter-actions {
  display: flex;
  align-items: center;
  gap: 18px;
  flex: 0 0 auto;
  margin-left: auto;
}
.log-refresh-btn { min-width: 104px; letter-spacing: 0.02em; }

@media (max-width: 900px) {
  .log-filter-bar { padding: 12px; gap: 12px; }
  .log-filter-group { flex: 1 1 100%; gap: 10px; }
  .log-filter-group .log-filter-select { flex: 1 1 105px; width: auto; max-width: none; }
  .log-filter-group .log-filter-keyword { flex: 1 1 100%; max-width: none; }
  .log-filter-actions { flex: 1 1 100%; justify-content: space-between; margin-left: 0; }
}

/* ---- 运行日志列表（v2.3.19 学 TTD 日志中心：时间 / 来源徽标 / 级别药丸 / 消息） ---- */
.log-list {
  /* 贴底：按视口高度自适应，保证日志卡片一直延伸到页面底部，不留空白 */
  height: calc(100vh - 360px);
  min-height: 660px;
  overflow-y: auto;
  overflow-x: hidden;
  border: 1px solid var(--mpt-w-008);
  border-radius: 10px;
  background: var(--mpt-w-0016);
}
.log-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--mpt-w-006);
  font-size: 13px;
  line-height: 1.6;
}
.log-row:hover { background: var(--mpt-w-005); }

/* 级别标签：描边药丸（学 TTD 日志中心），细边框 + 淡底 */
/* 2.4.15：宽度 60px→68px，WARNING 七个字母左右留白宽松些（全部级别共用，列对齐不变）。 */
.log-lv {
  flex: 0 0 auto;
  width: 68px;
  text-align: center;
  padding: 1px 0;
  border-radius: 999px;
  border: 1px solid transparent;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.7;
  white-space: nowrap;
}
.log-lv-info    { color: #38bdf8; border-color: rgba(56, 189, 248, 0.45); background: rgba(56, 189, 248, 0.07); }
.log-lv-warning { color: #fbbf24; border-color: rgba(251, 191, 36, 0.45); background: rgba(251, 191, 36, 0.07); }
.log-lv-error,
.log-lv-critical { color: #f87171; border-color: rgba(248, 113, 113, 0.5); background: rgba(248, 113, 113, 0.08); }
.log-lv-debug   { color: #94a3b8; border-color: rgba(148, 163, 184, 0.45); background: rgba(148, 163, 184, 0.07); }
.log-lv-unknown { color: var(--mpt-text-3); border-color: var(--mpt-w-008); background: var(--mpt-w-006); }
/* 浅色模式：级别标签改用深色字，否则浅色字压浅底对比不足 */
html[data-glass-color-scheme="light"] .log-lv-info { color: #0369a1; border-color: rgba(3, 105, 161, 0.4); background: rgba(3, 105, 161, 0.06); }
html[data-glass-color-scheme="light"] .log-lv-warning { color: #92400e; border-color: rgba(180, 83, 9, 0.4); background: rgba(180, 83, 9, 0.06); }
html[data-glass-color-scheme="light"] .log-lv-error,
html[data-glass-color-scheme="light"] .log-lv-critical { color: #b91c1c; border-color: rgba(185, 28, 28, 0.4); background: rgba(185, 28, 28, 0.06); }
html[data-glass-color-scheme="light"] .log-lv-debug { color: #475569; border-color: rgba(71, 85, 105, 0.4); background: rgba(71, 85, 105, 0.06); }

.log-ts  { flex: 0 0 auto; width: 76px; color: var(--mpt-text-3); font-size: 12px; font-variant-numeric: tabular-nums; white-space: nowrap; }
/* 2.4.26（U-S3）：点时间展开完整时间戳时取消 76px 定宽。 */
.log-ts-open { width: auto; }
/* 来源徽标：按模块名哈希取色（学 TTD 日志中心），同名同色 */
/* v2.3.20：来源列定宽 150px（用户 2026-12-10 反馈：徽标宽窄不一，级别和消息对不齐），文字居中，超长省略 */
.log-src { flex: 0 0 150px; width: 150px; padding: 1px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 600; line-height: 1.7; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.log-src-c0 { color: #c4b5fd; background: rgba(167, 139, 250, 0.15); }
.log-src-c1 { color: #93c5fd; background: rgba(96, 165, 250, 0.15); }
.log-src-c2 { color: #67e8f9; background: rgba(34, 211, 238, 0.13); }
.log-src-c3 { color: #86efac; background: rgba(74, 222, 128, 0.13); }
.log-src-c4 { color: #fcd34d; background: rgba(251, 191, 36, 0.13); }
.log-src-c5 { color: #f9a8d4; background: rgba(244, 114, 182, 0.14); }
.log-src-cx { color: var(--mpt-text-3); background: var(--mpt-w-006); }
html[data-glass-color-scheme="light"] .log-src-c0 { color: #6d28d9; background: rgba(109, 40, 217, 0.1); }
html[data-glass-color-scheme="light"] .log-src-c1 { color: #1d4ed8; background: rgba(29, 78, 216, 0.1); }
html[data-glass-color-scheme="light"] .log-src-c2 { color: #0e7490; background: rgba(14, 116, 144, 0.1); }
html[data-glass-color-scheme="light"] .log-src-c3 { color: #15803d; background: rgba(21, 128, 61, 0.1); }
html[data-glass-color-scheme="light"] .log-src-c4 { color: #a16207; background: rgba(161, 98, 7, 0.1); }
html[data-glass-color-scheme="light"] .log-src-c5 { color: #be185d; background: rgba(190, 24, 93, 0.1); }
/* 消息完整显示：自动换行，不再截断成一行 */
.log-msg { flex: 1 1 auto; min-width: 0; color: var(--mpt-text-1);
           white-space: pre-wrap; word-break: break-word; overflow-wrap: anywhere; }

@media (max-width: 900px) {
  .log-list { height: auto; min-height: 520px; max-height: 70vh; }
  .log-row { flex-wrap: wrap; gap: 6px 10px; }
  .log-ts { width: auto; }
  .log-src { flex-basis: 120px; width: 120px; }
  .log-msg { flex: 1 1 100%; }
}

/* ---- 快捷配置药丸（v2.2.96 统一四行样式）---- */
.qc-pill {
  display: inline-flex !important;
  align-items: center;
  justify-content: center;
  font-size: 12.5px !important;
  line-height: 1 !important;
  letter-spacing: 0.02em;
  padding: 7px 15px !important;
  min-width: 0 !important;
  height: auto !important;
  border-radius: 999px !important;
  /* 未选中态 = outlined：透明底、有淡描边、muted 文字，保持低调 */
  border: 1px solid rgba(var(--v-theme-on-surface), 0.28) !important;
  background: transparent !important;
  color: var(--mpt-text-1b) !important;
  font-weight: 400 !important;
  text-transform: none !important;
  cursor: pointer;
  user-select: none;
  opacity: 0.5;
  transition: background-color .16s ease, border-color .16s ease,
              color .16s ease, box-shadow .16s ease, opacity .16s ease;
}
.qc-pill:hover {
  background: rgba(var(--v-theme-on-surface), 0.07) !important;
  opacity: 1;
}
.qc-pill:active {
  transform: scale(0.97);
}
/* v-btn 的 outlined variant 未选中态强制压回浅色（开/关与上限按钮是 v-btn） */
.qc-pill:not(.qc-pill--on) .v-btn__content {
  color: var(--mpt-text-1b) !important;
}
/* 选中态 = outlined：透明底、primary 紫描边、primary 紫字、字重 600（2.4.13，用户要求快捷配置改空心） */
.qc-pill--on {
  border-color: rgb(var(--v-theme-primary)) !important;
  background: transparent !important;
  color: rgb(var(--v-theme-primary)) !important;
  font-weight: 600 !important;
  opacity: 1;
  box-shadow: none;
}
.qc-pill--on:hover {
  background: rgba(var(--v-theme-primary), 0.08) !important;
  opacity: 1;
}
.qc-pill--on .v-btn__content {
  color: rgb(var(--v-theme-primary)) !important;
}
.qc-pill--off {
  opacity: 0.3;
  cursor: not-allowed;
}
.qc-pill--off:hover {
  background: transparent !important;
  opacity: 0.3;
}
.qc-note {
  font-size: 12px;
  line-height: 1.6;
  color: rgb(var(--v-theme-on-surface));
  opacity: 0.55;
  margin-top: 12px;
}

/* 只读药丸（TTD 侧值，不可点）：底色/描边与 outlined 未选中态对齐 */
.qc-pill--ro {
  border-color: rgba(var(--v-theme-on-surface), 0.28) !important;
  background: transparent !important;
  color: rgb(var(--v-theme-on-surface)) !important;
  font-weight: 600 !important;
  cursor: default !important;
}
.qc-pill--ro:hover {
  background: transparent !important;
}

/* ---- 快捷配置表格（v2.2.99：改用与右侧后台任务完全相同的 Vuetify v-table；行高/底色/表头/分隔线由框架统一，旧原生表格规则已删除）---- */
/* 左表 v-table 单元格内容样式（字号/颜色/不换行）；行高、内边距、底色、表头样式由 v-table（density="compact"）提供，与右侧一致 */
/* 2.4.63（老板 01:19-01:21）：快捷配置表不横滚；说明短句右对齐、悬浮看详情，
   可选项在列内换行，右边不再参差或截断。 */
.qc-vtable .v-table__wrapper { overflow-x: hidden !important; }
.qc-vtable table { width: 100%; min-width: 0; table-layout: fixed; }
.qc-td-name { font-weight: 400; white-space: nowrap; color: var(--mpt-text-1b); }
.qc-td-opts { white-space: normal; }
.qc-td-opts > * { margin: 2px 6px 2px 0; vertical-align: middle; }
.qc-td-opts > *:last-child { margin-right: 0; }
.qc-td-note { width: 116px; padding: 0 20px 0 6px !important; text-align: right; font-size: 12px; opacity: 0.5; white-space: nowrap; cursor: help; }
/* 2.4.26（U-S6）：浅色下说明文字透明度提到 0.65（对比度约 3.4:1 → 达标）；深色下 0.5 白字等效已够，不动。 */
html[data-glass-color-scheme="light"] .qc-note,
html[data-glass-color-scheme="light"] .qc-td-note {
  opacity: 0.65;
}
/* 表格内药丸：字号与单元格一致 14px */
.qc-vtable .qc-pill {
  font-size: 13.5px !important;
  padding: 5px 11px !important;
  min-height: 28px;
}
.qc-vtable .qc-pill--ro { font-size: 14px !important; }

/* ---- 窄屏双标签默认态（桌面）：原因只显示短版，「最新记录（续）」不变 ---- */

@media (max-width: 480px) {
  /* --- 卡片留白收窄，给表格多留一点宽度 --- */
  .plugin-card > .v-card-text { padding: 12px 14px !important; }
  .site-header { padding: 12px 16px; gap: 10px; }
  .gapfill-header { padding: 12px 14px !important; }

  /* --- 触点尺寸：small 提到 36px、x-small 提到 32px（HIG 方向） --- */
  .mpttd-page .v-btn--size-small { min-height: 36px; }
  /* 2.4.26（U-S8）：顶栏主按钮手机端提到 40px（后出规则，同特异度覆盖上一条的 36px）。 */
  .site-header .v-btn--size-small { min-height: 40px; }
  .mpttd-page .v-btn--size-x-small { min-height: 32px; height: auto !important; }
  .gapfill-table td button:not(.v-btn) { display: inline-flex; align-items: center; min-height: 32px; padding: 4px 10px !important; }
  .qc-pill { min-height: 36px; }
  .qc-vtable .qc-pill { min-height: 36px; }

  /* --- 转存记录总表：表定宽 640px 横向滚动，时间列定宽 96px（MM-DD HH:mm 不截断） --- */
  .rec-table table { min-width: 640px; }
  .rec-table:not(.rec-table-main) th:nth-child(2),
  .rec-table-main th:nth-child(1) { width: 96px !important; }
  /* --- 总表另：无 ID 列，表放宽到 680px，原因列至少 160px（全文约 4 行读完） --- */
  .rec-table-main table { min-width: 680px; }
  .rec-table-main th:nth-child(7) { min-width: 160px; }

  /* --- 候选表（fixed 布局）：表定宽 600px 横向滚动，96px 选择按钮不再被夹 --- */
  .gapfill-table table { min-width: 600px; }
  /* --- 候选表汇总：改 2 列堆叠 --- */
  .gapfill-summary { grid-template-columns: 1fr 1fr !important; gap: 4px 12px; }
  .gapfill-summary > div { font-size: 13px !important; }

  /* --- 未联动清单：表定宽 600px 横向滚动 --- */
  .unlinked-table { overflow-x: auto; }
  .unlinked-table table { min-width: 600px; }

  /* --- 后台任务表：实测自然宽度已够用（476px，周期/操作列均完整），不设 min-width 避免多滚 --- */

  /* --- 快捷配置表：隐藏说明列，可选项药丸允许换行 --- */
  .qc-vtable th:nth-child(3), .qc-vtable td:nth-child(3) { display: none; }
  .qc-vtable .qc-td-opts { white-space: normal; }

  /* --- 原因全文：窄屏显示完整原因（短版隐藏），居中换行 --- */
  .rec-reason-short { display: none; }
  .rec-reason-full { display: inline; white-space: pre-line; overflow-wrap: break-word; }
  .rec-table td.rec-reason-td { text-align: center; }

  /* --- 「最新记录（续）」窄屏改「最新记录 2/2」 --- */
  .mpt-latest-t1 { display: none; }
  .mpt-latest-t2 { display: inline; }
}

.flow-desk { display: block; }
.flow-mob { display: none; }
@media (max-width: 960px) {
  .flow-desk { display: none; }
  .flow-mob { display: block; }
}
</style>
