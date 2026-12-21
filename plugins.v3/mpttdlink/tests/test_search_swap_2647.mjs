// v2.6.47 搜索框与计数徽章对掉（哥哥定：搜索在左、计数在右）
import assert from 'node:assert'
import fs from 'node:fs'

const rec = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')

assert.equal(rec.split('class="rec-search"').length - 1, 1, '搜索框只剩一个')
assert.equal(rec.split('>重置</v-btn>').length - 1, 1, '重置按钮只剩一个')
assert.equal(rec.split('{{ hint }}').length - 1, 1, '计数徽章只剩一个')

const summaryIdx = rec.indexOf('class="rec-table-summary"')
const searchIdx = rec.indexOf('class="rec-search"')
const hintIdx = rec.indexOf('{{ hint }}', summaryIdx)
const statusIdx = rec.indexOf('状态：', summaryIdx)
const channelIdx = rec.indexOf('渠道：', summaryIdx)
const resetIdx = rec.indexOf('>重置</v-btn>')
assert.ok(summaryIdx > -1 && searchIdx > summaryIdx, '搜索框在转存记录行')
assert.ok(searchIdx < hintIdx && hintIdx < statusIdx, '搜索框在计数左侧、都在筛选行之前')
const between = rec.slice(searchIdx, hintIdx)
assert.ok(!between.includes('<v-btn'), '搜索框与计数之间无按钮，紧邻成组')
assert.ok(resetIdx > statusIdx && resetIdx > channelIdx, '重置仍在状态/渠道筛选行内、排在渠道之后')
const resetLine = rec.slice(rec.lastIndexOf('<v-btn', resetIdx), resetIdx)
assert.ok(resetLine.includes('margin-left: auto'), '重置靠状态行最右侧')
assert.ok(rec.includes('@click.stop @keydown.stop'), '点搜索/计数不触发展开/收起')
assert.ok(rec.includes('flex: 0 0 200px'), '搜索框大小不变 200px')
console.log('test_search_swap_2647 OK')
