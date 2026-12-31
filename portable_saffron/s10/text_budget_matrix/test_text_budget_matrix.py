import json, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def cli(a):
    return subprocess.run([sys.executable,str(HERE/"text_budget_matrix.py")],input=json.dumps(a,ensure_ascii=True).encode(),capture_output=True)
def report(a):
    p=cli(a)
    if p.returncode!=0:raise AssertionError(p.stderr.decode())
    return json.loads(p.stdout)
class MatrixTests(unittest.TestCase):
    def test_astral_counts_and_caps(self):
        r=report({"texts":[{"id":"smile","text":"\U0001f642"*1024}]})["records"][0]
        self.assertEqual(r["counts"],{"codepoints":1024,"utf8_bytes":4096,"utf16_units":2048})
        self.assertTrue(r["profiles"]["sparse_value"]["fits_length"])
        self.assertTrue(r["profiles"]["literal_paste"]["fits_length"])
        self.assertFalse(r["profiles"]["sparse_label"]["fits_length"])
        self.assertEqual(r["profiles"]["sparse_label"]["excess"],896)
    def test_over_cap_single_byte(self):
        r=report({"texts":[{"id":"over","text":"\U0001f642"*1024+"a"}]})["records"][0]
        self.assertEqual(r["profiles"]["literal_paste"]["excess"],1)
        self.assertEqual(r["profiles"]["sparse_value"]["excess"],1)
        self.assertFalse(r["profiles"]["literal_paste"]["fits_length"])
    def test_normalization_is_reported_not_applied(self):
        rows=report({"texts":[{"id":"nfc","text":"\u00e9"},{"id":"nfd","text":"e\u0301"}]})["records"]
        self.assertEqual([r["id"] for r in rows],["nfc","nfd"])
        self.assertEqual(rows[0]["counts"],{"codepoints":1,"utf8_bytes":2,"utf16_units":1})
        self.assertEqual(rows[1]["counts"],{"codepoints":2,"utf8_bytes":3,"utf16_units":2})
        self.assertNotEqual(rows[0]["sha256_utf8"],rows[1]["sha256_utf8"])
        self.assertTrue(rows[0]["normalization"]["is_nfc"])
        self.assertFalse(rows[1]["normalization"]["is_nfc"])
        self.assertEqual(rows[0]["normalization"]["nfc_sha256_utf8"],rows[1]["normalization"]["nfc_sha256_utf8"])
    def test_empty_minimum_and_length_only(self):
        r=report({"texts":[{"id":"empty","text":""}]})
        self.assertFalse(r["records"][0]["profiles"]["sparse_label"]["fits_length"])
        self.assertTrue(r["records"][0]["profiles"]["sparse_value"]["fits_length"])
        self.assertIn("length only",r["scope"])
    def test_invalid_envelopes_and_surrogates(self):
        for a in [{"texts":[{"id":"a","text":"\ud800"}]},{"texts":[{"id":"a","text":"a"},{"id":"a","text":"b"}]},{"texts":[{"id":"a","text":False}]},{"texts":[]},{"texts":[{"id":"a","text":"x","extra":1}]}]:
            with self.subTest(a=a):
                p=cli(a);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"");self.assertTrue(p.stderr.startswith(b"Invalid input:"))
    def test_bounded_batch(self):
        p=cli({"texts":[{"id":f"a{i}","text":""} for i in range(33)]});self.assertEqual(p.returncode,2)
        p=cli({"texts":[{"id":"too_long","text":"a"*8193}]});self.assertEqual(p.returncode,2);self.assertTrue(p.stderr.startswith(b"Invalid input:"))
    def test_raw_duplicate_and_transport_refusal(self):
        for raw in (b'{"texts":[],"texts":[]}',b" "*262145):
            p=subprocess.run([sys.executable,str(HERE/"text_budget_matrix.py")],input=raw,capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,b"")
            self.assertTrue(p.stderr.startswith(b"Invalid input:"))
    def test_repeatable_output(self):
        a={"texts":[{"id":"text","text":"abc \u03b1"}]}
        self.assertEqual(report(a),report(a))
if __name__=="__main__":unittest.main()
