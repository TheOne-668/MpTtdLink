import importlib.util, pathlib, unittest
spec=importlib.util.spec_from_file_location("tb",pathlib.Path(__file__).resolve().parents[1]/"plugin.py")
tb=importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)

def batch(**kw):
    b={"started_at":"2026-12-24 03:30:30","finished_at":"2026-12-24 03:31:06",
       "trigger":"scheduled","status":"completed","scan_files":13,
       "video_generated":13,"subtitle_generated":0,"skipped_video":0,
       "skipped_subtitle":0,"snapshot_at":"2026-12-24 03:33:01",
       "snapshot_files":0,"snapshot_confidence":"低置信"}
    b.update(kw); return b

class Replay248(unittest.TestCase):
    def test_0330_batch_no_diff_green_with_deleted_detail(self):
        records=[{"id":i,"status":"success","file_name":"x%d.strm"%i,"tmdb_id":None,
                  "season_num":None,"episode_num":None,"message":"","error_message":""} for i in range(12)]
        records.append({"id":99,"status":"deleted",
            "file_name":"扬名立万.Be Somebody.2021.WEB-DL Vivid HDR.2160p.HEVC 10bit.DDP 5.1 4Audios-QHstudIo.strm",
            "tmdb_id":None,"season_num":None,"episode_num":None,
            "message":"保留现有版本，删除新文件：文件大小优先(大文件优先，目标更大)","error_message":""})
        d=tb._sl_reconcile(batch(),[],records,{"available":False},tb._sl_ts("2026-12-24 06:00:00"))
        self.assertEqual(d["diffs"],[]); self.assertEqual(d["red_count"],0)
        alarm=tb._sl_render_alarm(batch(),d)
        print(alarm)
        self.assertTrue(alarm.startswith("🟢")); self.assertNotIn("需决定补实体库",alarm)
        self.assertIn("跳过入库（删新）：扬名立万 (2021)｜保留现有版本",alarm)
        daily=tb._sl_render_daily_report("2026-12-24",[(batch(snapshot_at=None,snapshot_files=None,snapshot_confidence=None),d)],[])
        print(daily)
        self.assertTrue(daily.startswith("🟢")); self.assertIn("扬名立万 (2021)",daily)
        self.assertIn("无触发前清单",daily)
    def test_pre_snapshot_diff_yellow(self):
        b=batch(snapshot_at="2026-12-24 03:23:01",snapshot_files=10,snapshot_confidence="高置信")
        records=[{"id":i,"status":"success","file_name":"x%d.strm"%i,"tmdb_id":None,
                  "season_num":None,"episode_num":None,"message":"","error_message":""} for i in range(13)]
        d=tb._sl_reconcile(b,[],records,{"available":False},tb._sl_ts("2026-12-24 06:00:00"))
        self.assertTrue(any("快照清单 10" in x for x in d["diffs"]))
        alarm=tb._sl_render_alarm(b,d); print(alarm)
        self.assertTrue(alarm.startswith("🟡")); self.assertNotIn("需决定补实体库",alarm)
    def test_violation_missing_red(self):
        item={"fid":"1","name":"测试剧.2023.S01E03.mkv","rel_path":"剧集/测试剧 (2023) {tmdb-100}/Season 1/测试剧.2023.S01E03.mkv",
              "kind":"video","tmdb_id":100,"title":"测试剧","year":2023,"season":1,"episode":3,
              "violation":1,"violation_evidence":"涉嫌违规"}
        b=batch(scan_files=1,video_generated=0,snapshot_at="2026-12-24 03:23:01",snapshot_files=1,snapshot_confidence="高置信")
        idx={"available":True,"tmdb_ep":set(),"tmdb_any":set(),"title_ep":set(),"title_any":set()}
        d=tb._sl_reconcile(b,[item],[],idx,tb._sl_ts("2026-12-24 06:00:00"))
        self.assertEqual(d["red_count"],1)
        alarm=tb._sl_render_alarm(b,d); print(alarm)
        self.assertTrue(alarm.startswith("🔴")); self.assertIn("需决定补实体库",alarm)
    def test_deleted_episode_label(self):
        line=tb._sl_deleted_line({"file_name":"家在澳门.S01E05.2160p.WEB-DL.strm","season_num":1,"episode_num":5,"message":"保留现有版本，删除新文件"})
        self.assertIn("家在澳门 S01E05",line)
if __name__=="__main__": unittest.main(verbosity=2)
