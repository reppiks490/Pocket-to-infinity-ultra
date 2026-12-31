"""Independent exact Cartesian full-assignment and literal-subset oracle."""
import itertools,json,random,subprocess,sys,unittest,datetime as dt
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'joint_occupancy.py'
def ts(n):return (dt.datetime(2026,1,1)+dt.timedelta(seconds=n)).strftime('%Y-%m-%dT%H:%M:%SZ')
def req(ranges,n=3,required=(),prohibited=(),step=1):
    return dict(grid_request=dict(start=ts(0),end=ts(n*step),step_seconds=step,observations=[dict(id=str(i),earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in enumerate(ranges)]),required_bucket_indices=list(required),prohibited_bucket_indices=list(prohibited))
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(q=None,raw=None,path=CLI):
    return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=30)
def run(q):
    p=call(q)
    assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return json.loads(p.stdout)
def oracle(q,r):
    g=q['grid_request'];start=dt.datetime.fromisoformat(g['start']);end=dt.datetime.fromisoformat(g['end'])
    step=dt.timedelta(seconds=g['step_seconds']);points=[];t=start
    while t<end:points.append(t);t+=step
    ids=[x['id'] for x in g['observations']]
    edges=[[i for i,t in enumerate(points) if dt.datetime.fromisoformat(x['earliest'])<=t<dt.datetime.fromisoformat(x['end_exclusive'])] for x in g['observations']]
    partial=[tuple(b for b in xs if b is not None) for xs in itertools.product(*[[None]+es for es in edges])]
    mk=max(len(xs) for xs in partial if len(xs)==len(set(xs)))
    assert r['partial_matching_maximum']==mk and len(r['maximum_matching_certificate'])==mk
    rows=list(itertools.product(*edges))
    if not rows:
        assert r['classification']=='conditional_model_infeasible' and r['maximum_occupancy'] is None and r['joint_assignment_count'] is None and r['minimal_incompatibilities'] is None
        return
    K=max(len(set(x)) for x in rows);lo=min(len(set(x)) for x in rows)
    best=[x for x in rows if len(set(x))==K]
    assert (r['minimum_occupancy'],r['maximum_occupancy'],r['full_assignment_count'],r['maximum_assignment_count'])==(lo,K,len(rows),len(best))
    literals=[('require',i) for i in sorted(q['required_bucket_indices'])]+[('prohibit',i) for i in sorted(q['prohibited_bucket_indices'])]
    def valid(row,cs):return all((b in row)==(m=='require') for m,b in cs)
    def count(cs):return sum(valid(x,cs) for x in best)
    def witness(w,cs):
        if not count(cs):assert w is None;return
        assert [x['observation_id'] for x in w['hypothetical_assignment']]==ids
        assigned=tuple(x['bucket_index'] for x in w['hypothetical_assignment'])
        assert assigned in best and valid(assigned,cs) and w['occupied_bucket_indices']==sorted(set(assigned))
    j=count(literals);assert r['joint_assignment_count']==j
    assert r['classification']==('feasible' if j else 'infeasible')
    witness(r['joint_witness'],literals)
    for c,l in zip(r['individual_constraints'],literals):
        assert (c['mode'],c['bucket_index'])==l and c['assignment_count']==count([l]);witness(c['witness'],[l])
    assert r['all_individually_attainable_but_jointly_impossible']==bool(not j and all(count([l]) for l in literals))
    expected=[]
    for k in range(1,len(literals)+1):
        for cs in itertools.combinations(literals,k):
            if not count(cs) and all(count(cs[:i]+cs[i+1:]) for i in range(len(cs))):expected.append(cs)
    actual=[]
    for core in r['minimal_incompatibilities']:
        cs=tuple((v['mode'],v['bucket_index']) for v in core['constraints']);actual.append(cs)
        assert core['joint_assignment_count']==0 and len(core['drop_one'])==len(cs)
        for i,control in enumerate(core['drop_one']):
            assert (control['removed']['mode'],control['removed']['bucket_index'])==cs[i]
            sub=cs[:i]+cs[i+1:]
            assert control['assignment_count']==count(sub);witness(control['witness'],sub)
    assert actual==expected
class Test(unittest.TestCase):
    def test_optional_individually_but_jointly_impossible(self):
        q=req([(0,2),(2,3)],required=[0,1]);r=run(q);oracle(q,r)
        self.assertTrue(r['all_individually_attainable_but_jointly_impossible']);self.assertEqual(r['joint_assignment_count'],0)
        self.assertEqual(r['maximum_occupancy'],2);self.assertEqual(len(r['minimal_incompatibilities']),1)
    def test_forced_prohibition_and_several_cores(self):
        q=req([(0,2),(2,3)],required=[0,1],prohibited=[2]);r=run(q);oracle(q,r)
        self.assertEqual(len(r['minimal_incompatibilities']),2)
    def test_sharing_and_duplicate_ranges(self):
        q=req([(0,1),(0,1),(0,3)],required=[1]);r=run(q);oracle(q,r)
        self.assertEqual(r['maximum_occupancy'],2);self.assertEqual(r['joint_assignment_count'],1)
    def test_empty_missing_outside(self):
        for q in [req([],0),req([],3,prohibited=[0]),req([],3,required=[2]),req([(-2,-1),(0,1)],required=[0]),req([(1,2)],n=2,step=2)]:
            oracle(q,run(q))
    def test_boundary_maximum_and_all_masks(self):
        q=req([(0,12)]*6,n=12,required=[0,1,2,3],prohibited=[8,9,10,11])
        r=run(q)
        self.assertEqual(r['full_assignment_count'],12**6)
        self.assertEqual(r['maximum_assignment_count'],12*11*10*9*8*7)
        self.assertEqual(r['joint_assignment_count'],6*5*4*3*2*1*6)
        self.assertEqual(r['maximum_occupancy'],6)
    def test_seeded_independent_cartesian(self):
        rng=random.Random(504)
        for _ in range(80):
            n=rng.randrange(0,7);ranges=[]
            for i in range(rng.randrange(0,5)):
                a=rng.randrange(-1,n+1);b=rng.randrange(a+1,n+3)
                ranges.append((a,b))
            cp=list(range(n));rng.shuffle(cp);k=rng.randrange(n+1)
            q=req(ranges,n,cp[:k//2],cp[k//2:k])
            oracle(q,run(q))
    def test_refusals(self):
        base=req([(0,1)])
        for q in [dict(base,required_bucket_indices=[True]),dict(base,required_bucket_indices=[0,0]),dict(base,required_bucket_indices=[0],prohibited_bucket_indices=[0]),dict(base,required_bucket_indices=[3]),dict(base,required_bucket_indices=[-1]),req([(0,1)]*7),req([],13),req([],12,required=list(range(9))),dict(base,extra=1)]:
            r=call(q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_JOINT_OCCUPANCY"}\n'))
        for raw in [b'{"grid_request":{},"grid_request":{}}',b'\xff',b' '*(262144+1),b'{"x":1.0}',b'{"x":-0}']:
            r=call(raw=raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_actual_upstream_receipt(self):
        import hashlib
        q=req([(0,2),(2,3)],required=[0])
        r=run(q);p=call(q['grid_request'],path=ROOT/'portable_lattice/l03/occupancy-bounds/occupancy_bounds.py')
        self.assertEqual(p.returncode,0)
        self.assertEqual(r['occupancy_bounds_stdout_sha256'],hashlib.sha256(p.stdout).hexdigest())
        self.assertEqual(r['maximum_matching_certificate'],json.loads(p.stdout)['upstream']['maximum_matching_witness'])
    def test_actual_pin_tamper_and_missing(self):
        import tempfile,shutil
        q=req([(0,2),(2,3)],required=[0])
        paths=('portable_lattice/l03/grid_coverage.py','portable_lattice/l03/uncertain-grid/uncertain_grid.py','portable_lattice/l03/occupancy-bounds/occupancy_bounds.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                d=root/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,d)
            for f in paths:
                d=root/f;b=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(b)-len(payload)))
                p=call(q,path=entry);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();p=call(q,path=entry);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(b)
            self.assertEqual(call(q,path=entry).stdout,call(q).stdout)
    def test_literal_permutation_and_deterministic_assignment(self):
        q=req([(0,3),(0,3)],required=[2,1],prohibited=[0]);r=run(q);oracle(q,r)
        q['required_bucket_indices'].reverse();s=run(q);oracle(q,s)
        self.assertEqual(r['joint_witness'],s['joint_witness']);self.assertEqual(r['individual_constraints'],s['individual_constraints'])
        self.assertNotEqual(r['request_sha256'],s['request_sha256'])
    def test_many_minimal_cores_no_silent_lower_maximum(self):
        q=req([(0,3),(3,6)],n=6,required=[0,1,2,3,4,5]);r=run(q);oracle(q,r)
        self.assertEqual(r['maximum_occupancy'],2);self.assertEqual(len(r['minimal_incompatibilities']),6)
if __name__=='__main__':unittest.main()
