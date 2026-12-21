// 2.6.48 前端回归：来源渠道白名单 / 终态默认隐藏 / 旧称同步消费点
import assert from 'node:assert'
import fs from 'node:fs'
import { channelCodeOf, dispRecordCat, dispRecordSub, splitSource } from '../frontend/src/utils/helpers.js'

const vue = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')
const helpers = fs.readFileSync(new URL('../frontend/src/utils/helpers.js', import.meta.url), 'utf8')

// ④ 来源白名单：TTD 只观影/Re0/扣积分，MP 只站点+多站，全部显全部
assert.ok(vue.includes('function channelSubAllowed(cat, sub)'), '白名单函数存在')
assert.ok(vue.includes("['观影', 'Re0', '扣积分'].includes(sub)"), 'TTD 白名单')
assert.ok(vue.includes("if (cat === 'all') return true"), '全部渠道白名单放行(行隐藏)')
assert.ok(vue.includes("filterChannel !== 'all' && channelSubOptions.length > 1"), '2.6.49 全部渠道隐藏来源行')
assert.ok(vue.includes("if (a === '扣积分') return 1"), '扣积分恒末位保留')

// ⑥ 终态默认隐藏、筛选可见
assert.ok(vue.includes('terminalStatus'), '终态默认隐藏谓词')
for (const st of ['已删除', '下载失败', 'ignored', 'unrecognized']) {
  assert.ok(vue.includes(`'${st}'`), `终态含 ${st}`)
}
assert.ok(vue.includes("st === '失败'"), '失败筛选保留')

// ③/⑤ 前端分类：MP 证据优先、TTD搜索新称可认
assert.equal(channelCodeOf({ source_cat: 'MP-PT', source: 'MP-PT · 春天', is_ttd_history: true }), 'unknown', 'MP-PT 不误标 TTD')
assert.equal(channelCodeOf({ source_cat: 'TTD搜索', source: 'TTD搜索 · 观影' }), 'ttd_search', '新称认 TTD搜索')
assert.equal(dispRecordCat({ source_cat: 'TTD搜索', source: 'TTD搜索 · Re0', source_sub: 'RE0' }), 'TTD搜索')
assert.equal(dispRecordSub({ source_sub: 'RE0' }), 'Re0', 'RE0 归一 Re0')
assert.deepEqual(splitSource('TTD搜索（观影）', '', ''), { cat: 'TTD搜索', sub: '观影' })
assert.ok(helpers.includes('TTD搜索|手动链接'), '悬停 TTD 口径含新称')

console.log('test_batch_2648.mjs OK')
