# v2.6.26 记录标注终稿回归：真实时间/历史补录/状态统一/5视图/集数压缩/规则图
import os
import subprocess
import unittest

from _harness import ROOT, load_plugin

M = load_plugin()


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


class LabelingRulesTest(unittest.TestCase):
    def test_status_unified_and_no_conflict_removed(self):
        transfers = [{"title": "x", "status": "最新入库", "reason": "无冲突",
                      "organize_method": "115/分享整理",
                      "stage_hidden_default": True,
                      "at_raw": "2026-12-21 03:40:00",
                      "organize_at": "2026-12-21 03:40:00"}]
        M.MpTtdLink._apply_records_labeling_rules(transfers, [])
        self.assertEqual(transfers[0]["status"], "已入库")
        self.assertEqual(transfers[0]["reason"], "")
        self.assertEqual(transfers[0]["stage_role"], "strm")
        self.assertEqual(transfers[0]["real_at"], "2026-12-21 03:40:00")

    def test_real_at_priority_organize_transfer_emby(self):
        rec = {"title": "x", "status": "已入库",
               "organize_at": "2026-12-20 10:00:00",
               "transfer_at": "2026-12-20 09:00:00",
               "emby_at": "2026-12-20 11:00:00",
               "at_raw": "2026-12-21 05:51:00"}
        M.MpTtdLink._apply_records_labeling_rules([rec], [])
        self.assertEqual(rec["real_at"], "2026-12-20 10:00:00")

    def test_stock_direct_fallback_corrected_by_organize_evidence(self):
        # 05:51 批量补录行：同剧同集整理记录真实时间校正，不洗屏
        share = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                 "organize_method": "115/分享整理", "channel": "cloud",
                 "at_raw": "2026-12-18 20:00:00",
                 "organize_at": "2026-12-18 20:00:00"}
        hist = {"title": "剧", "sid": 1, "eps": "S01E05", "status": "已入库",
                "is_ttd_history": True, "organized_via": "direct_fallback",
                "channel": "pt", "at_raw": "2026-12-21 05:51:00",
                "organize_at": "2026-12-21 05:51:00"}
        M.MpTtdLink._apply_records_labeling_rules([share], [hist])
        self.assertFalse(hist.get("is_backfill"))
        self.assertEqual(hist["at_raw"], "2026-12-18 20:00:00")
        self.assertEqual(hist["real_at"], "2026-12-18 20:00:00")

    def test_stock_direct_fallback_no_evidence_marked_backfill(self):
        hist = {"title": "老剧", "sid": 2, "eps": "S01E01", "status": "已入库",
                "is_ttd_history": True, "organized_via": "direct_fallback",
                "channel": "pt", "at_raw": "2026-12-21 05:51:00"}
        M.MpTtdLink._apply_records_labeling_rules([], [hist])
        self.assertTrue(hist["is_backfill"])
        self.assertEqual(hist["real_at"], "")

    def test_writeback_history_uses_real_time_not_now(self):
        s = read("__init__.py")
        self.assertIn('"is_backfill": _is_backfill', s)
        self.assertIn('organize_at > transfer_at > emby_at', s)
        # 剧集历史不再无条件 now
        self.assertNotIn('channel="TTD",\n                date=datetime.now()', s)

    def test_today_movie_counted(self):
        s = read("__init__.py")
        self.assertIn('今日转存按 1 部计入', s)

    def test_frontend_views(self):
        rc = read("frontend/src/components/RecordsCard.vue")
        self.assertIn("展开当日剩余", rc)
        self.assertIn("今日暂无，展示最近记录", rc)
        self.assertIn("显示各阶段明细", rc)
        self.assertIn("isTransferTodayRow", rc)
        self.assertIn("今日网盘转存 ${trToday} 条", rc)
        self.assertNotIn("最新入库", rc)
        sd = read("frontend/src/components/ShowDetail.vue")
        self.assertIn("↳ ${stageLabel(nr)}", sd)
        hj = read("frontend/src/utils/helpers.js")
        self.assertIn("已完成（时间未记录）", hj)
        self.assertIn("compressEps", hj)

    def test_helpers_behavior_node(self):
        script = """
import('./frontend/src/utils/helpers.js').then(m => {
  const assert = (c, msg) => { if (!c) { console.error(msg); process.exit(1) } }
  assert(m.compressEps('S01 E107、E108、E109、E110、E111、E112、E113') === 'S01 E107-E113', 'range')
  assert(m.compressEps('S01E01-E10、E12') === 'S01 E01-E10, E12', 'segments')
  assert(m.normStatusText('最新入库', {channel:'cloud', organize_method:'115/分享整理'}) === '已入库·STRM', 'strm')
  assert(m.normStatusText('已入库', {channel:'pt'}) === '已整理·待确认', 'local pending 2658')
  assert(m.normStatusText('已入库', {channel:'pt', emby_at:'2026-12-22 12:07:22'}) === '已入库·本地', 'local verified')
  const tip = m.recTimeTip({channel:'cloud', status:'已入库', transfer_at:'2026-12-21 01:00:00', reason:'无冲突'})
  const txt = JSON.stringify(tip)
  assert(!txt.includes('待整理') && !txt.includes('待入库') && !txt.includes('已等待') && !txt.includes('无冲突'), 'tip terminal')
  assert(txt.includes('已完成（时间未记录）'), 'tip done')
  const packs = m.groupPackRecords([
    {title:'x', source:'主动订阅', status:'已入库', eps:'S01E01', at_raw:'2026-12-21 01:00:00', resolution:'1080p'},
    {title:'x', source:'主动订阅', status:'已洗版', eps:'S01E01', at_raw:'2026-12-21 01:01:00', resolution:'1080p'}])
  assert(packs.length === 2, 'wash separate')
  assert(m.recSortTs({is_backfill:true, at_raw:'2026-12-21 05:51:00'}) === 0, 'backfill last')
  console.log('node helpers ok')
})
"""
        out = subprocess.run(["node", "-e", script], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_rules_page_flowcharts_embedded(self):
        app = read("frontend/src/AppPage.vue")
        self.assertIn("architectureFlows", app)
        self.assertIn("labelingFlows", app)
        self.assertIn("全链路联动架构流程图（完整原图）", app)
        self.assertIn("记录标注判定规则（终极规格完整原图）", app)
        flows = read("frontend/src/rulesFlows.js")
        self.assertEqual(flows.count("<svg"), 12)  # 2.6.28 标注5图+架构7图
        self.assertTrue(os.path.exists(
            os.path.join(ROOT, "docs/records-labeling-rules.md")))
        readme = read("README.md")
        self.assertIn("docs/records-labeling-rules.md", readme)
        self.assertIn("docs/architecture.md", readme)


if __name__ == "__main__":
    unittest.main()
