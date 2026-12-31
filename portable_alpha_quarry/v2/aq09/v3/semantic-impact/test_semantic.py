"""Fixed generated semantic identity tests; independent tuple/row/cache arithmetic."""
import base64,copy,hashlib,io,itertools,json,os,random,subprocess,sys,unittest,zipfile
from pathlib import Path
NAMES=("adapter_pinned","audit_pinned","reconcile_pinned","generator_pinned","changes_pinned","semantic")
def sources():
    if "AQ09_SEMANTIC_SOURCES" in os.environ:return json.loads(os.environ["AQ09_SEMANTIC_SOURCES"])
    return {n:Path(__file__).with_name(n+".py").read_text() for n in NAMES}
SRC=sources()
PINS={"adapter_pinned":"537844cb600eff6f7c2973555a331f3e21a016d0b96f6f6b55eaa3d668bc90e1","audit_pinned":"82d791a7f06f4ca8189f076e7250c9e7f19ea02f9e82994bfd7ec2238f45b21d","reconcile_pinned":"a458c8825975b40810ec0b4e4036fa470473a95d08198a211f1c5fa81a6b9c01","generator_pinned":"87e5b1ff0da65d15354cf460351930e2f9e4ffe664cbb643ffa4163e980abc54","changes_pinned":"93021b1fa7366165477608f8b6aca827bc8b4b454f5c73da48d0185207967509"}
assert all(hashlib.sha256(SRC[k].encode()).hexdigest()==v for k,v in PINS.items())
BOOT="import types,sys,os,json\ns=json.loads(os.environ['AQ09_SEMANTIC_SOURCES'])\nfor n in ('adapter_pinned','audit_pinned','reconcile_pinned','changes_pinned'):\n m=types.ModuleType(n);sys.modules[n]=m;exec(compile(s[n],n+'.py','exec'),m.__dict__)\nexec(compile(s['semantic'],'semantic.py','exec'))"
def invoke(q,raw=False):
    cmd=[sys.executable,"-c",BOOT] if "AQ09_SEMANTIC_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("semantic.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),env=dict(os.environ,AQ09_SEMANTIC_SOURCES=json.dumps(SRC)),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def gen(q):
    cmd=[sys.executable,"-c",SRC["generator_pinned"]] if "AQ09_SEMANTIC_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("generator_pinned.py"))]
    return subprocess.run(cmd,input=json.dumps(q).encode(),capture_output=True,check=True,timeout=20).stdout
def ass(qs=[10,20],cs=[12,23],bs=[1,3],f=100,t="Synthetic paper"):
    return {"title":t,"quantities":qs,"unit_cost_cents":cs,"batches":bs,"fixed_cost_cents":f}
def side(q,b=None):return {"assumptions":copy.deepcopy(q),"workbook_base64":base64.b64encode(gen(q) if b is None else b).decode()}
def req(a,b):return {"schema":"aq09-semantic-grid-impact-v1","before":side(a),"after":side(b)}
def oracle(q):
    result={};r=1
    # Independent nested loops and formula-cache math, not the candidate graph.
    for x in q["quantities"]:
        for y in q["unit_cost_cents"]:
            for z in q["batches"]:
                r+=1;f=q["fixed_cost_cents"]
                result[(x,y,z)]=(r,{"B":x,"C":y,"D":z,"E":f,"F":x*z,"G":x*y*z,"H":x*y*z+f})
    return result
def alter(blob,name,f=None,extra=False):
    w=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(blob)) as z,zipfile.ZipFile(w,"w") as o:
        for n in z.namelist():o.writestr(n,f(z.read(n)) if n==name and f else z.read(n))
        if extra:o.writestr(name,b"x")
    return w.getvalue()
class Tests(unittest.TestCase):
    def compare(self,a,b):
        rc,o=invoke(req(a,b));self.assertEqual(rc,0,o)
        A,B=oracle(a),oracle(b)
        common=sorted(A.keys()&B.keys());old=sorted(A.keys()-B.keys());new=sorted(B.keys()-A.keys())
        self.assertEqual([tuple(x["identity"]) for x in o["surviving"]],common)
        self.assertEqual(o["introduced"],[{"identity":list(k),"after_row":B[k][0]} for k in new])
        self.assertEqual(o["removed"],[{"identity":list(k),"before_row":A[k][0]} for k in old])
        self.assertEqual(o["counts"],{"before":len(A),"after":len(B),"surviving":len(common),"moved":sum(A[k][0]!=B[k][0] for k in common),
            "same_coordinate":sum(A[k][0]==B[k][0] for k in common),"introduced":len(new),"removed":len(old),
            "changed_matched_caches":sum(A[k][1][c]!=B[k][1][c] for k in common for c in "BCDEFGH")})
        for out,k in zip(o["surviving"],common):
            r,v=A[k];s,V=B[k]
            self.assertEqual((out["before_row"],out["after_row"],out["moved"]),(r,s,r!=s))
            self.assertEqual(out["coordinate_map"],[{"column":c,"before_cell":"Scenarios!"+c+str(r),"after_cell":"Scenarios!"+c+str(s)} for c in "ABCDEFGH"])
            self.assertEqual(out["cache_comparison"],[{"column":c,"before":v[c],"after":V[c],"changed":v[c]!=V[c]} for c in "BCDEFGH"])
        self.assertEqual(o["global_assumption_change"],{"fixed_cost_cents":{"before":a["fixed_cost_cents"],"after":b["fixed_cost_cents"]},"title":{"before":a["title"],"after":b["title"]}})
        return o
    def test_reorder_with_unchanged_semantic_caches(self):
        a=ass();b=ass(qs=[20,10]);o=self.compare(a,b)
        self.assertEqual(o["counts"]["moved"],8);self.assertEqual(o["counts"]["changed_matched_caches"],0)
    def test_grid_reshape_and_fixed_cost(self):
        a=ass();b=ass(qs=[20,30],bs=[3,4],f=105);o=self.compare(a,b)
        self.assertEqual(o["counts"]["surviving"],2);self.assertEqual(o["counts"]["changed_matched_caches"],4)
    def test_title_only_and_disjoint(self):
        a=ass();self.compare(a,ass(t="Relabel"));o=self.compare(a,ass(qs=[30]))
        self.assertEqual(o["surviving"],[]);self.assertEqual(o["counts"]["changed_matched_caches"],0)
    def test_seeded_tuple_oracles(self):
        rng=random.Random(919)
        for _ in range(12):
            def q():return ass(rng.sample(range(1,9),rng.randint(1,3)),rng.sample(range(0,9),rng.randint(1,2)),rng.sample(range(1,9),rng.randint(1,2)),rng.randrange(200),str(rng.randrange(10)))
            self.compare(q(),q())
    def test_boundary(self):
        a=ass(qs=[1],cs=[0,1],bs=list(range(1,15)));o=self.compare(a,ass(qs=[1],cs=[1,0],bs=list(range(1,15))))
        self.assertEqual(o["before"]["explicit_cells"],256);self.assertEqual(o["counts"]["surviving"],28)
        rc,o=invoke(req(a,ass(qs=[1],cs=[0,1],bs=list(range(1,16)))));self.assertEqual((rc,o),(2,{"error":"after_adapter:aq09_cell_limit"}))
    def test_duplicate_factor_ambiguity(self):
        a=ass();q=req(a,a);q["after"]["assumptions"]["quantities"]=[10,10]
        self.assertEqual(invoke(q),(2,{"error":"after_ambiguous_duplicate_factor"}))
    def test_tampered_and_mismatch(self):
        a=ass();b=gen(a);p="xl/worksheets/sheet2.xml"
        for blob in [alter(b,p,lambda x:x.replace(b"B2*D2",b"F2*D2",1)),alter(b,p,lambda x:x.replace(b"B2*D2",b"[bad]A1",1)),
          alter(b,p,lambda x:x.replace(b"<v>120</v>",b"<v>121</v>",1)),alter(b,"xl/externalLinks/evil.xml",extra=True),
          alter(b,p,lambda x:x.replace(b"<worksheet",b"<!DOCTYPE worksheet><worksheet",1))]:
            q=req(a,a);q["after"]=side(a,blob);self.assertEqual(invoke(q)[0],2)
        q=req(a,a);q["after"]["assumptions"]["fixed_cost_cents"]=101;self.assertEqual(invoke(q)[0],2)
    def test_lexical_and_schema(self):
        self.assertEqual(invoke('{"schema":"a","schema":"b"}',True)[0],2)
        self.assertEqual(invoke({"schema":"wrong"})[0],2)
        self.assertEqual(invoke("x"*800001,True)[0],2)
if __name__=="__main__":unittest.main()
