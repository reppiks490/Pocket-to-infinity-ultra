"""Combined final bytes must be bounded before staging and readback."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import delta_restore_fixture as m
from test_delta_stage_recheck import tar,h
class FinalBudget(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.a=tar([('base',b'abc')]);self.b=tar([('delta',b'def')])
        self.manifest={'scope':'synthetic_fixture','base_sha256':h(self.a),'delta_sha256':h(self.b),'base_files':{'base':h(b'abc')},'operations':[{'op':'add','path':'delta'}],'final_files':{'base':h(b'abc'),'delta':h(b'def')},'sqlite_paths':[]}
    def test_final_limit_refuses_before_stage_creation(self):
        with patch.object(m,'MAX_STAGED_BYTES',5,create=True),patch.object(m.tempfile,'mkdtemp',side_effect=AssertionError('stage not permitted')) as stage:
            with self.assertRaises(m.RestoreRefusal):m.restore_fixture(self.a,self.b,self.manifest,self.root/'restored')
            stage.assert_not_called()
        with patch.object(m,'MAX_STAGED_BYTES',6,create=True):
            self.assertEqual(m.restore_fixture(self.a,self.b,self.manifest,self.root/'restored')['final_files'],2)
    def test_readback_refuses_before_excess_file_read(self):
        stage=self.root/'stage';stage.mkdir();(stage/'base').write_bytes(b'abc')
        with patch.object(m,'MAX_STAGED_BYTES',2,create=True),patch.object(m,'_read_staged_file',side_effect=AssertionError('excess read')) as read:
            with self.assertRaises(m.RestoreRefusal):m._read_staged_inventory(stage,{'final_files':{'base':h(b'abc')}})
            read.assert_not_called()
