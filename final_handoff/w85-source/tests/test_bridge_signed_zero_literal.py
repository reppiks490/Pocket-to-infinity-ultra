"""Exact receipt must not silently collapse integer negative-zero spelling."""
import json,subprocess,unittest
from unittest.mock import patch
import pocket
import test_bridge_numeric_budget as fixture
class SignedZeroLiteral(unittest.TestCase):
    setUp=fixture.BridgeNumericBudget.setUp
    def call(self,raw):
        with patch.object(pocket,'ROOT',self.root),patch.object(pocket,'APP',self.app),patch.object(pocket,'bounded_bridge',return_value=subprocess.CompletedProcess([],0,raw,b'')):
            return pocket.mcp_call('fixture',{})
    def test_negative_integer_zero_direct_and_nested_refused(self):
        for raw in (b'-0',b'{"x":-0}',b'{"x":[0,-0]}'):
            with self.subTest(raw=raw):
                with self.assertRaises(pocket.Refusal)as err:pocket.strict_bridge_json(raw)
                self.assertEqual(err.exception.code,'INVALID_RESPONSE')
    def test_dual_and_structured_wire_do_not_collapse_negative_zero(self):
        for raw in (b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"n":-0}}}',b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"n":0},"content":[{"type":"text","text":"{\\"n\\":-0}"}]}}'):
            with self.subTest(raw=raw):
                with self.assertRaises(pocket.Refusal)as err:self.call(raw)
                self.assertEqual(err.exception.code,'INVALID_RESPONSE')
    def test_ordinary_integer_and_decimal_signed_zero_remain_distinct(self):
        import math
        value=pocket.strict_bridge_json(b'{"int":0,"float":-0.0,"positive":0.0,"negative":-1}')
        self.assertIs(type(value['int']),int);self.assertEqual(math.copysign(1,value['float']),-1)
        self.assertFalse(pocket.same_bridge_json(value['float'],value['positive']))
        self.assertEqual(value['negative'],-1)
        self.assertEqual(self.call(b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"n":0}}}'),{'n':0})
