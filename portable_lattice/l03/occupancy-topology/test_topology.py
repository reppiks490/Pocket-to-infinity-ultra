"""Direct Cartesian, run-group oracle, analytic max boundary and CLI receipts."""
import collections,copy,datetime as dt,hashlib,itertools,json,math,pathlib,random,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
D="portable_lattice/l03/occupancy-spectrum/spectrum.py"
E="portable_lattice/l03/occupancy-topology/topology.py"
B="portable_lattice/l03/occupancy-bounds/occupancy_bounds.py"
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(x):return (dt.datetime(2026,1,1)+dt.timedelta(seconds=x)).strftime("%Y-%m-%dT%H:%M:%SZ")
def req(ranges,n=4,required=(),prohibited=(),step=1,end=None):
    return dict(grid_request=dict(start=stamp(0),end=stamp(n*step if end is None else end),step_seconds=step,observations=[dict(id=f"o{i}",earliest=stamp(a),end_exclusive=stamp(b)) for i,(a,b) in enumerate(ranges)]),required_bucket_indices=list(required),prohibited_bucket_indices=list(prohibited))
def call(q,path=E,root=ROOT,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(root/path)],input=enc(q) if raw is None else raw,capture_output=True,timeout=60)
def envelope(q,k):
    p=call(q,D);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return dict(spectrum_request=q,spectrum_stdout_sha256=sha(p.stdout),cardinality=k),json.loads(p.stdout)
def topology(occupied,n):
    if not occupied:return (0,None,None,0,0,n)
    runs=[(value,len(list(items))) for value,items in itertools.groupby(i in occupied for i in range(n))]
    leading=runs[0][1] if not runs[0][0] else 0
    trailing=runs[-1][1] if not runs[-1][0] else 0
    inside=[size for bit,size in runs[1:-1] if not bit]
    # If runs start/end with occupied, all zero runs strictly interior
    # (the first/last run is occupied). If they start/end uncovered, excluded.
    return (sum(bit for bit,size in runs),leading,trailing,sum(inside),max(inside,default=0),max(leading,trailing))
FIELDS=("occupied_blocks","leading_uncovered_points","trailing_uncovered_points","internal_uncovered_points","longest_internal_uncovered_run_points","longest_boundary_uncovered_run_points")
def projection(r):
    return {tuple(x[f] for f in FIELDS):(x["unconstrained_assignments"],x["constrained_assignments"]) for x in r["topology_distribution"]}
def graph(q):
    g=q["grid_request"];start=dt.datetime.fromisoformat(g["start"]);end=dt.datetime.fromisoformat(g["end"]);step=dt.timedelta(seconds=g["step_seconds"])
    pts=[];t=start
    while t<end:pts.append(t);t+=step
    es=[[i for i,t in enumerate(pts) if dt.datetime.fromisoformat(x["earliest"])<=t<dt.datetime.fromisoformat(x["end_exclusive"])] for x in g["observations"]]
    return len(pts),es
class TopologyTests(unittest.TestCase):
    def run_case(self,q,k):
        e,d=envelope(q,k);p=call(e);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
        self.assertEqual(r["spectrum_stdout_sha256"],e["spectrum_stdout_sha256"]);self.assertEqual(r["cardinality_histogram"],d["histogram"])
        self.assertEqual(r["fixed_maximum"],d["fixed_maximum"])
        self.assertNotIn("hypothetical_assignment",json.dumps(r));self.assertNotIn("occupied_bucket_indices",json.dumps(r))
        return r,e,d
    def oracle(self,q,k):
        r,e,d=self.run_case(q,k);n,edges=graph(q)
        if any(not x for x in edges):
            self.assertEqual(r["classification"],"conditional_model_infeasible");self.assertIsNone(r["topology_distribution"]);self.assertIsNone(r["selected_cardinality_counts"]);return r
        required=set(q["required_bucket_indices"]);prohibited=set(q["prohibited_bucket_indices"])
        counts=collections.defaultdict(lambda:[0,0])
        I=[0]*(min(n,len(edges))+1);J=I.copy()
        for assignment in itertools.product(*edges):
            occ=set(assignment);j=len(occ);ok=required<=occ and not prohibited&occ
            I[j]+=1;J[j]+=ok
            if j==k:
                t=topology(occ,n);counts[t][0]+=1;counts[t][1]+=ok
        self.assertEqual(projection(r),{t:tuple(c) for t,c in counts.items()})
        self.assertEqual(r["selected_cardinality_counts"],dict(unconstrained_assignments=I[k],constrained_assignments=J[k],excluded_assignments=I[k]-J[k]))
        self.assertEqual(r["cardinality_histogram"],[dict(cardinality=i,unconstrained_assignments=a,constrained_assignments=b,excluded_assignments=a-b) for i,(a,b) in enumerate(zip(I,J))])
        self.assertEqual(r["classification"],"available" if J[k] else "no_constrained_assignments" if I[k] else "no_unconstrained_assignments")
        return r
    def test_same_cardinality_contiguous_separated(self):
        q=req([(0,4),(0,4)],required=[0],prohibited=[3]);r=self.oracle(q,2)
        counts=collections.Counter()
        for x in r["topology_distribution"]:counts[x["occupied_blocks"],"unconstrained"]+=x["unconstrained_assignments"];counts[x["occupied_blocks"],"constrained"]+=x["constrained_assignments"]
        self.assertEqual(counts,{(1,"unconstrained"):6,(2,"unconstrained"):6,(1,"constrained"):2,(2,"constrained"):2})
        self.assertEqual(r["selected_cardinality_counts"],dict(unconstrained_assignments=12,constrained_assignments=4,excluded_assignments=8))
    def test_boundary_internal_and_empty_conventions(self):
        q=req([(1,2),(4,5)],n=6);r=self.oracle(q,2)
        x=r["topology_distribution"][0]
        self.assertEqual(tuple(x[f] for f in FIELDS),(2,1,1,2,2,1))
        for n in (0,5):
            r=self.oracle(req([],n=n),0);self.assertEqual(tuple(r["topology_distribution"][0][f] for f in FIELDS),(0,None,None,0,0,n))
    def test_no_support_vs_model_unavailable(self):
        x=self.oracle(req([(0,1),(0,1)]),2);self.assertEqual(x["classification"],"no_unconstrained_assignments");self.assertEqual(x["topology_distribution"],[])
        x=self.oracle(req([(0,4),(0,4)],required=[0],prohibited=[1,2,3]),2)
        self.assertEqual(x["classification"],"no_constrained_assignments");self.assertTrue(all(y["constrained_assignments"]==0 for y in x["topology_distribution"]))
        x=self.oracle(req([(-2,-1),(0,1)]),1);self.assertEqual(x["classification"],"conditional_model_infeasible")
        x=self.oracle(req([],n=3,required=[1]),0);self.assertEqual(x["classification"],"no_constrained_assignments")
    def test_seeded_tiny_direct_cartesian(self):
        rng=random.Random(825586)
        for _ in range(40):
            n=rng.randrange(7);step=rng.randrange(1,4);end=n*step-rng.randrange(step) if n else 0
            ranges=[]
            for i in range(rng.randrange(5)):
                a=rng.randrange(-1,end+2);b=rng.randrange(a+1,end+4);ranges.append((a,b))
            points=list(range(n));rng.shuffle(points);cnt=rng.randrange(n+1);split=rng.randrange(cnt+1)
            q=req(ranges,n,points[:split],points[split:cnt],step,end=end)
            self.oracle(q,rng.randrange(min(n,len(ranges))+1))
    def test_analytic_max_boundary(self):
        q=req([(0,12)]*6,n=12,required=[0],prohibited=[9,10,11]);r,e,d=self.run_case(q,6)
        expected=collections.defaultdict(lambda:[0,0])
        for choices in itertools.combinations(range(12),6):
            s=set(choices);t=topology(s,12);expected[t][0]+=math.factorial(6)
            if 0 in s and not s.intersection({9,10,11}):expected[t][1]+=math.factorial(6)
        self.assertEqual(projection(r),{k:tuple(v) for k,v in expected.items()})
        self.assertEqual(r["selected_cardinality_counts"]["unconstrained_assignments"],math.perm(12,6))
        for x in r["cardinality_histogram"]:
            k=x["cardinality"];onto=sum((-1)**i*math.comb(k,i)*(k-i)**6 for i in range(k+1))
            self.assertEqual(x["unconstrained_assignments"],math.comb(12,k)*onto)
            self.assertEqual(x["constrained_assignments"],math.comb(8,k-1)*onto if k else 0)
    def test_actual_d_b_receipts_and_refusals(self):
        q=req([(0,4),(0,4)],required=[0],prohibited=[3]);r,e,d=self.run_case(q,2)
        b=call(q["grid_request"],B);self.assertEqual(b.returncode,0);self.assertEqual(r["occupancy_bounds_stdout_sha256"],sha(b.stdout))
        for x in [dict(e,spectrum_stdout_sha256="0"*64),dict(e,cardinality=True),dict(e,cardinality=3),dict(e,cardinality=-1),dict(e,extra=1)]:
            p=call(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for invalid in [req([(0,1)]*7),req([],13),req([],12,required=list(range(9))),req([(0,4)],required=[1],prohibited=[1])]:
            p=call(dict(e,spectrum_request=invalid));self.assertEqual(p.returncode,2)
        for raw in [b'{"cardinality":0,"cardinality":0}',b'\xff',b'{"x":-0}',b'{"x":1.0}',b'{"x":1e0}',b' '*(512*1024+1)]:
            p=call(None,raw=raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        wire=enc(e);wire+=b" "*(512*1024-len(wire));self.assertEqual(call(None,raw=wire).returncode,0)
    def test_pin_missing_and_same_length_marker(self):
        e,d=envelope(req([(0,3)]),1)
        paths=[E,D,B,"portable_lattice/l03/grid_coverage.py","portable_lattice/l03/uncertain-grid/uncertain_grid.py","portable_lattice/l03/joint-occupancy/joint_occupancy.py"]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            for f in paths:
                p=root/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
            self.assertEqual(call(e,root=root).returncode,0)
            for f in paths[1:]:
                p=root/f;b=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+b[len(marker):])
                out=call(e,root=root);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",out.stderr)
                p.unlink();self.assertEqual(call(e,root=root).returncode,2);p.write_bytes(b)
    def test_half_open_nonaligned_and_limited_lower_cardinality(self):
        q=req([(0,3),(2,5),(4,5)],n=3,step=2,end=5,required=[2])
        self.oracle(q,3)
        q=req([(0,3),(0,3)],n=3,required=[0],prohibited=[1,2]);self.oracle(q,1)
if __name__=="__main__":unittest.main()
