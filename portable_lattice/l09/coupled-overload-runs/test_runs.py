import copy,hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'overload_runs.py';D=HERE.parent/'local-coupled-exposure'/'local_exposure.py';C=HERE.parent/'coupled-capacity'/'coupled_capacity.py';A=HERE.parent/'capacity-envelope'/'envelope.py'
METRICS=('overload_duration','deficit_unit_time','unused_unit_time','capacity_unit_time')
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(enc(x)).hexdigest()
def proc(path,x):return subprocess.run([sys.executable,'-I','-B',str(path)],input=x if type(x) is bytes else enc(x),capture_output=True)
def actual(path,x):
    r=proc(path,x)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def make(r,choices,rules,noms):
    units=dict(duration='unit',demand='load')
    q=dict(units=units,request=r,binding_sha256=sha(dict(units=units,request=r)),receipt_sha256=sha(actual(A,r)),choices=choices,rules=rules)
    d=dict(coupled_request=q,coupled_receipt_sha256=sha(actual(C,q)),nominated_ordinals=noms)
    return dict(local_request=d,local_receipt_sha256=sha(actual(D,d)))
def fixture():
    r=dict(window=[0,4],intervals=[dict(id='x',start=0,end=4,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=2) for i in range(4)])
    return make(r,[dict(schedule_ordinal=i,values=[0,2]) for i in range(4)],[dict(kind='budget',ordinals=[0,1,2,3],min_unit_time='4',max_unit_time='4')],[0,1,2,3])
def oracle(q):
    r=q['request'];ss=r['schedule'];opts={x['schedule_ordinal']:x['values'] for x in q['choices']};lo,hi=r['window'];counter=Counter()
    for vals in itertools.product(*[opts.get(i,[s['min_capacity']]) for i,s in enumerate(ss)]):
        ok=True
        for rule in q['rules']:
            ids=rule['ordinals']
            if rule['kind']=='equal':ok &= len({vals[i] for i in ids})==1
            else:ok &= int(rule['min_unit_time'])<=sum(vals[i]*(ss[i]['end']-ss[i]['start']) for i in ids)<=int(rule['max_unit_time'])
        if not ok:continue
        states={};glob=[0]*4
        for t in range(lo,hi):
            cap=next((vals[i] for i,s in enumerate(ss) if s['start']<=t<s['end']),None)
            load=sum(z['weight'] for z in r['intervals'] if z['start']<=t<z['end'])
            states[t]='unknown' if cap is None else 'overload' if load>cap else 'known_nonoverload'
            if cap is not None:
                glob[0]+=load>cap;glob[1]+=max(0,load-cap);glob[2]+=max(0,cap-load);glob[3]+=cap
        runs=[];t=lo
        while t<hi:
            if states[t]!='overload':t+=1;continue
            s=t
            while t<hi and states[t]=='overload':t+=1
            runs.append((s,t,'window' if s==lo else states[s-1],'window' if t==hi else states[t]))
        key=(tuple(runs),tuple(glob) if ss else (None,)*4)
        counter[key]+=1
    return counter
def project(y):
    return Counter({(tuple((r['start'],r['end'],r['left_barrier'],r['right_barrier']) for r in row['runs']),tuple(None if row['global_metrics'][k] is None else int(row['global_metrics'][k]) for k in METRICS)):row['combination_count'] for row in y['run_patterns']})
class Tests(unittest.TestCase):
    def test_falsifier(self):
        x=fixture();y=actual(CLI,x)
        self.assertEqual(y['feasible_combination_count'],6)
        self.assertEqual(len(y['run_patterns']),6)
        counts=Counter()
        for r in y['run_patterns']:
            self.assertEqual(r['global_metrics'],dict(overload_duration='2',deficit_unit_time='2',unused_unit_time='2',capacity_unit_time='4'))
            counts[r['run_count'],r['longest_run_duration']]+=r['combination_count']
        self.assertEqual(counts,{(1,2):3,(2,1):3})
        self.assertEqual(y['run_count_bounds'],dict(min=1,max=2));self.assertEqual(y['longest_run_duration_bounds'],dict(min=1,max=2))
    def test_unknown_barrier(self):
        r=dict(window=[0,5],intervals=[dict(id='x',start=0,end=5,weight=1)],schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=0),dict(start=3,end=5,min_capacity=0,max_capacity=0)])
        x=make(r,[],[],[0,1]);y=actual(CLI,x);p=y['run_patterns'][0]
        self.assertEqual(p['runs'],[dict(start=0,end=2,duration=2,left_barrier='window',right_barrier='unknown'),dict(start=3,end=5,duration=2,left_barrier='unknown',right_barrier='window')])
        self.assertEqual(p['longest_run_duration'],2);self.assertEqual(y['unknown_duration'],1)
    def test_oracle(self):
        rng=random.Random(52004)
        for _ in range(30):
            r=dict(window=[0,7],intervals=[dict(id=str(i),start=i,end=i+2,weight=rng.randrange(3)) for i in range(5)],
                   schedule=[dict(start=2*i,end=2*i+1,min_capacity=0,max_capacity=4) for i in range(3)])
            choices=[dict(schedule_ordinal=i,values=sorted(rng.sample(range(5),2))) for i in range(3)]
            target=rng.randrange(8);x=make(r,choices,[dict(kind='budget',ordinals=[0,1,2],min_unit_time=str(target),max_unit_time=str(target+2))],[0,1,2]);y=actual(CLI,x)
            expected=oracle(x['local_request']['coupled_request'])
            self.assertEqual(project(y),expected)
            self.assertEqual(y['feasible_combination_count'],sum(expected.values()))
            agg=Counter()
            for (runs,g),v in expected.items():
                agg[len(runs),max((b-a for a,b,_,_ in runs),default=0),runs[0][0] if runs else None,runs[-1][1] if runs else None,g]+=v
            got=Counter({(z['run_count'],z['longest_run_duration'],z['first_known_onset'],z['last_known_end'],tuple(int(z['global_metrics'][k]) for k in METRICS)):z['combination_count'] for z in y['joint_run_metrics']})
            self.assertEqual(got,agg)
    def test_null_and_zero(self):
        r=dict(window=[0,2],intervals=[],schedule=[])
        y=actual(CLI,make(r,[],[],[]));self.assertIsNone(y['run_patterns'][0]['run_count']);self.assertIsNone(y['longest_run_duration_bounds'])
        r=dict(window=[0,2],intervals=[],schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=0)])
        y=actual(CLI,make(r,[],[],[]));self.assertEqual(y['run_patterns'][0]['run_count'],0);self.assertEqual(y['run_patterns'][0]['longest_run_duration'],0);self.assertIsNone(y['run_patterns'][0]['first_known_onset'])
        y=actual(CLI,make(r,[],[dict(kind='budget',ordinals=[0],min_unit_time='1',max_unit_time='1')],[]));self.assertEqual(y['run_patterns'],[]);self.assertIsNone(y['run_count_bounds'])
    def test_refusals(self):
        x=fixture()
        for mutate in [lambda q:q.update(local_receipt_sha256='0'*64),lambda q:q['local_request'].update(coupled_receipt_sha256='0'*64),lambda q:q['local_request']['coupled_request']['rules'][0].update(max_unit_time='5'),lambda q:q['local_request']['coupled_request']['choices'][0].update(values=[0,0]),lambda q:q['local_request'].update(nominated_ordinals=[True])]:
            y=copy.deepcopy(x);mutate(y);r=proc(CLI,y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in (b'{"a":1,"a":2}',b'\xff',b'[]',b' '*524289):self.assertEqual(proc(CLI,b).returncode,2)
    def test_caps_and_large(self):
        r=dict(window=[0,6],intervals=[dict(id='x',start=0,end=6,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(6)])
        x=make(r,[dict(schedule_ordinal=i,values=[0,1]) for i in range(6)],[],list(range(6)));y=actual(CLI,x);self.assertEqual(y['feasible_combination_count'],64)
        b=enc(fixture());self.assertEqual(proc(CLI,b+b' '*(524288-len(b))).returncode,0);self.assertEqual(proc(CLI,b+b' '*(524289-len(b))).returncode,2)
        r=dict(window=[-2147483648,2147483647],intervals=[dict(id='x',start=-2147483648,end=2147483647,weight=2147483647)],schedule=[dict(start=-2147483648,end=2147483647,min_capacity=0,max_capacity=0)])
        y=actual(CLI,make(r,[],[],[0]));p=y['run_patterns'][0];self.assertEqual(p['longest_run_duration'],2**32-1);self.assertEqual(p['global_metrics']['deficit_unit_time'],str((2**32-1)*(2**31-1)))
    def test_equal_rule_and_onset(self):
        r=dict(window=[0,4],intervals=[dict(id='x',start=1,end=3,weight=1)],schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=2),dict(start=2,end=4,min_capacity=0,max_capacity=2)])
        x=make(r,[dict(schedule_ordinal=i,values=[0,2]) for i in range(2)],[dict(kind='equal',ordinals=[0,1])],[0,1])
        y=actual(CLI,x);self.assertEqual(y['feasible_combination_count'],2)
        over=next(p for p in y['run_patterns'] if p['run_count']==1)
        self.assertEqual(over['runs'],[dict(start=1,end=3,duration=2,left_barrier='known_nonoverload',right_barrier='known_nonoverload')])
        self.assertEqual(over['first_known_onset'],1);self.assertEqual(over['last_known_end'],3)
    def test_dependency_gate(self):
        import shutil,tempfile
        q=fixture()
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'portable_lattice'/'l09';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for target in (base/'interval_ledger.py',base/'capacity-envelope'/'envelope.py',base/'coupled-capacity'/'coupled_capacity.py',base/'local-coupled-exposure'/'local_exposure.py'):
                old=target.read_bytes();marker=base/'MARKER';target.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()+old)
                r=proc(cli,q);self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists());target.write_bytes(old)
if __name__=='__main__':unittest.main()
