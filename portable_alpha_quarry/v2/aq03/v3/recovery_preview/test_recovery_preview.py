"""Synthetic recovery preview independent raw/row/chunk oracle."""
import hashlib,json,pathlib,random,subprocess,sys,unittest
P=pathlib.Path(__file__).with_name("recovery_preview.py")
def compact(obj):return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def line(obj):return compact(obj)+b"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def logical(rows):
    all_chunks=hashlib.sha256()
    for i in range(0,len(rows),2):
        h=hashlib.sha256()
        for row in rows[i:i+2]:
            b=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode()
            h.update(len(b).to_bytes(8,"big"));h.update(b)
        all_chunks.update(line({"type":"chunk","index":i//2+1,"rows":len(rows[i:i+2]),"sha256":h.hexdigest()}))
    return all_chunks.hexdigest()
def data():
    rows=[[["1","2"],["2","NaN"],["3",""]],[["4","bad"],["5","3","extra"]],[["6","7"]],[["7","9"]]]
    raw=[b"id,v\n"+b"".join((",".join(r)+"\n").encode() for r in rs) for rs in rows]
    return raw,rows
def manifest(raw,rows):
    return {"schema":"AQ03-V3-recovery-manifest-1","header":["id","v"],"numeric":["v"],"chunk_rows":2,
            "parts":[{"ordinal":i,"bytes":len(p),"raw_sha256":sha(p),"logical_chunks_sha256":logical(rs)}
                     for i,(p,rs) in enumerate(zip(raw,rows),1)]}
def frame(i,p,declared=None):return line({"ordinal":i,"bytes":len(p) if declared is None else declared})+p
def wire(m,frames,pin=None):
    return line({"schema":"AQ03-V3-recovery-preview-1","manifest_sha256":sha(compact(m)) if pin is None else pin,"manifest":m})+b"".join(frames)
def cli(w):
    p=subprocess.run([sys.executable,"-I","-B",str(P)],input=w,capture_output=True,timeout=30)
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def preview(self,m,f,rc=2):
        c,p=cli(wire(m,f));self.assertEqual(c,rc,p);self.assertIsNone(p["whole_stream_aggregate"]);self.assertIsNone(p["joined"])
        self.assertFalse(p["whole_stream_verified"]);return p
    def test_out_of_order_partial(self):
        raw,rows=data();m=manifest(raw,rows);p=self.preview(m,[frame(3,raw[2]),frame(1,raw[0])])
        self.assertEqual(p["valid_ordinals"],[1,3]);self.assertEqual(p["missing_ordinals"],[2,4])
        t=p["verified_subset"]["totals"];self.assertEqual((t["rows"],t["numeric_cells"],t["missing"],t["nonfinite"]),(4,4,1,1))
        self.assertEqual(t["bytes"],len(raw[0])+len(raw[2]));self.assertEqual(t["parts"],2)
    def test_all_valid_but_no_whole_stream(self):
        raw,rows=data();m=manifest(raw,rows);p=self.preview(m,[frame(i,raw[i-1]) for i in (4,2,1,3)],rc=0)
        self.assertTrue(p["all_expected_parts_valid"]);self.assertEqual(p["valid_ordinals"],[1,2,3,4])
        t=p["verified_subset"]["totals"];self.assertEqual((t["rows"],t["numeric_cells"],t["width_mismatch"],t["invalid_numeric"]),(7,6,1,1))
    def test_duplicate_quarantines_all_copies(self):
        raw,rows=data();m=manifest(raw,rows);p=self.preview(m,[frame(1,raw[0]),frame(2,raw[1]),frame(1,raw[0])])
        self.assertEqual(p["valid_ordinals"],[2]);self.assertEqual(p["quarantined_ordinals"],[1]);self.assertEqual(p["verified_subset"]["totals"]["rows"],2)
        self.assertEqual([f["disposition"] for f in p["frames"]],["quarantined_duplicate","verified","quarantined_duplicate"])
    def test_raw_logical_and_length(self):
        raw,rows=data();m=manifest(raw,rows);m["parts"][2]["logical_chunks_sha256"]="0"*64
        p=self.preview(m,[frame(1,raw[0].replace(b"1,2",b"1,9")),frame(2,raw[1]+b"x"),frame(3,raw[2]),frame(4,raw[3])])
        self.assertEqual(p["valid_ordinals"],[4]);self.assertEqual(p["quarantined_ordinals"],[1,2,3])
        self.assertEqual([f["reason"] for f in p["frames"]],["raw_digest_mismatch","length_mismatch","logical_digest_mismatch",None])
    def test_extra_and_truncated(self):
        raw,rows=data();m=manifest(raw,rows);p=self.preview(m,[frame(1,raw[0]),frame(9,raw[0]),frame(2,raw[1][:-1],len(raw[1]))])
        self.assertEqual(p["valid_ordinals"],[1]);self.assertEqual(p["quarantined_ordinals"],[2]);self.assertEqual(p["missing_ordinals"],[3,4]);self.assertEqual(p["extra_ordinals"],[9])
        self.assertEqual(p["frames"][-1]["reason"],"truncated_part");self.assertFalse(p["all_supplied_frames_complete"])
    def test_anchored_manifest_and_invalid_frame(self):
        raw,rows=data();m=manifest(raw,rows)
        c,p=cli(wire(m,[frame(1,raw[0])],pin="0"*64));self.assertEqual(c,2,p);self.assertEqual(p["reason"],"manifest_pin_mismatch");self.assertIsNone(p["verified_subset"])
        c,p=cli(wire(m,[frame(1,raw[0]),b"malformed\n"]));self.assertEqual(c,2,p);self.assertEqual(p["reason"],"frame_invalid");self.assertIsNone(p["verified_subset"])
    def test_header_and_logical_refusal(self):
        raw,rows=data();raw[0]=b"v,id\n1,2\n";rows[0]=[["1","2"]];raw[1]=b"id,v\n4,\xff\n";rows[1]=[]
        m=manifest(raw,rows);p=self.preview(m,[frame(1,raw[0]),frame(2,raw[1])])
        self.assertEqual([x["reason"] for x in p["frames"]],["header_mismatch","logical_incomplete"]);self.assertEqual(p["verified_subset"]["totals"]["rows"],0)
    def test_empty_and_frame_cap(self):
        raw,rows=data();m=manifest(raw,rows);p=self.preview(m,[])
        self.assertEqual(p["missing_ordinals"],[1,2,3,4]);self.assertEqual(p["verified_subset"]["totals"]["parts"],0)
        c,p=cli(wire(m,[frame(1,raw[0])]*257));self.assertEqual(c,2,p);self.assertEqual(p["reason"],"frame_count_limit");self.assertIsNone(p["verified_subset"])
    def test_legacy_fail_closed_unchanged(self):
        raw,rows=data();m=manifest(raw,rows)
        old={"schema":"AQ03-V3-parts-1","header":m["header"],"numeric":m["numeric"],"chunk_rows":2,
             "parts":[{"ordinal":x["ordinal"],"bytes":x["bytes"],"sha256":x["raw_sha256"]} for x in m["parts"]]}
        w=line(old)+frame(3,raw[2])+frame(1,raw[0])
        proc=subprocess.run([sys.executable,"-I","-B",str(P.with_name("pinned_split_custody.py"))],input=w,capture_output=True,timeout=30)
        o=json.loads(proc.stdout);self.assertEqual(proc.returncode,2,o);self.assertFalse(o["complete"]);self.assertIsNone(o["joined"]);self.assertEqual(o["reason"],"unexpected_ordinal")
    def test_seeded_independent_subset_counts(self):
        raw,rows=data();m=manifest(raw,rows)
        rng=random.Random(312)
        orders=[[2,4],[4,3,2],[3],[4,3,4],[2,2,1],[1,3,2,1]]
        orders.extend([rng.choices(range(1,5),k=rng.randrange(0,9)) for _ in range(24)])
        for order in orders:
            valid=sorted(i for i in set(order) if order.count(i)==1)
            p=self.preview(m,[frame(i,raw[i-1]) for i in order],rc=0 if valid==[1,2,3,4] else 2)
            valid=sorted(i for i in set(order) if order.count(i)==1)
            self.assertEqual(p["valid_ordinals"],valid);self.assertEqual(p["verified_subset"]["totals"]["rows"],sum(len(rows[i-1]) for i in valid))
            self.assertEqual(p["verified_subset"]["totals"]["bytes"],sum(len(raw[i-1]) for i in valid))
if __name__=="__main__":unittest.main()
