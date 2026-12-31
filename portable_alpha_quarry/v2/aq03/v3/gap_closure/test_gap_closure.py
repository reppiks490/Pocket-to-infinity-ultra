"""Independent synthetic gap-closure row/ordinal evidence oracles."""
import base64,hashlib,json,pathlib,random,subprocess,sys,unittest
P=pathlib.Path(__file__).with_name("gap_closure.py")
def compact(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def chunk(rows):
    h=hashlib.sha256()
    for i in range(0,len(rows),2):
        j=hashlib.sha256()
        for row in rows[i:i+2]:
            b=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode()
            j.update(len(b).to_bytes(8,"big"));j.update(b)
        h.update(compact({"type":"chunk","index":i//2+1,"rows":len(rows[i:i+2]),"sha256":j.hexdigest()})+b"\n")
    return h.hexdigest()
def fixture():
    rows=[[["1","1"],["2","NaN"]],[["3",""],["4","bad"],["5","7"]],[["6","8"]]]
    parts=[b"id,v\n"+b"".join((",".join(r)+"\n").encode() for r in rs) for rs in rows]
    m={"schema":"AQ03-V3-recovery-manifest-1","header":["id","v"],"numeric":["v"],"chunk_rows":2,
       "parts":[{"ordinal":i,"bytes":len(p),"raw_sha256":sha(p),"logical_chunks_sha256":chunk(rs)} for i,(p,rs) in enumerate(zip(parts,rows),1)]}
    return parts,rows,m
def frame(i,b):return {"ordinal":i,"data_b64":base64.b64encode(b).decode()}
def req(before,after,m):
    return {"schema":"AQ03-V3-gap-closure-1","manifest":m,"manifest_sha256":sha(compact(m)),"before":before,"after":after}
def cli(x):
    cp=subprocess.run([sys.executable,"-I","-B",str(P)],input=x if isinstance(x,bytes) else compact(x),capture_output=True,timeout=30)
    return cp.returncode,json.loads(cp.stdout)
class Cases(unittest.TestCase):
    def ok(self,x):
        c,o=cli(x);self.assertEqual(c,0,o);self.assertFalse(o["original_stream_reconstructed"]);self.assertFalse(o["original_stream_verified"]);self.assertIsNone(o["whole_original_stream_aggregate"]);return o
    def fail(self,x,reason):
        c,o=cli(x);self.assertEqual(c,2,o);self.assertEqual(o["error"],reason);self.assertNotIn("conservation",o)
    def test_actual_gap_closure_and_ordered_A(self):
        p,rows,m=fixture();o=self.ok(req([frame(3,p[2])],[frame(3,p[2]),frame(1,p[0]),frame(2,p[1])],m))
        self.assertEqual(o["missing_to_verified"],[1,2]);self.assertEqual(o["gained_verified"],[1,2]);self.assertEqual(o["retained_verified"],[3]);self.assertEqual(o["lost_verified"],[])
        self.assertEqual(o["coverage_change"],"coverage_increased_without_loss")
        a=o["strict_ordered_verification"];self.assertTrue(a["ran"]);self.assertTrue(a["verified"]);self.assertEqual(a["declared_ordinals"],[1,2,3])
        self.assertEqual(a["declared_order_quality_totals"]["rows"],6);self.assertEqual(a["declared_order_quality_totals"]["bytes"],sum(map(len,p)))
        self.assertEqual(o["conservation"]["delta"]["rows"],5)
        self.assertEqual(o["conservation"]["delta"]["missing"],1);self.assertEqual(o["conservation"]["delta"]["nonfinite"],1);self.assertEqual(o["conservation"]["delta"]["invalid_numeric"],1)
    def test_quarantine_repair(self):
        p,rows,m=fixture();o=self.ok(req([frame(1,p[0]),frame(1,p[0]),frame(2,p[1].replace(b"3,",b"9,"))],[frame(1,p[0]),frame(2,p[1])],m))
        self.assertEqual(o["quarantine_to_verified"],[1,2]);self.assertEqual(o["missing_to_verified"],[])
        self.assertEqual(o["conservation"]["delta"]["rows"],5);self.assertFalse(o["strict_ordered_verification"]["ran"])
    def test_regression_and_mixed(self):
        p,rows,m=fixture();o=self.ok(req([frame(1,p[0]),frame(2,p[1])],[frame(1,p[0]),frame(3,p[2])],m))
        self.assertEqual(o["coverage_change"],"mixed_change");self.assertEqual(o["lost_verified"],[2]);self.assertEqual(o["gained_verified"],[3]);self.assertEqual(o["conservation"]["delta"]["rows"],-2)
        o=self.ok(req([frame(1,p[0])],[],m));self.assertEqual(o["coverage_change"],"regressed");self.assertEqual(o["conservation"]["delta"]["rows"],-2)
    def test_extras_prevent_A_even_full_expected(self):
        p,rows,m=fixture();o=self.ok(req([],[frame(1,p[0]),frame(2,p[1]),frame(3,p[2]),frame(9,p[0])],m))
        self.assertTrue(o["after_preview"]["all_expected_parts_valid"]);self.assertEqual(o["after_preview"]["extra_ordinals"],[9]);self.assertFalse(o["strict_ordered_verification"]["ran"])
    def test_refusals(self):
        p,rows,m=fixture();r=req([],[],m);r["manifest_sha256"]="0"*64;self.fail(r,"preview_refused")
        r=req([{"ordinal":1,"data_b64":"="}],[],m);self.fail(r,"frame_base64")
        r=req([{"ordinal":True,"data_b64":"YQ=="}],[],m);self.fail(r,"frame_schema")
        self.fail(req([frame(1,b"x"*1048577)],[],m),"snapshot_bytes_limit")
        self.fail(b" "*4194305,"input_limit")
        self.fail(b'{"schema":"x","schema":"y"}',"duplicate_json_key")
    def test_no_change_and_empty(self):
        p,rows,m=fixture();o=self.ok(req([],[],m));self.assertEqual(o["coverage_change"],"unchanged");self.assertEqual(o["conservation"]["delta"]["rows"],0)
        self.assertFalse(o["strict_ordered_verification"]["ran"])
    def test_bound_and_logical_pin(self):
        p=b"id,v\n";m={"schema":"AQ03-V3-recovery-manifest-1","header":["id","v"],"numeric":["v"],"chunk_rows":2,
             "parts":[{"ordinal":i,"bytes":len(p),"raw_sha256":sha(p),"logical_chunks_sha256":chunk([])} for i in range(1,129)]}
        o=self.ok(req([], [frame(i,p) for i in range(128,0,-1)],m))
        self.assertTrue(o["strict_ordered_verification"]["ran"]);self.assertEqual(o["conservation"]["after"]["parts"],128);self.assertEqual(o["conservation"]["after"]["rows"],0)
        self.fail(req([frame(1,p)]*257,[],m),"snapshot_frame_count")
        parts,rs,m=fixture();m["parts"][1]["logical_chunks_sha256"]="0"*64
        o=self.ok(req([], [frame(i,parts[i-1]) for i in (1,2,3)],m))
        self.assertEqual(o["after_preview"]["quarantined_ordinals"],[2]);self.assertFalse(o["strict_ordered_verification"]["ran"])
    def test_seeded_independent_transitions(self):
        p,rows,m=fixture();rng=random.Random(31203)
        for _ in range(18):
            before=rng.choices(range(1,4),k=rng.randrange(0,7));after=rng.choices(range(1,4),k=rng.randrange(0,7))
            o=self.ok(req([frame(i,p[i-1]) for i in before],[frame(i,p[i-1]) for i in after],m))
            bv={i for i in before if before.count(i)==1};av={i for i in after if after.count(i)==1}
            self.assertEqual(o["retained_verified"],sorted(bv&av));self.assertEqual(o["lost_verified"],sorted(bv-av));self.assertEqual(o["gained_verified"],sorted(av-bv))
            self.assertEqual(o["conservation"]["delta"]["rows"],sum(len(rows[i-1]) for i in av)-sum(len(rows[i-1]) for i in bv))
            self.assertEqual(o["strict_ordered_verification"]["ran"],av=={1,2,3})
if __name__=="__main__":unittest.main()
