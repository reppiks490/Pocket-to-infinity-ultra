"""Strict receipt decoder itself has bounded raw input and typed errors."""
import unittest
from unittest.mock import patch
import pocket
class DirectParseBoundary(unittest.TestCase):
    def test_raw_byte_or_utf8_expansion_refused_before_decoder(self):
        for raw in (b" "*64+b"{}", " "*64+"{}", '{"x":"'+"é"*40+'"}'):
            with self.subTest(kind=type(raw)):
                with patch.object(pocket,"MAX_BRIDGE_RAW_BYTES",64,create=True),patch.object(pocket.json,"loads",wraps=pocket.json.loads)as decode:
                    with self.assertRaises(pocket.Refusal)as err:pocket.strict_bridge_json(raw)
                    self.assertEqual(err.exception.code,"INVALID_RESPONSE")
                    decode.assert_not_called()
    def test_malformed_or_excessive_nesting_has_typed_redacted_refusal(self):
        for raw in (b'{"fixture":',b'['*1500+b'0'+b']'*1500,b'\xff'):
            with self.subTest(size=len(raw)):
                with self.assertRaises(pocket.Refusal)as err:pocket.strict_bridge_json(raw)
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
                self.assertNotIn("fixture",str(err.exception))
    def test_exact_byte_boundary_and_typical_receipts(self):
        with patch.object(pocket,"MAX_BRIDGE_RAW_BYTES",64,create=True):
            self.assertEqual(pocket.strict_bridge_json(b" "*62+b"{}"),{})
            s='{"x":"'+"é"*28+'"}'
            self.assertEqual(len(s.encode()),64)
            self.assertEqual(pocket.strict_bridge_json(s),{"x":"é"*28})
