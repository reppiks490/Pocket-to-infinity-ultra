import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,datetime,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('reconcile.py')
GRID=ROOT/'portable_lattice/l03/grid_coverage.py'
RANGE=ROOT/'portable_lattice/l03/verified-grid-entry/verified_entry.py'
A=ROOT/'portable_lattice/l03/uncertain-grid/uncertain_grid.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=60)
def get(p,q):
 r=run(p,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return r.stdout
def ts(n):return (datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=n)).isoformat().replace('+00:00','Z')
def bind(ranges,points,end=3,step=2):
 ids=[str(i) for i in range(len(ranges))]
 rr=dict(start=ts(0),end=ts(end),step_seconds=step,observations=[dict(id=i,earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in zip(ids,ranges)])
 pr=dict(start=rr['start'],end=rr['end'],step_seconds=step,observations=[ts(v) for v in points])
 return dict(range_request=rr,range_stdout_sha256=sha(get(RANGE,rr)),supplied_points=[dict(id=i,timestamp=ts(v)) for i,v in zip(ids,points)],point_stdout_sha256=sha(get(GRID,pr)))
def oracle(ranges,points,end,step):
 grid=list(range(0,end,step));edges=[[j for j,t in enumerate(grid) if a<=t<b] for a,b in ranges]
 # Tiny exhaustive matching enumerator for independent maximum and forced indices.
 masks=[]
 for a in itertools.product(*([None]+e for e in edges)):
  found=[x for x in a if x is not None]
  if len(found)==len(set(found)):masks.append(set(found))
 k=max(map(len,masks));opt=[x for x in masks if len(x)==k]
 categories=['forced' if all(i in x for x in opt) else 'optional' if any(i in x for x in opt) else 'uncoverable' for i in range(len(grid))]
 hit=collections.Counter(grid.index(v) for v in points if v in grid)
 return dict(expected_buckets=len(grid),maximum_distinct_coverage=k,supplied_distinct_on_grid=len(hit),shortfall_from_maximum=k-len(hit),duplicate_on_grid_observations=sum(hit.values())-len(hit),off_grid_observations=sum(0<=v<end and v not in grid for v in points),out_of_window_observations=sum(not 0<=v<end for v in points),range_status_counts={s:dict(supplied_observed=sum(c==s and i in hit for i,c in enumerate(categories)),not_supplied_observed=sum(c==s and i not in hit for i,c in enumerate(categories))) for s in ('forced','optional','uncoverable')})
class Reconcile(unittest.TestCase):
 def verify(self,ranges,points,end=3,step=2):
  q=bind(ranges,points,end,step);a=json.loads(get(CLI,q));o=oracle(ranges,points,end,step)
  self.assertEqual(a['counts'],o);self.assertEqual(a['range_stdout_sha256'],q['range_stdout_sha256']);self.assertEqual(a['point_stdout_sha256'],q['point_stdout_sha256'])
  self.assertFalse(a['actual_timestamps_inferred']);self.assertFalse(a['source_truth_verified']);return q,a
 def test_forced_missing_without_contradiction(self):
  _,a=self.verify([(0,3),(0,3)],[1,0])
  self.assertEqual(a['counts']['maximum_distinct_coverage'],2);self.assertEqual(a['counts']['supplied_distinct_on_grid'],1);self.assertEqual(a['counts']['range_status_counts']['forced']['not_supplied_observed'],1)
 def test_exact_attainment(self):
  _,a=self.verify([(0,3),(0,3)],[0,2]);self.assertEqual(a['counts']['shortfall_from_maximum'],0)
 def test_duplicate_offgrid_outside(self):
  _,a=self.verify([(-1,4)]*4,[0,0,1,3])
  self.assertEqual([a['counts'][k] for k in ('duplicate_on_grid_observations','off_grid_observations','out_of_window_observations')],[1,1,1])
 def test_zero_window_and_empty(self):
  self.verify([],[],0,2);self.verify([(-1,1)],[-1],0,2)
 def test_optional_uncoverable(self):self.verify([(0,3)],[2],5,2)
 def test_seeded_oracle(self):
  rng=random.Random(3)
  for _ in range(12):
   ranges=[];points=[]
   for _ in range(rng.randrange(5)):
    lo=rng.randrange(-1,4);hi=rng.randrange(lo+1,6);ranges.append((lo,hi));points.append(rng.randrange(lo,hi))
   self.verify(ranges,points,5,2)
 def test_actual_full_64_grid_bound(self):
  q=bind([(0,64)]*64,[0]*64,64,1);v=json.loads(get(CLI,q))['counts']
  self.assertEqual((v['expected_buckets'],v['maximum_distinct_coverage'],v['supplied_distinct_on_grid'],v['shortfall_from_maximum'],v['duplicate_on_grid_observations']),(64,64,1,63,63))
  self.assertEqual(v['range_status_counts']['forced'],dict(supplied_observed=1,not_supplied_observed=63))
 def test_explicit_roster_order_is_not_implicit_position(self):
  q=bind([(0,3),(0,3)],[1,0]);v=json.loads(get(CLI,q))
  q['supplied_points'].reverse();a=json.loads(get(CLI,q))
  self.assertEqual(a['counts'],v['counts']);self.assertNotEqual(a['input_sha256'],v['input_sha256'])
 def test_refusals(self):
  q=bind([(0,3),(0,3)],[1,0])
  cases=[]
  for k in ('range_stdout_sha256','point_stdout_sha256'):
   a=copy.deepcopy(q);a[k]='0'*64;cases.append(a)
  a=copy.deepcopy(q);a['supplied_points'][0]['timestamp']=ts(3);cases.append(a)
  a=copy.deepcopy(q);a['supplied_points'].pop();cases.append(a)
  a=copy.deepcopy(q);a['supplied_points'][1]['id']='0';cases.append(a)
  a=copy.deepcopy(q);a['supplied_points'][0]['id']='other';cases.append(a)
  for x in cases+[b'{"x":1.0}',b'{"x":1,"x":1}',b' '*524289]:
   r=run(CLI,x);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_source_marker_refusal(self):
  q=bind([(0,3)],[1])
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,RANGE,A,GRID):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/RANGE.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   r=run(d/CLI.relative_to(ROOT),q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
