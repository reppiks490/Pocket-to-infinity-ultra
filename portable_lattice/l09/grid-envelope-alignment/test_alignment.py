import collections,copy,datetime as dt,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('grid_envelope_alignment.py')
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
def sample(obs=(0,2,2,5)):
    return bind(5,1,obs,[demand('x',0,5,4)],[span(0,1,0,1),span(1,2,4,4),span(2,3,0,8),span(4,5,4,4)])
def oracle(q):
    # Tiny independent dense seconds oracle, intentionally tests only small windows.
    g=q['grid']['request'];a=q['envelope']['request'];origin=dt.datetime.fromisoformat(g['start']);n=a['window'][1];step=g['step_seconds']
    obs=collections.Counter(int((dt.datetime.fromisoformat(x)-origin).total_seconds()) for x in g['observations'])
    cell={c:{s:[0,0] for s in STATES} for c in CLASSES};tot={c:dict(known=0,unknown=0,known_demand=0,unknown_demand=0,capacity=[0,0],deficit=[0,0],unused=[0,0]) for c in CLASSES}
    for t in range(n):
        m=obs[(t//step)*step];c=CLASSES[0 if m==1 else 1 if m>1 else 2]
        D=sum(r['weight'] for r in a['intervals'] if r['start']<=t<r['end'])
        cap=next((r for r in a['schedule'] if r['start']<=t<r['end']),None)
        x=tot[c]
        if cap is None:s='unknown';x['unknown']+=1;x['unknown_demand']+=D
        else:
            l,u=cap['min_capacity'],cap['max_capacity'];s=STATES[0 if D>u else 1 if D>l else 2]
            x['known']+=1;x['known_demand']+=D
            for k,(lo,hi) in [('capacity',(l,u)),('deficit',(max(0,D-u),max(0,D-l))),('unused',(max(0,l-D),max(0,u-D)))]:
                x[k][0]+=lo;x[k][1]+=hi
        cell[c][s][0]+=1;cell[c][s][1]+=D
    return cell,tot
class Alignment(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);m,tot=oracle(q)
        self.assertEqual(x['grid_receipt_sha256'],q['grid']['receipt_sha256']);self.assertEqual(x['envelope_receipt_sha256'],q['envelope']['receipt_sha256'])
        for c in CLASSES:
            self.assertEqual(x['cross_partition'][c],{s:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for s,v in m[c].items()})
            a=x['by_grid_class'][c];t=tot[c]
            self.assertEqual(a['known_duration_seconds'],t['known']);self.assertEqual(a['unknown_duration_seconds'],t['unknown'])
            self.assertEqual(a['known_declared_demand_unit_time'],str(t['known_demand']));self.assertEqual(a['unknown_declared_demand_unit_time'],str(t['unknown_demand']))
            for k in ('capacity','deficit','unused'):
                self.assertEqual(a[k+'_unit_time'],dict(min=str(t[k][0]),max=str(t[k][1])) if t['known'] else None)
        self.assertEqual(x['unique_on_grid_mask'],x['by_grid_class']['unique_on_grid']);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout)
    def test_equal_margins_different_overlap(self):
        a=self.check(sample((0,2,2,5)));b=self.check(sample((3,2,2,5)));c=self.check(sample((1,2,2,5)))
        self.assertEqual(a['bucket_counts'],b['bucket_counts']);self.assertEqual(a['bucket_counts'],c['bucket_counts'])
        self.assertEqual(a['unique_on_grid_mask']['deficit_unit_time'],dict(min='3',max='4'))
        self.assertIsNone(b['unique_on_grid_mask']['deficit_unit_time'])
        self.assertEqual(c['unique_on_grid_mask']['deficit_unit_time'],dict(min='0',max='0'))
    def test_partial_bucket_offgrid_outside(self):
        x=self.check(bind(7,3,[0,1,3,3,6,7,-1],[demand('x',-2,9,2)],[span(0,2,0,0),span(2,5,1,3),span(6,7,2,2)]))
        self.assertEqual(x['bucket_counts'],dict(unique_on_grid=2,duplicate_on_grid=1,missing_on_grid=0));self.assertEqual(x['unique_on_grid_mask']['duration_seconds'],4)
    def test_zero_window(self):self.check(bind(0,2,[0,-1],[],[]))
    def test_unknown_and_known_zero(self):
        self.check(bind(4,2,[0,2],[demand('x',0,4,1)],[]))
        x=self.check(bind(4,2,[0,2],[demand('x',0,4,1)],[span(0,4,0,0)]));self.assertEqual(x['unique_on_grid_mask']['capacity_unit_time'],dict(min='0',max='0'))
    def test_touch_and_zero_weight(self):
        self.check(bind(4,1,[0,1,1,3],[demand('zero',0,4,0),demand('one',1,2,2),demand('two',2,4,1)],[span(0,2,1,2),span(2,4,1,1)]))
    def test_boundaries_and_large_arithmetic(self):
        q=bind(128,1,[0,127],[demand('x',0,128,2**31-1)],[span(0,128,0,2**31-1)]);self.check(q)
        self.bad(bind(129,1,[],[],[]))
        n=2**31-1;q=bind(n,31_622_400,[0],[demand('x',0,n,2**31-1)],[span(0,n,0,0)])
        x=get(CLI,q);self.assertEqual(x['unique_on_grid_mask']['known_declared_demand_unit_time'],str(31_622_400*(2**31-1)))
    def test_stale_and_incompatible(self):
        q=sample()
        for k in ('grid','envelope'):
            x=copy.deepcopy(q);x[k]['receipt_sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['envelope']['binding_sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['envelope']['units']['duration']='hours';x['envelope']['binding_sha256']=sha(dict(units=x['envelope']['units'],request=x['envelope']['request']));self.bad(x)
        x=copy.deepcopy(q);x['envelope']=bind(6,1,[],[],[])['envelope'];self.bad(x)
        self.bad(dict(q,mask='any_observation'))
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for v in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":-0}'):self.bad(v)
    def test_seeded_dense(self):
        rng=random.Random(20270101)
        for _ in range(20):
            n=rng.randrange(1,10);step=rng.randrange(1,5);obs=[rng.randrange(-1,n+2) for _ in range(rng.randrange(10))]
            d=[]
            for i in range(rng.randrange(1,5)):
                a,b=sorted((rng.randrange(-2,n+3),rng.randrange(-2,n+3)));d.append(demand('d'+str(i),a,b,rng.randrange(4)))
            spans=[]
            for t in range(n):
                if rng.randrange(3):
                    l,u=sorted([rng.randrange(5),rng.randrange(5)]);spans.append(span(t,t+1,l,u))
            self.check(bind(n,step,obs,d,spans))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l09h-test-') as d:
            t=Path(d)
            for p in (CLI,GRID,A,R):
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            mark=t/'marker';p=t/GRID.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(mark))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(mark.exists())
if __name__=='__main__':unittest.main()
