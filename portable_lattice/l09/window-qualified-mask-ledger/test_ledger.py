from pathlib import Path
from collections import Counter
import copy,datetime,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'window_ledger.py';GRID=ROOT/'portable_lattice/l03/grid_coverage.py';A=ROOT/'portable_lattice/l03/verified-grid-entry/verified_entry.py';B=ROOT/'portable_lattice/l03/range-point-reconciliation/reconcile.py';ENV=ROOT/'portable_lattice/l09/capacity-envelope/envelope.py';H=ROOT/'portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py';M=ROOT/'portable_lattice/l09/masked-envelope-runs/masked_runs.py';Q=ROOT/'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def get(p,q):
 r=call(p,q);assert r.returncode==0 and not r.stderr,r.stderr;return r.stdout
def ts(n):return (datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=n)).isoformat().replace('+00:00','Z')
def span(a,b,l,u):return dict(start=a,end=b,min_capacity=l,max_capacity=u)
def bind(ranges,points,n=4,step=1,spans=None,thresholds=(1,3),windows=()):
 ids=list(map(str,range(len(ranges))));rr=dict(start=ts(0),end=ts(n),step_seconds=step,observations=[dict(id=i,earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in zip(ids,ranges)])
 pr=dict(start=rr['start'],end=rr['end'],step_seconds=step,observations=[ts(v) for v in points]);root=get(GRID,pr)
 br=dict(range_request=rr,range_stdout_sha256=sha(get(A,rr)),supplied_points=[dict(id=i,timestamp=ts(v)) for i,v in zip(ids,points)],point_stdout_sha256=sha(root))
 ep=dict(window=[0,n],intervals=[dict(id='synthetic-demand',start=0,end=n,weight=4)] if n else [],schedule=spans if spans is not None else [span(0,n,0,1)] if n else [])
 units=dict(duration='seconds',demand='declared units')
 hr=dict(grid=dict(request=pr,receipt_sha256=sha(canon(json.loads(root)))),envelope=dict(request=ep,units=units,binding_sha256=sha(canon(dict(units=units,request=ep))),receipt_sha256=sha(canon(json.loads(get(ENV,ep))))),mask='unique_on_grid_only')
 mr=dict(alignment_request=hr,h_stdout_sha256=sha(get(H,hr)),minimum_duration_seconds=list(thresholds))
 q=dict(reconciliation_request=br,reconciliation_stdout_sha256=sha(get(B,br)),masked_runs_request=mr,masked_runs_stdout_sha256=sha(get(M,mr)))
 return dict(qualified_request=q,qualified_stdout_sha256=sha(get(Q,q)),windows=[dict(start=a,end=b) for a,b in windows])
def dense(ranges,points,n,step,spans):
 grid=list(range(0,n,step));edges=[[j for j,v in enumerate(grid) if a<=v<b] for a,b in ranges];masks=[]
 for row in itertools.product(*([None]+x for x in edges)):
  x=[v for v in row if v is not None]
  if len(x)==len(set(x)):masks.append(set(x))
 k=max(map(len,masks));best=[x for x in masks if len(x)==k]
 labels=['forced' if all(i in x for x in best) else 'optional' if any(i in x for x in best) else 'uncoverable' for i in range(len(grid))]
 counts=Counter(points);out=[]
 for t in range(n):
  j=t//step;cap=next((x for x in spans if x['start']<=t<x['end']),None);s='unknown' if cap is None else 'guaranteed_overload' if 4>cap['max_capacity'] else 'possible_only_overload' if 4>cap['min_capacity'] else 'no_overload_possible'
  c=labels[j] if counts[grid[j]]==1 else 'duplicate' if counts[grid[j]]>1 else 'missing'
  out.append((c,s))
 return out
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def verify(self,rg,pts,n,step,spans,windows):
  q=bind(rg,pts,n,step,spans,windows=windows);r=self.good(q);oracle=dense(rg,pts,n,step,spans)
  rem=set(range(n))-set(t for a,b in windows for t in range(a,b))
  for seg,times in zip(r['windows']+[r['complement']],[set(range(a,b)) for a,b in windows]+[rem]):
   want=Counter(oracle[i] for i in times)
   self.assertEqual(seg['duration_seconds'],len(times))
   for c,v in seg['cross_partition'].items():
    for s,x in v.items():self.assertEqual(x['duration_seconds'],want[c,s]);self.assertEqual(x['declared_demand_unit_time'],str(want[c,s]*4))
  return r
 def test_whole_vs_fragment_threshold(self):
  r=self.verify([(i,i+1) for i in range(4)],list(range(4)),4,1,[span(0,4,0,1)],[(0,2),(2,4)])
  a,b=r['windows'];x=a['by_range_status']['forced']['guaranteed_runs'];y=b['by_range_status']['forced']['guaranteed_runs']
  for z in (x,y):
   self.assertEqual(z['thresholds'][1]['qualifying_fragment_count'],0);self.assertEqual(z['thresholds'][1]['qualifying_whole_runs_touching'],1)
  self.assertEqual(r['whole_run_partition']['forced']['guaranteed_runs']['cross_partition_run_count'],1)
 def test_disjoint_complement_not_merged(self):
  r=self.verify([(i,i+1) for i in range(5)],list(range(5)),5,1,[span(0,5,0,1)],[(1,2),(3,4)])
  q=r['complement']['by_range_status']['forced']['guaranteed_runs'];self.assertEqual(q['fragment_count'],3);self.assertEqual(q['distinct_whole_runs_touching'],1);self.assertEqual(q['total_fragment_seconds'],3)
 def test_unknown_duplicate_missing_and_partial(self):
  r=self.verify([(0,6)]*5,[0,2,2,4,5],5,2,[span(0,1,0,1),span(2,5,0,8)],[(0,3)])
  self.assertEqual(r['windows'][0]['cross_partition']['forced']['unknown']['duration_seconds'],1)
 def test_seeded_dense(self):
  rng=random.Random(903)
  for _ in range(6):
   ranges=[];points=[]
   for j in range(rng.randrange(4)):
    a=rng.randrange(-1,4);b=rng.randrange(a+1,6);ranges.append((a,b));points.append(rng.randrange(a,b))
   spans=[span(t,t+1,*sorted((rng.randrange(6),rng.randrange(6)))) for t in range(4) if rng.randrange(3)]
   self.verify(ranges,points,4,2,spans,[(0,1),(2,4)])
 def test_empty_and_large_sparse(self):
  r=self.good(bind([],[],0,2,[],windows=[]));self.assertEqual(r['complement']['duration_seconds'],0)
  step=31622400;n=64*step;r=self.good(bind([(0,1)],[0],n,step,[span(0,n,0,1)],thresholds=(step,),windows=[(1,step)]))
  self.assertEqual(r['windows'][0]['duration_seconds'],step-1)
 def test_bad_windows_receipt(self):
  q=bind([(0,4)],[0],windows=[(0,1)])
  for w in ([dict(start=0,end=0)],[dict(start=True,end=1)],[dict(start=0,end=5)],[dict(start=0,end=2),dict(start=1,end=3)],[dict(start=2,end=3),dict(start=0,end=1)]):
   z=copy.deepcopy(q);z['windows']=w;self.bad(z)
  z=copy.deepcopy(q);z['qualified_stdout_sha256']='0'*64;self.bad(z);self.bad(b'{"windows":[],"windows":[]}')
 def test_runtime_all_dependency_gates(self):
  q=bind([(0,4)],[0],windows=[(0,1)]);deps=[GRID,A,B,ENV,H,M,Q,ROOT/'portable_lattice/l03/uncertain-grid/uncertain_grid.py',ROOT/'portable_lattice/l09/interval_ledger.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    x=root/p.relative_to(ROOT);x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,x)
   for p in deps:
    x=root/p.relative_to(ROOT);b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
