import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,datetime,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('residual.py')
GRID=ROOT/'portable_lattice/l03/grid_coverage.py'
A=ROOT/'portable_lattice/l03/verified-grid-entry/verified_entry.py'
B=ROOT/'portable_lattice/l03/range-point-reconciliation/reconcile.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=60)
def get(p,q):
 r=run(p,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return r.stdout
def ts(n):return (datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=n)).isoformat().replace('+00:00','Z')
def bind(ranges,points,end=3,step=2):
 ids=list(map(str,range(len(ranges))))
 rr=dict(start=ts(0),end=ts(end),step_seconds=step,observations=[dict(id=i,earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in zip(ids,ranges)])
 all_points=[dict(id=i,timestamp=None if v is None else ts(v)) for i,v in zip(ids,points)]
 known={i for i,v in zip(ids,points) if v is not None}
 kr=dict(rr,observations=[r for r in rr['observations'] if r['id'] in known])
 ks=[r for r in all_points if r['timestamp'] is not None]
 pr=dict(start=rr['start'],end=rr['end'],step_seconds=step,observations=[r['timestamp'] for r in ks])
 br=dict(range_request=kr,range_stdout_sha256=sha(get(A,kr)),supplied_points=ks,point_stdout_sha256=sha(get(GRID,pr)))
 return dict(range_request=rr,range_stdout_sha256=sha(get(A,rr)),roster_points=all_points,known_reconciliation_request=br,known_reconciliation_stdout_sha256=sha(get(B,br)))
def maxsets(edges):
 opts=[]
 for values in itertools.product(*([None]+e for e in edges)):
  occupied=[x for x in values if x is not None]
  if len(occupied)==len(set(occupied)):opts.append(set(occupied))
 k=max(map(len,opts));return k,[s for s in opts if len(s)==k]
def oracle(ranges,points,end,step):
 grid=list(range(0,end,step));edges=[[j for j,t in enumerate(grid) if a<=t<b] for a,b in ranges]
 full,_=maxsets(edges);known={j for j,t in enumerate(grid) if t in points}
 residual=[[j for j in es if j not in known] for es,v in zip(edges,points) if v is None]
 k,opt=maxsets(residual)
 status=collections.Counter('forced_at_residual_maximum' if all(j in x for x in opt) else 'optional_at_residual_maximum' if any(j in x for x in opt) else 'uncoverable_by_unresolved' for j in range(len(grid)) if j not in known)
 return dict(expected_buckets=len(grid),known_distinct_on_grid=len(known),known_missing_buckets=len(grid)-len(known),unconditional_maximum_distinct=full,maximum_additional_distinct=k,conditional_maximum_distinct=len(known)+k,conditional_shortfall_from_unconditional=full-len(known)-k,
  conditional_missing_at_maximum=len(grid)-len(known)-k,residual_bucket_status_counts={x:status[x] for x in ('forced_at_residual_maximum','optional_at_residual_maximum','uncoverable_by_unresolved')})
class Test(unittest.TestCase):
 def verify(self,ranges,points,end=3,step=2):
  q=bind(ranges,points,end,step);r=json.loads(get(CLI,q));self.assertEqual(r['counts'],oracle(ranges,points,end,step))
  self.assertEqual(r['unknown_roster_count'],sum(x is None for x in points));self.assertFalse(r['actual_timestamps_inferred']);self.assertFalse(r['source_truth_verified']);return q,r
 def test_same_ranges_different_known_point_conditional_ceiling(self):
  a,x=self.verify([(0,3),(2,3)],[0,None]);b,y=self.verify([(0,3),(2,3)],[1,None]);c,z=self.verify([(0,3),(2,3)],[2,None])
  self.assertEqual(a['range_stdout_sha256'],b['range_stdout_sha256']);self.assertEqual([v['counts']['conditional_maximum_distinct'] for v in (x,y,z)],[2,1,1])
 def test_all_known_and_all_unknown(self):
  self.verify([(0,3),(0,3)],[1,0]);self.verify([(0,3),(0,3)],[None,None])
 def test_empty_zero_window(self):
  self.verify([],[],0,2);self.verify([(-1,2),(-1,2)],[-1,None],0,2)
 def test_explicit_known_outside_duplicate(self):
  _,r=self.verify([(-2,4)]*4,[-1,0,0,None]);self.assertEqual(r['known_classification']['out_of_window_observations'],1);self.assertEqual(r['known_classification']['duplicate_on_grid_observations'],1)
 def test_residual_hall_contention(self):
  self.verify([(0,1),(0,3),(0,3),(0,3)],[0,None,None,None])
 def test_seeded(self):
  rng=random.Random(92)
  for _ in range(8):
   ranges=[];points=[]
   for _ in range(rng.randrange(5)):
    lo=rng.randrange(-1,4);hi=rng.randrange(lo+1,6);ranges.append((lo,hi));points.append(None if rng.randrange(2) else rng.randrange(lo,hi))
   self.verify(ranges,points,5,2)
 def test_dense_64_bound(self):
  q=bind([(0,64)]*64,[0]*32+[None]*32,64,1);r=json.loads(get(CLI,q))
  self.assertEqual((r['counts']['unconditional_maximum_distinct'],r['counts']['maximum_additional_distinct'],r['counts']['conditional_maximum_distinct']),(64,32,33))
  self.assertEqual(r['known_classification']['duplicate_on_grid_observations'],31)
  self.assertEqual(r['counts']['residual_bucket_status_counts']['optional_at_residual_maximum'],63)
 def test_reordered_full_roster_no_inferred_order(self):
  q=bind([(0,3),(2,3)],[0,None]);a=json.loads(get(CLI,q));q['roster_points'].reverse()
  b=json.loads(get(CLI,q));self.assertEqual(a['counts'],b['counts']);self.assertNotEqual(a['input_sha256'],b['input_sha256'])
  q['known_reconciliation_request']['range_request']['observations']=q['range_request']['observations']
  r=run(CLI,q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_refusals(self):
  q=bind([(0,3),(2,3)],[0,None]);cases=[]
  a=copy.deepcopy(q);a['roster_points'][0]['timestamp']=ts(3);cases.append(a)
  a=copy.deepcopy(q);a['roster_points'][0]['timestamp']=None;cases.append(a)
  a=copy.deepcopy(q);del a['roster_points'][1]['timestamp'];cases.append(a)
  a=copy.deepcopy(q);a['roster_points'].pop();cases.append(a)
  a=copy.deepcopy(q);a['roster_points'][0]['id']='1';cases.append(a)
  a=copy.deepcopy(q);a['known_reconciliation_stdout_sha256']='0'*64;cases.append(a)
  a=copy.deepcopy(q);a['range_stdout_sha256']='0'*64;cases.append(a)
  for a in cases+[b'{"x":1,"x":2}',b'{"x":1.0}',b' '*1048577]:
   r=run(CLI,a);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_changed_known_source(self):
  q=bind([(0,3),(2,3)],[0,None])
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,GRID,A,B,ROOT/'portable_lattice/l03/uncertain-grid/uncertain_grid.py'):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   r=run(d/CLI.relative_to(ROOT),q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
