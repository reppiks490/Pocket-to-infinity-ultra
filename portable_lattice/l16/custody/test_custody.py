import base64,hashlib,copy,json,random,re,subprocess,sys,unittest
from portable_lattice.l16.custody.custody import split,restore,MAX_INPUT_BYTES,MAX_SOURCE_BYTES
from portable_lattice.l16.quarantine import quarantine
def b64(x):return base64.b64encode(x).decode("ascii")
def sha(x):return hashlib.sha256(x).hexdigest()
RAW=b'{"x":1}\r\n\xff\n\n{"x":2,"x":3}\n{"x":4}'
class CustodyTests(unittest.TestCase):
    def test_roundtrip_and_classifications(self):
        x=split(RAW);self.assertEqual(restore(x),RAW);self.assertEqual(x["source_sha256"],sha(RAW))
        self.assertEqual(x["receipt"],quarantine(RAW))
        self.assertEqual([l["classification"] for l in x["lines"]],["accepted","rejected","rejected","rejected","accepted"])
        self.assertEqual(x["source_length"],len(RAW))
    def test_independent_byte_oracle(self):
        rng=random.Random(42)
        for raw in [b"",b"\n",b"\r",b"\r\n",b"\r\r\n\n",RAW]+[bytes(rng.randrange(256) for _ in range(n)) for n in range(0,300,3)]:
            x=split(raw);parts=re.findall(rb"[^\n]*\n|[^\n]+$",raw)
            self.assertEqual([l["base64"] for l in x["lines"]],list(map(b64,parts)))
            self.assertEqual([l["sha256"] for l in x["lines"]],list(map(sha,parts)))
            self.assertEqual([l["ordinal"] for l in x["lines"]],list(range(1,len(parts)+1)))
            self.assertEqual(restore(x),raw)
    def test_line_missing_duplicate_order(self):
        for change in [lambda x:x["lines"].pop(),lambda x:x["lines"].append(x["lines"][0]),lambda x:x["lines"].reverse(),lambda x:x["lines"][0].update(ordinal=True)]:
            x=split(RAW);change(x)
            with self.assertRaises(ValueError):restore(x)
    def test_hash_length_base64_refusal(self):
        for change in [lambda x:x["lines"][0].update(sha256="0"*64),lambda x:x["lines"][0].update(length=1),
                       lambda x:x["lines"][0].update(base64=x["lines"][0]["base64"]+"="),
                       lambda x:x.update(source_sha256="0"*64),lambda x:x.update(source_length=True)]:
            x=split(RAW);change(x)
            with self.assertRaises(ValueError):restore(x)
    def test_classification_and_receipt_refusal(self):
        x=split(RAW);x["lines"][0]["classification"]="rejected"
        with self.assertRaises(ValueError):restore(x)
        x=split(RAW);x["receipt"]["accepted"][0]["record"]["x"]=True
        with self.assertRaises(ValueError):restore(x)
        x=split(RAW);x["receipt"]["rejected"][0]["reason"]="false_reason"
        with self.assertRaises(ValueError):restore(x)
    def test_resegmentation_even_with_updated_hashes(self):
        x=split(b"{}\n{}\n")
        x["lines"][0].update(base64=b64(b"{}\n{}\n"),length=6,sha256=sha(b"{}\n{}\n"))
        x["lines"].pop()
        with self.assertRaises(ValueError):restore(x)
    def test_large_rejected_line_roundtrip(self):
        raw=b"x"*70000+b"\n{}\n"
        x=split(raw);self.assertEqual(x["lines"][0]["classification"],"rejected");self.assertEqual(restore(x),raw)
    def test_bounds(self):
        with self.assertRaises(ValueError):split(b"x"*(MAX_SOURCE_BYTES+1))
        with self.assertRaises(ValueError):split(b"\n"*10001)
        with self.assertRaises(ValueError):split("text")
        x=split(b"");x["lines"]=[{}]*10001
        with self.assertRaises(ValueError):restore(x)
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l16.custody.custody"]
        raw=json.dumps({"operation":"split","source_base64":b64(RAW)}).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);inv=json.loads(a.stdout)
        req=json.dumps({"operation":"restore","inventory":inv}).encode()
        r=subprocess.run(argv,input=req,capture_output=True,check=True);self.assertEqual(base64.b64decode(json.loads(r.stdout)["source_base64"]),RAW)
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

