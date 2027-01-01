"""Legacy bound input must not silently remove a signed-zero literal."""
import json,unittest
from unittest.mock import patch
import pocket
import test_bound_decimal_identity as fixture
class BoundSignedZero(unittest.TestCase):
    setUp=fixture.BoundDecimalIdentity.setUp
    call=fixture.BoundDecimalIdentity.call
    def test_integer_negative_zero_refused_before_mock_bridge_in_both_modes(self):
        for run in (False,True):
            with self.subTest(run=run,source='argument'):
                self.assertEqual(self.call('{"nested":[-0]}',run=run),('INPUT_INVALID',0,None))
            with self.subTest(run=run,source='stdin'):
                self.assertEqual(self.call('-',run=run,stdin=b'{"x":-0}'),('INPUT_INVALID',0,None))
    def test_decimal_signed_zero_and_ordinary_integers_preserved(self):
        code,n,args=self.call('{"decimal":-0.0,"negative":-1,"zero":0,"big":9007199254740993}')
        self.assertEqual((code,n),(0,1))
        self.assertEqual(json.dumps(args),json.dumps({"decimal":-0.0,"negative":-1,"zero":0,"big":9007199254740993}))
    def test_offline_default_parser_unchanged(self):
        self.assertEqual(pocket.core.read_json('{"x":-0}'),{"x":0})
        with patch.object(pocket.core,'local',return_value=0)as local:
            self.assertEqual(pocket.bound('ultra.fixture','{"x":-0}',False),0)
            local.assert_called_once_with('offline.call',{'id':'ultra.fixture','args':{'x':0},'mode':'plan'})
