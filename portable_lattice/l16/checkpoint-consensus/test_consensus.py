"""Independent exact LF split and multiple source-bound seam oracle."""
import base64,copy,hashlib,importlib,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l16.checkpoint-consensus.checkpoint_consensus"
BMOD="portable_lattice.l16.stream-resume.stream_resume"
def api():return importlib.import_module(MOD)
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(enc(v))
def b64(b):return base64.b64encode(b).decode("ascii")
def cli(req,mod=MOD,root=ROOT):
    return subprocess.run([sys.executable,"-I","-B",str(root/pathlib.Path(*mod.split(".")).with_suffix(".py"))],input=enc(req),capture_output=True,timeout=60)
def chunks(raw,offset=0,step=1024*1024):
    return [dict(offset=offset+i,length=len(raw[i:i+step]),sha256=sha(raw[i:i+step]),base64=b64(raw[i:i+step])) for i in range(0,len(raw),step)]
def seam(raw,cursor,step=1024*1024):
    B=api().B
    prefix=dict(total_bytes=cursor,source_sha256=sha(raw[:cursor]),chunks=chunks(raw[:cursor],0,step))
    r=dict(prefix=prefix,checkpoint=B.checkpoint(prefix),total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(raw)-cursor,suffix_sha256=sha(raw[cursor:]),suffix_chunks=chunks(raw[cursor:],cursor,step))
    return dict(resume=r,resume_receipt_sha256=digest(B.resume(r)))
def request(raw,cursors,step=1024*1024):
    return dict(source_base64=b64(raw),source_sha256=sha(raw),seams=[seam(raw,c,step) for c in cursors])
def physical(raw):
    parts=raw.split(b"\n")
    lines=[p+b"\n" for p in parts[:-1]]
    if parts[-1]:lines.append(parts[-1])
    out=[];offset=0
    for i,p in enumerate(lines,1):
        out.append(dict(line=i,offset=offset,length=len(p),sha256=sha(p),terminated_by_lf=p.endswith(b"\n")))
        offset+=len(p)
    return out
def fixture():
    return '{"text":"é"}\r\n'.encode()+b'\n{"x":1,"x":2}\n\xff\n{"z":2}'
def direct_seam(raw,cursor,inventory):
    prefix=raw[:cursor];complete=prefix.count(b"\n");end=prefix.rfind(b"\n")+1;pending=prefix[end:]
    return dict(cursor=cursor,prefix_sha256=sha(prefix),suffix_sha256=sha(raw[cursor:]),completed_lines=complete,
                completed_bytes=end,pending_bytes=len(pending),pending_sha256=sha(pending),
                pending_buffered_bytes=len(pending) if len(pending)<=65536 else 0,pending_over_line_limit=len(pending)>65536,
                pending_line_ordinal=complete+1 if pending else None,
                pending_line_final_status=inventory[complete]["status"] if pending else None,
                pending_line_final_reason=inventory[complete].get("reason") if pending else None,
                split_crlf=0<cursor<len(raw) and raw[cursor-1:cursor+1]==b"\r\n",
                next_byte_is_utf8_continuation=cursor<len(raw) and 128<=raw[cursor]<=191,
                remaining_source_bytes=len(raw)-cursor,remaining_final_line_count=len(inventory)-complete,
                pending_at_source_end=bool(pending) and cursor==len(raw))
class ConsensusTests(unittest.TestCase):
    def oracle(self,raw,cursors,step=1024*1024):
        req=request(raw,cursors,step);r=api().audit(req)
        lines=physical(raw);inventory=r["line_inventory"]
        self.assertEqual([{k:x[k] for k in ("line","offset","length","sha256","terminated_by_lf")} for x in inventory],lines)
        self.assertEqual(r["counts"]["lines"],len(lines))
        for x,c in zip(r["seam_consensus"],sorted(cursors)):
            expected=direct_seam(raw,c,inventory)
            self.assertEqual({k:x[k] for k in expected},expected)
            self.assertEqual(x["completed_accepted_lines"],sum(y["status"]=="accepted" for y in inventory[:expected["completed_lines"]]))
            self.assertEqual(x["completed_rejected_lines"],sum(y["status"]=="rejected" for y in inventory[:expected["completed_lines"]]))
        self.assertEqual(r["source_sha256"],sha(raw));self.assertEqual(r["total_bytes"],len(raw))
        self.assertNotIn("VALUE_SECRET",json.dumps(r));self.assertNotIn("base64",json.dumps(r))
        return r,req
    def test_all_mixed_byte_seams_with_complete_inventory(self):
        raw=fixture();cursors=list(range(len(raw)+1))
        for start in range(0,len(cursors),4):
            batch=list(reversed(cursors[start:start+4]));r,req=self.oracle(raw,batch,step=3)
            self.assertEqual(r["counts"],dict(lines=5,accepted=2,rejected=3))
            last=r["seam_consensus"][-1]
            if last["cursor"]==len(raw):self.assertTrue(last["pending_at_source_end"]);self.assertEqual(last["pending_line_final_status"],"accepted")
    def test_crlf_utf8_and_actual_cli_receipt(self):
        raw=fixture()
        cursors=[0,raw.index(b"\xc3")+1,raw.index(b"\r")+1,len(raw)]
        r,req=self.oracle(raw,cursors,step=2)
        self.assertTrue(r["seam_consensus"][1]["next_byte_is_utf8_continuation"]);self.assertTrue(r["seam_consensus"][2]["split_crlf"])
        p=cli(req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(r)+b"\n")
        for s in req["seams"]:
            p=cli(dict(s["resume"],operation="resume"),BMOD);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(digest(json.loads(p.stdout)),s["resume_receipt_sha256"])
        p=subprocess.run([sys.executable,"-I","-B",str(ROOT/"portable_lattice/l16/quarantine.py")],input=raw,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        q=json.loads(p.stdout)
        projection=sorted([dict(line=x["line"],sha256=x["sha256"],status="accepted") for x in q["accepted"]]+[dict(line=x["line"],sha256=x["sha256"],status="rejected",reason=x["reason"]) for x in q["rejected"]],key=lambda x:x["line"])
        self.assertEqual(projection,[{k:v for k,v in x.items() if k in ("line","sha256","status","reason")} for x in r["line_inventory"]])
    def test_valid_alt_same_length_and_count_refused(self):
        raw=b'{"a":1}\n{"b":2}';other=b'{"a":9}\n{"b":2}'
        x=request(raw,[3,9]);y=request(other,[3,9])
        self.assertEqual(api().audit(x)["counts"],api().audit(y)["counts"])
        self.assertEqual(len(raw),len(other))
        mixed=copy.deepcopy(x);mixed["seams"][0]=y["seams"][0]
        p=cli(mixed);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        alt=copy.deepcopy(x);alt["source_base64"]=y["source_base64"];alt["source_sha256"]=y["source_sha256"]
        self.assertEqual(cli(alt).returncode,2)
        forged=copy.deepcopy(mixed);forged["seams"][0]["resume"]["source_sha256"]=x["source_sha256"]
        self.assertEqual(cli(forged).returncode,2)
    def test_stale_checkpoints_and_seam_metadata_fail(self):
        raw=fixture();req=request(raw,[2,3],2)
        for patch in ("stale_cp","duplicate","receipt","bad_chunk","wrong_prefix_sha","wrong_suffix_sha","boolean","extra","empty","too_many"):
            x=copy.deepcopy(req)
            if patch=="stale_cp":x["seams"][0]["resume"]["checkpoint"]=x["seams"][1]["resume"]["checkpoint"]
            elif patch=="duplicate":x["seams"][1]=x["seams"][0]
            elif patch=="receipt":x["seams"][0]["resume_receipt_sha256"]="0"*64
            elif patch=="bad_chunk":x["seams"][0]["resume"]["suffix_chunks"][0]["offset"]+=1
            elif patch=="wrong_prefix_sha":x["seams"][0]["resume"]["prefix"]["source_sha256"]="0"*64
            elif patch=="wrong_suffix_sha":x["seams"][0]["resume"]["suffix_sha256"]="0"*64
            elif patch=="boolean":x["seams"][0]["resume"]["checkpoint"]["pending_over_line_limit"]=0
            elif patch=="extra":x["extra"]=0
            elif patch=="empty":x["seams"]=[]
            else:x["seams"]=[seam(raw,i) for i in range(5)]
            p=cli(x);self.assertEqual(p.returncode,2,patch);self.assertEqual(p.stdout,b"")
        x=copy.deepcopy(req);x["source_base64"]+="=";self.assertEqual(cli(x).returncode,2)
        for raw in [b'{"source_base64":"","source_base64":""}',b'\xff',b'{"x":-0}',b'{"x":1.0}',b'{"x":1e0}',b'{"x":NaN}']:
            p=subprocess.run([sys.executable,"-I","-B",str(ROOT/"portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py")],input=raw,capture_output=True,timeout=15)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_empty_lf_unterminated_and_no_phantom_lines(self):
        for raw in (b"",b"\n",b"{}\r\n",b"{}",b"\r",b"\n\n",b"\xff\n"):
            r,req=self.oracle(raw,sorted({0,len(raw)}))
            if not raw:self.assertEqual(r["counts"],dict(lines=0,accepted=0,rejected=0))
            if raw.endswith(b"\n"):self.assertIsNone(r["seam_consensus"][-1]["pending_line_ordinal"])
    def test_seeded_small_physical_oracle(self):
        rng=random.Random(825544)
        variants=[b"{}",b'{"x":null}',b'{"text":"VALUE_SECRET"}',b'{"x":1,"x":2}',b"\xff",b"",b'{bad}',b'{"x":[]}',b'{"x":"'+b"\xc3\xa9"+b'"}']
        for _ in range(65):
            raw=b"".join(rng.choice(variants)+rng.choice([b"\n",b"\r\n"]) for _ in range(rng.randrange(6)))+rng.choice(variants)
            cursors=rng.sample(range(len(raw)+1),min(len(raw)+1,rng.randrange(1,5)))
            self.oracle(raw,cursors,step=rng.randrange(1,8))
    def test_common_domain_and_pending_overlong_limits(self):
        raw=b"x"*65537+b"\n{}"
        r,req=self.oracle(raw,[65535,65536,65537,65538])
        self.assertEqual([x["pending_buffered_bytes"] for x in r["seam_consensus"]],[65535,65536,0,0])
        self.assertEqual(r["line_inventory"][0]["reason"],"line_too_long")
        raw=b"x"*(2*1024*1024)
        r,req=self.oracle(raw,[len(raw)])
        self.assertEqual(r["counts"]["rejected"],1);self.assertEqual(cli(req).returncode,0)
        x=request(raw+b"x",[0]);p=cli(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        raw=b"\n"*10000
        r,req=self.oracle(raw,[0,len(raw)]);self.assertEqual(r["counts"]["lines"],10000);self.assertEqual(cli(req).returncode,0)
        x=request(raw+b"\n",[0]);self.assertEqual(cli(x).returncode,2)
        # The wire limit, unlike canonical content domain, includes padding.
        inner=enc(request(b"{}",[0,2]));cmd=[sys.executable,"-I","-B",str(ROOT/"portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py")]
        at_limit=inner+b" "*(16*1024*1024-len(inner))
        self.assertEqual(subprocess.run(cmd,input=at_limit,capture_output=True,timeout=30).returncode,0)
        p=subprocess.run(cmd,input=at_limit+b" ",capture_output=True,timeout=30)
        self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_exact_pin_preactivation(self):
        req=request(fixture(),[2,8])
        with tempfile.TemporaryDirectory() as td:
            dest=pathlib.Path(td);paths=["portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py"]+[p[0] for p in api().PINS]
            for s in paths:
                p=dest/s;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/s,p)
            self.assertEqual(cli(req,root=dest).returncode,0)
            for s in paths[1:]:
                p=dest/s;raw=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+raw[len(marker):])
                x=cli(req,root=dest);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();self.assertEqual(cli(req,root=dest).returncode,2);p.write_bytes(raw)
if __name__=="__main__":unittest.main()
