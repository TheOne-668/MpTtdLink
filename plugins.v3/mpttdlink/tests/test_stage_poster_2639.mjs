// v2.6.39：阶段明细成组倒序 + 海报角标链 + 右下相对时间
import assert from 'node:assert'
import { sortStageDetailRows, posterTopBadge, downloadRelText } from '../frontend/src/utils/helpers.js'

// 主行 A 首次早、最终晚；B 首次晚、最终早。阶段行继承 first_at 散排输入。
const aMain = { sid: 1, title: 'A', eps: 'S01E01', transfer_at: '2026-12-21 08:00:00', organize_at: '2026-12-21 12:00:00', display_at: '2026-12-21 12:00:00' }
const aStage = { sid: 1, title: 'A', eps: 'S01E01', stage_hidden_default: true, transfer_at: '2026-12-21 08:00:00', organize_at: '2026-12-21 11:00:00', display_at: '2026-12-21 11:00:00' }
const bMain = { sid: 2, title: 'B', eps: 'S01E02', submit_at: '2026-12-21 09:00:00', organize_at: '2026-12-21 09:30:00', display_at: '2026-12-21 09:30:00' }
const bStage = { sid: 2, title: 'B', eps: 'S01E02', stage_hidden_default: true, submit_at: '2026-12-21 09:00:00', display_at: '2026-12-21 09:10:00' }
const scrambled = [aStage, bStage, aMain, bMain]
const byFirst = sortStageDetailRows(scrambled, 'first')
assert.deepEqual(byFirst.map(r => r.title + (r.stage_hidden_default ? '*' : '')), ['B', 'B*', 'A', 'A*'], '按首次：B组在前，阶段跟随主行，组内时间倒序')
const byFinal = sortStageDetailRows(scrambled, 'final')
assert.deepEqual(byFinal.map(r => r.title + (r.stage_hidden_default ? '*' : '')), ['A', 'A*', 'B', 'B*'], '按最终：A组在前')
for (const rows of [byFirst, byFinal]) {
  for (let i = 0; i + 1 < rows.length; i += 2) {
    assert.ok(rows[i].display_at >= rows[i + 1].display_at, '组内左侧时间倒序')
  }
}

// 电影角标链
assert.equal(posterTopBadge({ state: 'S', isMovie: true, posterWall: true, bestVersion: 1, obtained: true, priority: 100 })[0], '已暂停')
assert.equal(posterTopBadge({ state: 'R', isMovie: true, posterWall: true, bestVersion: 1, obtained: true, priority: 100 })[0], '顶档')
assert.equal(posterTopBadge({ state: 'R', isMovie: true, posterWall: true, bestVersion: 1, obtained: true, priority: 99 })[0], '洗版')
assert.equal(posterTopBadge({ state: 'R', isMovie: true, posterWall: true, bestVersion: 0, obtained: true, priority: 100 }), null, '未开洗版留白')
assert.equal(posterTopBadge({ state: 'R', isMovie: true, posterWall: true, bestVersion: 1, obtained: false, priority: 100 }), null, '未入库留白')
// 剧集角标链：暂停 > 今日缺 > 已完结 > 洗版
assert.equal(posterTopBadge({ state: 'P', posterWall: true, todayMissN: 2, bestVersion: 1, haveN: 5 })[0], '待定')
assert.equal(posterTopBadge({ state: 'R', posterWall: true, todayMissN: 2, unairedN: 3, bestVersion: 1, haveN: 5 })[0], '缺 2 集')
assert.equal(posterTopBadge({ state: 'R', posterWall: true, unairedN: 0, bestVersion: 1, haveN: 5 })[0], '已完结')
assert.equal(posterTopBadge({ state: 'R', posterWall: true, unairedN: 3, bestVersion: 1, haveN: 5 })[0], '洗版')
assert.equal(posterTopBadge({ state: 'R', posterWall: true, unairedN: 3, bestVersion: 1, haveN: 0 }), null, '零入库不显洗版')
assert.equal(posterTopBadge({ state: 'R', posterWall: true, unairedN: 3, bestVersion: 0, haveN: 5 }), null)

// 右下相对时间
const now = Date.parse('2026-12-21T12:00:00')
assert.equal(downloadRelText('', now), '')
assert.equal(downloadRelText('2026-12-21 11:30:00', now), '⬇刚刚')
assert.equal(downloadRelText('2026-12-21 09:00:00', now), '⬇3小时前')
assert.equal(downloadRelText('2026-12-20 11:00:00', now), '⬇昨天')
assert.equal(downloadRelText('2026-12-18 12:00:00', now), '⬇3天前')
assert.equal(downloadRelText('2026-12-22 12:00:00', now), '', '未来时间不显')
console.log('stage+poster 2639 ok')

// 明细显隐完全由口径控制（无手动开关）
import { stageDetailForSortMode } from '../frontend/src/utils/helpers.js'
assert.equal(stageDetailForSortMode('final'), true, '按最终入库显示各阶段明细')
assert.equal(stageDetailForSortMode('first'), false, '按首次获取只显最初来源主行')
assert.equal(stageDetailForSortMode(''), false)
// 无手动明细开关守卫
import { readFileSync } from 'node:fs'
const recVue = readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')
assert.ok(!recVue.includes('label="显示各阶段明细"'), '明细开关已去掉')
assert.ok(recVue.includes('const showStageDetail = computed'), '明细由口径派生')
console.log('sort-detail linkage 2639 ok')
