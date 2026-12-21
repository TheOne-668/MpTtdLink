// v2.6.45 搜索框换计数位 + 计数移标题旁（哥哥定）
import assert from 'node:assert'
import fs from 'node:fs'

const rec = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')

// 只有一个搜索框
assert.equal(rec.split('class="rec-search"').length - 1, 1, '搜索框只剩一个')

const summaryIdx = rec.indexOf('class="rec-table-summary"')
const titleIdx = rec.indexOf('转存记录', summaryIdx)
const hintIdx = rec.indexOf('{{ hint }}', summaryIdx)
const searchIdx = rec.indexOf('class="rec-search"')
const filterBarIdx = rec.indexOf('状态：', summaryIdx)
assert.ok(summaryIdx > -1 && titleIdx > summaryIdx, '转存记录标题在 summary 行')
assert.ok(searchIdx > titleIdx && searchIdx < hintIdx, '搜索框在计数徽章之前（2.6.47 对掉，搜索在左）')
assert.ok(hintIdx > searchIdx && hintIdx < filterBarIdx, '计数徽章在转存记录行右侧、筛选行之前')
assert.ok(rec.includes('flex: 0 0 auto">{{ hint }}'), '计数徽章在搜索框右侧成组（2.6.47）')
assert.ok(rec.includes('@click.stop @keydown.stop'), '点搜索不触发展开/收起')
assert.ok(rec.includes('if (keyword.value) showFullTable.value = true'), '收起时搜索自动展开')
assert.ok(rec.includes('flex: 0 0 200px'), '搜索框大小不变 200px')
console.log('test_search_swap_2645 OK')
