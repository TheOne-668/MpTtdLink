// v2.6.40 双排序左侧严格倒序 + 积分行体积 + 扣积分末位 + 搜索框加长
import assert from 'node:assert'
import fs from 'node:fs'
import { recFirstAt, recFinalAt, recModeText, recSortTsMode, sortStageDetailRows, qualAndTip } from '../frontend/src/utils/helpers.js'

// 截图复刻：提交/整理交叉，两种口径左侧都必须严格倒序
const rows = [
  { title: '一斩苍穹', submit_at: '2026-12-21 09:00:00', organize_at: '2026-12-21 10:13:00', at_raw: '2026-12-21 10:13:00' },
  { title: '扬名立万', transfer_at: '2026-12-21 08:41:00', organize_at: '2026-12-21 12:21:00', at_raw: '2026-12-21 12:21:00' },
  { title: '家在澳门', submit_at: '2026-12-21 08:36:00', organize_at: '2026-12-21 09:24:00', at_raw: '2026-12-21 09:24:00' },
  { title: '失控玩家', transfer_at: '2026-12-21 07:57:00', organize_at: '2026-12-21 12:22:00', at_raw: '2026-12-21 12:22:00' },
]
for (const mode of ['first', 'final']) {
  const sorted = [...rows].sort((a, b) => recSortTsMode(b, mode) - recSortTsMode(a, mode))
  const texts = sorted.map((r) => recModeText(r, mode))
  assert.deepEqual(texts, [...texts].sort().reverse(), `${mode} 左侧严格倒序: ${texts}`)
}
assert.equal(recFirstAt(rows[1]), '2026-12-21 08:41:00', '首次=转存时间')
assert.equal(recFinalAt(rows[1]), '2026-12-21 12:21:00', '最终=入库时间')
assert.equal(recModeText(rows[0], 'first'), '12-21 09:00')
assert.equal(recModeText(rows[0], 'final'), '12-21 10:13')

// 明细平排：同文件旧阶段行不得挡在新行之前
const stages = [
  { title: '扬名立万', organize_at: '2026-12-21 12:21:00', stage_hidden_default: true },
  { title: '扬名立万', organize_at: '2026-12-21 08:41:00' },
  { title: '家在澳门', organize_at: '2026-12-21 09:24:00' },
]
const flat = sortStageDetailRows(stages, 'final').map((r) => recModeText(r, 'final'))
assert.deepEqual(flat, ['12-21 12:21', '12-21 09:24', '12-21 08:41'], '明细平排严格倒序')

// 扣分记录画质·体积·积分三段齐全（helper 暴露 size，模板拼接）
const q = qualAndTip({ channel: 'cloud', resolution: '2160p', quality: 'BluRay', size: '12.1GB', points: 4 }).qual
assert.equal(q.q, '2160p BluRay'); assert.equal(q.size, '12.1GB'); assert.equal(q.pts, '4 分')
assert.equal(q.text, '2160p BluRay · 12.1GB · 4 分')

// 模板/样式回归：积分行拼体积、扣积分末位、搜索框 280px、电影角标暗紫
const rec = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')
assert.ok(rec.includes("r._qual.size"), '总表积分行显体积')
assert.ok(rec.includes("if (a === '扣积分') return 1"), '扣积分最后一位')
assert.ok(rec.includes('flex: 0 0 200px; width: 200px; min-width: 200px'), '搜索框与一键洗版同长200不挤短（2.6.41）')
assert.ok(rec.includes("recModeText(r, sortMode)"), '总表左侧口径时间')
const show = fs.readFileSync(new URL('../frontend/src/components/ShowDetail.vue', import.meta.url), 'utf8')
assert.ok(show.includes('r._qual.size'), '详情页积分行显体积')
const poster = fs.readFileSync(new URL('../frontend/src/components/PosterWall.vue', import.meta.url), 'utf8')
assert.ok(poster.includes('rgba(17, 17, 20, 0.78)'), '电影角标黑色系（2.6.41）')
const app = fs.readFileSync(new URL('../frontend/src/AppPage.vue', import.meta.url), 'utf8')
assert.ok(app.includes("(shareLedger.total || 0) > 0 ? 'var(--mpt-red)'"), '台账有失败条数标红')
assert.ok(app.includes('loadShareLedger(false)'), '台账条数加载即读')
console.log('strict sort 2640 ok')
