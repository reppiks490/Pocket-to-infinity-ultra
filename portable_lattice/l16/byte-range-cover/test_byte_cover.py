"""Independent dense-position coverage oracle; synthetic actual D verification."""
import base64,copy,hashlib,importlib,itertools,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l16.byte-range-cover.byte_range_cover"
DMOD="portable_lattice.l16.physical-line-proof.physical_proof"
def api():return importlib.import_module(MOD)
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(enc(v))
def b64(b):return base64.b64encode(b).decode("ascii")
def call(q,mod=MOD,root=ROOT,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(root/pathlib.Path(*mod.split(".")).with_suffix(".py"))],input=enc(q) if raw is None else raw,capture_output=True,timeout=60)
def physical_parts(raw):
    parts=raw.split(b"\n")
    return [p+b"\n" for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
def packet(raw,ords,header_sha=None):
    # Generate test-only valid D proof from reviewed exact D grammar and
    # actual original root classification. Consumer itself never proves.
    D=api().D;counts,metadata=D.metadata(raw)
    tree=D.levels(metadata);source=header_sha or sha(raw)
    root=D.root_hash(source,len(raw),counts,tree[-1][0] if metadata else D.h(b"empty"))
    coords=D.frontier(len(metadata),[i-1 for i in sorted(ords)])
    proof=dict(schema="l16-physical-line-proof-v1",root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[metadata[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=i,sha256=tree[l][i].hex()) for l,i in coords])
    parts=physical_parts(raw)
    return dict(operation="verify",expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=b64(parts[i-1])) for i in sorted(ords)])
def query(name,a,b):return dict(range_id=name,start_offset=a,end_offset_exclusive=b)
def request(raw,ords,ranges,header_sha=None):
    p=packet(raw,ords,header_sha)
    return dict(physical_request=p,verification_receipt_sha256=digest(api().D.verify(p)),ranges=ranges)
def oracle(raw,ords,ranges):
    selected=set(ords);owner={};offset=0
    for i,p in enumerate(physical_parts(raw),1):
        if i in selected:
            for j in range(len(p)):owner[offset+j]=(i,j)
        offset+=len(p)
    result=[]
    for q in ranges:
        a,b=q["start_offset"],q["end_offset_exclusive"];frags=[];runs=[];gaps=[]
        for tag,group in itertools.groupby(range(a,b),key=lambda j:owner[j][0] if j in owner else None):
            xs=list(group);start,end=xs[0],xs[-1]+1
            if tag is not None:frags.append((tag,start,end,owner[start][1],sha(raw[start:end])))
        for known,group in itertools.groupby(range(a,b),key=lambda j:j in owner):
            xs=list(group);start,end=xs[0],xs[-1]+1
            if known:runs.append((start,end,sha(raw[start:end])))
            else:gaps.append((start,end))
        covered=sum(y-x for x,y,h in runs);total=b-a
        status="empty_scope" if not total else "complete" if covered==total else "none" if not covered else "partial"
        result.append((q["range_id"],status,covered,total-covered,sha(raw[a:b]) if covered==total else None,frags,runs,gaps))
    return result
def got(r):
    return [(x["range_id"],x["status"],x["covered_byte_count"],x["unverified_byte_count"],x["requested_range_sha256"],
        [(f["line"],f["start_offset"],f["end_offset_exclusive"],f["line_local_start"],f["slice_sha256"]) for f in x["verified_fragments"]],
        [(v["start_offset"],v["end_offset_exclusive"],v["sha256"]) for v in x["covered_runs"]],
        [(g["start_offset"],g["end_offset_exclusive"]) for g in x["unverified_gaps"]]) for x in r["ranges"]]
class ByteTests(unittest.TestCase):
    def oracle(self,raw,ords,ranges):
        q=request(raw,ords,ranges);r=api().audit(q);self.assertEqual(got(r),oracle(raw,ords,ranges))
        self.assertFalse(r["whole_source_verified"]);self.assertNotIn("base64",json.dumps(r));self.assertNotIn("VALUE_SECRET",json.dumps(r))
        return r,q
    def test_gap_and_digest_withholding(self):
        raw=b'{}\n{"hidden":"VALUE_SECRET"}\r\n{}'
        r,q=self.oracle(raw,[1,3],[query("whole",0,len(raw))])
        x=r["ranges"][0];self.assertEqual(x["status"],"partial");self.assertIsNone(x["requested_range_sha256"])
        self.assertEqual(len(x["covered_runs"]),2);self.assertEqual(len(x["unverified_gaps"]),1)
        r,q=self.oracle(raw,[1,3],[query("gap only",3,len(raw)-2)])
        self.assertEqual(r["ranges"][0]["status"],"none")
    def test_arbitrary_utf8_crlf_seams_adjacent_lines(self):
        raw='{"text":"é"}\r\n'.encode()+b'\xff\n{}'
        a=raw.index(b"\xc3")+1;b=raw.index(b"\r")+1
        r,q=self.oracle(raw,[1,2,3],[query("inside UTF8 to CR",a,b),query("LF and next",b,len(raw))])
        self.assertEqual([x["status"] for x in r["ranges"]],["complete","complete"])
        self.assertEqual(len(r["ranges"][1]["verified_fragments"]),3);self.assertEqual(len(r["ranges"][1]["covered_runs"]),1)
        self.assertEqual(r["ranges"][1]["verified_fragments"][1]["status"],"rejected")
        self.assertIsNone(r["full_range_digest_matches_committed_source_hash"])
    def test_full_range_rejects_self_consistent_wrong_header(self):
        raw=b'{}\r\n\xff\n{}'
        r,q=self.oracle(raw,[1,2,3],[query("whole",0,len(raw))])
        self.assertTrue(r["full_range_digest_matches_committed_source_hash"]);self.assertEqual(r["ranges"][0]["requested_range_sha256"],sha(raw))
        # Synthetic internally valid D membership root with intentionally
        # inconsistent source hash header. D verifies selected leaves under
        # that explicit root; full available bytes expose header mismatch.
        forged=request(raw,[1,2,3],[query("whole",0,len(raw))],header_sha="11"*32)
        self.assertTrue(api().D.verify(forged["physical_request"])["verified"])
        self.assertEqual(call(forged).returncode,2)
        partial=request(raw,[1,3],[query("partial",0,len(raw))],header_sha="11"*32)
        self.assertIsNone(api().audit(partial)["full_range_digest_matches_committed_source_hash"])
    def test_empty_source_and_no_hidden_bytes(self):
        r,q=self.oracle(b"",[],[query("empty",0,0)])
        self.assertEqual(r["ranges"][0]["status"],"empty_scope");self.assertEqual(r["ranges"][0]["requested_range_sha256"],sha(b""))
        self.assertTrue(r["full_range_digest_matches_committed_source_hash"])
        self.assertEqual(call(q).returncode,0)
        raw=b'{}\n'
        x=request(raw,[1],[query("empty nonempty",0,0)]);self.assertEqual(call(x).returncode,2)
    def test_seeded_dense_byte_oracle(self):
        rng=random.Random(825725)
        choices=[b"{}\n",b"{}\r\n",b"\xff\n",b"\n",b'{"text":"'+b"\xc3\xa9"+b'"}\n',b"[]\n"]
        for _ in range(100):
            raw=b"".join(rng.choice(choices) for _ in range(rng.randrange(1,9)))
            if rng.randrange(2):raw=raw[:-1]
            parts=physical_parts(raw)
            if not parts:continue
            ords=rng.sample(range(1,len(parts)+1),rng.randrange(1,len(parts)+1))
            points=sorted(rng.sample(range(len(raw)+1),min(len(raw)+1,rng.randrange(2,8))))
            ranges=[query(f"Q{i}",a,b) for i,(a,b) in enumerate(zip(points[::2],points[1::2]))]
            self.oracle(raw,ords,ranges)
    def test_actual_d_cli_and_transport_refusals(self):
        raw=b'{}\r\n{}\n{}';r,q=self.oracle(raw,[1,3],[query("Q",0,len(raw))])
        p=call(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(r)+b"\n")
        p=call(q["physical_request"],DMOD);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(digest(json.loads(p.stdout)),q["verification_receipt_sha256"])
        for ranges in ([],[query("x",0,2),query("y",1,3)],[query("a",0,1),query("a",2,3)],[query("A",0,len(raw)+1)],[query("A",True,3)],[query(" ",1,2)],[query(str(i),i,i+1) for i in range(9)]):
            x=copy.deepcopy(q);x["ranges"]=ranges;self.assertEqual(call(x).returncode,2)
        for patch in ("receipt","raw","root","operation","extra"):
            x=copy.deepcopy(q)
            if patch=="receipt":x["verification_receipt_sha256"]="0"*64
            elif patch=="raw":x["physical_request"]["selected_raw_lines"][0]["base64"]=b64(b"{}\n")
            elif patch=="root":x["physical_request"]["expected_root"]="0"*64
            elif patch=="operation":x["physical_request"]["operation"]="prove"
            else:x["extra"]=True
            p=call(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for raw in [b'{"ranges":[],"ranges":[]}',b'\xff',b'{"x":-0}',b'{"x":1.0}',b'{"x":1e0}',b' '*(8*1024*1024+1)]:
            p=call(None,raw=raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        raw=enc(q);self.assertEqual(call(None,raw=raw+b" "*(8*1024*1024-len(raw))).returncode,0)
    def test_real_caps_64_lines_8_queries_and_large_slice(self):
        raw=b"{}\n"*65;ords=list(range(1,65));ranges=[query(f"Q{i}",i*24,(i+1)*24) for i in range(8)]
        r,q=self.oracle(raw,ords,ranges);self.assertEqual(r["aggregate_covered_byte_count"],192);self.assertEqual(call(q).returncode,0)
        raw=b"x"*65537+b"\n";r,q=self.oracle(raw,[1],[query("long slice",65535,65538)])
        self.assertEqual(r["ranges"][0]["verified_fragments"][0]["status"],"rejected")
        self.assertEqual(r["ranges"][0]["verified_fragments"][0]["reason"],"line_too_long")
        # Candidate source cap and slice hashing: an entire 2MiB overlong
        # line is valid rejected selected evidence, no raw echo.
        raw=b"x"*(2*1024*1024);q=request(raw,[1],[query("full",0,len(raw))]);r=api().audit(q)
        self.assertEqual(r["ranges"][0]["requested_range_sha256"],sha(raw));self.assertTrue(r["full_range_digest_matches_committed_source_hash"])
        self.assertEqual(call(q).returncode,0)
    def test_exact_source_preflight(self):
        q=request(b"{}\n",[1],[query("Q",0,3)])
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);paths=["portable_lattice/l16/byte-range-cover/byte_range_cover.py"]+[p[0] for p in api().PINS]
            for s in paths:
                p=root/s;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/s,p)
            self.assertEqual(call(q,root=root).returncode,0)
            for s in paths[1:]:
                p=root/s;data=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+data[len(marker):])
                x=call(q,root=root);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();self.assertEqual(call(q,root=root).returncode,2);p.write_bytes(data)
if __name__=="__main__":unittest.main()
