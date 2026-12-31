"""Reviewed first-party pure argument-boundary tests, no real dispatch."""
import pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import offline_cli as cli

class OfflineInputContract(unittest.TestCase):
    def test_unpaired_surrogate_in_key_or_value_refuses_at_parser(self):
        for raw in (r'{"name":"\ud800"}',r'{"\udfff":1}'):
            with self.subTest(raw=raw):
                with self.assertRaises(cli.Refusal) as exc:cli.read_json(raw)
                self.assertEqual(exc.exception.code,"INPUT_INVALID")
    def test_utf16_and_utf32_bytes_not_silently_transcoded(self):
        for encoding in ("utf-16","utf-16-le","utf-32","utf-32-be"):
            with self.subTest(encoding=encoding):
                with self.assertRaises(cli.Refusal) as exc:cli.read_json('{"ok":true}'.encode(encoding))
                self.assertEqual(exc.exception.code,"INPUT_INVALID")
    def test_byte_limit_not_character_limit(self):
        with patch.object(cli,"LIMIT",12):
            with self.assertRaises(cli.Refusal) as exc:cli.read_json('{"x":"ééé"}')
            self.assertEqual(exc.exception.code,"INPUT_LIMIT")
    def test_utf8_bom_and_valid_surrogate_pair_supported(self):
        self.assertEqual(cli.read_json(b'\xef\xbb\xbf'+b'{"ok":true}'),{"ok":True})
        self.assertEqual(cli.read_json(r'{"x":"\ud83d\ude00"}'),{"x":"😀"})
    def test_direct_invalid_scalar_refusal_before_process(self):
        with patch.object(cli,"manifest"),patch.object(cli,"node_runtime",return_value="/usr/bin/node"),patch.object(cli.subprocess,"run") as proc:
            with self.assertRaises(cli.Refusal) as exc:cli.local("offline.describe",{"id":chr(0xd800)})
            self.assertEqual(exc.exception.code,"INPUT_INVALID")
            proc.assert_not_called()
    def test_direct_nonfinite_refusal_before_process(self):
        with patch.object(cli,"manifest"),patch.object(cli,"node_runtime",return_value="/usr/bin/node"),patch.object(cli.subprocess,"run") as proc:
            with self.assertRaises(cli.Refusal) as exc:cli.local("offline.describe",{"id":float("inf")})
            self.assertEqual(exc.exception.code,"INPUT_INVALID")
            proc.assert_not_called()
