import hashlib,json,re,subprocess,sys,unittest
from pathlib import Path
from inert_table import encode,decode,MAX_COLUMNS,MAX_ROWS,MAX_TEXT_BYTES,MAX_INPUT_BYTES

def canonical(v):return json.dumps(v,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))
def table(headers,rows):return {"headers":headers,"rows":rows}
class InertTests(unittest.TestCase):
    def test_adversarial_literal_roundtrip(self):
        rows=[["=1+1","+command","-3","@SUM","00012","","\t=1","\n=1","雪","x,y",'"q"',"\x00"]]
        t=table(["=HEADER"]+[str(i) for i in range(11)],rows)
        e=encode(t)
        for row in e["transport"].splitlines():
            self.assertTrue(all(re.fullmatch(r"L14_[A-Za-z0-9_-]+",tok) for tok in row.split(",")))
        self.assertEqual(canonical(decode(e["transport"],e["manifest"])),canonical(t))
    def test_types(self):
        t=table(["a","b","c","d","e","f","g"],[[None,"",True,1,1.0,-0.0,"1"]])
        e=encode(t);out=decode(e["transport"],e["manifest"])
        self.assertEqual(canonical(out),canonical(t))
        self.assertEqual([type(x) for x in out["rows"][0]],[type(None),str,bool,int,float,float,str])
    def test_exact_digest(self):
        t=table(["a"],[[1]])
        e=encode(t)
        self.assertEqual(e["manifest"]["transport_sha256"],hashlib.sha256(e["transport"].encode("ascii")).hexdigest())
        self.assertEqual(e["manifest"]["table_sha256"],hashlib.sha256(canonical(t).encode("ascii")).hexdigest())
        self.assertEqual(e,encode(t))
    def test_zero_rows(self):
        t=table(["a"],[])
        e=encode(t);self.assertEqual(decode(e["transport"],e["manifest"]),t)
    def test_tamper_transport_hash(self):
        e=encode(table(["a"],[[1]]))
        with self.assertRaises(ValueError):decode(e["transport"].replace("L14_","Z14_",1),e["manifest"])
    def test_tamper_table_hash(self):
        e=encode(table(["a"],[[1]]));m=dict(e["manifest"],table_sha256="0"*64)
        with self.assertRaises(ValueError):decode(e["transport"],m)
    def test_canonical_token_refusal_even_rehashed(self):
        e=encode(table(["a"],[[1]]))
        altered=e["transport"].replace("L14_","L14_=",1)
        m=dict(e["manifest"],transport_sha256=hashlib.sha256(altered.encode()).hexdigest())
        with self.assertRaises(ValueError):decode(altered,m)
        altered=e["transport"].replace("\n","\r\n")
        m=dict(e["manifest"],transport_sha256=hashlib.sha256(altered.encode()).hexdigest())
        with self.assertRaises(ValueError):decode(altered,m)
    def test_invalid_schema_and_headers(self):
        for v in [table([],[]),table(["a","a"],[]),table([None],[]),table(["a"],[[1,2]]),table(["a"],[[]]),table(["a"],[[[]]]),table(["\ud800"],[]),table(["a"],[[float("inf")]]),table(["a"],[[float("nan")]])]:
            with self.assertRaises(ValueError):encode(v)
    def test_bounds(self):
        for v in [table([str(i) for i in range(MAX_COLUMNS+1)],[]),table(["a"],[[1]]*(MAX_ROWS+1)),table(["a"],[["x"*(MAX_TEXT_BYTES+1)]])]:
            with self.assertRaises(ValueError):encode(v)
    def test_manifest_shape(self):
        e=encode(table(["a"],[[1]]))
        for m in [dict(e["manifest"],rows=True),dict(e["manifest"],columns=2),dict(e["manifest"],extra="x")]:
            with self.assertRaises(ValueError):decode(e["transport"],m)
    def test_cli(self):
        argv=[sys.executable,str(Path(__file__).with_name("inert_table.py"))]
        t=table(["=header"],[["001"]])
        raw=json.dumps({"operation":"encode","table":t}).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True)
        b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout)
        e=json.loads(a.stdout)
        out=subprocess.run(argv,input=json.dumps({"operation":"decode",**e}).encode(),capture_output=True,check=True)
        self.assertEqual(json.loads(out.stdout),t)
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout));self.assertEqual(r.stderr,b"")
if __name__=="__main__":unittest.main()

