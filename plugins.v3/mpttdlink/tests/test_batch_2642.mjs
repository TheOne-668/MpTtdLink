// v2.6.42：记录展示层「主动订阅」改名「TTD搜索」（内部口径不变）
import assert from "node:assert"
import fs from "node:fs"
import { dispSourceCat, dispSourceText, sourceColors, originTip, recTimeTip, normalizeRecord } from "../frontend/src/utils/helpers.js"

assert.equal(dispSourceCat("主动订阅"), "TTD搜索")
assert.equal(dispSourceCat("主动订阅·定时"), "TTD搜索·定时")
assert.equal(dispSourceCat("MP-PT"), "MP-PT")
assert.equal(dispSourceCat("115频道监控"), "频道监控")
assert.equal(dispSourceText("主动订阅 · 观影"), "TTD搜索 · 观影")
assert.equal(dispSourceText("多渠道构成：主动订阅/观影"), "多来源构成：TTD搜索/观影")
// 蓝色不变
assert.equal(sourceColors("TTD搜索", "观影").catColor, "var(--mpt-blue)")
assert.equal(sourceColors("主动订阅", "观影").catColor, "var(--mpt-blue)")

// 悬停最初来源改名，内部 source_cat 不变
const nc = normalizeRecord({
  title: "失控玩家", eps: "电影", status: "已入库", kind: "movie",
  source: "主动订阅（观影）", source_cat: "主动订阅", source_sub: "观影",
  origin_source: "主动订阅 · 观影",
}, "cloud", {})
assert.equal(nc.source_cat, "主动订阅", "内部口径不变")
assert.ok(originTip(nc).includes("最初来源：TTD 搜索 / 观影"), originTip(nc))
assert.ok(!originTip(nc).includes("主动订阅"), originTip(nc))
const tipRows = recTimeTip(nc)
const origRow = tipRows.find((x) => x.label === "最初来源")
assert.equal(origRow && origRow.value, "TTD 搜索 / 观影")

// 三处渲染走 dispSourceCat
const rec = fs.readFileSync(new URL("../frontend/src/components/RecordsCard.vue", import.meta.url), "utf8")
assert.ok(rec.includes("dispRecordCat(r)"), "总表来源列渠道定稿")
assert.ok(rec.includes("dispRecordCat(r)"), "最新卡渠道定稿")
assert.ok(rec.includes("{ label: 'TTD搜索', value: 'TTD搜索' }"), "2.6.44 渠道筛选紧凑值")
const det = fs.readFileSync(new URL("../frontend/src/components/ShowDetail.vue", import.meta.url), "utf8")
assert.ok(det.includes("dispSourceCat(r._srcParts.cat)"), "详情页改名")
console.log("batch 2642 frontend ok")
