import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,datetime,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];L03=ROOT/'portable_lattice/l03';L09=ROOT/'portable_lattice/l09'
CLI=Path(__file__).with_name('handoff.py');GRID=L03/'grid_coverage.py';A=L03/'verified-grid-entry/verified_entry.py';B=L03/'range-point-reconciliation/reconcile.py';C=L03/'partial-point-residual/residual.py'
ENV=L09/'capacity-envelope/envelope.py';H=L09/'grid-envelope-alignment/grid_envelope_alignment.py';M=L09/'masked-envelope-runs/masked_runs.py';Q=L09/'range-qualified-mask-runs/qualified_runs.py';W=L09/'window-qualified-mask-ledger/window_ledger.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def get(p,q):
 x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return x.stdout
def ts(n):return (datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=n)).isoformat().replace('+00:00','Z')
def span(a,b,l,u):return dict(start=a,end=b,min_capacity=l,max_capacity=u)
def bind(ranges,points,n=4,step=2,windows=None,spans=None):
 ids=list(map(str,range(len(ranges))))
 rr=dict(start=ts(0),end=ts(n),step_seconds=step,observations=[dict(id=i,earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in zip(ids,ranges)])
 roster=[dict(id=i,timestamp=None if v is None else ts(v)) for i,v in zip(ids,points)]
 known={i for i,v in zip(ids,points) if v is not None}
 kr=dict(rr,observations=[r for r in rr['observations'] if r['id'] in known])
 ks=[r for r in roster if r['timestamp'] is not None]
 pr=dict(start=rr['start'],end=rr['end'],step_seconds=step,observations=[r['timestamp'] for r in ks])
 root=get(GRID,pr);br=dict(range_request=kr,range_stdout_sha256=sha(get(A,kr)),supplied_points=ks,point_stdout_sha256=sha(root))
 bpin=sha(get(B,br))
 partial=dict(range_request=rr,range_stdout_sha256=sha(get(A,rr)),roster_points=roster,known_reconciliation_request=br,known_reconciliation_stdout_sha256=bpin)
 ep=dict(window=[0,n],intervals=[dict(id='d',start=0,end=n,weight=4)] if n else [],schedule=spans if spans is not None else [span(0,n,0,1)] if n else [])
 units=dict(duration='seconds',demand='declared units')
 hr=dict(grid=dict(request=pr,receipt_sha256=sha(cj(json.loads(root)))),envelope=dict(request=ep,units=units,binding_sha256=sha(cj(dict(units=units,request=ep))),receipt_sha256=sha(cj(json.loads(get(ENV,ep))))),mask='unique_on_grid_only')
 mr=dict(alignment_request=hr,h_stdout_sha256=sha(get(H,hr)),minimum_duration_seconds=[1,2])
 qr=dict(reconciliation_request=br,reconciliation_stdout_sha256=bpin,masked_runs_request=mr,masked_runs_stdout_sha256=sha(get(M,mr)))
 windows=windows if windows is not None else [dict(start=0,end=n)] if n else []
 wr=dict(qualified_request=qr,qualified_stdout_sha256=sha(get(Q,qr)),windows=windows)
 return dict(partial_request=partial,partial_stdout_sha256=sha(get(C,partial)),window_ledger_request=wr,window_stdout_sha256=sha(get(W,wr)))
def maxsets(edges):
 m=[]
 for a in itertools.product(*([None]+e for e in edges)):
  b=[i for i in a if i is not None]
  if len(b)==len(set(b)):m.append(set(b))
 k=max(map(len,m));return k,[x for x in m if len(x)==k]
def oracle(ranges,points,n,step,windows,spans):
 grid=list(range(0,n,step));edges=[[j for j,t in enumerate(grid) if a<=t<b] for a,b in ranges];known=[j for j,v in enumerate(points) if v is not None]
 _,opt=maxsets([edges[i] for i in known]);hit=collections.Counter(v for v in points if v in grid)
 labels=[]
 for t in grid:
  j=grid.index(t)
  labels.append('duplicate' if hit[t]>1 else 'forced' if hit[t]==1 and all(j in x for x in opt) else 'optional' if hit[t]==1 else 'missing')
 full,_=maxsets(edges);occupied={grid.index(v) for v in points if v in grid}
 residual,_=maxsets([[j for j in es if j not in occupied] for es,v in zip(edges,points) if v is None])
 env=[]
 for t in range(n):
  cap=next((x for x in spans if x['start']<=t<x['end']),None)
  status='unknown' if cap is None else 'guaranteed_overload' if 4>cap['max_capacity'] else 'possible_only_overload' if 4>cap['min_capacity'] else 'no_overload_possible'
  env.append((labels[t//step],status))
 def band(offsets):
  c=collections.Counter(env[t] for t in offsets)
  return {k:{s:dict(duration_seconds=c[k,s],declared_demand_unit_time=str(4*c[k,s])) for s in ('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')} for k in ('forced','optional','duplicate','missing')}
 windows=[set(range(x['start'],x['end'])) for x in windows];rest=set(range(n))-set().union(*windows)
 return full,len(occupied)+residual,[band(x) for x in windows]+[band(rest)]
class Test(unittest.TestCase):
 def verify(self,ranges,points,n=4,step=2,windows=None,spans=None):
  windows=windows if windows is not None else [dict(start=0,end=n)] if n else []
  spans=spans if spans is not None else [span(0,n,0,1)] if n else []
  q=bind(ranges,points,n,step,windows,spans);r=json.loads(get(CLI,q));full,ceiling,bands=oracle(ranges,points,n,step,windows,spans)
  self.assertEqual(r['partial_point_feasibility']['counts']['unconditional_maximum_distinct'],full);self.assertEqual(r['partial_point_feasibility']['counts']['conditional_maximum_distinct'],ceiling)
  actual=r['known_only_window_ledger'];self.assertEqual([x['cross_partition'] for x in actual['windows']+[actual['complement']]],bands)
  self.assertEqual(sha(cj(actual)+b'\n'),q['window_stdout_sha256']);self.assertFalse(r['hypothetical_points_used_as_mask']);return q,r
 def test_same_window_different_residual(self):
  a,x=self.verify([(0,1),(0,1)],[0,None]);b,y=self.verify([(0,1),(2,3)],[0,None])
  self.assertEqual(a['window_stdout_sha256'],b['window_stdout_sha256']);self.assertEqual(x['known_only_window_ledger'],y['known_only_window_ledger'])
  self.assertEqual([v['partial_point_feasibility']['counts']['conditional_maximum_distinct'] for v in (x,y)],[1,2])
 def test_all_unresolved_no_mask(self):
  _,r=self.verify([(0,1),(2,3)],[None,None])
  self.assertEqual(r['partial_point_feasibility']['counts']['conditional_maximum_distinct'],2)
  self.assertEqual(r['known_only_window_ledger']['windows'][0]['by_range_status']['forced']['known_duration_seconds'],0)
 def test_duplicate_missing_unknown_bands(self):
  self.verify([(0,5)]*4,[0,0,2,None],5,2,[dict(start=1,end=3),dict(start=4,end=5)],[span(0,1,0,1),span(2,5,0,8)])
 def test_offgrid_fixed_and_all_known(self):
  self.verify([(0,3),(2,3)],[1,None],3,2)
  self.verify([(0,3),(2,3)],[0,2],3,2)
 def test_empty(self):self.verify([],[],0,2,[],[])
 def test_mismatch_valid_projection(self):
  a=bind([(0,4),(2,3)],[0,None]);b=bind([(0,4),(2,3)],[2,None]);a['window_ledger_request']=b['window_ledger_request'];a['window_stdout_sha256']=b['window_stdout_sha256']
  r=run(CLI,a);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_large_sparse_scope(self):
  step=31622400;n=64*step
  q=bind([(0,1),(n-step,n)],[0,None],n,step,[dict(start=0,end=n)],[span(0,n,0,1)])
  r=json.loads(get(CLI,q));self.assertEqual(r['partial_point_feasibility']['counts']['conditional_maximum_distinct'],2)
  w=r['known_only_window_ledger']['windows'][0]
  self.assertEqual(w['by_range_status']['forced']['known_duration_seconds'],step)
  self.assertEqual(w['cross_partition']['missing']['guaranteed_overload']['duration_seconds'],n-step)
 def test_benign_source_refusal(self):
  q=bind([(0,1),(2,3)],[0,None])
  deps=(GRID,A,B,C,ENV,H,M,Q,W,L03/'uncertain-grid/uncertain_grid.py',L09/'interval_ledger.py')
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,*deps):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/C.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   r=run(d/CLI.relative_to(ROOT),q);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_refusal(self):
  q=bind([(0,1),(2,3)],[0,None]);a=copy.deepcopy(q);a['partial_stdout_sha256']='0'*64;b=copy.deepcopy(q);b['window_stdout_sha256']='0'*64
  for x in (a,b,b'{"x":1,"x":2}',b'{"x":1.0}',b' '*2103300):
   r=run(CLI,x);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
