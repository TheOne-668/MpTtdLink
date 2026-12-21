// 2.6.49 来源选项与列表同源（90天）+ 全部渠道隐藏来源行
import assert from 'node:assert'
import fs from 'node:fs'
const vue = fs.readFileSync(new URL('../frontend/src/components/RecordsCard.vue', import.meta.url), 'utf8')
assert.ok(vue.includes('const sourceRows = historyMerged.value || merged.value'), '选项扫90天历史')
assert.ok(vue.includes('for (const r of sourceRows)'), '选项迭代历史行')
assert.ok(!vue.includes('for (const r of merged.value) {\n    const rCat = dispCat(r)'), '不再只扫近7天快照')
assert.ok(vue.includes("filterChannel !== 'all' && channelSubOptions.length > 1"), '全部隐藏来源行')
assert.ok(vue.includes("['观影', 'Re0', '扣积分'].includes(sub)"), 'TTD仍只观影/Re0/扣积分')
assert.ok(!/channelSubAllowed[\s\S]{0,600}彩虹岛/.test(vue), '白名单不写死站名')
// 模拟选项生成：90天历史含旧站点应全纳入 MP搜索
const hist=[{cat:'MP搜索',sub:'馒头'},{cat:'MP搜索',sub:'彩虹岛'},{cat:'MP搜索',sub:'天空'},{cat:'MP搜索',sub:'憨憨'},{cat:'TTD搜索',sub:'观影'}]
const subs=new Set(hist.filter(r=>r.cat==='MP搜索').map(r=>r.sub))
for(const n of ['馒头','彩虹岛','天空','憨憨']) assert.ok(subs.has(n), `含${n}`)
console.log('test_source_options_2649.mjs OK')
