// v2.6.28 终极规格前端 helpers 回归（#2/#3/#4/#5/#6/#8/#10/#11/#14）
import assert from 'node:assert'
import {
  recTimeTip, recSortTs, recDisplayAt, recDisplayText,
  statusBadgeStyle, normStatusText, computeQualPts, groupPackRecords, compactStageSub,
} from '../frontend/src/utils/helpers.js'

const tipText = (r) => recTimeTip(r).map((x) => `${x.label}:${x.value}`).join(' | ')

// #2/#3 主动删除：禁待整理/待入库/总耗时/已等待/替代位置，最初来源不拼时间
const aborted = {
  channel: 'cloud', status: '下载失败', reason: '主动删除',
  origin_source: '主动订阅 · Re0', origin_at_raw: '2026-12-20 01:00:00',
  transfer_at: '2026-12-20 01:00:00', organize_at: '', emby_at: '2026-12-21 01:00:00',
  storage_stage: 'SHARE_STRM', at_raw: '2026-12-20 01:00:00',
}
const t1 = tipText(aborted)
assert.ok(!/待整理|待入库|总耗时|已等待|分享 STRM/.test(t1), t1)
assert.ok(t1.includes('当前位置:已删除'), t1)
assert.ok(t1.includes('最初来源:TTD 搜索 / Re0'), t1)
assert.ok(!t1.includes('12-20 01:00') || t1.includes('网盘转存'), t1)

// #4 emby 空不抄 organize_at；总耗时 max(org,emby)-初始
const done = {
  channel: 'cloud', status: '已入库', source: '主动订阅（观影）',
  transfer_at: '2026-12-21 01:00:00', organize_at: '2026-12-21 02:00:00',
  emby_at: '', at_raw: '2026-12-21 02:00:00', storage_stage: 'SHARE_STRM',
}
const t2 = tipText(done)
assert.ok(t2.includes('Emby 入库:已入库（时间未记录）'), t2)
assert.ok(t2.includes('总耗时:1 小时'), t2)
assert.ok(!t2.includes('已等待'), t2)

// #4 洗版倒挂已刷新（原建档）
const wash = { ...done, status: '已洗版', emby_at: '2026-12-20 02:00:00' }
assert.ok(tipText(wash).includes('已刷新（原建档 12-20 02:00）'), tipText(wash))

// #5 display_at 单一主时间
const rec = { status: '已入库', at_raw: '2026-12-20 07:31:00', organize_at: '2026-12-21 01:10:00' }
assert.equal(recDisplayAt(rec), '2026-12-21 01:10:00')
assert.equal(recDisplayText(rec), '12-21 01:10')
assert.equal(recSortTs(rec), recSortTs({ status: '已转存', at_raw: '2026-12-21 01:10:00' }))

// #10 颜色
assert.equal(statusBadgeStyle('已删除')[0], 'var(--mpt-text-3)')
assert.equal(statusBadgeStyle('主动删除')[0], 'var(--mpt-text-3)')
assert.equal(statusBadgeStyle('下载失败')[0], 'var(--mpt-red)')
assert.equal(statusBadgeStyle('整理失败')[0], 'var(--mpt-red)')
assert.equal(normStatusText('下载失败', { reason: '主动删除' }), '主动删除')

// #14 画质空不显 TTD；混排紧凑子行
assert.equal(computeQualPts({ channel: 'pt', downloader: 'TTD' }).text, '—')
assert.deepEqual(
  compactStageSub({ organize_method: '115/分享整理', origin_source: '主动订阅 · 观影' }),
  { cat: '观影', sub: '→ STRM' })
assert.deepEqual(
  compactStageSub({ organize_method: '115/分享整理', source_cat: '115存量' }),
  { cat: '115存量', sub: '→ STRM' })

// #6/#11 洗版覆盖不拼原因 + 同批入库扣重叠集
const pack = groupPackRecords([
  { title: '剧', source: '主动订阅（观影）', status: '已入库', eps: 'S01E01、E02、E03',
    at_raw: '2026-12-21 03:38:00', channel: 'cloud', resolution: '2160p' },
  { title: '剧', source: '主动订阅（观影）', status: '已洗版', eps: 'S01E02',
    reason: '洗版覆盖：DD+ > AAC', at_raw: '2026-12-21 03:39:00', channel: 'cloud', resolution: '2160p' },
])
const inRow = pack.find((r) => r.status === '已入库')
assert.ok(inRow, JSON.stringify(pack))
assert.ok(!/E02/.test(inRow.eps), inRow.eps)

console.log('records ultimate 2628 mjs ok')
