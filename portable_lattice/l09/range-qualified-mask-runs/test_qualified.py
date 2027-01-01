import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,datetime,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('qualified_runs.py')
GRID=ROOT/'portable_lattice/l03/grid_coverage.py'
A=ROOT/'portable_lattice/l03/verified-grid-entry/verified_entry.py'
B=ROOT/'portable_lattice/l03/range-point-reconciliation/reconcile.py'
ENV=ROOT/'portable_lattice/l09/capacity-envelope/envelope.py'
H=ROOT/'portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py'
M=ROOT/'portable_lattice/l09/masked-envelope-runs/masked_runs.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=60)
def get(p,q):
 x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return x.stdout
def ts(n):return (datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=n)).isoformat().replace('+00:00','Z')
def span(a,b,l,u):return dict(start=a,end=b,min_capacity=l,max_capacity=u)
def bind(ranges,points,n=3,step=1,spans=None,thresholds=(1,2)):
 ids=list(map(str,range(len(ranges))))
 rr=dict(start=ts(0),end=ts(n),step_seconds=step,observations=[dict(id=i,earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in zip(ids,ranges)])
 pr=dict(start=rr['start'],end=rr['end'],step_seconds=step,observations=[ts(v) for v in points])
 root=get(GRID,pr)
 br=dict(range_request=rr,range_stdout_sha256=sha(get(A,rr)),supplied_points=[dict(id=i,timestamp=ts(v)) for i,v in zip(ids,points)],point_stdout_sha256=sha(root))
 ep=dict(window=[0,n],intervals=[dict(id='d',start=0,end=n,weight=4)] if n else [],schedule=spans if spans is not None else [span(0,n,0,1)] if n else [])
 units=dict(duration='seconds',demand='declared units')
 hr=dict(grid=dict(request=pr,receipt_sha256=sha(cj(json.loads(root)))),envelope=dict(request=ep,units=units,binding_sha256=sha(cj(dict(units=units,request=ep))),receipt_sha256=sha(cj(json.loads(get(ENV,ep))))),mask='unique_on_grid_only')
 mr=dict(alignment_request=hr,h_stdout_sha256=sha(get(H,hr)),minimum_duration_seconds=list(thresholds))
 return dict(reconciliation_request=br,reconciliation_stdout_sha256=sha(get(B,br)),masked_runs_request=mr,masked_runs_stdout_sha256=sha(get(M,mr)))
def oracle(ranges,points,n,step,spans,thresholds):
 grid=list(range(0,n,step));edges=[[j for j,v in enumerate(grid) if a<=v<b] for a,b in ranges];masks=[]
 for row in itertools.product(*([None]+x for x in edges)):
  x=[v for v in row if v is not None]
  if len(x)==len(set(x)):masks.append(set(x))
 k=max(map(len,masks));best=[x for x in masks if len(x)==k]
 labels=['forced' if all(i in x for x in best) else 'optional' if any(i in x for x in best) else 'uncoverable' for i in range(len(grid))]
 counts=collections.Counter(points);dense=[]
 for t in range(n):
  j=t//step;cap=next((x for x in spans if x['start']<=t<x['end']),None);s='unknown' if cap is None else 'guaranteed_overload' if 4>cap['max_capacity'] else 'possible_only_overload' if 4>cap['min_capacity'] else 'no_overload_possible'
  dense.append((labels[j] if counts[grid[j]]==1 else 'outside',s))
 def summarize(label,allowed):
  known=sum(c==label and s!='unknown' for c,s in dense);selected=[c==label and s in allowed for c,s in dense];runs=[]
  for chosen,group in itertools.groupby(enumerate(selected),key=lambda x:x[1]):
   g=list(group)
   if chosen:runs.append(dict(start_offset_seconds=g[0][0],end_offset_seconds=g[-1][0]+1,duration_seconds=len(g)))
  d=sum(x['duration_seconds'] for x in runs)
  return dict(runs=runs,run_count=len(runs),total_duration_seconds=d,longest_run_seconds=max([x['duration_seconds'] for x in runs],default=0),duration_fraction=dict(numerator=d,denominator=known) if known else None,thresholds=[dict(minimum_duration_seconds=t,qualifying_run_count=sum(x['duration_seconds']>=t for x in runs),qualifying_duration_seconds=sum(x['duration_seconds'] for x in runs if x['duration_seconds']>=t)) for t in thresholds])
 return {c:dict(known_duration_seconds=sum(l==c and s!='unknown' for l,s in dense),unknown_duration_seconds=sum(l==c and s=='unknown' for l,s in dense),guaranteed_runs=summarize(c,{'guaranteed_overload'}),possible_envelope_runs=summarize(c,{'guaranteed_overload','possible_only_overload'})) for c in ('forced','optional')}
class Test(unittest.TestCase):
 def verify(self,ranges,points,n=3,step=1,spans=None,thresholds=(1,2)):
  spans=spans if spans is not None else [span(0,n,0,1)] if n else []
  q=bind(ranges,points,n,step,spans,thresholds)
  r=json.loads(get(CLI,q));self.assertEqual(r['by_range_status'],oracle(ranges,points,n,step,spans,thresholds));self.assertFalse(r['actual_capacity_measured']);self.assertFalse(r['actual_timestamps_inferred'])
  return q,r
 def test_same_mask_different_class(self):
  a,x=self.verify([(0,3),(0,3)],[0,1]);b,y=self.verify([(0,1),(1,2)],[0,1])
  self.assertEqual(a['masked_runs_stdout_sha256'],b['masked_runs_stdout_sha256'])
  self.assertEqual(x['by_range_status']['optional']['guaranteed_runs']['longest_run_seconds'],2)
  self.assertEqual(y['by_range_status']['forced']['guaranteed_runs']['longest_run_seconds'],2)
 def test_status_split(self):
  self.verify([(0,1),(1,4),(1,4)],[0,1,2],4,1)
 def test_partial_bucket_unknown_duplicate(self):
  self.verify([(0,6)]*5,[0,2,2,4,5],5,2,[span(0,1,0,1),span(2,5,0,8)])
 def test_empty_and_no_known(self):
  self.verify([],[],0,2,[]);self.verify([(0,3)],[1],3,1,[])
 def test_forced_missing_not_used_as_label(self):
  _,r=self.verify([(0,3),(0,3)],[1,0],3,2)
  self.assertEqual(r['by_range_status']['forced']['guaranteed_runs']['total_duration_seconds'],2)
  self.assertEqual(r['range_counts']['shortfall_from_maximum'],1)
 def test_same_grid_count_but_wrong_roster_projection(self):
  q=bind([(0,3),(0,3)],[0,1]);other=bind([(0,3),(0,3)],[0,2])
  q['masked_runs_request']=other['masked_runs_request'];q['masked_runs_stdout_sha256']=other['masked_runs_stdout_sha256']
  r=run(CLI,q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_seeded_controls(self):
  rng=random.Random(19)
  for _ in range(6):
   ranges=[];points=[]
   for _ in range(rng.randrange(4)):
    lo=rng.randrange(-1,4);hi=rng.randrange(lo+1,6);ranges.append((lo,hi));points.append(rng.randrange(lo,hi))
   spans=[span(t,t+1,*sorted((rng.randrange(6),rng.randrange(6)))) for t in range(4) if rng.randrange(3)]
   self.verify(ranges,points,4,2,spans)
 def test_large_sparse_domain(self):
  step=31622400;n=64*step
  q=bind([(0,1)],[0],n,step,[span(0,n,0,1)],(step,n))
  r=json.loads(get(CLI,q));self.assertEqual(r['by_range_status']['forced']['guaranteed_runs']['longest_run_seconds'],step)
  self.assertEqual(r['range_counts']['expected_buckets'],64)
 def test_benign_source_change_refused(self):
  q=bind([(0,3)],[0])
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,GRID,A,B,ENV,H,M,ROOT/'portable_lattice/l03/uncertain-grid/uncertain_grid.py',ROOT/'portable_lattice/l09/interval_ledger.py'):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   r=run(d/CLI.relative_to(ROOT),q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_refusals(self):
  q=bind([(0,3),(0,3)],[0,1])
  for k in ('reconciliation_stdout_sha256','masked_runs_stdout_sha256'):
   a=copy.deepcopy(q);a[k]='0'*64;r=run(CLI,a);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
  for a in (b'{"x":1,"x":2}',b'{"x":1.0}',b' '*1049601):
   r=run(CLI,a);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
