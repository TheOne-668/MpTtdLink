// 2.6.58 前端显示口径回归：LOCAL 无验真证据显已整理·待确认（金色），
// 有证据显已入库·本地（绿色），洗版/STRM 定稿不动，筛选归待验真。
import assert from "node:assert"
import fs from "node:fs"
import { normStatusText, statusBadgeStyle } from "../frontend/src/utils/helpers.js"

assert.equal(normStatusText("已整理·待确认", {}), "已整理·待确认")
assert.equal(normStatusText("已入库", { storage_stage: "LOCAL", source: "MP-PT" }), "已整理·待确认")
assert.equal(normStatusText("最新入库", { storage_stage: "LOCAL", source: "MP-PT" }), "已整理·待确认")
assert.equal(normStatusText("已入库", { storage_stage: "LOCAL", source: "MP-PT", emby_at: "2026-12-22 12:07:22" }), "已入库·本地")
assert.equal(normStatusText("已入库", { storage_stage: "LOCAL", source: "MP-PT", emby_path: "/media/x.mkv" }), "已入库·本地")
assert.equal(normStatusText("已洗版", { storage_stage: "LOCAL", source: "MP-PT" }), "已洗版·本地")
assert.equal(normStatusText("最新入库", { storage_stage: "SHARE_STRM", source: "115 分享整理" }), "已入库·STRM")
assert.equal(statusBadgeStyle("已整理·待确认")[0], "var(--mpt-gold)")
assert.equal(statusBadgeStyle("已入库·本地")[0], "var(--mpt-green)")

const rc = fs.readFileSync(new URL("../frontend/src/components/RecordsCard.vue", import.meta.url), "utf8")
assert.ok(rc.includes("'待 Emby 验真', '已整理·待确认'"), "待验真筛选含已整理·待确认")
assert.ok(!rc.includes("['已入库', '已整理', '洗版入库', '已洗版'].includes(s)"), "入库筛选不再误纳已整理")
console.log("local pending 2658 mjs ok")
