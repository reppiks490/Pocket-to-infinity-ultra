"""Independent set-state DP and analytic regional multinomial boundary."""
import collections,copy,datetime as dt,hashlib,itertools,json,math,pathlib,random,shutil,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
F="portable_lattice/l03/regional-occupancy/regional_occupancy.py"
E="portable_lattice/l03/occupancy-topology/topology.py"
D="portable_lattice/l03/occupancy-spectrum/spectrum.py"
B="portable_lattice/l03/occupancy-bounds/occupancy_bounds.py"
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(x):return (dt.datetime(2026,1,1)+dt.timedelta(seconds=x)).strftime("%Y-%m-%dT%H:%M:%SZ")
def req(ranges,n=4,required=(),prohibited=(),step=1,end=None):
    return dict(grid_request=dict(start=stamp(0),end=stamp(n*step if end is None else end),step_seconds=step,observations=[dict(id=f"o{i}",earliest=stamp(a),end_exclusive=stamp(b)) for i,(a,b) in enumerate(ranges)]),required_bucket_indices=list(required),prohibited_bucket_indices=list(prohibited))
def call(q,path=F,root=ROOT,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(root/path)],input=enc(q) if raw is None else raw,capture_output=True,timeout=120)
def window(i,a,b):return dict(window_id=i,start_index=a,end_index_exclusive=b)
def envelope(q,k,windows):
    d=call(q,D);assert d.returncode==0 and not d.stderr,(d.returncode,d.stderr)
    e=dict(spectrum_request=q,spectrum_stdout_sha256=sha(d.stdout),cardinality=k)
    p=call(e,E);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return dict(topology_request=e,topology_stdout_sha256=sha(p.stdout),windows=windows),json.loads(d.stdout),json.loads(p.stdout)
def graph(q):
    g=q["grid_request"];start=dt.datetime.fromisoformat(g["start"]);end=dt.datetime.fromisoformat(g["end"]);step=dt.timedelta(seconds=g["step_seconds"])
    pts=[];t=start
    while t<end:pts.append(t);t+=step
    edges=[[i for i,x in enumerate(pts) if dt.datetime.fromisoformat(r["earliest"])<=x<dt.datetime.fromisoformat(r["end_exclusive"])] for r in g["observations"]]
    return len(pts),edges
def independent(q,k,windows):
    n,edges=graph(q)
    if any(not x for x in edges):return None
    regions=[set(range(w["start_index"],w["end_index_exclusive"])) for w in windows];regions.append(set(range(n))-set().union(*regions))
    # Set-valued DP independent of production Cartesian assignment counting.
    states={frozenset():1}
    for edge in edges:
        new=collections.Counter()
        for old,count in states.items():
            for point in edge:new[old|{point}]+=count
        states=new
    required=set(q["required_bucket_indices"]);prohibited=set(q["prohibited_bucket_indices"])
    result=collections.defaultdict(lambda:[0,0])
    for occupied,count in states.items():
        if len(occupied)!=k:continue
        vector=tuple(len(occupied&r) for r in regions);res=result[vector];res[0]+=count
        if required<=occupied and not prohibited&occupied:res[1]+=count
    return {k:tuple(v) for k,v in result.items()},[len(r) for r in regions]
def projection(r):
    return {tuple(x["occupied_point_counts"]):(x["unconstrained_assignments"],x["constrained_assignments"]) for x in r["joint_vectors"]}
class RegionalTests(unittest.TestCase):
    def run_case(self,q,k,windows):
        e,d,t=envelope(q,k,windows);p=call(e);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
        self.assertEqual(r["topology_stdout_sha256"],e["topology_stdout_sha256"]);self.assertEqual(r["cardinality_histogram"],d["histogram"])
        self.assertEqual(r["global_topology_distribution_sha256"],sha(enc(t["topology_distribution"])))
        self.assertEqual(r["fixed_maximum"],d["fixed_maximum"])
        self.assertNotIn("occupied_bucket_indices",json.dumps(r));self.assertNotIn("hypothetical_assignment",json.dumps(r))
        return r,e,d,t
    def oracle(self,q,k,windows):
        r,e,d,t=self.run_case(q,k,windows);v=independent(q,k,windows)
        if v is None:
            self.assertEqual(r["classification"],"conditional_model_infeasible");self.assertIsNone(r["joint_vectors"]);self.assertIsNone(r["marginal_support"]);self.assertIsNone(r["marginal_compatible_but_jointly_impossible"]);return r
        expected,widths=v
        self.assertEqual(projection(r),expected)
        self.assertEqual(r["selected_cardinality_counts"],t["selected_cardinality_counts"])
        self.assertEqual([x["region_point_count"] for x in r["marginal_support"]],widths)
        support=[[],[]]
        for j,component in enumerate(r["marginal_support"]):
            for lane,name in enumerate(("unconstrained","constrained")):
                counts=collections.Counter()
                for v,c in expected.items():counts[v[j]]+=c[lane]
                wanted=[x for x in range(min(k,widths[j])+1) if counts[x]]
                self.assertEqual(component[name+"_support"],wanted)
                self.assertEqual(component[name+"_bounds"],[min(wanted),max(wanted)] if wanted else None)
                support[lane].append(wanted)
                for x in component["count_distribution"]:self.assertEqual(x[name+"_assignments"],counts[x["occupied_points"]])
        for lane,name in enumerate(("unconstrained","constrained")):
            missing=[list(x) for x in itertools.product(*support[lane]) if sum(x)==k and (x not in expected or not expected[x][lane])]
            self.assertEqual(r["marginal_compatible_but_jointly_impossible"][name],missing)
        return r
    def test_same_all_marginals_different_joint(self):
        w=[window("A",0,1),window("B",1,2),window("C",2,3)]
        a=self.oracle(req([(0,4),(0,4)]),2,w);b=self.oracle(req([(0,2),(2,4)]),2,w)
        self.assertEqual([x["unconstrained_support"] for x in a["marginal_support"]],[x["unconstrained_support"] for x in b["marginal_support"]])
        self.assertEqual(a["marginal_compatible_but_jointly_impossible"]["unconstrained"],[])
        self.assertEqual(b["marginal_compatible_but_jointly_impossible"]["unconstrained"],[[0,0,1,1],[1,1,0,0]])
        self.assertEqual([len(a["joint_vectors"]),len(b["joint_vectors"])],[6,4])
        self.assertEqual(a["selected_cardinality_counts"]["unconstrained_assignments"],12);self.assertEqual(b["selected_cardinality_counts"]["unconstrained_assignments"],4)
    def test_constraints_outside_and_caller_order(self):
        q=req([(0,6),(0,6),(0,6)],n=6,required=[3],prohibited=[0]);w=[window("late",3,5),window("early",0,2)]
        r=self.oracle(q,2,w);self.assertEqual([x["window_id"] for x in r["windows"]],["late","early"]);self.assertEqual(r["outside_point_count"],2)
        r=self.oracle(req([(0,4),(0,4)]),2,[window("A",0,2),window("B",2,4)]);self.assertEqual(r["outside_point_count"],0);self.assertEqual(r["marginal_support"][-1]["unconstrained_support"],[0])
    def test_zero_and_unavailable_and_zero_outside(self):
        w=[window("A",0,1),window("B",1,2)]
        self.oracle(req([(0,1),(0,1)]),2,w)
        self.oracle(req([(0,4),(0,4)],required=[0],prohibited=[1,2,3]),2,w)
        r=self.oracle(req([(-2,-1),(0,1)]),1,w);self.assertEqual(r["classification"],"conditional_model_infeasible")
        r=self.oracle(req([],n=2),0,w);self.assertEqual(r["joint_vectors"][0]["occupied_point_counts"],[0,0,0])
    def test_seeded_small_independent_set_dp(self):
        rng=random.Random(825657)
        for _ in range(30):
            n=rng.randrange(2,7);step=rng.randrange(1,3);end=n*step-rng.randrange(step)
            ranges=[]
            for i in range(rng.randrange(5)):
                a=rng.randrange(-1,end+2);b=rng.randrange(a+1,end+4);ranges.append((a,b))
            cut=rng.randrange(1,n);windows=[window("left",0,cut),window("right",cut,n)]
            if n>=3 and rng.randrange(2):windows=[window("L",0,1),window("R",n-1,n)]
            ids=list(range(n));rng.shuffle(ids);j=rng.randrange(n+1);t=rng.randrange(j+1)
            self.oracle(req(ranges,n,ids[:t],ids[t:j],step,end=end),rng.randrange(min(n,len(ranges))+1),windows)
    def test_analytic_full_bound_and_multinomial(self):
        q=req([(0,12)]*6,n=12,required=[0],prohibited=[11]);windows=[window("A",0,3),window("B",3,6),window("C",6,9),window("D",9,11)]
        r,e,d,t=self.run_case(q,6,windows)
        widths=[3,3,3,2,1]
        for x in r["joint_vectors"]:
            v=x["occupied_point_counts"]
            allm=math.prod(math.comb(w,a) for w,a in zip(widths,v))*math.factorial(6)
            # required index0 in region A, prohibited11 in outside singleton
            keep=(math.comb(2,v[0]-1) if v[0]>=1 else 0)*math.prod(math.comb(w,a) for w,a in zip(widths[1:4],v[1:4]))*(v[4]==0)*math.factorial(6)
            self.assertEqual((x["unconstrained_assignments"],x["constrained_assignments"]),(allm,keep))
        self.assertEqual(r["enumerated_full_assignment_count"],12**6)
        self.assertEqual(r["selected_cardinality_counts"]["unconstrained_assignments"],math.perm(12,6))
    def test_actual_receipts_and_invalid_windows(self):
        q=req([(0,4),(0,4)]);windows=[window("A",0,1),window("B",2,4)]
        r,e,d,t=self.run_case(q,2,windows)
        b=call(q["grid_request"],B);self.assertEqual(b.returncode,0);self.assertEqual(r["occupancy_bounds_stdout_sha256"],sha(b.stdout))
        bads=[[],[windows[0]],windows+[window("C",1,2),window("D",2,3),window("E",3,4)],[window("A",0,2),window("B",1,3)],[window("A",0,1),window("A",1,2)],[window("A",0,0),window("B",1,2)],[window("A",0,5),window("B",1,2)],[window("A",True,2),window("B",2,4)],[window(" ",0,1),window("B",1,2)],[dict(windows[0],extra=1),windows[1]]]
        for w in bads:
            p=call(dict(e,windows=w));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for x in [dict(e,topology_stdout_sha256="0"*64),dict(e,extra=1)]:
            p=call(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for raw in [b'{"windows":[],"windows":[]}',b'\xff',b'{"x":-0}',b'{"x":1.0}',b'{"x":1e0}',b' '*(768*1024+1)]:
            p=call(None,raw=raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        raw=enc(e);self.assertEqual(call(None,raw=raw+b" "*(768*1024-len(raw))).returncode,0)
    def test_empty_grid_or_adjacent_window_validation(self):
        q=req([],n=0);e,d,t=envelope(q,0,[window("A",0,1),window("B",1,2)])
        self.assertEqual(call(e).returncode,2)
        r=self.oracle(req([(0,3),(2,5),(4,5)],n=3,step=2,end=5,required=[2]),3,[window("A",0,1),window("B",1,3)])
        self.assertEqual(r["outside_point_count"],0)
    def test_exact_pins_marker_and_missing(self):
        e,d,t=envelope(req([(0,3)],n=3),1,[window("A",0,1),window("B",1,2)])
        paths=[F,E,D,B,"portable_lattice/l03/grid_coverage.py","portable_lattice/l03/uncertain-grid/uncertain_grid.py","portable_lattice/l03/joint-occupancy/joint_occupancy.py"]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            for f in paths:
                p=root/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
            self.assertEqual(call(e,root=root).returncode,0)
            for f in paths[1:]:
                p=root/f;data=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+data[len(marker):])
                r=call(e,root=root);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",r.stderr)
                p.unlink();self.assertEqual(call(e,root=root).returncode,2);p.write_bytes(data)
if __name__=="__main__":unittest.main()
