import pathlib, unittest
BASE = pathlib.Path(__file__).resolve().parents[1]
class SourceColumn2625(unittest.TestCase):
    def test_records_only_stage_rows_relabelled(self):
        t=(BASE/'frontend/src/components/RecordsCard.vue').read_text()
        self.assertIn('showStages && r.organize_method && r.stage_hidden_default',t)
        self.assertIn('originLabel(r)',t)  # 2.6.28 收口
        self.assertIn('parts.sub',t)  # 2.6.28 收口
        self.assertNotIn('if (showStages && r.organize_method) {',t)
    def test_detail_only_stage_rows_relabelled(self):
        t=(BASE/'frontend/src/components/ShowDetail.vue').read_text()
        self.assertIn('nr.organize_method && nr.stage_hidden_default',t)
        self.assertIn('↳ ${stageLabel(nr)}',t)
if __name__=='__main__': unittest.main()
