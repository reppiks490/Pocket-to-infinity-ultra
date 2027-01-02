import unittest
import test_bound_mode_receipt as f
class RecoveredBoundAttempts(unittest.TestCase):
    setUp=f.BoundModeReceipt.setUp
    call=f.BoundModeReceipt.call
    def test_known_success_counter_conflicts(self):
        for status,run in [('PLANNED',False),('SHAPE_CHECKED',False),('EXECUTED',True)]:
            for invalid in (-1,True,0.5,None,'1',{}):
                for field in ('attempts','retries'):
                    code,_=self.call({'status':status,field:invalid},run)
                    self.assertNotEqual(code,0)
        for payload,run in [({'status':'PLANNED','attempts':1},False),({'status':'EXECUTED','attempts':0},True),({'status':'EXECUTED','attempts':2,'retries':2},True)]:
            self.assertNotEqual(self.call(payload,run)[0],0)
    def test_legacy_and_valid_success(self):
        for payload,run in [({'status':'PLANNED','attempts':0,'retries':0},False),({'status':'EXECUTED','attempts':2,'retries':1},True),({'status':'EXECUTED'},True),({'status':'future-label','attempts':None},False)]:
            self.assertEqual(self.call(payload,run),(0,payload))
