import unittest
import test_bound_mode_receipt as f
class RecoveredProvenanceShape(unittest.TestCase):
    setUp=f.BoundModeReceipt.setUp
    call=f.BoundModeReceipt.call
    def test_known_success_bad_provenance(self):
        for k in ('input_sha256','result_sha256','file_sha256'):
            for val in ('',None,123,'g'*64,True):
                self.assertNotEqual(self.call({'status':'EXECUTED',k:val},True)[0],0)
        for k,val in [('bytes',-1),('bytes',True),('validated_output',1)]:
            self.assertNotEqual(self.call({'status':'EXECUTED',k:val},True)[0],0)
        for k,val in [('result_sha256','a'*64),('file_sha256','a'*64),('bytes',0),('validated_output',True)]:
            self.assertNotEqual(self.call({'status':'SHAPE_CHECKED',k:val},False)[0],0)
        self.assertNotEqual(self.call({'status':'SHAPE_CHECKED','attempt_count':1},False)[0],0)
    def test_valid_shape_and_legacy(self):
        for payload,run in [({'status':'SHAPE_CHECKED','input_sha256':'a'*64,'attempt_count':0,'retry_count':0},False),({'status':'EXECUTED','input_sha256':'a'*64,'result_sha256':'b'*64,'bytes':0,'validated_output':True,'attempt_count':1,'retry_count':0},True),({'status':'future-label','file_sha256':None},False)]:
            self.assertEqual(self.call(payload,run),(0,payload))
