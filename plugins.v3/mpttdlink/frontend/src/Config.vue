<!-- Config —— 反推自备份 v252（dist/assets/__federation_expose_Config-96iMKgL1.js，全 509 行）。
     联邦暴露 ./Config。还原完整度：完整（脚本逐字还原，模板由 render 函数还原）。
     注意：备份的 Config 暴露文件里没有 <style> 与 scopeId；emits 声明曾含 "switch"
     但模板/脚本里从未 emit("switch")；第二阶段优化已从声明里去掉（组件从不 emit 它，
     去声明不改变任何行为），见 OPTIMIZATION.md 第 3 项。 -->
<template>
  <div class="pa-4">
    <div class="text-h6 mb-4">插件配置</div>
    <div class="text-subtitle-1 mb-2">基本</div>
    <v-row dense>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.enabled" label="启用插件" color="primary" hide-details density="compact" />
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.notify" label="发送通知（总开关）" color="primary" hide-details density="compact" />
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.auto_run" label="新建订阅后立即检查" color="primary" hide-details density="compact" />
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.start_ep_auto" label="新剧默认从最新集往前开始" color="primary" hide-details density="compact" />
      </v-col>
      <v-col cols="12" sm="4">
        <v-text-field
          v-model.number="config.start_ep_back"
          label="往前集数"
          type="number"
          min="0"
          max="10"
          hint="0–10，默认 3"
          persistent-hint
          density="compact"
          @change="clampStartEpBack"
          @blur="clampStartEpBack"
        />
      </v-col>
    </v-row>
    <v-divider class="my-4" />
    <div class="text-subtitle-1 mb-2">通知设置</div>
    <div class="text-caption text-medium-emphasis mb-2">总开关「发送通知」关则全部不发；总开关开时，关掉哪类就只停哪类。默认全开，与升级前一致。</div>
    <v-row dense>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_linked" label="已联动" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_link_failed" label="联动失败" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_unlinked" label="已取消联动" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_ingest" label="入库（含洗版入库）" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_auto_gapfill" label="自动补全" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_gapfill" label="一键补全" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_wash" label="一键洗版" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
      <v-col cols="12" sm="3">
        <v-switch v-model="config.notify_movie_oneshot" label="电影一次性搜索" color="primary" hide-details density="compact" :disabled="!config.notify" />
      </v-col>
    </v-row>
    <v-divider class="my-4" />
    <div class="text-subtitle-1 mb-2">回写与选片</div>
    <v-row dense>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.writeback" label="回写 episode_priority" color="primary" hide-details density="compact" />
        <div class="text-caption text-medium-emphasis">开启后每 1 小时检查：已转存且已入库的集按画质定档回写 episode_priority；只对分集洗版订阅生效。入库时另有立即回写（主路），轮询只做兜底。</div>
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.auto_gapfill" label="首次订阅自动补全" color="primary" hide-details density="compact" />
        <v-switch v-model="config.wash_exclude_iso" label="洗版排除 ISO（默认开，逐集排除）" color="primary" hide-details density="compact" />
        <v-switch v-model="config.wash_exclude_bdmv" label="洗版排除原盘 BDMV（默认开，逐集排除）" color="primary" hide-details density="compact" />
        <v-switch v-model="config.wash_exclude_sensitive" label="洗版排除情色（默认开，纳入扫描、全部列表显示默认跳过）" color="primary" hide-details density="compact" />
        <v-switch v-model="config.wash_exclude_protect" label="洗版排除洗版保护（默认开）" color="primary" hide-details density="compact" />
        <v-switch v-model="config.wash_exclude_strm_no_info" label="洗版排除无信息 STRM（默认关，逐集排除）" color="primary" hide-details density="compact" />
        <div class="text-caption text-medium-emphasis">与详情页快捷配置「洗版排除」同字段同步，改哪边都生效。</div>
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.selection_driver" label="选片执行器" color="primary" hide-details density="compact" />
        <div class="text-caption text-medium-emphasis">执行器开启时：新增订阅首轮与手动触发时，按值得 gate 执行选片转存（只选值得的，单集上限 10 分）；关闭时不执行任何选片转存（新增订阅仍走旧的整剧立即检查、手动补搜仍只搜索）。不新增定时搜索。审计只评估并记日志，不调转存接口、不花积分。</div>
      </v-col>
    </v-row>
    <v-divider class="my-4" />
    <div class="text-subtitle-1 mb-2">连接</div>
    <v-row dense>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="config.ttd_base"
          label="TgtoDrive 地址"
          hint="MP 容器内请填 Docker 网关地址（默认），局域网 IP 与 127.0.0.1 在容器内不通"
          persistent-hint
          density="compact"
        />
      </v-col>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="config.ttd_token"
          label="访问令牌"
          type="password"
          hint="令牌只存配置，不会出现在日志与通知中"
          persistent-hint
          density="compact"
        />
      </v-col>
    </v-row>
    <v-divider class="my-4" />
    <div class="text-subtitle-1 mb-2">账本与去重</div>
    <div class="text-body-2 text-medium-emphasis mb-3">账本与去重（Phase 1）：Emby 账本是缺判断 Gate 0（Emby 里有没有）的快速通道，账本一行就是一集的“已转存一次”去重记录。以下改动保存即生效。</div>
    <v-row dense>
      <v-col cols="12" sm="4">
        <v-select
          v-model="config.emby_server"
          :items="embyOptions"
          item-title="title"
          item-value="value"
          label="认哪个 Emby"
          hint="所有判断（缺判断、账本）都认该 Emby；选错会认错库。选项来自 MP 系统设置 → 媒体服务器。"
          persistent-hint
          density="compact"
        />
        <div v-if="embyLoadFailed" class="text-caption text-warning" style="margin-top: 4px">
          Emby 列表加载失败，<v-btn variant="outlined" size="small" density="compact" @click="loadEmbyOptions">点重试</v-btn>
        </div>
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.dedup_enabled" label="同一集只转存一次" color="primary" hide-details density="compact" />
        <div class="text-caption text-medium-emphasis">关 → 同一集多帖/多版本各自评估，可能重复花积分。</div>
      </v-col>
      <v-col cols="12" sm="4">
        <v-switch v-model="config.ledger_enabled" label="Emby 账本" color="primary" hide-details density="compact" />
        <div class="text-caption text-medium-emphasis">关 → 不查账本、每次现查 Emby（更慢）。</div>
      </v-col>
      <v-col cols="12" sm="6">
        <v-select
          v-model="config.ledger_reconcile_interval"
          :items="reconcileOptions"
          item-title="title"
          item-value="value"
          label="账本与 Emby 对账周期"
          hint="全量对账更勤 → 账本更准、Emby 读负担更大；更疏 → 账本更可能过期。轻量核对固定每天 1 次。"
          persistent-hint
          density="compact"
        />
      </v-col>
      <v-col cols="12" sm="6">
        <v-select
          v-model="config.ledger_fallback"
          :items="fallbackOptions"
          item-title="title"
          item-value="value"
          label="账本不确定时回退策略"
          hint="账本说没有/不确定时：回退现查最稳；按缺处理可能花冤枉积分；按不缺处理可能漏集。"
          persistent-hint
          density="compact"
        />
      </v-col>
    </v-row>
    <v-divider class="my-4" />
    <div class="d-flex align-center ga-3">
      <v-btn color="primary" :disabled="saving" @click="onSave">保存配置</v-btn>
      <v-btn variant="outlined" @click="emit('close')">关闭</v-btn>
      <span v-if="saved" class="text-caption text-medium-emphasis">配置已提交保存，插件将自动重载（如未生效请手动重启插件）</span>
      <span v-if="formError" class="text-caption text-error">{{ formError }}</span>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'

const props = defineProps({
  initialConfig: { type: Object, default: () => ({}) },
  api: { type: Object, default: () => ({}) },
  pluginId: { type: String, default: '' },
  sourcePluginId: { type: String, default: '' }
})
const emit = defineEmits(['save', 'close'])

const DEFAULTS = {
  enabled: false,
  notify: true,
  notify_linked: true,
  notify_link_failed: true,
  notify_unlinked: true,
  notify_ingest: true,
  notify_auto_gapfill: true,
  notify_gapfill: true,
  notify_wash: true,
  notify_movie_oneshot: true,
  auto_run: true,
  start_ep_auto: true,
  start_ep_back: 3,
  writeback: true,
  auto_gapfill: true,
  wash_exclude_iso: true,
  wash_exclude_bdmv: true,
  wash_exclude_strm_no_info: false,
  wash_exclude_sensitive: true,
  wash_exclude_protect: true,
  selection_driver: false,
  ttd_base: 'http://172.19.0.1:12366',
  ttd_token: '',
  emby_server: 'TheOne（New）',
  dedup_enabled: true,
  ledger_enabled: true,
  ledger_reconcile_interval: '1/7',
  ledger_fallback: 'emby'
}
const config = ref({ ...DEFAULTS, ...(props.initialConfig || {}) })
const clampStartEpBack = () => {
  const n = Number(config.value.start_ep_back)
  config.value.start_ep_back = Number.isFinite(n) ? Math.max(0, Math.min(10, Math.round(n))) : 3
}
clampStartEpBack()
const embyOptions = ref([
  { title: String(config.value.emby_server || DEFAULTS.emby_server), value: String(config.value.emby_server || DEFAULTS.emby_server) }
])
const reconcileOptions = [
  { title: '每天轻量 + 每 3 天全量', value: '1/3' },
  { title: '每天轻量 + 每 7 天全量', value: '1/7' },
  { title: '每天轻量 + 每 14 天全量', value: '1/14' }
]
const fallbackOptions = [
  { title: '回退现查 Emby', value: 'emby' },
  { title: '按缺处理', value: 'missing' },
  { title: '按不缺处理', value: 'present' }
]
const saved = ref(false)
const saving = ref(false)
const embyLoadFailed = ref(false)
const formError = ref('')
watch(config, () => {
  saved.value = false
  formError.value = ''
}, { deep: true })

function findEmbyItems(node) {
  if (!node || typeof node !== 'object') return null
  if (node.props && node.props.model === 'emby_server' && Array.isArray(node.props.items)) {
    return node.props.items
  }
  const children = Array.isArray(node) ? node : node.children ?? node.content ?? []
  if (Array.isArray(children)) {
    for (const child of children) {
      const found = findEmbyItems(child)
      if (found) return found
    }
  }
  if (node.props && typeof node.props === 'object') {
    for (const v of Object.values(node.props)) {
      const found = findEmbyItems(v)
      if (found) return found
    }
  }
  return null
}
// Emby 下拉选项加载（P1-19）：失败时显示“加载失败，点重试”，不静默空下拉。
const loadEmbyOptions = async () => {
  if (!props.api || typeof props.api.get !== 'function' || !props.pluginId) return
  embyLoadFailed.value = false
  try {
    const raw = await props.api.get('plugin/form/' + props.pluginId)
    const res = raw && raw.data && typeof raw.data === 'object' && ('conf' in raw.data || 'model' in raw.data) ? raw.data : raw
    const items = findEmbyItems(res && res.conf)
    if (items && items.length) {
      embyOptions.value = items.map(
        (it) => typeof it === 'string' ? { title: it, value: it } : { title: String(it.title ?? it.value), value: String(it.value ?? it.title) }
      )
    } else if (!res) {
      // 接口无返回才算加载失败；有返回但无 Emby 选项，可能是确实没配 Emby，不报错。
      embyLoadFailed.value = true
    }
  } catch {
    embyLoadFailed.value = true
  }
}
onMounted(loadEmbyOptions)

// 保存回执校验（P1-19）：emit("save") 只是发给宿主的异步保存请求，不等回执
// 就显示“已保存”不可信。保存后立即用同一通道（plugin/form）读回已保存的配置：
// 该接口返回的 model 是“默认值 + 已保存配置”合并后的值，可直接与提交值比对。
// 宿主保存是异步的，轮询等它落库（最多约 5 秒）；比对一致才置 saved，
// 不一致或读回失败时明确报错，绝不显示“已保存”。
function sameConfigValue(a, b, key) {
  if (a === b) return true
  // 令牌若被宿主打码回显（全 *），无法逐字比对，按“已保存”处理，不误报。
  if (key === 'ttd_token' && typeof a === 'string' && typeof b === 'string' && b && /^\*+$/.test(a)) return true
  return String(a) === String(b)
}
async function verifySavedConfig(submitted) {
  const keys = Object.keys(submitted)
  for (let attempt = 0; attempt < 10; attempt++) {
    try {
      const raw = await props.api.get('plugin/form/' + props.pluginId)
      const res = raw && raw.data && typeof raw.data === 'object' && ('conf' in raw.data || 'model' in raw.data) ? raw.data : raw
      const model = res && res.model && typeof res.model === 'object' ? res.model : null
      if (model) {
        const mismatched = keys.filter((k) => !sameConfigValue(model[k], submitted[k], k))
        if (mismatched.length === 0) return { ok: true }
        if (attempt === 9) return { ok: false, mismatched }
      }
    } catch (e) {
      if (attempt === 9) return { ok: false, readError: true }
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  return { ok: false, readError: true }
}
async function onSave() {
  clampStartEpBack()
  const base = String(config.value.ttd_base || '').trim()
  if (base && !/^https?:\/\//i.test(base)) {
    formError.value = 'TgtoDrive 地址格式不对，请以 http:// 或 https:// 开头。'
    return
  }
  formError.value = ''
  const submitted = { ...config.value }
  emit('save', submitted)
  if (!props.api || typeof props.api.get !== 'function' || !props.pluginId) {
    // 没有回读通道时不谎报成功：宿主未提供 api，无法校验。
    formError.value = '已提交保存，但无法回读校验（宿主未提供配置读取接口），请到插件列表确认是否生效。'
    return
  }
  saving.value = true
  const result = await verifySavedConfig(submitted)
  saving.value = false
  if (result.ok) {
    saved.value = true
  } else if (result.readError) {
    formError.value = '保存后回读配置失败，请检查网络后重试；不要以“已保存”为准。'
  } else {
    formError.value = '保存校验不一致（' + (result.mismatched || []).join('、') + ' 与提交值不符），配置可能未保存成功，请重试。'
  }
}
</script>
