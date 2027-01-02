"""Independent exact Fraction direct sets and one-source-per-group intersection oracle."""
import copy,hashlib,importlib,itertools,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[3]
MOD="portable_lattice.l18.version-frontier-delta.version_frontier_delta"
CMOD="portable_lattice.l18.dependence-frontier.group_frontier"
def api():return importlib.import_module(MOD)
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(enc(v)).hexdigest()
def claim(s,rev,lo,hi):return dict(measurement_id="M",unit="u",window_start="2026-01-01T00:00:00Z",window_end="2026-01-01T00:01:00Z",source_id=s,revision_id=rev,lower=str(lo),upper=str(hi))
def scenario(label,items):
    req=dict(group_id=label+" context",claims=[claim(s,rev,lo,hi) for s,rev,lo,hi,g in items],source_groups=[dict(source_id=s,dependence_group_id=g) for s,rev,lo,hi,g in items])
    return dict(scenario_revision_id=label,frontier_request=req,receipt_sha256=digest(api().C.audit(req)))
def request(old,new,k=2):return dict(old=scenario("old version",old),new=scenario("new version",new),target_k=str(k))
def call(q,mod=MOD,root=ROOT,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(root/pathlib.Path(*mod.split(".")).with_suffix(".py"))],input=enc(q) if raw is None else raw,capture_output=True,timeout=45)
def independent(items,k):
    by={}
    for s,rev,l,h,g in items:by.setdefault(g,[]).append((Fraction(l),Fraction(h)))
    regions=[]
    for chosen in itertools.combinations(by,k):
        for bounds in itertools.product(*(by[g] for g in chosen)):
            l=max(p[0] for p in bounds);h=min(p[1] for p in bounds)
            if l<=h:regions.append((l,h))
    return regions
def atoms_for(old,new,k):
    pts=sorted({Fraction(x) for r in (old,new) for s,rev,l,h,g in r for x in (l,h)})
    oa,na=independent(old,k),independent(new,k)
    items=[]
    for i,p in enumerate(pts):
        items.append(("point",p,p,p))
        if i+1<len(pts):items.append(("open_span",p,pts[i+1],(p+pts[i+1])/2))
    out=[]
    for kind,l,h,x in items:
        memberships=[sorted({g for s,rev,a,b,g in rows if Fraction(a)<=x<=Fraction(b)}) for rows in (old,new)]
        o,n=(any(a<=x<=b for a,b in v) for v in (oa,na))
        assert (o,n)==tuple(len(x)>=k for x in memberships)
        cat="both" if o and n else "old_only" if o else "new_only" if n else "neither"
        out.append(dict(kind=kind,lower=str(l),upper=str(h),witness_coordinate=str(x),old_group_ids=memberships[0],new_group_ids=memberships[1],old_group_support=len(memberships[0]),new_group_support=len(memberships[1]),classification=cat))
    return out
def components(atoms,accept):
    # Independent contiguous qualifying runs (each atom itself a connected
    # exact point or open span). A missing endpoint splits adjacent spans.
    out=[]
    for yes,group in itertools.groupby(atoms,key=lambda a:accept(a["classification"])):
        group=list(group)
        if yes:out.append(dict(lower=group[0]["lower"],upper=group[-1]["upper"],lower_closed=group[0]["kind"]=="point",upper_closed=group[-1]["kind"]=="point"))
    return out
class VersionTests(unittest.TestCase):
    def oracle(self,old,new,k):
        q=request(old,new,k);r=api().audit(q);expected=atoms_for(old,new,k)
        self.assertEqual(r["atoms"],expected)
        for c in ("both","old_only","new_only","neither"):
            self.assertEqual(r["class_regions"][c],components(expected,lambda x:x==c))
            a=[x for x in expected if x["classification"]==c]
            self.assertEqual(r["class_totals"][c],dict(point_atoms=sum(x["kind"]=="point" for x in a),open_span_atoms=sum(x["kind"]=="open_span" for x in a),coordinate_width=str(sum((Fraction(x["upper"])-Fraction(x["lower"]) for x in a),Fraction(0)))))
        for side,qual in (("old",{"both","old_only"}),("new",{"both","new_only"})):
            self.assertEqual(r[side]["target_regions"],components(expected,lambda x:x in qual))
            self.assertEqual(r[side]["maximum_compatible_declared_groups"],max(x[side+"_group_support"] for x in expected))
        return r,q
    def test_equal_max_disjoint_and_touching(self):
        old=[("a","r1",0,1,"A"),("b","r1",0,1,"B")]
        new=[("a","r2",2,3,"A"),("b","r2",2,3,"B")]
        r,q=self.oracle(old,new,2);self.assertEqual(r["old"]["maximum_compatible_declared_groups"],r["new"]["maximum_compatible_declared_groups"]);self.assertEqual(r["class_regions"]["both"],[])
        new=[("a","r2",1,2,"A"),("b","r2",1,2,"B")]
        r,q=self.oracle(old,new,2)
        self.assertEqual(r["class_regions"]["both"],[dict(lower="1",upper="1",lower_closed=True,upper_closed=True)])
        self.assertEqual(r["class_regions"]["old_only"],[dict(lower="0",upper="1",lower_closed=True,upper_closed=False)])
        self.assertEqual(r["class_regions"]["new_only"],[dict(lower="1",upper="2",lower_closed=False,upper_closed=True)])
        self.assertEqual(r["class_totals"]["both"]["coordinate_width"],"0")
    def test_hole_open_difference_and_group_mapping(self):
        old=[("a","r1","-1","3","G"),("b","r1","-1","3","H")]
        new=[("a","r2","0","1","G"),("a2","r2","1","2","G"),("b","r2","0","2","H")]
        r,q=self.oracle(old,new,2)
        self.assertEqual(r["class_regions"]["old_only"],[dict(lower="-1",upper="0",lower_closed=True,upper_closed=False),dict(lower="2",upper="3",lower_closed=False,upper_closed=True)])
        self.assertEqual(r["class_regions"]["both"],[dict(lower="0",upper="2",lower_closed=True,upper_closed=True)])
        old=[("a","r","0","1","G"),("b","r","0","1","G")];new=[("a","r","0.0","1.00","G"),("b","r","0","1","H")]
        r,q=self.oracle(old,new,2);self.assertEqual(r["old"]["target_regions"],[]);self.assertTrue(r["new"]["target_regions"])
    def test_seeded_exact_cartesian_union(self):
        rng=random.Random(825636)
        for i in range(90):
            sides=[]
            for side in ("r1","r2"):
                rows=[]
                for j in range(rng.randrange(2,7)):
                    a=rng.randrange(-4,5);b=rng.randrange(a,6)
                    rows.append((f"s{j}",side,str(a/2),str(b/2),f"G{rng.randrange(4)}"))
                sides.append(rows)
            self.oracle(*sides,rng.randrange(1,6))
    def test_exact_decimal_large_and_tiny_point(self):
        o=[("a","r1","99999999999999999999999999999999.00000000000000000000000000000001","99999999999999999999999999999999.00000000000000000000000000000002","A"),("b","r1","99999999999999999999999999999999.00000000000000000000000000000002","99999999999999999999999999999999.00000000000000000000000000000003","B")]
        n=[("a","r2","-0.00000000000000000000000000000001","0.00000000000000000000000000000001","A"),("b","r2","0","0","B")]
        r,q=self.oracle(o,n,2);self.assertEqual(len(r["class_regions"]["old_only"]),1);self.assertEqual(len(r["class_regions"]["new_only"]),1)
    def test_actual_c_cli_and_refusals(self):
        old=[("a","r1",0,1,"A"),("b","r1",0,1,"B")];new=[("a","r2",1,2,"A"),("b","r2",1,2,"B")]
        r,q=self.oracle(old,new,2)
        p=call(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,enc(r)+b"\n")
        for side in ("old","new"):
            p=call(q[side]["frontier_request"],CMOD);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(digest(json.loads(p.stdout)),q[side]["receipt_sha256"])
        for x in [dict(q,target_k="0"),dict(q,target_k="01"),dict(q,target_k="65"),dict(q,target_k=2),dict(q,extra=1)]:
            p=call(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        x=copy.deepcopy(q);x["new"]["scenario_revision_id"]=x["old"]["scenario_revision_id"];self.assertEqual(call(x).returncode,2)
        for key,value in [("unit","other"),("measurement_id","other"),("window_end","2026-01-01T00:02:00Z")]:
            x=copy.deepcopy(q)
            for c in x["new"]["frontier_request"]["claims"]:c[key]=value
            x["new"]["receipt_sha256"]=digest(api().C.audit(x["new"]["frontier_request"]))
            self.assertEqual(call(x).returncode,2)
        x=copy.deepcopy(q);x["old"]["receipt_sha256"]="0"*64;self.assertEqual(call(x).returncode,2)
        x=request(old,[("a","r1",1,2,"A"),("b","r2",1,2,"B")]);self.assertEqual(call(x).returncode,2)
        for raw in [b'{"target_k":"2","target_k":"3"}',b'\xff',b'{"x":1}',b'{"x":NaN}',b' '*(4*1024*1024+1)]:
            p=call(None,raw=raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        raw=enc(q);self.assertEqual(call(None,raw=raw+b" "*(4*1024*1024-len(raw))).returncode,0)
    def test_grid_bound_and_target_above_both(self):
        # Actual 128 distinct endpoints per side, disjoint common 256.
        old=[(f"s{i}","r1",4*i,4*i+1,"A") for i in range(64)]
        new=[(f"s{i}","r2",4*i+2,4*i+3,"B") for i in range(64)]
        r,q=self.oracle(old,new,64);self.assertEqual(len(r["atoms"]),511)
        self.assertEqual(r["old"]["target_regions"],[]);self.assertEqual(r["new"]["target_regions"],[])
        self.assertEqual(call(q).returncode,0)
        # Dense genuine group memberships across 511 common atoms exceed
        # the explicit 16,384 output witness budget, though both C inputs
        # independently produce valid exact receipts.
        old=[(f"s{i}","r1",2*i,512-2*i,f"G{i}") for i in range(64)]
        new=[(f"s{i}","r2",2*i+1,513-2*i,f"G{i}") for i in range(64)]
        q=request(old,new,2)
        with self.assertRaises(ValueError):api().audit(q)
        p=call(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_pin_gate_and_no_raw_pooled_claims(self):
        q=request([("a","r1",0,1,"A"),("b","r1",0,1,"B")],[("a","r2",1,2,"A"),("b","r2",1,2,"B")])
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);paths=["portable_lattice/l18/version-frontier-delta/version_frontier_delta.py"]+[p[0] for p in api().PINS]
            for f in paths:
                p=root/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
            self.assertEqual(call(q,root=root).returncode,0)
            for f in paths[1:]:
                p=root/f;original=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+original[len(marker):])
                x=call(q,root=root);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();self.assertEqual(call(q,root=root).returncode,2);p.write_bytes(original)
    def test_exact_permutation_and_closed_singletons(self):
        old=[("a","r1",0,0,"A"),("b","r1",0,0,"B"),("c","r1",2,2,"C")];new=[("a","r2",0,0,"A"),("b","r2",2,2,"B"),("c","r2",2,2,"C")]
        r,q=self.oracle(old,new,2);s,_=self.oracle(old[::-1],new[::-1],2)
        self.assertEqual(r["atoms"],s["atoms"]);self.assertEqual(r["class_regions"],s["class_regions"])
        self.assertEqual(r["class_regions"]["old_only"],[dict(lower="0",upper="0",lower_closed=True,upper_closed=True)])
        self.assertEqual(r["class_regions"]["new_only"],[dict(lower="2",upper="2",lower_closed=True,upper_closed=True)])
if __name__=="__main__":unittest.main()
