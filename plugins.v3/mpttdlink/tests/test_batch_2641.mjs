// v2.6.41：黑色角标/同长搜索框/TTD搜索改名排序/多来源悬浮详细
import assert from 'node:assert'
import fs from 'node:fs'
import { normalizeRecord, originTip } from '../frontend/src/utils/helpers.js'

const rec = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')
// 渠道顺序：全部 → MP-PT → TTD搜索 → 115频道监控 → 115网盘
const chanBlock = rec.slice(rec.indexOf('const channelOptions'))
const order = [...chanBlock.matchAll(/\{ label: '([^']+)', value: '([^']+)' \}/g)]
  .map((m) => m[1]).filter((x) => ['全部', 'MP搜索', 'MP-RSS', 'TTD搜索', '频道监控', '手动链接', '115网盘'].includes(x))
assert.deepEqual(order.slice(0, 7), ['全部', 'MP搜索', 'MP-RSS', 'TTD搜索', '频道监控', '手动链接', '115网盘'], `渠道顺序 ${order}`)
assert.ok(rec.includes('flex: 0 0 200px; width: 200px; min-width: 200px; max-width: 200px'), '搜索框同长不挤短')
const plan = fs.readFileSync(new URL('../frontend/src/components/PlanCard.vue', import.meta.url), 'utf8')
assert.ok(plan.includes('.plan-search { flex: 0 1 200px; max-width: 200px; }'), '一键洗版搜索框200px基准')
const poster = fs.readFileSync(new URL('../frontend/src/components/PosterWall.vue', import.meta.url), 'utf8')
assert.ok(poster.includes('background: rgba(17, 17, 20, 0.78)'), '电影角标黑色系')
assert.ok(!poster.includes('rgba(76, 29, 149'), '旧深紫角标已去')

// origin_detail 归一化透传 + 悬浮逐行展示
const detail = '多站构成（按集）：\n· 观众：S01 E404（1集）\n· 馒头：S01 E399（1集）\n其余 3 集无详细来源证据'
const nr = normalizeRecord({
  title: '炼气十万年', eps: 'S01E01,E02,E399,E400,E404', status: '已入库',
  source: 'MP-PT', source_cat: 'MP-PT', source_sub: '多站',
  origin_source: 'MP-PT · 多站', origin_detail: detail,
  organize_method: '115/网盘整理',
}, 'pt', {})
assert.equal(nr.origin_detail, detail, 'pt 行透传 origin_detail')
const tip = originTip(nr)
assert.ok(tip.includes('最初来源：MP-PT / 多站'), tip)
assert.ok(tip.includes('· 观众：S01 E404（1集）'), tip)
assert.ok(tip.includes('· 馒头：S01 E399（1集）'), tip)
assert.ok(tip.includes('其余 3 集无详细来源证据'), tip)
assert.ok(tip.includes('整理方式：115/网盘整理'), tip)
const nc = normalizeRecord({
  title: '某剧', eps: 'S01E01-E04', status: '已入库', source: '主动订阅（多渠道）',
  source_cat: '主动订阅', source_sub: '多渠道', origin_source: '主动订阅 · 多渠道',
  origin_detail: '多渠道构成（按集）：\n· 观影：S01 E01-E02（2集）\n· Re0：S01 E03-E04（2集）',
}, 'cloud', {})
assert.ok(originTip(nc).includes('· Re0：S01 E03-E04（2集）'), originTip(nc))
console.log('batch 2641 frontend ok')
