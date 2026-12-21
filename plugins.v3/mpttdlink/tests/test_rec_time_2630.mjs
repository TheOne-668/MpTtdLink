// v2.6.30 recTimeTip 校验前置 / isTtdOrigin / 真实提交时间回归
import assert from 'node:assert'
import { recTimeTip, normalizeRecord } from '../frontend/src/utils/helpers.js'
const tip = (r) => recTimeTip(r).map((x) => `${x.label}:${x.value}`).join(' | ')

// 非已转存 + 初始=整理同刻 + 无真实证据(origin_at_raw 推断) → 网盘转存 —
const fake = {
  channel: 'cloud', status: '已入库', source: '主动订阅（观影）',
  origin_source: '主动订阅 · 观影',
  origin_at_raw: '2026-12-21 07:57:41', transfer_at: '',
  organize_at: '2026-12-21 07:57:41', at_raw: '2026-12-21 07:57:41',
  emby_at: '2026-12-21 07:58:00', storage_stage: 'SHARE_STRM',
}
const t1 = tip(fake)
assert.ok(t1.includes('网盘转存:—'), t1)
assert.ok(t1.includes('整理完成:12-21 07:57:41'), t1)

// 真实 transfer_at(台账继承)早于整理 → 显示真实转存 + 总耗时
const real = { ...fake, transfer_at: '2026-12-21 07:56:04', submit_evidence: true }
const t2 = tip(real)
assert.ok(t2.includes('网盘转存:12-21 07:56:04'), t2)
assert.ok(t2.includes('总耗时:'), t2)

// 已转存阶段同刻不误清
const transferred = {
  channel: 'cloud', status: '已转存', source: '主动订阅（观影）',
  origin_at_raw: '2026-12-21 07:56:04', transfer_at: '',
  organize_at: '2026-12-21 07:56:04', at_raw: '2026-12-21 07:56:04',
}
assert.ok(tip(transferred).includes('网盘转存:12-21 07:56:04'), tip(transferred))

// TTD 历史行 channel=pt 不误标下载提交，显网盘转存
const ttdHist = {
  channel: 'pt', is_ttd_history: true, downloader: 'TTD',
  status: '已入库', source: '主动订阅（观影）',
  origin_source: '主动订阅 · 观影',
  transfer_at: '2026-12-21 01:00:00', submit_at: '',
  organize_at: '2026-12-21 02:00:00', at_raw: '2026-12-21 02:00:00',
  emby_at: '2026-12-21 02:01:00',
}
const t3 = tip(ttdHist)
assert.ok(!t3.includes('下载提交'), t3)
assert.ok(t3.includes('网盘转存:12-21 01:00:00'), t3)

// PT 分享行继承真实 submit_at → 下载提交真实时间，不显整理时刻
const ptShare = {
  channel: 'cloud', status: '已入库', source: 'MP-PT/观众',
  origin_source: 'MP-PT/观众', submit_at: '2026-12-21 01:00:00',
  submit_evidence: true, organize_at: '2026-12-21 05:00:00',
  at_raw: '2026-12-21 05:00:00', emby_at: '2026-12-21 05:01:00',
  storage_stage: 'SHARE_STRM',
}
const t4 = tip(ptShare)
assert.ok(t4.includes('下载提交:12-21 01:00:00'), t4)
assert.ok(t4.includes('整理完成:12-21 05:00:00'), t4)

// PT 无 submit 证据不拿 at_raw(整理)冒充
const ptNoEvidence = { ...ptShare, submit_at: '', submit_evidence: false }
assert.ok(tip(ptNoEvidence).includes('下载提交:—'), tip(ptNoEvidence))

// normalizeRecord 云盘行透传 submit_at/downloader
const n = normalizeRecord(
  { title: '片', eps: '电影', status: '已入库', source: 'MP-PT/观众',
    submit_at: '2026-12-21 01:00:00', downloader: 'qb',
    at_raw: '2026-12-21 05:00:00' }, 'cloud')
assert.equal(n.submit_at, '2026-12-21 01:00:00')
assert.equal(n.downloader, 'qb')

console.log('test_rec_time_2630 ok')
