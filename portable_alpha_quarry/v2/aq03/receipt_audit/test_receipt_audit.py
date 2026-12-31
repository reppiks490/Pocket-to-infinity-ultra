import base64,hashlib,io,json,pathlib,subprocess,sys,unittest,zipfile
ZIP_SHA="31483c9afae64cd1f2de5bf9ffc4ef3826287d16dcd2eb0534409790a6770c0d"
SRC_SHA="2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"
if "QA_ZIP" not in globals():
    QA_ZIP=sys.stdin.buffer.read(20000)
if "AUDIT_SOURCE" not in globals():
    AUDIT_SOURCE=pathlib.Path(__file__).with_name("receipt_audit.py").read_text()
def load_qa(blob):
    if hashlib.sha256(blob).hexdigest()!=ZIP_SHA:raise ValueError("QA pin")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ");assert hashlib.sha256(z.read(n)).hexdigest()==h
        src=z.read("csvqa.py")
    assert hashlib.sha256(src).hexdigest()==SRC_SHA
    return src.decode()
QA_SOURCE=load_qa(QA_ZIP)
def qa(data,n=2,numeric=("v",)):
    cmd=[sys.executable,"-I","-B","-c",QA_SOURCE,"--chunk-rows",str(n)]
    for col in numeric:cmd+=["--numeric",col]
    p=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    assert p.returncode in (0,2) and not p.stderr
    return p.stdout.decode()
def compare(left,right):
    data=json.dumps({"left":left,"right":right}).encode()
    p=subprocess.run([sys.executable,"-I","-B","-c",AUDIT_SOURCE],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    assert not p.stderr
    return p.returncode,json.loads(p.stdout)
def events(s):return [json.loads(x) for x in s.splitlines()]
def ndjson(rows):return "".join(json.dumps(x)+"\n" for x in rows)
def digest(rows):
    out=b""
    for row in rows:
        b=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode();out+=len(b).to_bytes(8,"big")+b
    return hashlib.sha256(out).hexdigest()
class Tests(unittest.TestCase):
    def test_equal_logical_not_raw(self):
        a=qa(b"v,x\n1,a\n2,b\n3,c\n");b=qa(b'"v","x"\r\n"1","a"\r\n"2","b"\r\n"3","c"\r\n')
        rc,r=compare(a,b);self.assertEqual(rc,0)
        self.assertEqual(r["status"],"complete_equal")
        self.assertEqual((r["matching_claimed_prefix_chunks"],r["matching_claimed_prefix_rows"]),(2,3))
        self.assertFalse(r["raw_byte_authenticity_verified"]);self.assertFalse(r["numeric_column_identity_verified"])
        self.assertEqual(events(a)[0]["sha256"],digest([["1","a"],["2","b"]]))
        self.assertIn("bytes_read",r["summary_difference_fields"])
    def test_changed_and_extra(self):
        a=qa(b"v\n1\n2\n3\n4\n");b=qa(b"v\n1\n2\n3\n5\n6\n")
        rc,r=compare(a,b);self.assertEqual(rc,0)
        self.assertEqual(r["status"],"complete_changed")
        self.assertEqual(r["matching_claimed_prefix_rows"],2)
        self.assertEqual(r["mismatched_chunk_indexes"],[2]);self.assertEqual(r["extra_in_right_indexes"],[3])
        self.assertEqual(compare(b,a)[1]["missing_from_right_indexes"],[3])
    def test_ambiguous_partial_tail(self):
        a=qa(b"v\n1\n2\n3\n\"open\n");b=qa(b"v\n1\n2\n3\n4\n")
        rc,r=compare(a,b);self.assertEqual(rc,0)
        self.assertEqual(r["status"],"incomplete_ambiguous_tail")
        self.assertEqual(r["ambiguous_length_indexes"],[2]);self.assertEqual(r["matching_claimed_prefix_rows"],2)
    def test_partial_boundary(self):
        a=qa(b"v\n1\n2\n\"open\n");b=qa(b"v\n1\n2\n3\n4\n")
        rc,r=compare(a,b);self.assertEqual(rc,0)
        self.assertEqual(r["status"],"incomplete_prefix_only")
        self.assertEqual(r["matching_claimed_prefix_rows"],2);self.assertEqual(r["extra_in_right_indexes"],[2])
        self.assertFalse(r["automatic_resume_supported"])
        c=qa(b"v\n1\n9\n\"open\n")
        self.assertEqual(compare(c,b)[1]["status"],"incomplete_with_hash_difference")
    def test_parameter_and_header(self):
        a=qa(b"v\n1\n2\n")
        self.assertEqual(compare(a,qa(b"v\n1\n2\n",n=3))[1]["status"],"partition_changed")
        self.assertEqual(compare(a,qa(b"x\n1\n2\n",numeric=()))[1]["status"],"header_changed")
        self.assertEqual(compare(a,qa(b""))[1]["status"],"header_unavailable")
        self.assertEqual(compare(a,qa(b"v\n1\n2\n",numeric=()))[1]["status"],"complete_equal")
        self.assertIn("numeric_cells",compare(a,qa(b"v\n1\n2\n",numeric=()))[1]["summary_difference_fields"])
    def test_schema_refusals(self):
        a=qa(b"v\n1\n2\n3\n4\n")
        es=events(a);cases=[]
        cases.append((ndjson([es[1],es[0],es[2]]),"right:chunk_index"))
        cases.append((ndjson([es[0],es[2]]),"right:summary_chunk_total"))
        cases.append((ndjson(es[:-1]),"right:missing_summary"))
        cases.append((ndjson(es+[es[0]]),"right:event_after_summary"))
        for key,value,reason in [("complete",False,"complete_flag"),("rows",3,"summary_chunk_total"),
                                ("numeric_cells",99,"numeric_counts"),("width_mismatch",5,"width_count"),
                                ("parse_anomalies",1,"complete_summary"),("physical_lines_read",0,"physical_counts"),
                                ("rows",True,"summary_count")]:
            rows=events(a);rows[-1][key]=value;cases.append((ndjson(rows),"right:"+reason))
        rows=events(a);rows[0]["sha256"]="f"*63;cases.append((ndjson(rows),"right:chunk_value"))
        rows=events(a);rows[0]["extra"]=True;cases.append((ndjson(rows),"right:chunk_schema"))
        for bad,reason in cases:self.assertEqual(compare(a,bad),(2,{"error":reason}))
    def test_swapped_hashes(self):
        a=qa(b"v\n1\n2\n3\n4\n")
        rows=events(a);rows[0]["sha256"],rows[1]["sha256"]=rows[1]["sha256"],rows[0]["sha256"]
        rc,r=compare(a,ndjson(rows));self.assertEqual(rc,0)
        self.assertEqual(r["mismatched_chunk_indexes"],[1,2]);self.assertEqual(r["matching_claimed_prefix_rows"],0)
        self.assertFalse(r["raw_byte_authenticity_verified"])
    def test_authentic_failure_receipts(self):
        for data in (b"\xff\n",b"v\n1\n\xff\n",b"v\n"+b"x"*65537+b"\n",b'v,v\n',b'v\n',b"v\n1\n"):
            a=qa(data);rc,r=compare(a,a);self.assertEqual(rc,0,data[:8])
    def test_source_pin_refusal(self):
        with self.assertRaises(ValueError):load_qa(QA_ZIP[:-1])
if __name__=="__main__":unittest.main()
