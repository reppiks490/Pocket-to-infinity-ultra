"""Direct accepted-row oracle and actual fixed synthetic CLI tests."""
import base64,copy,hashlib,importlib,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l13.contract-diagnosis.contract_diagnosis"
AMOD="portable_lattice.l13.contract-check.contract_check"
def api():return importlib.import_module(MOD)
def enc(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def sha(v):return hashlib.sha256(enc(v)).hexdigest()
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def decl(name,types=None,required=True,nullable=False):return dict(name=name,types=types or ["integer"],required=required,nullable=nullable)
def contract(*fields,unknown="reject"):return dict(fields=list(fields),unknown_fields=unknown)
def rule(name,field,reason="type_disallowed",kind="string"):return dict(name=name,field=field,reason=reason,observed_kind=kind)
def wire(rows):return b"".join(enc(r)+b"\n" for r in rows)
def request(raw,c,rules):
    A=api().A
    q=A.l16.quarantine(raw)
    common=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=hashbytes(raw),accepted_sha256=sha(q["accepted"]),contract=c)
    return dict(common,receipt_sha256=sha(A.audit(common)),rules=rules)
def cli(req,mod=MOD,root=ROOT):
    return subprocess.run([sys.executable,"-I","-B",str(root/pathlib.Path(*mod.split(".")).with_suffix(".py"))],input=enc(req),capture_output=True,timeout=30)
def direct_issues(row,c):
    # Independent decisions from the declared opportunities per physical row.
    d={f["name"]:f for f in c["fields"]};out=set()
    kind=lambda v:"null" if v is None else "boolean" if isinstance(v,bool) else "integer" if isinstance(v,int) else "real" if isinstance(v,float) else "string"
    for name in d.keys()|row.keys():
        if name not in d:
            if c["unknown_fields"]=="reject":out.add((name,"unknown_field",kind(row[name])))
        elif name not in row:
            if d[name]["required"]:out.add((name,"missing_required","absent"))
        elif row[name] is None:
            if not d[name]["nullable"]:out.add((name,"null_disallowed","null"))
        elif kind(row[name]) not in d[name]["types"]:out.add((name,"type_disallowed",kind(row[name])))
    return out
def direct_oracle(rows,c,rules):
    rules=sorted(rules,key=lambda r:r["name"]);predicates=[(r["field"],r["reason"],r["observed_kind"]) for r in rules]
    bits=range(len(predicates));out={}
    for mask in range(1<<len(predicates)):
        for residual in (False,True):
            classes=[]
            for ordinal,row in rows:
                issues=direct_issues(row,c)
                want={predicates[i] for i in bits if mask&(1<<i)}
                if (issues&set(predicates))==want and bool(issues-set(predicates))==residual:
                    classes.append((ordinal,len(issues-set(predicates))))
            out[mask,residual]=(len(classes),sum(n for _,n in classes),classes[0][0] if classes else None)
    support={}
    for mask in range(1,1<<len(predicates)):
        required={predicates[i] for i in bits if mask&(1<<i)};matched=[direct_issues(row,c) for _,row in rows if required<=direct_issues(row,c)]
        support[mask]=(len(matched),sum(bool(issues-set(predicates)) for issues in matched))
    return out,support
class DiagnosisTests(unittest.TestCase):
    def check_oracle(self,rows,c,rules,raw=None,ordinals=None):
        req=request(wire(rows) if raw is None else raw,c,rules);r=api().audit(req)
        pairs=list(zip(ordinals or range(1,len(rows)+1),rows))
        buckets,support=direct_oracle(pairs,c,rules)
        self.assertEqual({(x["mask"],x["has_other_violations"]):(x["accepted_rows"],x["other_violation_occurrences"],None if x["first_witness"] is None else x["first_witness"]["line"]) for x in r["exact_classes"]},buckets)
        self.assertEqual({x["subset_mask"]:(x["accepted_rows_containing_subset"],x["with_other_violations"]) for x in r["subset_support"]},support)
        self.assertEqual(r["counts"]["accepted_rows"],len(rows));self.assertEqual(r["counts"]["valid_accepted_rows"],sum(not direct_issues(row,c) for row in rows));self.assertEqual(r["counts"]["violations"],sum(len(direct_issues(row,c)) for row in rows))
        self.assertNotIn("VALUE_SECRET",json.dumps(r))
        return r,req
    def test_equal_margins_different_overlap(self):
        c=contract(decl("a"),decl("b"));rules=[rule("A","a"),rule("B","b")]
        a,ra=self.check_oracle([{"a":"VALUE_SECRET","b":"bad"},{"a":"bad","b":"bad"},{"a":1,"b":1},{"a":2,"b":2}],c,rules)
        b,rb=self.check_oracle([{"a":"bad","b":1},{"a":"bad","b":1},{"a":1,"b":"bad"},{"a":1,"b":"bad"}],c,rules)
        self.assertEqual([x["matched_rows"] for x in a["rule_margins"]],[x["matched_rows"] for x in b["rule_margins"]])
        self.assertEqual([a["subset_support"][-1]["accepted_rows_containing_subset"],b["subset_support"][-1]["accepted_rows_containing_subset"]],[2,0])
        self.assertEqual([a["counts"]["valid_accepted_rows"],b["counts"]["valid_accepted_rows"]],[2,0])
    def test_residual_quarantine_and_null_absent_kind(self):
        c=contract(decl("a"),decl("b"));rules=[rule("A string","a"),rule("B missing","b","missing_required","absent"),rule("A real","a","type_disallowed","real")]
        rows=[{"a":"VALUE_SECRET","b":1},{"a":1,"b":None},{"a":True,"b":1},{"a":1,"b":1},{"a":1.0},{"a":None,"b":1,"x":None}]
        raw=wire(rows[:1])+b"bad\r\n"+wire(rows[1:])
        r,req=self.check_oracle(rows,c,rules,raw,[1,3,4,5,6,7])
        self.assertEqual(r["counts"]["rejected_lines"],1);self.assertEqual(r["quarantine_witnesses"][0]["line"],2)
        residual=next(x for x in r["exact_classes"] if x["mask"]==0 and x["has_other_violations"])
        self.assertEqual(residual["accepted_rows"],3);self.assertEqual(residual["other_violation_occurrences"],4)
        self.assertEqual(residual["first_witness"]["line"],3)
        self.assertEqual(residual["first_witness"]["line_sha256"],hashbytes(wire(rows[1:2])))
    def test_seeded_direct_oracle(self):
        rng=random.Random(14719)
        c=contract(decl("a"),decl("b",["boolean"],required=False),decl("é",["string"],nullable=True))
        rules=[rule("A null","a","null_disallowed","null"),rule("A missing","a","missing_required","absent"),rule("A real","a","type_disallowed","real"),rule("B int","b","type_disallowed","integer"),rule("unknown","x","unknown_field","null"),rule("unicode","é","type_disallowed","integer")]
        for i in range(65):
            rows=[{name:rng.choice([1,1.0,False,None,"VALUE_SECRET"]) for name in ("a","b","é","x") if rng.randrange(2)} for _ in range(rng.randrange(9))]
            chosen=rng.sample(rules,rng.randrange(1,len(rules)+1))
            r,req=self.check_oracle(rows,c,chosen)
            rng.shuffle(chosen);rr=api().audit(dict(req,rules=chosen))
            for k in ("rule_margins","exact_classes","subset_support"):self.assertEqual(r[k],rr[k])
    def test_all_eight_named_masks(self):
        c=contract(*(decl(f"f{i}") for i in range(8)))
        rules=[rule(f"R{i}",f"f{i}") for i in range(8)]
        rows=[dict({f"f{i}":"bad" if mask&(1<<i) else 1 for i in range(8)},**({"residual":None} if other else {})) for mask in range(256) for other in (False,True)]
        r,req=self.check_oracle(rows,c,rules)
        self.assertEqual(len(r["exact_classes"]),512);self.assertEqual(len(r["subset_support"]),255)
        self.assertEqual(sum(x["first_witness"] is not None for x in r["exact_classes"]),512)
        self.assertTrue(all(x["matched_rows"]==256 for x in r["rule_margins"]))
        self.assertEqual(r["subset_support"][-1]["accepted_rows_containing_subset"],2)
        # Original A witness cap 64; independently reconstruct all 2304.
        self.assertEqual(r["counts"]["violations"],2304)
    def test_empty_and_quarantine_only(self):
        c=contract(decl("a"));rules=[rule("missing","a","missing_required","absent")]
        for raw,qcount in [(b"",0),(b"bad\n",1)]:
            r,req=self.check_oracle([],c,rules,raw)
            self.assertIsNone(r["accepted_rows_conform"]);self.assertEqual(r["counts"]["rejected_lines"],qcount)
            self.assertEqual(r["supplied_source_conforms"],False if qcount else None)
            self.assertTrue(all(x["first_witness"] is None for x in r["exact_classes"]))
    def test_actual_producer_and_cli_refusals(self):
        c=contract(decl("a"));rules=[rule("A","a")]
        r,req=self.check_oracle([{"a":"VALUE_SECRET"}],c,rules)
        a=cli({k:req[k] for k in ("source_base64","source_sha256","accepted_sha256","contract")},AMOD)
        self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(sha(json.loads(a.stdout)),req["receipt_sha256"])
        p=cli(req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(r)+b"\n")
        badvalues=[[],[rules[0],rules[0]],[rules[0],dict(rules[0],name="B")],[rules[0],rule("A","a","missing_required","absent")],[rule("bad","a","type_disallowed","integer")],[rule("bad","a","null_disallowed","integer")],[rule("bad","a","unknown_field","string")],[rule("bad","unknown","missing_required","absent")],[rule("bad","a","unknown_field","absent")],[rule(" ","a")],[rule("A","\u0000")],[rule("A","a",kind="*")],[dict(rules[0],extra=1)],[rule(f"N{i}",f"unknown{i}","unknown_field","integer") for i in range(9)]]
        for bad in badvalues:
            p=cli(dict(req,rules=bad));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for k in ("source_sha256","accepted_sha256","receipt_sha256"):
            p=cli(dict(req,**{k:"0"*64}));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        p=cli(dict(req,source_base64=req["source_base64"]+"="));self.assertEqual(p.returncode,2)
        for raw in [b'{"rules":[],"rules":[]}',b'\xff',b'{"x":NaN}',b' '* (4*1024*1024+1)]:
            p=subprocess.run([sys.executable,"-I","-B",str(ROOT/"portable_lattice/l13/contract-diagnosis/contract_diagnosis.py")],input=raw,capture_output=True,timeout=20)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_exact_preflight_gate(self):
        req=request(wire([{"a":1}]),contract(decl("a")),[rule("A","a")])
        with tempfile.TemporaryDirectory() as td:
            dest=pathlib.Path(td);paths=["portable_lattice/l13/contract-diagnosis/contract_diagnosis.py"]+[p[0] for p in api().PINS]
            for s in paths:
                p=dest/s;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/s,p)
            self.assertEqual(cli(req,root=dest).returncode,0)
            for s in paths[1:]:
                p=dest/s;data=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+data[len(marker):])
                x=cli(req,root=dest);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();x=cli(req,root=dest);self.assertEqual(x.returncode,2);p.write_bytes(data)
    def test_residual_only_and_quarantine_cap(self):
        c=contract(decl("a"))
        rows=[{"a":None} for _ in range(70)]
        raw=wire(rows)+b"bad\n"*70
        r,req=self.check_oracle(rows,c,[rule("A","a")],raw)
        self.assertEqual(r["quarantine_witnesses_omitted"],6);self.assertEqual(len(r["quarantine_witnesses"]),64)
        self.assertEqual(r["counts"]["rejected_lines"],70);self.assertEqual(r["counts"]["violations"],70)
        self.assertEqual(r["rule_margins"][0]["matched_rows"],0)
if __name__=="__main__":unittest.main()
