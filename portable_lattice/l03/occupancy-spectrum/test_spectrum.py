"""Direct Cartesian and independent analytic onto-count oracles."""
import itertools,json,random,subprocess,sys,unittest,math,datetime as dt
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'spectrum.py'
def ts(i):return (dt.datetime(2026,1,1)+dt.timedelta(seconds=i)).strftime('%Y-%m-%dT%H:%M:%SZ')
def req(ranges,n=3,required=(),prohibited=(),step=1):
    return dict(grid_request=dict(start=ts(0),end=ts(n*step),step_seconds=step,observations=[dict(id=str(i),earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in enumerate(ranges)]),required_bucket_indices=list(required),prohibited_bucket_indices=list(prohibited))
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(q=None,raw=None,path=CLI):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def run(q):
    p=call(q);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr);return json.loads(p.stdout)
def oracle(q,r):
    g=q['grid_request'];start=dt.datetime.fromisoformat(g['start']);end=dt.datetime.fromisoformat(g['end']);step=dt.timedelta(seconds=g['step_seconds']);points=[];t=start
    while t<end:points.append(t);t+=step
    es=[[i for i,t in enumerate(points) if dt.datetime.fromisoformat(x['earliest'])<=t<dt.datetime.fromisoformat(x['end_exclusive'])] for x in g['observations']]
    rows=list(itertools.product(*es))
    if not rows:
        assert r['classification']=='conditional_model_infeasible' and r['histogram'] is None and r['constrained_assignment_count'] is None
        assert r['fixed_maximum']['classification']=='conditional_model_infeasible'
        return
    n=min(len(es),len(points));I=[0]*(n+1);C=[0]*(n+1)
    reqs=set(q['required_bucket_indices']);prohs=set(q['prohibited_bucket_indices'])
    for row in rows:
        occupied=set(row);k=len(occupied);I[k]+=1
        if reqs<=occupied and not (prohs&occupied):C[k]+=1
    assert r['histogram']==[dict(cardinality=i,unconstrained_assignments=a,constrained_assignments=b,excluded_assignments=a-b) for i,(a,b) in enumerate(zip(I,C))]
    ii=[i for i,n in enumerate(I) if n];cc=[i for i,n in enumerate(C) if n]
    assert r['unconstrained']['attainable_cardinalities']==ii and r['constrained']['attainable_cardinalities']==cc
    assert r['unconstrained']['unattainable_cardinalities']==[i for i in range(n+1) if not I[i]]
    assert r['constrained']['unattainable_cardinalities']==[i for i in range(n+1) if not C[i]]
    assert r['unconstrained']['interior_gaps']==[i for i in range(min(ii),max(ii)+1) if not I[i]]
    assert r['constrained']['interior_gaps']==([i for i in range(min(cc),max(cc)+1) if not C[i]] if cc else [])
    assert r['eliminated_cardinalities']==[i for i in ii if not C[i]]
    assert r['full_assignment_count']==sum(I) and r['constrained_assignment_count']==sum(C)
    K=max(ii);assert r['fixed_maximum']['maximum_occupancy']==K and r['fixed_maximum']['joint_assignment_count']==C[K]
    assert r['classification']==('feasible_at_original_maximum' if C[K] else 'feasible_only_below_original_maximum' if cc else 'no_joint_assignment')
class Test(unittest.TestCase):
    def test_joint_only_below_original_maximum(self):
        q=req([(0,3),(0,3)],required=[0],prohibited=[1,2]);r=run(q);oracle(q,r)
        self.assertEqual(r['classification'],'feasible_only_below_original_maximum')
        self.assertTrue(r['fixed_maximum']['all_individually_attainable_but_jointly_impossible'])
        self.assertEqual(r['constrained_assignment_count'],1)
        self.assertEqual(r['fixed_maximum']['joint_assignment_count'],0)
    def test_forced_bucket_prohibition_and_impossible(self):
        for q in [req([(0,2),(0,2)],n=2,prohibited=[1]),req([(0,1),(0,1)],required=[2]),req([(0,1),(1,2)],prohibited=[0])]:
            oracle(q,run(q))
    def test_shared_and_disjoint_range_controls(self):
        for q in [req([(0,1),(0,1),(0,3)],required=[0]),req([(0,1),(1,2),(2,3)]),req([(0,3),(1,2)],prohibited=[2]),req([(0,1),(1,2)],required=[0,1])]:
            oracle(q,run(q))
    def test_empty_model_and_unavailable(self):
        for q in [req([],0),req([],3,prohibited=[1]),req([],3,required=[2]),req([(-2,-1),(0,1)],required=[0]),req([(1,2)],n=2,step=2)]:
            oracle(q,run(q))
    def test_analytic_max_boundary(self):
        q=req([(0,12)]*6,n=12,required=[0],prohibited=[8,9,10,11]);r=run(q)
        def onto(k):return sum((-1)**j*math.comb(k,j)*(k-j)**6 for j in range(k+1))
        for row in r['histogram']:
            k=row['cardinality'];self.assertEqual(row['unconstrained_assignments'],math.comb(12,k)*onto(k))
            self.assertEqual(row['constrained_assignments'],math.comb(7,k-1)*onto(k) if k else 0)
        self.assertEqual(r['full_assignment_count'],12**6)
    def test_seeded_cartesian_oracle(self):
        rng=random.Random(69)
        for _ in range(60):
            n=rng.randrange(7);ranges=[]
            for i in range(rng.randrange(5)):
                a=rng.randrange(-1,n+1);b=rng.randrange(a+1,n+3);ranges.append((a,b))
            cs=list(range(n));rng.shuffle(cs);k=rng.randrange(n+1)
            q=req(ranges,n,cs[:k//2],cs[k//2:k]);oracle(q,run(q))
    def test_exact_receipt_hashes_and_preserved_C(self):
        import hashlib
        q=req([(0,3),(0,3)],required=[0],prohibited=[1,2]);r=run(q)
        C=call(q,path=ROOT/'portable_lattice/l03/joint-occupancy/joint_occupancy.py');B=call(q['grid_request'],path=ROOT/'portable_lattice/l03/occupancy-bounds/occupancy_bounds.py')
        self.assertEqual(C.returncode,0);self.assertEqual(B.returncode,0)
        self.assertEqual(r['joint_occupancy_stdout_sha256'],hashlib.sha256(C.stdout).hexdigest());self.assertEqual(r['occupancy_bounds_stdout_sha256'],hashlib.sha256(B.stdout).hexdigest())
        c=json.loads(C.stdout)
        for k,v in r['fixed_maximum'].items():self.assertEqual(v,c[k])
        self.assertNotIn('hypothetical_assignment',json.dumps(r))
    def test_refusal(self):
        base=req([(0,1)])
        for q in [dict(base,required_bucket_indices=[True]),dict(base,required_bucket_indices=[0,0]),dict(base,required_bucket_indices=[0],prohibited_bucket_indices=[0]),dict(base,required_bucket_indices=[3]),req([(0,1)]*7),req([],13),req([],12,required=list(range(9))),dict(base,extra=1)]:
            r=call(q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_OCCUPANCY_SPECTRUM"}\n'))
        for b in [b'{"grid_request":{},"grid_request":{}}',b'\xff',b' '*(262144+1),b'{"x":1.0}',b'{"x":-0}']:
            r=call(raw=b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_pin_tamper_and_missing_all_four(self):
        import tempfile,shutil
        q=req([(0,3),(0,3)],required=[0],prohibited=[1,2])
        paths=('portable_lattice/l03/grid_coverage.py','portable_lattice/l03/uncertain-grid/uncertain_grid.py','portable_lattice/l03/occupancy-bounds/occupancy_bounds.py','portable_lattice/l03/joint-occupancy/joint_occupancy.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                dest=root/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,dest)
            for f in paths:
                d=root/f;b=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(b)-len(payload)))
                r=call(q,path=entry);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();r=call(q,path=entry);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(b)
            self.assertEqual(call(q,path=entry).stdout,call(q).stdout)
    def test_half_open_nonaligned_window(self):
        q=req([(0,3),(2,5),(4,5)],n=3,step=2,required=[2])
        q['grid_request']['end']=ts(5)
        r=run(q);oracle(q,r);self.assertEqual(r['expected_bucket_count'],3)
        q['grid_request']['end']=ts(4);q['required_bucket_indices']=[]
        r=run(q);oracle(q,r);self.assertEqual(r['classification'],'conditional_model_infeasible')
    def test_no_constraint_and_lower_cardinality_not_recommended(self):
        q=req([(0,3),(0,3)]);r=run(q);oracle(q,r)
        self.assertEqual(r['full_assignment_count'],r['constrained_assignment_count'])
        self.assertEqual(r['unconstrained'],r['constrained'])
        self.assertNotIn('recommended',json.dumps(r));self.assertNotIn('hypothetical_assignment',json.dumps(r))
if __name__=='__main__':unittest.main()
