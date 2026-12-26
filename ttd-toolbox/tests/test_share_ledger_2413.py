import importlib.util, pathlib, unittest
spec=importlib.util.spec_from_file_location("tb",pathlib.Path(__file__).resolve().parents[1]/"plugin.py")
tb=importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)

def rec(i,name,status,t="2026-12-25 01:00:00"):
    return {"id":i,"status":status,"event_time":t,"file_name":name,
            "title":"","year":2023,"season_num":1,"episode_num":i,
            "tmdb_id":None,"message":"保留现有版本","error_message":""}
def batch(gen):
    return {"started_at":"2026-12-25 00:56:00","finished_at":"2026-12-25 00:56:38",
            "trigger":"restart","status":"completed","scan_files":gen,
            "video_generated":gen,"subtitle_generated":0,
            "skipped_video":0,"skipped_subtitle":0,"snapshot_confidence":""}

class Retry2413(unittest.TestCase):
    def test_retry_then_terminal_no_diff(self):
        # 生成2，failed重试3次后终局2 -> 差额0、重试单列
        recs=[rec(1,"A.mkv","failed"),rec(2,"A.mkv","failed"),
              rec(3,"B.mkv","failed"),rec(4,"A.mkv","deleted"),
              rec(5,"B.mkv","success")]
        d=tb._sl_reconcile(batch(2),[],recs,{"available":False},9999999999)
        self.assertEqual(d["diffs"],[])
        self.assertEqual(d["organize_total"],2)
        self.assertEqual(d["retry_count"],3); self.assertEqual(d["retry_files"],2)
        self.assertNotIn("failed",d["organize_counts"])
        self.assertEqual(d["organize_counts"]["deleted"],1)
    def test_failed_no_terminal_still_counts(self):
        recs=[rec(1,"A.mkv","failed"),rec(2,"A.mkv","failed"),
              rec(3,"B.mkv","success")]
        d=tb._sl_reconcile(batch(2),[],recs,{"available":False},9999999999)
        self.assertEqual(d["organize_total"],2)
        self.assertEqual(d["organize_counts"].get("failed"),1)
        self.assertEqual(d["retry_count"],1)
    def test_missing_terminal_diff(self):
        recs=[rec(1,"A.mkv","failed"),rec(2,"A.mkv","deleted")]
        d=tb._sl_reconcile(batch(2),[],recs,{"available":False},9999999999)
        self.assertTrue(any("差额" in x for x in d["diffs"]))
    def test_daily_detail_expandable_and_retry_line(self):
        recs=[rec(1,"沧元图.S01E38.mkv","failed"),rec(2,"沧元图.S01E38.mkv","deleted")]
        d=tb._sl_reconcile(batch(1),[],recs,{"available":False},9999999999)
        txt=tb._sl_render_daily_report("2026-12-25",[(batch(1),d)],[])
        print(txt)
        self.assertIn("<blockquote expandable>",txt)
        self.assertIn("</blockquote>",txt)
        self.assertIn("整理重试1次（1个文件）后全部处置，不算失败",txt)
        self.assertIn("重试1次（1个文件）后恢复",txt)
        self.assertNotIn("失败1",txt); self.assertNotIn("差额对不平",txt)
        # 明细在折叠块内
        self.assertLess(txt.index("<blockquote expandable>"),
                        txt.index("跳过入库（删新）："))
        self.assertLess(txt.index("跳过入库（删新）："),
                        txt.index("</blockquote>"))
    def test_alarm_detail_expandable(self):
        d={"red_count":0,"diffs":["x"],"anomalies":[],
           "organize_counts":{"deleted":1},
           "deleted_records":[{"file_name":"A.2023.mkv","message":"保留"}]}
        txt=tb._sl_render_alarm(batch(1),d)
        self.assertIn("<blockquote expandable>",txt)
if __name__=="__main__": unittest.main(verbosity=2)
