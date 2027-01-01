"""Lexical numeric bounds must precede conversion, including redundant digits."""
import unittest
from unittest.mock import patch
import pocket
class LiteralBudget(unittest.TestCase):
    def test_redundant_decimal_refuses_before_conversion(self):
        with patch.object(pocket,'MAX_BRIDGE_DECIMAL_LITERAL_BYTES',8,create=True),patch.object(pocket,'Decimal',wraps=pocket.Decimal) as dec:
            self.assertEqual(pocket.strict_bridge_json(b'{"v":1.000000}'),{'v':1.0})
            dec.reset_mock()
            for raw in (b'{"v":1.0000000}',b'{"v":1e0000000}'):
                with self.subTest(raw=raw):
                    with self.assertRaises(pocket.Refusal) as err:pocket.strict_bridge_json(raw)
                    self.assertEqual(err.exception.code,'INVALID_RESPONSE')
            dec.assert_not_called()
    def test_integer_sign_and_exact_digit_boundary(self):
        with patch.object(pocket,'MAX_BRIDGE_INTEGER_LITERAL_DIGITS',4,create=True):
            self.assertEqual(pocket.strict_bridge_json(b'{"v":-9999}'),{'v':-9999})
            for raw in (b'{"v":10000}',b'{"v":-10000}'):
                with self.subTest(raw=raw),self.assertRaises(pocket.Refusal):pocket.strict_bridge_json(raw)
