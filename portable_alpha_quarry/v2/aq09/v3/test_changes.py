"""AQ09 V3-A CLI tests, independent coordinate/dependency/impact/cache oracle."""
import base64,copy,hashlib,io,itertools,json,os,random,subprocess,sys,unittest,zipfile
from pathlib import Path
NAMES=("adapter_pinned","audit_pinned","reconcile_pinned","generator_pinned","changes")
def sources():
    if "AQ09_V3_SOURCES" in os.environ:return json.loads(os.environ["AQ09_V3_SOURCES"])
    return {n:Path(__file__).with_name(n+".py").read_text() for n in NAMES}
SRC=sources()
PINS={"adapter_pinned":"537844cb600eff6f7c2973555a331f3e21a016d0b96f6f6b55eaa3d668bc90e1","audit_pinned":"82d791a7f06f4ca8189f076e7250c9e7f19ea02f9e82994bfd7ec2238f45b21d","reconcile_pinned":"a458c8825975b40810ec0b4e4036fa470473a95d08198a211f1c5fa81a6b9c01","generator_pinned":"87e5b1ff0da65d15354cf460351930e2f9e4ffe664cbb643ffa4163e980abc54","changes":"93021b1fa7366165477608f8b6aca827bc8b4b454f5c73da48d0185207967509"}
assert all(hashlib.sha256(SRC[k].encode()).hexdigest()==v for k,v in PINS.items()), 'fixed_source_pin_mismatch'
# Fixed reviewed source modules only, no arbitrary operation or workbook evaluation.
BOOT="import types,sys,os,json\ns=json.loads(os.environ['AQ09_V3_SOURCES'])\nfor n in ('adapter_pinned','audit_pinned','reconcile_pinned'):\n m=types.ModuleType(n);sys.modules[n]=m;exec(compile(s[n],n+'.py','exec'),m.__dict__)\nexec(compile(s['changes'],'changes.py','exec'))"
def run_new(q,raw=False):
    cmd=[sys.executable,"-c",BOOT] if "AQ09_V3_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("changes.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),
        env=dict(os.environ,AQ09_V3_SOURCES=json.dumps(SRC)),capture_output=True,timeout=15)
    return p.returncode,json.loads(p.stdout)
def gen(q):
    cmd=[sys.executable,"-c",SRC["generator_pinned"]] if "AQ09_V3_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("generator_pinned.py"))]
    p=subprocess.run(cmd,input=json.dumps(q).encode(),capture_output=True,check=True,timeout=15)
    return p.stdout
def assumptions(qs=[10,20],cs=[12,23],bs=[1,3],f=100,t="Synthetic paper"):
    return dict(title=t,quantities=qs,unit_cost_cents=cs,batches=bs,fixed_cost_cents=f)
def side(q,b=None):
    return {"assumptions":q,"workbook_base64":base64.b64encode(gen(q) if b is None else b).decode()}
def req(a,b):return {"schema":"aq09-template-edition-change-v1","before":side(a),"after":side(b)}
def expected(q):
    qs,cs,bs=q["quantities"],q["unit_cost_cents"],q["batches"]
    lit={"assumptions!D2":q["fixed_cost_cents"],"assumptions!E2":q["title"]};g={};v={};txt={}
    for col,seq in zip("ABC",(qs,cs,bs)):
        for i,x in enumerate(seq,2):lit["assumptions!"+col+str(i)]=x
    for r,(i,j,k) in enumerate(itertools.product(range(len(qs)),range(len(cs)),range(len(bs))),2):
        s=lambda c:"scenarios!"+c+str(r)
        a,b,c,d=qs[i],cs[j],bs[k],q["fixed_cost_cents"]
        for dest,refs,val,formula in [
            ("B",["assumptions!A"+str(i+2)],a,"=Assumptions!$A$"+str(i+2)),
            ("C",["assumptions!B"+str(j+2)],b,"=Assumptions!$B$"+str(j+2)),
            ("D",["assumptions!C"+str(k+2)],c,"=Assumptions!$C$"+str(k+2)),
            ("E",["assumptions!D2"],d,"=Assumptions!$D$2"),
            ("F",[s("B"),s("D")],a*c,f"=B{r}*D{r}"),
            ("G",[s("F"),s("C")],a*c*b,f"=F{r}*C{r}"),
            ("H",[s("G"),s("E")],a*c*b+d,f"=G{r}+E{r}")]:
            g[s(dest)]=set(refs);v[s(dest)]=val;txt[s(dest)]=formula
    return lit,g,v,txt
def closure(g,roots):
    # Independently fixed-point iterate, not traversal.
    reached=set(roots);seen=set()
    while True:
        n={k for k,refs in g.items() if refs & reached}
        if n<=seen:return seen
        seen|=n;reached|=n
def oracle(a,b):
    l,g,v,t=expected(a);L,G,V,T=expected(b)
    changed={k for k in set(l)|set(L) if l.get(k)!=L.get(k)}
    roots={k for k in set(t)|set(T) if t.get(k)!=T.get(k)}
    def impact(l,g):
        direct={k for k,r in g.items() if r&(changed&l.keys())}
        downstream=closure(g,changed&l.keys())
        topo=(roots&g.keys())|closure(g,roots&g.keys())
        return {"direct_from_assumptions":sorted(direct),"transitive_from_assumptions":sorted(downstream-direct),
                "topology_affected_including_roots":sorted(topo),"affected":sorted(downstream|topo)}
    edges={(k,d) for k,rs in g.items() for d in rs};E={(k,d) for k,rs in G.items() for d in rs}
    return changed,roots,impact(l,g),impact(L,G),sorted(E-edges),sorted(edges-E),{k for k in v.keys()&V.keys() if v[k]!=V[k]}
def mutate(blob,part,transform=None,new=False):
    o=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(blob)) as z,zipfile.ZipFile(o,"w") as w:
        for n in z.namelist():w.writestr(n,transform(z.read(n)) if n==part and transform else z.read(n))
        if new:w.writestr(part,b"x")
    return o.getvalue()
class TestChanges(unittest.TestCase):
    def compare(self,a,b):
        rc,o=run_new(req(a,b));self.assertEqual(rc,0,o)
        ch,roots,before,after,add,drop,cache=oracle(a,b)
        self.assertEqual(sorted(x["cell"] for x in o["assumption_edits"]),sorted(ch))
        self.assertEqual(sorted(x["cell"] for x in o["formula_edits"]),sorted(roots))
        self.assertEqual(o["before_impact"],before);self.assertEqual(o["after_impact"],after)
        self.assertEqual(o["edges_added"],[list(x) for x in add]);self.assertEqual(o["edges_removed"],[list(x) for x in drop])
        self.assertEqual({x["cell"] for x in o["common_cache_changes"]},cache)
        self.assertTrue(o["cache_changes_within_impact"])
        return o
    def test_single_quantity_edit_untouched_branch(self):
        o=self.compare(assumptions(),assumptions(qs=[11,20]))
        self.assertEqual(len(o["before_impact"]["direct_from_assumptions"]),4)
        self.assertEqual(len(o["before_impact"]["affected"]),16)
        self.assertIn("scenarios!H6",o["untouched_common_formulas"])
    def test_title_only_and_noop(self):
        a=assumptions();o=self.compare(a,assumptions(t="Changed name"));self.assertEqual(o["before_impact"]["affected"],[])
        o=self.compare(a,a);self.assertEqual(o["assumption_edits"],[])
    def test_shape_change_and_reordered_assumptions(self):
        self.assertTrue(self.compare(assumptions(),assumptions(bs=[1,3,4]))["coordinate_identity_only"])
        self.compare(assumptions(),assumptions(qs=[20,10]))
    def test_seeded_oracles(self):
        rng=random.Random(1709)
        for _ in range(12):
            def q():
                return assumptions(rng.sample(range(1,11),rng.randint(1,3)),rng.sample(range(0,10),rng.randint(1,2)),
                  rng.sample(range(1,10),rng.randint(1,2)),rng.randrange(8),str(rng.randrange(5)))
            self.compare(q(),q())
    def test_zero_cache_change_despite_impact(self):
        a=assumptions(cs=[0],bs=[1]);o=self.compare(a,assumptions(qs=[11,20],cs=[0],bs=[1]))
        self.assertIn("scenarios!H2",o["impacted_common_cache_unchanged"])
    def test_limit(self):
        a=assumptions(qs=[1],cs=[0,1],bs=list(range(1,15)))
        self.compare(a,a)
        b=assumptions(qs=[1],cs=[0,1],bs=list(range(1,16)))
        rc,o=run_new(req(a,b));self.assertEqual(rc,2);self.assertEqual(o["error"],"after_adapter:aq09_cell_limit")
    def test_tampering_and_external_cycle(self):
        a=assumptions();b=gen(a);p="xl/worksheets/sheet2.xml"
        for blob in [mutate(b,p,lambda x:x.replace(b"B2*D2",b"F2*D2",1)),mutate(b,p,lambda x:x.replace(b"B2*D2",b"[evil]A1",1)),
          mutate(b,p,lambda x:x.replace(b"<v>120</v>",b"<v>121</v>",1)),mutate(b,"xl/externalLinks/link.xml",new=True),
          mutate(b,p,lambda x:x.replace(b"<worksheet",b"<!DOCTYPE worksheet><worksheet",1))]:
            q=req(a,a);q["after"]=side(a,blob);rc,o=run_new(q);self.assertEqual(rc,2,o)
    def test_declared_mismatch_and_schema(self):
        a=assumptions();q=req(a,a);q["after"]["assumptions"]["fixed_cost_cents"]=101;self.assertEqual(run_new(q)[0],2)
        q=req(a,a);q["after"]["workbook_base64"]="ab!";self.assertEqual(run_new(q)[0],2)
        self.assertEqual(run_new({"schema":"bad"})[0],2)
        self.assertEqual(run_new('{"schema":"a","schema":"b"}',True)[0],2)
if __name__=="__main__": unittest.main()
