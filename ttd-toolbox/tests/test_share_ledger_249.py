import importlib.util, pathlib, sqlite3, tempfile, unittest
spec=importlib.util.spec_from_file_location("tb",pathlib.Path(__file__).resolve().parents[1]/"plugin.py")
tb=importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)

def item(fid,rel="01-国产剧/奋斗 (2007) {tmdb=89486}/Season 01/奋斗.S01E08.1080p.WEB-DL.AVC.AAC.mp4",
         size=715674227,sha1="E5C21D158AE2AA12E90BC0B1E78DE733974D5E3B",name="奋斗.S01E08.1080p.WEB-DL.AVC.AAC.mp4"):
    return {"fid":fid,"rel_path":rel,"name":name,"size":size,"sha1":sha1}

class Dup249(unittest.TestCase):
    def test_triple_same_detected_keep_min_fid(self):
        d=tb._sl_find_duplicates([item("3590690175413388996"),item("3590690175346280098")])
        self.assertEqual(len(d),1)
        self.assertEqual(d[0]["keep_fid"],"3590690175346280098")
        self.assertEqual(d[0]["delete_fids"],["3590690175413388996"])
    def test_same_name_diff_sha1_not_deleted(self):
        self.assertEqual(tb._sl_find_duplicates([item("1"),item("2",sha1="A"*40)]),[])
    def test_same_name_diff_size_not_deleted(self):
        self.assertEqual(tb._sl_find_duplicates([item("1"),item("2",size=123)]),[])
    def test_empty_sha1_or_zero_size_not_deleted(self):
        self.assertEqual(tb._sl_find_duplicates([item("1",sha1=""),item("2",sha1="")]),[])
        self.assertEqual(tb._sl_find_duplicates([item("1",size=0),item("2",size=0)]),[])
    def test_diff_dir_not_deleted(self):
        self.assertEqual(tb._sl_find_duplicates([item("1"),item("2",rel="其他/奋斗.S01E08.1080p.WEB-DL.AVC.AAC.mp4")]),[])
    def test_cleanup_deletes_extra_and_records(self):
        with tempfile.TemporaryDirectory() as td:
            con=tb._sl_db(td)
            deleted=[]
            recs,remaining=tb._sl_cleanup_duplicates(
                "cookie",[item("3590690175413388996"),item("3590690175346280098")],
                con,tb._sl_ts("2026-12-24 06:50:00"),
                delete_fn=lambda c,f: deleted.append(f) or True)
            self.assertEqual(deleted,["3590690175413388996"])
            self.assertEqual([i["fid"] for i in remaining],["3590690175346280098"])
            self.assertEqual(recs[0]["status"],"deleted")
            rows=con.execute("select status,deleted_fid,keep_fid from sl_dup_cleanups").fetchall()
            self.assertEqual(rows[0][0],"deleted")
            con.close()
    def test_cleanup_failure_recorded_not_raised(self):
        with tempfile.TemporaryDirectory() as td:
            con=tb._sl_db(td)
            def boom(c,f): raise RuntimeError("115 删除失败：测试")
            recs,remaining=tb._sl_cleanup_duplicates(
                "cookie",[item("1"),item("2")],con,
                tb._sl_ts("2026-12-24 06:50:00"),delete_fn=boom)
            self.assertEqual(recs[0]["status"],"failed")
            self.assertEqual(len(remaining),2)
            con.close()
    def test_daily_report_dup_lines(self):
        rec={"name":"奋斗.S01E08.1080p.WEB-DL.AVC.AAC.mp4","status":"deleted","error":""}
        txt=tb._sl_render_daily_report("2026-12-24",[],[],dup_cleanups=[rec])
        self.assertIn("🧹 重复清理：奋斗.S01E08",txt)
        bad=dict(rec,status="failed",error="115 删除失败")
        txt2=tb._sl_render_daily_report("2026-12-24",[],[],dup_cleanups=[bad])
        self.assertTrue(txt2.startswith("🟡"))
        self.assertIn("⚠️ 重复清理失败",txt2)
if __name__=="__main__": unittest.main(verbosity=2)
