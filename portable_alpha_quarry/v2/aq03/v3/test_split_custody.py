"""Independent synthetic CLI verification for AQ03 V3 custody."""
import hashlib, json, pathlib, subprocess, sys, unittest
P=pathlib.Path(__file__).with_name("split_custody.py")
def line(obj):
    return json.dumps(obj,ensure_ascii=True,separators=(",",":")).encode()+b"\n"
def fixture(parts, order=None, header=None, numeric=None, mutate=None):
    manifest={"schema":"AQ03-V3-parts-1","header":header or ["id","reading"],
      "numeric":numeric if numeric is not None else ["reading"],"chunk_rows":2,
      "parts":[{"ordinal":i,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
               for i,b in enumerate(parts,1)]}
    if mutate: mutate(manifest)
    frames=b"".join(line({"ordinal":i,"bytes":len(parts[i-1])})+parts[i-1]
      for i in (range(1,len(parts)+1) if order is None else order))
    return line(manifest)+frames
def cli(payload):
    cp=subprocess.run([sys.executable,"-I","-B",str(P)],input=payload,capture_output=True,check=False)
    try: out=json.loads(cp.stdout)
    except Exception as exc: raise AssertionError(f"invalid CLI receipt: {cp.returncode} {cp.stderr!r}") from exc
    return cp.returncode,out
class Contract(unittest.TestCase):
    def complete(self,payload):
        rc,o=cli(payload); self.assertEqual(rc,0,o); self.assertTrue(o["complete"])
        self.assertIsNotNone(o["joined"]); return o
    def reject(self,payload,reason):
        rc,o=cli(payload); self.assertEqual(rc,2,o); self.assertFalse(o["complete"])
        self.assertIsNone(o["joined"]); self.assertEqual(o["reason"],reason); return o
    def test_independent_totals(self):
        a=b"id,reading\n1,7\n2,\n3,NaN\n4\n"; b=b"id,reading\r\n5,nope\r\n6,-3.5\r\n7,4,extra\r\n"
        o=self.complete(fixture([a,b]))
        self.assertEqual({k:o["joined"][k] for k in ["rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric"]},
                         {"rows":7,"width_mismatch":2,"numeric_cells":5,"missing":1,"nonfinite":1,"invalid_numeric":1})
        self.assertEqual(o["joined"]["bytes"],len(a)+len(b))
        for p,raw in zip(o["parts"],[a,b]):
            self.assertEqual(p["raw_sha256"],hashlib.sha256(raw).hexdigest()); self.assertTrue(p["accepted"])
    def test_header_only_and_bom(self):
        a=b"\xef\xbb\xbfid,reading\r\n"
        o=self.complete(fixture([a,a])); self.assertEqual(o["joined"]["rows"],0)
        self.assertEqual(len(o["parts"]),2)
    def test_ordinals(self):
        a=b"id,reading\n1,2\n"; b=b"id,reading\n2,3\n"
        self.reject(fixture([a,b],order=[1]),"missing_part")
        self.reject(fixture([a,b],order=[2,1]),"unexpected_ordinal")
        self.reject(fixture([a,b],order=[1,1]),"unexpected_ordinal")
        self.reject(fixture([a,b],order=[1,2,2]),"trailing_bytes")
    def test_tamper(self):
        value=fixture([b"id,reading\n1,2\n"]).replace(b"1,2\n",b"1,9\n")
        o=self.reject(value,"raw_digest_mismatch"); self.assertFalse(o["parts"][-1]["accepted"])
    def test_schema(self):
        self.reject(fixture([b"reading,id\n1,2\n"]),"header_mismatch")
        self.reject(fixture([b"id,reading\n1,2\n"],numeric=["missing"]),"manifest_invalid")
        self.reject(fixture([b"id,reading\n1,2\n"],mutate=lambda m:m["parts"][0].update(ordinal=True)),"manifest_invalid")
    def test_incomplete_and_malformed(self):
        self.reject(fixture([b"id,reading\n1,2\n"])[:-1],"truncated_part")
        self.reject(fixture([b"id,reading\n1,\"unfinished\n"]),"logical_incomplete")
        self.reject(fixture([b"id,reading\n1,\xff\n"]),"logical_incomplete")
    def test_lexical_equivalence_not_byte_equivalence(self):
        a=b'id,reading\n1,2\n'; b=b'\xef\xbb\xbf"id","reading"\r\n"1","2"\r\n'
        o=self.complete(fixture([a,b])); x,y=o["parts"]
        self.assertNotEqual(x["raw_sha256"],y["raw_sha256"])
        self.assertEqual(x["logical_chunks_sha256"],y["logical_chunks_sha256"])
    def test_manifest_bounds_and_duplicate_json(self):
        a=b"id,reading\n1,2\n"
        self.reject(fixture([a],mutate=lambda m:m["parts"][0].update(bytes=33554433)),"manifest_invalid")
        self.reject(fixture([a]).replace(b'"schema":',b'"schema":"bad","schema":',1),"manifest_invalid")
        self.reject(b"{" + b"x"*65536 + b"}\n","manifest_invalid")
    def test_exact_chunk_oracle(self):
        rows=[[str(i),str(i*i)] for i in range(9)]
        payload=b"id,reading\n"+b"".join((",".join(r)+"\n").encode() for r in rows)
        o=self.complete(fixture([payload])); acc=hashlib.sha256()
        for i in range(0,len(rows),2):
            h=hashlib.sha256()
            for row in rows[i:i+2]:
                j=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode()
                h.update(len(j).to_bytes(8,"big")); h.update(j)
            rec={"type":"chunk","index":i//2+1,"rows":len(rows[i:i+2]),"sha256":h.hexdigest()}
            acc.update(json.dumps(rec,sort_keys=True,separators=(",",":")).encode()+b"\n")
        self.assertEqual(o["parts"][0]["logical_chunks_sha256"],acc.hexdigest())
if __name__=="__main__":
    unittest.main()

