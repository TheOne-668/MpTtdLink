// v2.6.38 双排序口径：按首次获取 first_at / 按最终入库 final_at
import assert from 'node:assert'
import { recFirstTs, recFinalTs, recSortTsMode } from '../frontend/src/utils/helpers.js'

// A 先提交后入库（转 STRM 晚），B 后提交先入库
const a = { transfer_at: '2026-12-21 08:00:00', organize_at: '2026-12-21 12:00:00', at_raw: '2026-12-21 12:00:00' }
const b = { submit_at: '2026-12-21 09:00:00', organize_at: '2026-12-21 09:30:00', emby_at: '2026-12-21 09:31:00', at_raw: '2026-12-21 09:30:00' }
const byFirst = [a, b].sort((x, y) => recSortTsMode(y, 'first') - recSortTsMode(x, 'first'))
assert.equal(byFirst[0], b, '按首次获取：B 提交晚排前')
const byFinal = [a, b].sort((x, y) => recSortTsMode(y, 'final') - recSortTsMode(x, 'final'))
assert.equal(byFinal[0], a, '按最终入库：A 整理晚排前')

// first 取 submit/transfer/origin 最早真实值
assert.ok(recFirstTs({ submit_at: '2026-12-21 10:00:00', transfer_at: '2026-12-21 09:00:00' })
  < recFirstTs({ submit_at: '2026-12-21 10:00:00' }))
// final 取 organize/emby 最晚；全缺退回原时间不为 0
assert.ok(recFinalTs({ organize_at: '2026-12-21 10:00:00', emby_at: '2026-12-21 11:00:00' })
  > recFinalTs({ organize_at: '2026-12-21 10:00:00' }))
assert.ok(recFirstTs({ at_raw: '2026-12-21 10:00:00' }) > 0)
assert.ok(recFinalTs({ at_raw: '2026-12-21 10:00:00' }) > 0)
// 补录恒末尾
assert.equal(recSortTsMode({ is_backfill: true, transfer_at: '2026-12-21 10:00:00' }, 'first'), 0)
assert.equal(recSortTsMode({ is_backfill: true, organize_at: '2026-12-21 10:00:00' }, 'final'), 0)
console.log('dual sort 2638 ok')
