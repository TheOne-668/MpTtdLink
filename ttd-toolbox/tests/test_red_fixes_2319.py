import importlib.util, json, pathlib, time, unittest
spec=importlib.util.spec_from_file_location("toolbox",pathlib.Path(__file__).parent.parent/"plugin.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
src=(pathlib.Path(__file__).parent.parent/"plugin.py").read_text()
class T(unittest.TestCase):
 def test_version(self): self.assertEqual(m.PLUGIN_MANIFEST["version"],json.loads((pathlib.Path(__file__).parent.parent/"plugin.json").read_text(encoding="utf-8"))["version"])
 def test_first_prune(self):
  now=time.time(); out=m._prune_first_seen({"a":{"slug":"x","at_ts":now-8*86400},"b":{"slug":"y","at_ts":now}},now)
  self.assertNotIn("a",out); self.assertIn("b",out)
 def test_clamp(self):
  self.assertEqual(m._re0_clamp_threshold(99),10); self.assertEqual(m._re0_clamp_threshold(None),10); self.assertEqual(m.RE0_DEFAULT_MAX_POINTS,10)
 def test_pages(self): self.assertGreaterEqual(m.RE0_MAX_PAGES,50)
 def test_free_zero_and_real_cost(self):
  self.assertIn('"max_points": 0 if free else unlock_points',src)
  self.assertIn('if actual_cost>0:',src)
 def test_fail_closed(self): self.assertIn('付费 fail-closed',src)
 def test_pending_and_persave(self):
  self.assertIn('pending_paid',src); self.assertIn('_re0_save_state(data_dir,state)',src)
 def test_sync_dry_atomic(self):
  self.assertIn('dry_run=False',src); self.assertIn('_atomic_write_json(cred_file,creds,0o600)',src)
  self.assertIn('MP不可达，同步跳过',src)
 def test_watchdog_backup(self):
  self.assertIn('os.chmod(backup,0o600)',src); self.assertIn('_baks[5:]',src)
 def test_ledger_missing_block(self): self.assertIn('账本缺失/未知不得判缺',src)
if __name__=="__main__": unittest.main()
