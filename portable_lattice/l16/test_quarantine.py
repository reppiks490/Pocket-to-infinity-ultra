import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

from quarantine import MAX_FIELDS, MAX_INPUT_BYTES, MAX_LINES, MAX_LINE_BYTES, MAX_RECORD_BYTES, quarantine

def sha(b):
    return hashlib.sha256(b).hexdigest()

class QuarantineTests(unittest.TestCase):
    def reasons(self, raw):
        return [row["reason"] for row in quarantine(raw)["rejected"]]

    def test_exact_bytes_and_separators(self):
        a, b, c = b'{"x":1}\r\n', b'{"x":2}\n', b'{"x":3}'
        r = quarantine(a+b+c)
        self.assertEqual(r["input_sha256"], sha(a+b+c))
        self.assertEqual(r["counts"], {"lines":3, "accepted":3, "rejected":0})
        self.assertEqual(r["accepted"], [
            {"line":i, "sha256":sha(raw), "record":{"x":i}}
            for i, raw in enumerate((a,b,c),1)])
        self.assertNotEqual(sha(a), sha(a[:-2]+b'\n'))

    def test_empty_and_blank(self):
        self.assertEqual(quarantine(b"")["counts"], {"lines":0,"accepted":0,"rejected":0})
        self.assertEqual(self.reasons(b"\n\r\n \t"), ["blank_line"]*3)
        r = quarantine(b"{}\n\n")
        self.assertEqual(r["counts"], {"lines":2,"accepted":1,"rejected":1})
        self.assertEqual(r["rejected"][0]["sha256"], sha(b"\n"))
        self.assertEqual(quarantine(b"{}\n")["counts"]["lines"], 1)

    def test_duplicate_names_including_escape_equivalence(self):
        self.assertEqual(self.reasons(br'{"s":1,"\u0073":2}'), ["duplicate_key"])
        self.assertEqual(self.reasons(br'{"s":{"x":1,"x":2}}'), ["duplicate_key"])

    def test_nonfinite_and_numeric_length(self):
        self.assertEqual(self.reasons(b'{"x":NaN}\n{"x":Infinity}\n{"x":-Infinity}\n{"x":1e400}'), ["nonfinite_number"]*4)
        self.assertEqual(self.reasons(b'{"x":'+b'1'*600+b'}'), ["number_too_long"])
        self.assertEqual(quarantine(b'{"x":1.25e2}')["accepted"][0]["record"]["x"], 125.0)

    def test_invalid_utf8_unicode_surrogates_and_bom(self):
        self.assertEqual(self.reasons(b'{"x":"\xff"}'), ["invalid_utf8"])
        self.assertEqual(self.reasons(br'{"x":"\ud800"}' + b"\n" + br'{"\udfff":null}'), ["invalid_unicode"]*2)
        self.assertEqual(self.reasons(b"\xef\xbb\xbf{}"), ["invalid_json"])
        self.assertEqual(quarantine(br'{"x":"\ud83d\ude00"}')["accepted"][0]["record"]["x"], "😀")

    def test_malformed_trailer_and_lone_cr(self):
        self.assertEqual(self.reasons(b'{}\r{}\n{} garbage\n{}{}'), ["invalid_json"]*3)

    def test_flat_typed_values(self):
        self.assertEqual(self.reasons(b'1\nnull\n[]\n{"x":[]}\n{"x":{"y":true}}'), ["not_object"]*3 + ["non_scalar"]*2)
        r=quarantine('{"missing":null,"no":false,"zero":0,"text":"Å"}'.encode())
        self.assertIs(r["accepted"][0]["record"]["no"], False)
        self.assertEqual(r["accepted"][0]["record"]["text"], "Å")

    def test_no_rejected_text_or_decoded_exception(self):
        raw=b"DROP UNIQUE SENTINEL !!!\n"
        result=quarantine(raw)
        self.assertEqual(result["rejected"], [{"line":1,"sha256":sha(raw),"reason":"invalid_json"}])
        self.assertNotIn("SENTINEL", json.dumps(result))

    def test_physical_and_record_limits(self):
        self.assertEqual(self.reasons(b' '*MAX_LINE_BYTES+b'\n'), ["line_too_long"])
        self.assertEqual(self.reasons(b' '*MAX_RECORD_BYTES+b'{}\n'), ["record_too_large"])
        raw=b' '*MAX_LINE_BYTES+b'!\n{}\n'
        self.assertEqual(quarantine(raw)["counts"], {"lines":2,"accepted":1,"rejected":1})

    def test_total_limits(self):
        with self.assertRaisesRegex(ValueError, "input_too_large"):
            quarantine(b' '*(MAX_INPUT_BYTES+1))
        with self.assertRaisesRegex(ValueError, "too_many_lines"):
            quarantine(b'\n'*(MAX_LINES+1))
        self.assertEqual(quarantine(b'\n'*MAX_LINES)["counts"]["lines"], MAX_LINES)
        with self.assertRaises(TypeError):
            quarantine("{}")

    def test_fields_bound(self):
        raw=json.dumps({str(i):i for i in range(MAX_FIELDS+1)}).encode()
        self.assertEqual(self.reasons(raw), ["too_many_fields"])
        raw=json.dumps({str(i):i for i in range(MAX_FIELDS)}).encode()
        self.assertEqual(quarantine(raw)["counts"]["accepted"], 1)

    def test_overdeep_record_does_not_interrupt_next_line(self):
        r=quarantine(b'{"x":'+b'['*1200+b'0'+b']'*1200+b'}\n{}')
        self.assertEqual(r["rejected"][0]["reason"], "nesting_too_deep")
        self.assertEqual(r["accepted"][0]["line"], 2)

    def test_cli_exact_deterministic_json(self):
        raw=b'{"a":1}\r\n???\n'
        argv=[sys.executable, str(Path(__file__).with_name("quarantine.py"))]
        a=subprocess.run(argv,input=raw,capture_output=True,check=True)
        b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout)
        self.assertEqual(a.stderr,b"")
        self.assertEqual(json.loads(a.stdout),quarantine(raw))
        too_big=subprocess.run(argv,input=b'x'*(MAX_INPUT_BYTES+1),capture_output=True)
        self.assertEqual(too_big.returncode, 2)
        self.assertEqual(json.loads(too_big.stdout), {"error":"input_too_large"})

if __name__ == "__main__":
    unittest.main()

