import collections,copy,datetime as dt,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
P=Path(__file__).resolve().parent
H=ROOT/'portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py'
CLI=P/'masked_runs.py'
GRID=ROOT/'portable_lattice/l03/grid_coverage.py'
A=ROOT/'portable_lattice/l09/capacity-envelope/envelope.py'
R=ROOT/'portable_lattice/l09/interval_ledger.py'
CLASSES=('unique_on_grid','duplicate_on_grid','missing_on_grid')
STATES=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
ORIGIN=dt.datetime(2026,12,31,tzinfo=dt.timezone.utc)
def ts(n):return (ORIGIN+dt.timedelta(seconds=n)).strftime('%Y-%m-%dT%H:%M:%SZ')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def demand(id,a,b,w):return dict(id=id,start=a,end=b,weight=w)
def span(a,b,l,u):return dict(start=a,end=b,min_capacity=l,max_capacity=u)
def bind(n,step,obs,demand_rows,spans):
    g=dict(start=ts(0),end=ts(n),step_seconds=step,observations=[ts(x) for x in obs])
    a=dict(window=[0,n],intervals=demand_rows,schedule=spans);units=dict(duration='seconds',demand='declared units')
    return dict(grid=dict(request=g,receipt_sha256=sha(get(GRID,g))),
        envelope=dict(request=a,units=units,binding_sha256=sha(dict(units=units,request=a)),receipt_sha256=sha(get(A,a))),mask='unique_on_grid_only')
def wrap(q,thresholds=(1,2)):
 x=run(H,q);assert x.returncode==0 and not x.stderr,x.stderr
 return dict(alignment_request=q,h_stdout_sha256=hashlib.sha256(x.stdout).hexdigest(),minimum_duration_seconds=list(thresholds))
def example():return json.loads((P/'example.json').read_bytes())
def dense(q):
 g=q['grid']['request'];a=q['envelope']['request'];origin=dt.datetime.fromisoformat(g['start']);n=a['window'][1];step=g['step_seconds']
 obs=collections.Counter(int((dt.datetime.fromisoformat(x)-origin).total_seconds()) for x in g['observations'])
 labels=[]
 for t in range(n):
  m=obs[(t//step)*step];c=CLASSES[0 if m==1 else 1 if m>1 else 2]
  D=sum(x['weight'] for x in a['intervals'] if x['start']<=t<x['end'])
  cap=next((x for x in a['schedule'] if x['start']<=t<x['end']),None)
  s=STATES[3] if cap is None else STATES[0 if D>cap['max_capacity'] else 1 if D>cap['min_capacity'] else 2]
  labels.append((c,s))
 return labels
def expected_runs(labels,possible):
 def reason(i):
  if not 0<=i<len(labels):return 'window_edge'
  c,s=labels[i]
  if c!='unique_on_grid':return c
  if s=='unknown':return 'unknown_capacity'
  if s=='no_overload_possible':return s
  if not possible and s=='possible_only_overload':return s
  return None
 out=[];i=0
 while i<len(labels):
  if reason(i) is not None:i+=1;continue
  a=i
  while i<len(labels) and reason(i) is None:i+=1
  out.append(dict(start_offset_seconds=a,end_offset_seconds=i,duration_seconds=i-a,left_barrier=reason(a-1),right_barrier=reason(i)))
 return out
class Tests(unittest.TestCase):
 def good(self,q,tiny=True):
  x=run(CLI,q);self.assertEqual((x.returncode,x.stderr),(0,b''));r=json.loads(x.stdout)
  if tiny:
   labels=dense(q['alignment_request'])
   for name,p in [('guaranteed_runs',False),('possible_envelope_runs',True)]:
    want=expected_runs(labels,p);got=r[name];self.assertEqual(got['runs'],want)
    for t,v in zip(q['minimum_duration_seconds'],got['thresholds']):
     found=[z['duration_seconds'] for z in want if z['duration_seconds']>=t]
     self.assertEqual(v,dict(minimum_duration_seconds=t,qualifying_run_count=len(found),qualifying_duration_seconds=sum(found)))
   self.assertFalse(r['actual_overload_episode_inferred'])
  return r
 def bad(self,q):
  x=run(CLI,q);self.assertEqual((x.returncode,x.stdout),(2,b''))
 def test_equal_cross_totals_different_runs(self):
  a=example();b=wrap(bind(4,1,[0,2],[demand('x',0,4,4)],[span(0,4,0,1)]))
  self.assertEqual(get(H,a['alignment_request'])['cross_partition'],get(H,b['alignment_request'])['cross_partition'])
  x=self.good(a);y=self.good(b);self.assertEqual(x['guaranteed_runs']['thresholds'][1]['qualifying_run_count'],1);self.assertEqual(y['guaranteed_runs']['thresholds'][1]['qualifying_run_count'],0)
 def test_guaranteed_vs_possible(self):
  q=wrap(bind(4,1,[0,1,2,3],[demand('x',0,4,4)],[span(0,1,0,1),span(1,2,0,8),span(2,3,0,1),span(3,4,4,4)]));x=self.good(q)
  self.assertEqual(x['guaranteed_runs']['run_count'],2);self.assertEqual(x['possible_envelope_runs']['run_count'],1)
 def test_unknown_duplicate_missing_barriers(self):
  q=wrap(bind(7,1,[0,1,1,2,3,4,6],[demand('x',0,7,4)],[span(0,3,0,1),span(4,7,0,1)]));self.good(q)
 def test_partial_last_and_multiple_cells(self):
  q=wrap(bind(7,3,[0,3,6,7],[demand('x',-2,9,4)],[span(0,2,0,1),span(2,7,0,2)]),(1,7,8));x=self.good(q)
  self.assertEqual(x['guaranteed_runs']['longest_run_seconds'],7)
 def test_empty_unknown_scope(self):
  for q in (wrap(bind(0,2,[],[],[])),wrap(bind(4,1,[0,1],[],[])),wrap(bind(4,1,[0,0],[demand('x',0,4,1)],[span(0,4,0,0)]))):
   x=self.good(q);self.assertEqual(x['known_unique_duration_seconds'],0);self.assertIsNone(x['guaranteed_runs']['duration_fraction'])
 def test_large_sparse_no_dense_production(self):
  n=2**31-1;q=wrap(bind(n,31_622_400,[0],[demand('x',0,n,1)],[span(0,n,0,0)]),(31_622_400,n))
  x=self.good(q,False);self.assertEqual(x['guaranteed_runs']['longest_run_seconds'],31_622_400)
 def test_receipt_and_threshold_refusals(self):
  q=example();q['h_stdout_sha256']='0'*64;self.bad(q)
  for bad in ([],[0],[True],[1,1],[2**31],[1,2,3,4,5,6,7,8,9]):
   self.bad(dict(example(),minimum_duration_seconds=bad))
 def test_seeded(self):
  rng=random.Random(909)
  for _ in range(8):
   n=rng.randrange(1,8);step=rng.randrange(1,4);obs=[rng.randrange(-1,n+2) for i in range(8)]
   spans=[]
   for t in range(n):
    if rng.randrange(3):
     l,u=sorted((rng.randrange(5),rng.randrange(5)));spans.append(span(t,t+1,l,u))
   self.good(wrap(bind(n,step,obs,[demand('x',0,n,3)],spans)))
 def test_dependency_marker_refusal(self):
  for dependency in (H,GRID,A,R):
   with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for f in (H,GRID,A,R,CLI):
     dst=root/f.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    mark=root/'marker';target=root/dependency.relative_to(ROOT)
    target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path\nPath("+repr(str(mark))+").touch()\n").encode())
    x=run(root/CLI.relative_to(ROOT),example());self.assertEqual((x.returncode,x.stdout),(2,b''));self.assertFalse(mark.exists())
 def test_eight_thresholds(self):
  q=wrap(bind(8,1,list(range(8)),[demand('x',0,8,4)],[span(0,8,0,1)]),range(1,9));x=self.good(q)
  self.assertEqual(x['guaranteed_runs']['thresholds'][-1]['qualifying_duration_seconds'],8)
 def test_raw_invalid(self):
  for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":-0}',b'\xff'):
   self.bad(raw)
if __name__=='__main__':unittest.main(verbosity=2)
