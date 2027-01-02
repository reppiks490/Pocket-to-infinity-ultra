"""Independent exact typed nested-loop candidate oracle; synthetic only."""
import copy,hashlib,importlib,json,pathlib,random,shutil,struct,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l07.ambiguity-explanation.ambiguity_explanation"
BMOD="portable_lattice.l07.chain-impact.chain_impact"
AMOD="portable_lattice.l07.typed-chain.typed_chain"
def api():return importlib.import_module(MOD)
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(v):return hashlib.sha256(enc(v)).hexdigest()
def cli(req,mod=MOD,root=ROOT):
    return subprocess.run([sys.executable,"-I","-B",str(root/pathlib.Path(*mod.split(".")).with_suffix(".py"))],input=enc(req),capture_output=True,timeout=50)
def child(i,r=1):return dict(cid=i,ref=r,secret="VALUE_SECRET")
def bridge(i,r=1,t=1):return dict(bid=i,k=r,target=t,secret="VALUE_SECRET")
def parent(i,k=1):return dict(pid=i,k=k,secret="VALUE_SECRET")
def snap(b,p):return dict(bridges=b,parents=p)
def make(children,before,after,bridge_ids=None):
    impact=dict(children=children,child_identity_keys=["cid"],terminal_identity_keys=["pid"],child_keys=["ref"],bridge_keys=["k"],bridge_parent_keys=["target"],parent_keys=["k"],before=before,after=after)
    return dict(impact=impact,impact_sha256=sha(api().B.audit(impact)),bridge_identity_keys=bridge_ids or ["bid"])
def typed(v):
    if type(v) is float:return ("f",struct.pack(">d",v))
    return (type(v).__name__,v)
def key(row,fields):
    if any(f not in row for f in fields):return ("absent",None)
    if any(row[f] is None for f in fields):return ("null",None)
    return ("complete",tuple(typed(row[f]) for f in fields))
def matches(row,keys,targets,targetkeys):
    status,k=key(row,keys)
    if status!="complete":return status,[]
    found=[i for i,r in enumerate(targets) if key(r,targetkeys)==(status,k)]
    return ("orphan" if not found else "valid" if len(found)==1 else "ambiguous"),found
def identity(row,fields,rows):
    s,k=key(row,fields)
    if s!="complete":return s,k
    return ("valid" if sum(key(r,fields)==("complete",k) for r in rows)==1 else "ambiguous"),k
def direct(impact,bridge_keys,side):
    children=impact["children"];b,p=(impact[side][k] for k in ("bridges","parents"));out=[]
    for i,ch in enumerate(children):
        s,bindices=matches(ch,impact["child_keys"],b,impact["bridge_keys"])
        if s!="ambiguous":continue
        paths=[];all_single_valid=True;known=set();all_candidates=True;all_complete=True
        for j in bindices:
            bs,bk=identity(b[j],bridge_keys,b)
            status,indices=matches(b[j],impact["bridge_parent_keys"],p,impact["parent_keys"])
            all_candidates&=bool(indices);all_single_valid&=status=="valid"
            candidates=[]
            for t in indices:
                ps,pk=identity(p[t],impact["terminal_identity_keys"],p)
                all_single_valid&=ps=="valid";all_complete&=pk is not None
                if pk is not None:known.add(pk)
                candidates.append((t,ps))
            paths.append((j,bs,status,candidates))
        cls=("convergent_unique" if len(known)==1 else "divergent_unique") if all_single_valid else "unresolved_path_or_identity"
        out.append((i,cls,all_candidates,bool(all_candidates and all_complete and len(known)==1),len(known),paths))
    return out
def got(r,side):
    out=[]
    for c in r["snapshots"][side]["ambiguous_children"]:
        paths=[]
        for b in c["candidate_bridge_paths"]:
            paths.append((b["candidate_bridge_index"],b["bridge_identity_status"],b["terminal_hop_status"],[(p["candidate_terminal_parent_index"],p["terminal_identity_status"]) for p in b["terminal_candidates"]]))
        out.append((c["child_index"],c["classification"],c["all_paths_have_candidates"],c["all_candidate_rows_same_complete_identity"],c["distinct_complete_terminal_identity_count"],paths))
    return out
class AmbiguityTests(unittest.TestCase):
    def oracle(self,req):
        r=api().audit(req)
        for side in ("before","after"):
            self.assertEqual(got(r,side),direct(req["impact"],req["bridge_identity_keys"],side))
            for c in r["snapshots"][side]["ambiguous_children"]:
                self.assertEqual(c["actual_bridge_status"],"ambiguous");self.assertEqual(c["actual_terminal_status"],"blocked_upstream")
                self.assertIsNone(c["actual_bridge_index"]);self.assertIsNone(c["actual_terminal_parent_index"])
        self.assertNotIn("VALUE_SECRET",json.dumps(r))
        return r
    def test_convergent_vs_divergent_no_resolution(self):
        ch=[child("C")];p=[parent("one",1),parent("two",2)]
        req=make(ch,snap([bridge("a",t=1),bridge("b",t=1)],p),snap([bridge("a",t=1),bridge("b",t=2)],p))
        r=self.oracle(req);self.assertEqual([got(r,s)[0][1] for s in ("before","after")],["convergent_unique","divergent_unique"])
        x=r["snapshots"]["before"]["ambiguous_children"][0]
        self.assertTrue(x["all_candidate_rows_same_complete_identity"])
        self.assertEqual(x["candidate_bridge_paths"][0]["terminal_candidates"][0]["terminal_identity_sha256"],x["candidate_bridge_paths"][1]["terminal_candidates"][0]["terminal_identity_sha256"])
        self.assertFalse(r["actual_resolution_performed"])
    def test_missing_orphan_duplicate_and_identity_ambiguity(self):
        ch=[child("C")];p=[parent("same",1),parent("same",2),parent("other",3),parent("other2",3),{"k":4},{"k":5,"pid":None}]
        b=[bridge("dup",t=1),bridge("dup",t=2),bridge("c",t=3),bridge("d",t=4),bridge("e",t=5),bridge("f",t=99),bridge("g",t=None),{"k":1,"bid":None},{"k":1}]
        req=make(ch,snap(b,p),snap([bridge("a",t=1),bridge("b",t=1)],p))
        r=self.oracle(req)
        x=r["snapshots"]["before"]["ambiguous_children"][0]
        self.assertEqual(x["classification"],"unresolved_path_or_identity");self.assertFalse(x["all_paths_have_candidates"])
        self.assertEqual(x["terminal_hop_status_counts"],dict(valid=4,ambiguous=1,orphan=1,absent=2,null=1))
        self.assertEqual(x["candidate_terminal_identity_status_counts"],dict(valid=2,ambiguous=2,absent=1,null=1))
        y=r["snapshots"]["after"]["ambiguous_children"][0]
        self.assertTrue(y["all_candidate_rows_same_complete_identity"]);self.assertEqual(y["classification"],"unresolved_path_or_identity")
    def test_signed_zero_bool_int_real_and_composite(self):
        ch=[child(1,True),child(True,1),child(1.0,1.0),child(-0.0,-0.0),child(+0.0,+0.0)]
        b=[];p=[]
        for i,v in enumerate([True,1,1.0,-0.0,+0.0]):
            p.append(parent(f"T{i}",v));b.extend([bridge(f"b{i}x",v,v),bridge(f"b{i}y",v,v)])
        req=make(ch,snap(b,p),snap(list(reversed(b)),list(reversed(p))))
        r=self.oracle(req);self.assertEqual(len(r["snapshots"]["before"]["ambiguous_children"]),5)
        hashes=[x["child_identity_sha256"] for x in r["snapshots"]["before"]["ambiguous_children"]];self.assertEqual(len(set(hashes)),5)
        for rows in (req["impact"]["children"],req["impact"]["before"]["bridges"],req["impact"]["after"]["bridges"],req["impact"]["before"]["parents"],req["impact"]["after"]["parents"]):
            for row in rows:row["tenant"]="x"
        req["impact"]["child_keys"].append("tenant");req["impact"]["bridge_keys"].append("tenant");req["impact"]["bridge_parent_keys"].append("tenant");req["impact"]["parent_keys"].append("tenant")
        req["impact_sha256"]=sha(api().B.audit(req["impact"]));self.oracle(req)
    def test_seeded_exact_typed_oracle(self):
        rng=random.Random(525900)
        dom=[None,True,False,0,1,1.0,-0.0,0.0,"1","é"]
        for case in range(100):
            ch=[child(f"C{i}",rng.choice(dom)) for i in range(rng.randrange(0,6))]
            def t():
                b=[bridge(rng.choice(dom),rng.choice(dom),rng.choice(dom)) for _ in range(rng.randrange(8))]
                p=[parent(rng.choice(dom),rng.choice(dom)) for _ in range(rng.randrange(7))]
                for row in b+p:
                    for k in list(row):
                        if k!="secret" and rng.randrange(10)==0:row.pop(k)
                return snap(b,p)
            self.oracle(make(ch,t(),t()))
    def test_actual_b_a_cli_and_refusals(self):
        req=make([child("C")],snap([bridge("a"),bridge("b")],[parent("P")]),snap([],[]))
        r=self.oracle(req);p=cli(req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(r)+b"\n")
        b=cli(req["impact"],BMOD);self.assertEqual(b.returncode,0,b.stderr);self.assertEqual(sha(json.loads(b.stdout)),req["impact_sha256"])
        for side in ("before","after"):
            common={k:req["impact"][k] for k in ("children","child_keys","bridge_keys","bridge_parent_keys","parent_keys")}
            a=cli(dict(common,**req["impact"][side]),AMOD)
            self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(sha(json.loads(a.stdout)),r["snapshots"][side]["chain_receipt_sha256"])
        for x in [dict(req,impact_sha256="0"*64),dict(req,bridge_identity_keys=[]),dict(req,bridge_identity_keys=["bid","bid"]),dict(req,bridge_identity_keys=[None]),dict(req,extra=True)]:
            p=cli(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for patch in ("duplicate_child","bad_future","wrong_arity"):
            x=copy.deepcopy(req)
            if patch=="duplicate_child":x["impact"]["children"].append(child("C"))
            elif patch=="bad_future":x["impact"]["after"]["bridges"].append({"secret":[]})
            else:x["impact"]["parent_keys"].append("other")
            p=cli(x);self.assertEqual(p.returncode,2)
        for raw in [b'{"impact":{},"impact":{}}',b'\xff',b'{"x":NaN}',b' '*(1024*1024+1)]:
            p=subprocess.run([sys.executable,"-I","-B",str(ROOT/"portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py")],input=raw,capture_output=True,timeout=20)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_real_candidate_edge_limits(self):
        p=[parent(f"P{i}") for i in range(16)];b=[bridge(f"B{i}") for i in range(16)]
        req=make([child(f"C{i}") for i in range(32)],snap(b,p),snap([],[]))
        r=api().audit(req);self.assertEqual(r["work"]["terminal_candidate_incidences"],8192)
        pcli=cli(req);self.assertEqual(pcli.returncode,0,pcli.stderr);self.assertEqual(pcli.stdout,enc(r)+b"\n")
        x=make([child(f"C{i}") for i in range(33)],snap(b,p),snap([],[]));self.assertEqual(cli(x).returncode,2)
        b=[bridge(f"B{i}") for i in range(128)]
        x=make([child(f"C{i}") for i in range(32)],snap(b,[]),snap([],[]));r=api().audit(x);self.assertEqual(r["work"]["bridge_candidate_incidences"],4096)
        pcli=cli(x);self.assertEqual(pcli.returncode,0,pcli.stderr);self.assertEqual(pcli.stdout,enc(r)+b"\n")
        x=make([child(f"C{i}") for i in range(33)],snap(b,[]),snap([],[]));self.assertEqual(cli(x).returncode,2)
    def test_no_ambiguity_and_duplicate_terminal_not_first_hop(self):
        req=make([child("C")],snap([bridge("a")],[parent("P"),parent("Q")]),snap([],[]))
        r=self.oracle(req);self.assertEqual(r["snapshots"]["before"]["ambiguous_children"],[])
        self.assertEqual(r["snapshots"]["before"]["actual_chain_counts"]["terminal_status"]["ambiguous"],1)
        self.assertEqual(r["work"]["bridge_candidate_incidences"],0)
    def test_exact_preactivation_gate(self):
        req=make([child("C")],snap([bridge("b1"),bridge("b2")],[parent("P")]),snap([],[]))
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            paths=["portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py"]+[p[0] for p in api().PINS]
            for s in paths:
                p=root/s;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/s,p)
            self.assertEqual(cli(req,root=root).returncode,0)
            for s in paths[1:]:
                p=root/s;raw=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+raw[len(marker):])
                x=cli(req,root=root);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();self.assertEqual(cli(req,root=root).returncode,2);p.write_bytes(raw)
if __name__=="__main__":unittest.main()
