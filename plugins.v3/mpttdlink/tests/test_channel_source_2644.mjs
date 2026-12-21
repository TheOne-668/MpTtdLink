// 2.6.44 渠道定稿前端回归
import assert from "node:assert"
import fs from "node:fs"
import { dispRecordCat, dispRecordSub, channelFullOf, triggerTextOf, originTip, recTimeTip, normalizeRecord, cleanOriginDetail } from "../frontend/src/utils/helpers.js"

const rss = normalizeRecord({ title: "x", eps: "S01E01", status: "已入库", source: "MP-PT", source_cat: "MP-PT", source_sub: "观众", origin_channel: "mp_rss", trigger_detail: "RSS 推送", display_cat: "MP-RSS", channel_full: "MP-PT RSS 监控" }, "pt", {})
assert.equal(dispRecordCat(rss), "MP-RSS")
assert.equal(channelFullOf(rss), "MP-PT RSS 监控")
assert.equal(triggerTextOf(rss), "RSS 推送")
const unk = normalizeRecord({ title: "x", eps: "S01E01", status: "已入库", source: "MP-PT", source_cat: "MP-PT", source_sub: "馒头" }, "pt", {})
assert.equal(dispRecordCat(unk), "MP-PT")
assert.equal(dispRecordSub(unk), "馒头")
assert.ok(originTip(unk).includes("触发方式：未知"), originTip(unk))
const chan = normalizeRecord({ title: "x", eps: "电影", status: "已入库", source: "115 频道监控", source_cat: "115频道监控", source_sub: "" }, "cloud", {})
assert.equal(dispRecordCat(chan), "频道监控")
assert.equal(dispRecordSub(chan), "频道未知")
assert.equal(cleanOriginDetail("多渠道构成：主动订阅/Re0"), "多来源构成：TTD搜索/Re0")
const rows = recTimeTip(rss)
assert.equal(rows.find((x) => x.label === "最初来源").value, "MP-PT RSS 监控 / 观众")
assert.equal(rows.find((x) => x.label === "触发方式").value, "RSS 推送")

const rc = fs.readFileSync(new URL("../frontend/src/components/RecordsCard.vue", import.meta.url), "utf8")
const order = ["MP搜索", "MP-RSS", "TTD搜索", "频道监控", "手动链接", "115网盘"].map((x) => rc.indexOf(`label: '${x}'`))
assert.ok(order.every((v, i) => v >= 0 && (i === 0 || v > order[i - 1])), "渠道按钮顺序")
assert.ok(!rc.includes("{ label: '扣分', value: '扣分' }"), "状态筛选删扣分")
assert.ok(rc.includes("ch === 'TTD搜索' && chSub === '扣积分'"), "扣积分末位筛选")
console.log("channel 2644 mjs ok")
