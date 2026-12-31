import json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
def call(raw):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"normalize_doi.py")],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
def request(v):
    return call(json.dumps(v).encode())
class TestDOI(unittest.TestCase):
    def test_fixtures(self):
        cases=json.loads((HERE/"cases.json").read_text())
        p=request([x[0] for x in cases])
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),[{"supported":r=="ok","doi":d,"url":u,"reason":r} for _,d,u,r in cases])
    def test_roundtrip(self):
        cases=json.loads((HERE/"cases.json").read_text())
        values=[u for _,d,u,r in cases if r=="ok"]
        p=request(values)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([r["url"] for r in json.loads(p.stdout)],values)
    def test_each_supported_ascii_symbol(self):
        chars=[chr(c) for c in range(33,127) if c!=92]
        raw=["10.1/A"+c+"B" for c in chars]
        first=json.loads(request(raw).stdout)
        self.assertEqual(len(first),93)
        self.assertTrue(all(r["supported"] for r in first))
        safe="abcdefghijklmnopqrstuvwxyz0123456789-._~!$&'()*+,=:@"
        expected=[]
        for char in chars:
            lower=char.lower()
            expected.append("https://doi.org/10.1/a"+(lower if lower in safe else "%"+format(ord(lower),"02X"))+"b")
        self.assertEqual([r["url"] for r in first],expected)
        self.assertEqual(json.loads(request(expected).stdout),first)
    def test_invalid_request(self):
        for raw in [b'{',b'[]',b'{"value":"10.1/a"}',b'NaN',b'\xff']:
            with self.subTest(raw=raw):
                p=call(raw)
                self.assertEqual(p.returncode,2,p.stderr)
                self.assertEqual(json.loads(p.stdout),{"error":"invalid_request"})
    def test_bounds(self):
        self.assertEqual(json.loads(call(b' '*1048577).stdout),{"error":"input_limit"})
        self.assertEqual(json.loads(request(["10.1/a"]*1001).stdout),{"error":"input_limit"})
        p=request("10.1/"+"x"*4092)
        self.assertEqual(json.loads(p.stdout)["reason"],"length")
        p=request("10.1/"+"x"*4075)
        self.assertTrue(json.loads(p.stdout)["supported"])
        self.assertEqual(len(json.loads(p.stdout)["url"]),4096)
        p=request("10.1/"+"x"*4076)
        self.assertEqual(json.loads(p.stdout)["reason"],"length")
        self.assertEqual(json.loads(request("10.1/"+"é"*1000).stdout)["reason"],"length")
        p=request(["10.1/a"]*1000)
        self.assertEqual(len(json.loads(p.stdout)),1000)
    def test_single(self):
        p=request("10.1234/X")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),{"supported":True,"doi":"10.1234/x","url":"https://doi.org/10.1234/x","reason":"ok"})
if __name__=="__main__":unittest.main()
