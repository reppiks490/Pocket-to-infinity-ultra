import json, pathlib, subprocess, sys, unittest
HERE = pathlib.Path(__file__).resolve().parent
def cli(raw):
    p = subprocess.run([sys.executable, "-I", "-B", str(HERE / "identifiers.py")], input=raw,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
    return p
class TestIdentifiers(unittest.TestCase):
    def test_fixture_batch(self):
        cases=json.loads((HERE/"cases.json").read_text())
        req=[{k:r[k] for k in ("kind","value")} for r in cases]
        p=cli(json.dumps(req).encode())
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),[{k:r[k] for k in ("valid","canonical","reason")} for r in cases])
    def test_single(self):
        p=cli(b'{"kind":"issn","value":" 00000019 "}')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),{"valid":True,"canonical":"0000-0019","reason":"ok"})
    def test_bad_envelopes(self):
        for raw in (b'{', b'null', b'[]', b'[42]', b'{"kind":"issn","value":"x","extra":1}',
                    b'{"kind":"issn","kind":"orcid","value":"x"}', b'{"kind":"issn","value":NaN}', b'\xff'):
            with self.subTest(raw=raw):
                p=cli(raw)
                self.assertEqual(p.returncode,2,p.stderr)
                self.assertEqual(json.loads(p.stdout),{"error":"invalid_request"})
    def test_limits(self):
        self.assertEqual(json.loads(cli(b' '*1048577).stdout),{"error":"input_limit"})
        self.assertEqual(json.loads(cli(json.dumps([{"kind":"issn","value":""}]*1001).encode()).stdout),{"error":"input_limit"})
        self.assertEqual(json.loads(cli(json.dumps({"kind":"issn","value":"x"*129}).encode()).stdout),{"valid":False,"canonical":None,"reason":"length"})
    def test_every_single_symbol_mutation(self):
        rows = []
        for kind, original in [("isbn10", "000000006X"), ("isbn13", "9780000000002"),
                               ("issn", "0000006X"), ("orcid", "000000000000001X")]:
            for index, old in enumerate(original):
                symbols = "0123456789" + ("X" if index == len(original)-1 and kind != "isbn13" else "")
                for char in symbols:
                    if char != old:
                        rows.append({"kind":kind, "value":original[:index]+char+original[index+1:]})
        p = cli(json.dumps(rows).encode())
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(len(result), len(rows))
        self.assertTrue(all(not r["valid"] and r["canonical"] is None for r in result))
    def test_exact_row_limit(self):
        p = cli(json.dumps([{"kind":"issn","value":"00000019"}]*1000).encode())
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(json.loads(p.stdout)),1000)
    def test_valid_alternate_prefix(self):
        p=cli(b'{"kind":"isbn13","value":"9791000000008"}')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),{"valid":True,"canonical":"9791000000008","reason":"ok"})
if __name__=="__main__": unittest.main()
