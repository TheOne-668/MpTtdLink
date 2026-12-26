import importlib.util, pathlib, unittest
spec=importlib.util.spec_from_file_location("tb",pathlib.Path(__file__).resolve().parents[1]/"plugin.py")
tb=importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
def item(fid,rel="剧/奋斗/Season 01/E08.mp4",size=100,sha1="A"*40,name="E08.mp4"):
    return {"fid":fid,"rel_path":rel,"name":name,"size":size,"sha1":sha1}
class Iso2410(unittest.TestCase):
    def test_true_conflict_diff_sha_isolated_not_auto(self):
        items=[item("1"),item("2",sha1="B"*40),item("3",rel="剧/其他/E01.mp4")]
        iso=tb._sl_conflict_isolation(items)
        self.assertEqual(iso["auto_delete"],[])
        self.assertEqual(len(iso["isolated"]),1)
        self.assertEqual(iso["isolated"][0]["fids"],["1","2"])
    def test_triple_same_auto_not_isolated(self):
        iso=tb._sl_conflict_isolation([item("2"),item("1")])
        self.assertEqual(len(iso["auto_delete"]),1)
        self.assertEqual(iso["isolated"],[])
    def test_missing_evidence_isolated(self):
        iso=tb._sl_conflict_isolation([item("1",sha1=""),item("2",sha1="")])
        self.assertEqual(len(iso["isolated"]),1)
    def test_daily_sample_layout(self):
        def b(t,status,scan,gen):
            return {"started_at":t,"trigger":"restart","status":status,"scan_files":scan,
                    "video_generated":gen,"subtitle_generated":0,"skipped_video":0,
                    "skipped_subtitle":0,"snapshot_confidence":"高置信",
                    "conflict_detail":["本地路径冲突 RuntimeError: 全量扫描出现重复 FID"] if status=="conflict" else []}
        entries=[(b("2026-12-24 03:30:00","completed",13,12),
                  {"anomalies":[],"red_count":0,"diffs":[],"organize_counts":{"success":11,"deleted":1},
                   "deleted_records":[{"file_name":"扬名立万.2021.mkv","message":"保留现有版本"}]}),
                 (b("2026-12-24 06:21:00","conflict",35,0),
                  {"anomalies":[],"red_count":0,"diffs":[],"organize_counts":{}}),
                 (b("2026-12-24 06:35:00","conflict",35,0),
                  {"anomalies":[],"red_count":0,"diffs":[],"organize_counts":{}}),
                 (b("2026-12-24 06:53:00","completed",34,34),
                  {"anomalies":[],"red_count":0,"diffs":[],"organize_counts":{"success":33,"deleted":1}})]
        txt=tb._sl_render_daily_report("2026-12-24",entries,[])
        print(txt)
        self.assertTrue(txt.startswith("🟡 115分享STRM日报·12-24·无违规，2批冲突已隔离"))
        self.assertIn("一眼结论：扫描117 · 生成46 · 异常0 · 违规0",txt)
        self.assertIn("需你定：无",txt)
        self.assertIn("⚠️ 注意（2）",txt)
        self.assertIn("1. 06:21 冲突中止",txt)
        self.assertIn("✅ 正常（折叠）",txt)
        self.assertLess(txt.index("⚠️ 注意"),txt.index("📋 明细（后置，点开折叠）"))
        self.assertNotIn("RuntimeError",txt); self.assertNotIn("Traceback",txt)
    def test_daily_green_only_conclusion(self):
        b={"started_at":"2026-12-24 03:30:00","trigger":"scheduled","status":"completed",
           "scan_files":10,"video_generated":10,"subtitle_generated":0,
           "snapshot_confidence":"高置信"}
        txt=tb._sl_render_daily_report("2026-12-24",[(b,{"anomalies":[],"red_count":0,"diffs":[],"organize_counts":{"success":10}})],[])
        self.assertIn("一眼结论：扫描10 · 生成10 · 异常0 · 违规0",txt)
        self.assertNotIn("📋 明细",txt); self.assertNotIn("03:30定时触发",txt)
    def test_daily_true_conflict_need_decision(self):
        txt=tb._sl_render_daily_report("2026-12-24",[],[],
            true_conflicts=[{"rel_path":"剧/E08.mp4","name":"E08.mp4","fids":["1","2"]}])
        self.assertIn("需你定：真冲突隔离1处",txt)
        self.assertIn("真冲突隔离：剧/E08.mp4",txt)
if __name__=="__main__": unittest.main(verbosity=2)
