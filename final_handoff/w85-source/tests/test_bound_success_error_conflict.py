"""A recognized success cannot also claim explicit error evidence."""
import unittest
import test_bound_mode_receipt as fixture
class BoundSuccessErrorConflict(unittest.TestCase):
    setUp=fixture.BoundModeReceipt.setUp
    call=fixture.BoundModeReceipt.call
    def test_success_and_error_code_conflict(self):
        for status,run in (('PLANNED',False),('SHAPE_CHECKED',False),('EXECUTED',True)):
            for value in ('POLICY_BLOCKED','',False,0,{},[]):
                with self.subTest(status=status,value=value):
                    self.assertEqual(self.call({'status':status,'error_code':value},run),('BRIDGE_ERROR_CONFLICT',None))
    def test_malformed_falsey_error_envelope(self):
        for value in ('',0,{},[]):
            with self.subTest(value=value):
                self.assertEqual(self.call({'status':'PLANNED','error':value},False),('BRIDGE_ERROR_CONFLICT',None))
    def test_absent_null_false_error_and_legacy_data_preserved(self):
        for payload in ({'status':'PLANNED'},{'status':'PLANNED','error':None,'error_code':None},{'status':'PLANNED','error':False},{'status':'future-data-label','error_code':'domain_fixture'}):
            self.assertEqual(self.call(payload,False),(0,payload))
        failed={'status':'REFUSED','error_code':'POLICY_BLOCKED'}
        self.assertEqual(self.call(failed,False),(3,failed))
    def test_mode_route_conflict_precedence(self):
        self.assertEqual(self.call({'status':'EXECUTED','error_code':'bad'},False),('BRIDGE_MODE_MISMATCH',None))
        self.assertEqual(self.call({'status':'PLANNED','route':'other','error_code':'bad'},False),('BRIDGE_ROUTE_MISMATCH',None))
