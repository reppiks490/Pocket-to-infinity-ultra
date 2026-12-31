from fractions import Fraction
from itertools import product
import json,random,subprocess,sys,tempfile,shutil,py_compile
from pathlib import Path
import unittest
import joint_feasibility as m
METRICS={"eligible_complete":(False,{"complete"}),"invited_eligible_complete":(True,{"complete"}),"eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),"invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"})}
CMP={"<":lambda a,b:a<b,"<=":lambda a,b:a<=b,"==":lambda a,b:a==b,">=":lambda a,b:a>=b,">":lambda a,b:a>b}
def row(id,e="unknown",s="complete",i=True):return dict(id=id,eligibility=e,invited=i,response_status=s)
def req(a,b,shared,conditions,metric="eligible_complete"):
    return dict(coupled_request=dict(roster_ids=sorted({r["id"] for r in a+b}),waves=[dict(wave_id="before",records=a),dict(wave_id="after",records=b)],shared_unknown_ids=shared),metric=metric,constraints=[dict(target=t,op=o,value=v) for t,o,v in conditions])
def oracle(q):
    c=q["coupled_request"];a,b=[w["records"] for w in c["waves"]]
    ids=[[r["id"] for r in table if r["eligibility"]=="unknown"] for table in (a,b)]
    inv,statuses=METRICS[q["metric"]];all_= []
    for x in product((False,True),repeat=len(ids[0])):
        for y in product((False,True),repeat=len(ids[1])):
            maps=[dict(zip(ident,bits)) for ident,bits in zip(ids,(x,y))]
            if any(maps[0][s]!=maps[1][s] for s in c["shared_unknown_ids"]):continue
            counts=[]
            for rows,assign in zip((a,b),maps):
                chosen=[r for r in rows if (r["eligibility"]=="eligible" or (r["eligibility"]=="unknown" and assign[r["id"]])) and (not inv or r["invited"])]
                counts.append((sum(r["response_status"] in statuses for r in chosen),len(chosen)))
            (n,d),(nn,dd)=counts
            if not d or not dd:all_.append((None,maps,counts));continue
            values={"before_rate":Fraction(n,d),"after_rate":Fraction(nn,dd),"change":Fraction(nn,dd)-Fraction(n,d)}
            ok=[CMP[k["op"]](values[k["target"]],Fraction(k["value"])) for k in q["constraints"]]
            all_.append((ok,maps,counts))
    return all_
class Tests(unittest.TestCase):
    def check(self,q):
        z=m.audit(q);a=oracle(q);defined=[x for x in a if x[0] is not None];good=[x for x in defined if all(x[0])]
        self.assertEqual(z["assignment_count"],len(a))
        self.assertEqual(z["both_defined_assignment_count"],len(defined))
        self.assertEqual(z["undefined_assignment_count"],len(a)-len(defined))
        self.assertEqual(z["satisfying_assignment_count"],len(good))
        self.assertEqual(z["defined_nonsatisfying_assignment_count"],len(defined)-len(good))
        self.assertEqual(z["classification"],"feasible" if good else "infeasible" if defined else "undefined_only")
        def matches(x,w):return x[1]==w["unknown_assignments"] and x[2]==[(w["before"]["numerator"],w["before"]["denominator"]),(w["after"]["numerator"],w["after"]["denominator"])]
        if good:self.assertTrue(any(matches(x,z["satisfying_witness"]) for x in good))
        else:self.assertIsNone(z["satisfying_witness"])
        undefined=[x for x in a if x[0] is None]
        if undefined:self.assertTrue(any(matches(x,z["undefined_witness"]) for x in undefined))
        else:self.assertIsNone(z["undefined_witness"])
        for i,c in enumerate(z["constraint_results"]):
            individually=[x for x in defined if x[0][i]]
            self.assertEqual(c["satisfying_assignment_count"],len(individually))
            if individually:self.assertTrue(any(matches(x,c["witness"]) for x in individually))
            else:self.assertIsNone(c["witness"])
        return z
    def test_marginals_impossible_joint(self):
        a=[row("x"),row("k","eligible","none")]
        q=req(a,a,["x"],[("before_rate","==","0"),("after_rate","==","1/2")])
        z=self.check(q);self.assertTrue(z["each_constraint_individually_attainable_jointly_impossible"])
        self.assertEqual(z["classification"],"infeasible")
        cli=Path(__file__).with_name("joint_feasibility.py")
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(q).encode(),capture_output=True)
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),z)
        q["coupled_request"]["shared_unknown_ids"]=[];self.assertEqual(self.check(q)["classification"],"feasible")
    def test_permutation_and_exact_rational_bound(self):
        a=[row("x"),row("z","eligible","none")];b=[row("x","unknown","partial"),row("z","eligible","complete")]
        q=req(a,b,["x"],[("change",">=","-1000000000/1000000000"),("before_rate","<=","1/1")])
        expected=self.check(q)
        q["coupled_request"]["roster_ids"].reverse()
        for w in q["coupled_request"]["waves"]:w["records"].reverse()
        self.assertEqual(expected,self.check(q))
    def test_undefined_and_strict(self):
        z=self.check(req([row("x")],[row("x")],["x"],[("change",">","0")]))
        self.assertEqual(z["undefined_assignment_count"],1);self.assertEqual(z["classification"],"infeasible")
        self.assertEqual(self.check(req([],[],[],[("before_rate","==","0")]))["classification"],"undefined_only")
    def test_rate_operator_and_partial(self):
        self.check(req([row("x","unknown","partial"),row("k","eligible","none")],[row("x","unknown","none",False),row("k","eligible","complete")],["x"],[("change",">=","1/3"),("before_rate","<","1"),("after_rate","<=","1")],"invited_eligible_nonexcluded_recorded_response"))
    def test_seeded(self):
        rng=random.Random(70123)
        for _ in range(120):
            tables=[]
            for w in range(2):
                rows=[]
                for i in range(4):
                    if rng.randrange(4)==0:continue
                    inv=bool(rng.randrange(2));rows.append(row(str(i),rng.choice(["unknown","eligible","ineligible"]),rng.choice(["complete","partial","none"]) if inv else "none",inv))
                tables.append(rows)
            shared=set(r["id"] for r in tables[0] if r["eligibility"]=="unknown")&set(r["id"] for r in tables[1] if r["eligibility"]=="unknown")
            self.check(req(*tables,sorted(s for s in shared if rng.randrange(2)),[(rng.choice(["before_rate","after_rate","change"]),rng.choice(list(CMP)),rng.choice(["-1","0","1/3","1/2","1"])) for i in range(rng.randrange(1,5))],rng.choice(list(METRICS))))
    def test_invalid(self):
        q=req([row("x")],[row("x")],["x"],[("change","==","0")])
        for bad in [dict(q,metric="other"),dict(q,constraints=[]),dict(q,constraints=q["constraints"]*9),dict(q,extra=True),dict(q,constraints=[dict(target="other",op="==",value="0")]),dict(q,constraints=[dict(target="change",op="or",value="0")]),*[dict(q,constraints=[dict(target="change",op="==",value=v)]) for v in ("1/0","1e-3","0.5","1/-2","1000000001/1",True,1," 1")],req([row("x")],[],["x"],[("change","==","0")])]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):m.audit(bad)
    def test_boundary_cli(self):
        a=[row(str(i)) for i in range(12)];q=req(a,a,[r["id"] for r in a],[("change","==","0")]*8)
        z=m.audit(q);self.assertEqual(z["assignment_count"],4096);self.assertEqual(z["satisfying_assignment_count"],4095)
        cli=Path(__file__).with_name("joint_feasibility.py");raw=json.dumps(q).encode()
        for data in (raw,raw+b" "*(1048576-len(raw))):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=data,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),z)
        for data in (b'{"metric":"a","metric":"b"}',b'\xff',b' '*1048577,b'{"value":1}'):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=data,capture_output=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        with self.assertRaises(ValueError):m.audit(req(a+[row("extra")],a,[r["id"] for r in a],[("change","==","0")]))
    def test_dependency_gate(self):
        here=Path(__file__).resolve().parent;root=here.parents[2]
        paths=["portable_lattice/l10/survey_flow.py","portable_lattice/l10/bounds/eligibility_bounds.py","portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py","portable_lattice/l10/joint-feasibility/joint_feasibility.py"]
        raw=json.dumps(req([row("x")],[row("x")],["x"],[("change","==","0")])).encode()
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)
            for rel in paths:
                p=dst/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,p)
            cli=dst/paths[-1]
            good=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(good.returncode,0,good.stderr)
            for rel in paths[:-1]:
                dep=dst/rel;original=dep.read_bytes()
                dep.write_bytes(original+b'\nprint("BENIGN_PYC")\n');py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH);dep.write_bytes(original)
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,good.stdout);self.assertEqual(p.returncode,0)
                dep.write_bytes(original+b'\nprint("BENIGN_TAMPER")\n')
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)["error"]["code"],"DEPENDENCY_MISMATCH")
                dep.unlink()
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2)
                dep.write_bytes(original)
if __name__=="__main__":unittest.main()
