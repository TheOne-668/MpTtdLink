// v2.6.46 计数移搜索框左侧 + 重置回状态行最右侧（哥哥定）；2.6.47 搜索与计数对掉后断言同步新序
import assert from 'node:assert'
import fs from 'node:fs'

const rec = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')

assert.equal(rec.split('class="rec-search"').length - 1, 1, '搜索框只剩一个')
assert.equal(rec.split('>重置</v-btn>').length - 1, 1, '重置按钮只剩一个')

const summaryIdx = rec.indexOf('class="rec-table-summary"')
const hintIdx = rec.indexOf('{{ hint }}', summaryIdx)
const searchIdx = rec.indexOf('class="rec-search"')
const statusIdx = rec.indexOf('状态：', summaryIdx)
const channelIdx = rec.indexOf('渠道：', summaryIdx)
const resetIdx = rec.indexOf('>重置</v-btn>')
assert.ok(summaryIdx > -1 && hintIdx > summaryIdx, '计数徽章在转存记录行')
assert.ok(searchIdx < hintIdx && hintIdx < statusIdx, '搜索框在计数左侧（2.6.47 对掉）、都在筛选行之前')
const between = rec.slice(searchIdx, hintIdx)
assert.ok(!between.includes('<v-btn'), '搜索框与计数之间无按钮，紧邻成组')
assert.ok(resetIdx > statusIdx && resetIdx > channelIdx, '重置在状态/渠道筛选行内、排在渠道之后')
const resetLine = rec.slice(rec.lastIndexOf('<v-btn', resetIdx), resetIdx)
assert.ok(resetLine.includes('margin-left: auto'), '重置靠状态行最右侧')
assert.ok(rec.includes('@click.stop @keydown.stop'), '点计数/搜索不触发展开/收起')
assert.ok(rec.includes('flex: 0 0 200px'), '搜索框大小不变 200px')
console.log('test_search_swap_2646 OK')
