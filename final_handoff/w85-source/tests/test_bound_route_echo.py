"""A recognized success cannot certify a different explicitly echoed route."""
import unittest
import test_bound_mode_receipt as f
class BoundRouteEcho(unittest.TestCase):
    setUp=f.BoundModeReceipt.setUp
    call=f.BoundModeReceipt.call
    def test_wrong_and_untyped_route_refuse(self):
        for status,run in (('PLANNED',False),('SHAPE_CHECKED',False),('EXECUTED',True)):
            for route in ('other.fixture','Bound.Fixture','bound.fixture\x00',None,True,{'route':'bound.fixture'}):
                with self.subTest(status=status,route=route):self.assertEqual(self.call({'status':status,'route':route},run),('BRIDGE_ROUTE_MISMATCH',None))
    def test_matching_omitted_and_unknown_payload_shape_preserved(self):
        for status,run in (('PLANNED',False),('SHAPE_CHECKED',False),('EXECUTED',True)):
            for payload in ({'status':status,'route':'bound.fixture'},{'status':status}):self.assertEqual(self.call(payload,run),(0,payload))
        payload={'status':'future-data-label','route':{'domain':'fixture'}};self.assertEqual(self.call(payload,False),(0,payload))
    def test_mode_and_failure_semantics_not_weakened(self):
        self.assertEqual(self.call({'status':'EXECUTED','route':'other'},False),('BRIDGE_MODE_MISMATCH',None))
        payload={'status':'REFUSED','route':'other'};self.assertEqual(self.call(payload,False),(3,payload))
