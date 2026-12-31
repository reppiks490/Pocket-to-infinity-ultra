import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('coupled_capacity.py')
A=ROOT/'portable_lattice/l09/capacity-envelope/envelope.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode()).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode(),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def request():
    return dict(window=[0,3],intervals=[dict(id='load',start=0,end=3,weight=4)],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=8),dict(start=1,end=2,min_capacity=0,max_capacity=8)])
def budget(ids,lo,hi):return dict(kind='budget',ordinals=ids,min_unit_time=str(lo),max_unit_time=str(hi))
def eq(ids):return dict(kind='equal',ordinals=ids)
def binding(req,choices,rules):
    units=dict(duration='hour',demand='units')
    return dict(units=units,request=req,binding_sha256=sha(dict(units=units,request=req)),receipt_sha256=sha(get(A,req)),choices=choices,rules=rules)
def choose(i,values):return dict(schedule_ordinal=i,values=values)
def base(rules):return binding(request(),[choose(0,[0,8]),choose(1,[0,8])],rules)
METRICS=('overload_duration','deficit_unit_time','unused_unit_time','capacity_unit_time')
def oracle(q):
    r=q['request'];ss=r['schedule'];known=sum(s['end']-s['start'] for s in ss)
    unk=r['window'][1]-r['window'][0]-known
    options={x['schedule_ordinal']:x['values'] for x in q['choices']}
    combos=list(itertools.product(*(options.get(i,[s['min_capacity']]) for i,s in enumerate(ss))))
    states={};feasible=0
    for v in combos:
        ok=True
        for rule in q['rules']:
            ids=rule['ordinals']
            if rule['kind']=='equal':ok &= len(set(v[i] for i in ids))==1
            else:
                total=sum(v[i]*(ss[i]['end']-ss[i]['start']) for i in ids)
                ok &= int(rule['min_unit_time'])<=total<=int(rule['max_unit_time'])
        if not ok:continue
        feasible+=1;metrics=[0]*4
        for t in range(*r['window']):
            load=sum(x['weight'] for x in r['intervals'] if x['start']<=t<x['end'])
            cap=next((v[i] for i,s in enumerate(ss) if s['start']<=t<s['end']),None)
            if cap is None:continue
            metrics[0]+=load>cap;metrics[1]+=max(load-cap,0);metrics[2]+=max(cap-load,0);metrics[3]+=cap
        key=tuple(str(x) if known else None for x in metrics)
        states[key]=states.get(key,0)+1
    return len(combos),feasible,known,unk,states
class Coupled(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing coupled-capacity receipt')
        x=json.loads(p.stdout);total,feasible,known,unk,states=oracle(q)
        self.assertEqual((x['candidate_combination_count'],x['feasible_combination_count'],x['known_duration'],x['unknown_duration']),(total,feasible,known,unk))
        self.assertEqual({tuple(row['metrics'][m] for m in METRICS):row['combination_count'] for row in x['joint_attainable']},states)
        self.assertEqual(x['classification'],'feasible' if feasible else 'infeasible')
        self.assertEqual(x['fixed_replay_count'],feasible)
        self.assertEqual(x['receipt_sha256'],q['receipt_sha256'])
        if feasible and known:
            for j,k in enumerate(METRICS):
                vals=[int(s[j]) for s in states]
                self.assertEqual(x['coupled_bounds'][k],dict(min=str(min(vals)),max=str(max(vals))))
        else:self.assertIsNone(x['coupled_bounds'])
        for row in x['joint_attainable']:
            fixed=copy.deepcopy(q['request'])
            for sel in row['hypothetical_witness']:
                k=sel['schedule_ordinal'];fixed['schedule'][k]['min_capacity']=fixed['schedule'][k]['max_capacity']=sel['capacity']
            self.assertEqual(sha(get(A,fixed)),row['fixed_receipt_sha256'])
        return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error'],'invalid_coupled_capacity')
    def test_shared_budget_excludes_independent_extremes(self):
        x=self.check(base([budget([0,1],8,8)]))
        self.assertEqual(x['coupled_bounds']['deficit_unit_time'],dict(min='4',max='4'))
        self.assertEqual(x['independent_bounds']['deficit_unit_time'],dict(min='0',max='8'))
        self.assertFalse(x['independent_extrema_attainable']['deficit_unit_time']['max'])
    def test_equality_and_budget_infeasible(self):
        x=self.check(base([eq([0,1]),budget([0,1],8,8)]));self.assertEqual(x['joint_attainable'],[])
    def test_equality_feasible(self):self.check(base([eq([0,1])]))
    def test_independent_unrestricted_choices(self):self.check(base([]))
    def test_unknown_all(self):
        r=request();r['schedule']=[];x=self.check(binding(r,[],[]));self.assertEqual(x['joint_attainable'][0]['metrics'],dict.fromkeys(METRICS))
    def test_zero_window(self):
        self.check(binding(dict(window=[1,1],intervals=[],schedule=[]),[],[]))
    def test_duration_weighted_budget(self):
        r=dict(window=[0,4],intervals=[dict(id='a',start=0,end=4,weight=2)],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=4),dict(start=1,end=4,min_capacity=0,max_capacity=4)])
        x=self.check(binding(r,[choose(0,[0,4]),choose(1,[0,4])],[budget([0,1],12,12)]))
        self.assertEqual(x['coupled_bounds']['capacity_unit_time'],dict(min='12',max='12'))
    def test_fixed_known_and_narrow_values(self):
        r=request();r['schedule'][1]['min_capacity']=r['schedule'][1]['max_capacity']=3
        self.check(binding(r,[choose(0,[2,4,6])],[budget([0,1],5,9)]))
    def test_input_order_and_half_open(self):
        r=request();r['schedule'].reverse();r['intervals']+=[dict(id='clip',start=-1,end=1,weight=2),dict(id='zero',start=1,end=2,weight=0)]
        self.check(binding(r,[choose(0,[0,8]),choose(1,[0,8])],[budget([0,1],8,8)]))
    def test_exact_combination_cap(self):
        r=dict(window=[0,6],intervals=[],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(6)])
        x=self.check(binding(r,[choose(i,[0,1]) for i in range(6)],[]));self.assertEqual(x['candidate_combination_count'],64)
        r['schedule'][0]['max_capacity']=2;self.bad(binding(r,[choose(0,[0,1,2])]+[choose(i,[0,1]) for i in range(1,6)],[]))
    def test_large_exact_integer_unit_time(self):
        lo,hi,w=-(1<<31),(1<<31)-1,(1<<31)-1
        r=dict(window=[lo,hi],intervals=[dict(id='a',start=lo,end=hi,weight=w)],schedule=[dict(start=lo,end=hi,min_capacity=0,max_capacity=w)])
        q=binding(r,[choose(0,[0,w])],[budget([0],w*(hi-lo),w*(hi-lo))])
        x=get(CLI,q);self.assertEqual(x['coupled_bounds']['capacity_unit_time'],dict(min=str(w*(hi-lo)),max=str(w*(hi-lo))))
        self.assertGreater(int(x['coupled_bounds']['capacity_unit_time']['max']),2**53)
    def test_invalid_choices(self):
        q=base([])
        for cs in ([],[choose(0,[0,8])],[choose(0,[8,0]),choose(1,[0,8])],[choose(0,[0,0]),choose(1,[0,8])],[choose(0,[-1,8]),choose(1,[0,8])],[choose(0,[0,8]),choose(2,[0,8])],[choose(0,[True,8]),choose(1,[0,8])]):
            x=copy.deepcopy(q);x['choices']=cs;self.bad(x)
    def test_invalid_rules_and_stale(self):
        q=base([])
        for rules in ([eq([0,0])],[eq([0])],[eq([0,2])],[budget([1,0],0,8)],[budget([0],9,8)],[budget([0],0,8)]*2,[dict(kind='unknown',ordinals=[0])],[budget([0],'01',8)]):
            x=copy.deepcopy(q);x['rules']=rules;self.bad(x)
        for k in ('receipt_sha256','binding_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['units']['duration']='day';self.bad(x)
    def test_wire_and_refusal(self):
        b=cj(base([])).encode();self.assertEqual(run(CLI,b+b' '*(524288-len(b))).returncode,0);self.bad(b+b' '*(524289-len(b)))
        for raw in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(raw)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(30):
            n=rng.randrange(1,5);r=dict(window=[0,n+1],intervals=[dict(id='a',start=0,end=n+1,weight=rng.randrange(5))],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=4) for i in range(n)])
            choices=[choose(i,[0,4]) for i in range(n)]
            rules=[budget(list(range(n)),rng.randrange(n+1)*4,n*4)]
            self.check(binding(r,choices,rules))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l09c-test-') as d:
            t=Path(d)
            for p in (CLI,A,ROOT/'portable_lattice/l09/interval_ledger.py'):
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/A.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),base([]));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
