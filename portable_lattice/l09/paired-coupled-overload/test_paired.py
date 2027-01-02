import copy,hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'paired_overload.py';E=HERE.parent/'coupled-overload-runs'/'overload_runs.py';D=HERE.parent/'local-coupled-exposure'/'local_exposure.py';C=HERE.parent/'coupled-capacity'/'coupled_capacity.py';A=HERE.parent/'capacity-envelope'/'envelope.py'
METRICS=('overload_duration','deficit_unit_time','unused_unit_time','capacity_unit_time')
PAIR=('both_overload','left_only','right_only','neither_overload')
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(enc(v)).hexdigest()
def proc(path,v):return subprocess.run([sys.executable,'-I','-B',str(path)],input=v if type(v) is bytes else enc(v),capture_output=True)
def actual(path,v):
    r=proc(path,v)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def side(req,choices,rules=[]):
    u=dict(demand='load',duration='unit');c=dict(units=u,request=req,binding_sha256=sha(dict(units=u,request=req)),receipt_sha256=sha(actual(A,req)),choices=choices,rules=rules)
    d=dict(coupled_request=c,coupled_receipt_sha256=sha(actual(C,c)),nominated_ordinals=[])
    e=dict(local_request=d,local_receipt_sha256=sha(actual(D,d)))
    return dict(run_request=e,run_receipt_sha256=sha(actual(E,e)))
def pair_rule(i,j,values):return dict(left_ordinal=i,right_ordinal=j,allowed_pairs=[dict(left_capacity=a,right_capacity=b) for a,b in values])
def fixture(invert=False):
    r=dict(window=[0,1],intervals=[dict(id='x',start=0,end=1,weight=1)],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=2)])
    x=side(r,[dict(schedule_ordinal=0,values=[0,2])])
    return dict(left=x,right=copy.deepcopy(x),pair_rules=[pair_rule(0,0,[(0,2),(2,0)] if invert else [(0,0),(2,2)])])
def side_cases(q):
    c=q['run_request']['local_request']['coupled_request'];r=c['request'];ss=r['schedule'];options={x['schedule_ordinal']:x['values'] for x in c['choices']};out=[]
    for vals in itertools.product(*[options.get(i,[s['min_capacity']]) for i,s in enumerate(ss)]):
        ok=True
        for rule in c['rules']:
            i=rule['ordinals']
            if rule['kind']=='equal':ok &= len({vals[j] for j in i})==1
            else:ok &= int(rule['min_unit_time'])<=sum(vals[j]*(ss[j]['end']-ss[j]['start']) for j in i)<=int(rule['max_unit_time'])
        if not ok:continue
        time=[];g=[0]*4
        for t in range(*r['window']):
            load=sum(z['weight'] for z in r['intervals'] if z['start']<=t<z['end']);cap=next((vals[i] for i,s in enumerate(ss) if s['start']<=t<s['end']),None)
            if cap is None:time.append(None)
            else:
                deficit=max(0,load-cap);time.append(deficit);g[0]+=int(deficit>0);g[1]+=deficit;g[2]+=max(0,cap-load);g[3]+=cap
        out.append((vals,time,tuple(g) if ss else (None,)*4))
    return out
def oracle(x):
    left=side_cases(x['left']);right=side_cases(x['right']);counts=Counter()
    for lv,ls,lg in left:
        for rv,rs,rg in right:
            if any((lv[p['left_ordinal']],rv[p['right_ordinal']]) not in {(z['left_capacity'],z['right_capacity']) for z in p['allowed_pairs']} for p in x['pair_rules']):continue
            durations=[0]*4;ld=rd=lbd=rbd=0;runs=[];lo=x['left']['run_request']['local_request']['coupled_request']['request']['window'][0]
            for i,(a,b) in enumerate(zip(ls,rs)):
                if a is None or b is None:continue
                ix=0 if a and b else 1 if a else 2 if b else 3;durations[ix]+=1;ld+=a;rd+=b
                if ix==0:
                    lbd+=a;rbd+=b;t=lo+i
                    if runs and runs[-1][1]==t:runs[-1]=(runs[-1][0],t+1)
                    else:runs.append((t,t+1))
            supported=any(a is not None and b is not None for a,b in zip(ls,rs))
            key=(lg,rg,tuple(durations) if supported else (None,)*4,(ld,rd,lbd,rbd) if supported else (None,)*4,tuple(runs))
            counts[key]+=1
    return counts
def key(m):return tuple(None if m[k] is None else int(m[k]) for k in METRICS)
def projection(y):
    out=Counter()
    for row in y['paired_joint']:
        d=row['common_status_durations'];f=row['common_deficits']
        k=(key(row['left_global_metrics']),key(row['right_global_metrics']),tuple(d[p] for p in PAIR) if d is not None else (None,)*4,tuple(int(f[n]) for n in ('left','right','left_during_both','right_during_both')) if f is not None else (None,)*4,tuple((z['start'],z['end']) for z in row['both_overload_runs']))
        out[k]+=row['pair_count']
    return out
class Tests(unittest.TestCase):
    def test_falsifier(self):
        a=actual(CLI,fixture());b=actual(CLI,fixture(True))
        self.assertEqual(a['standalone_global_counts'],b['standalone_global_counts'])
        self.assertEqual(a['paired_global_counts'],b['paired_global_counts'])
        self.assertEqual(a['compatible_pair_count'],2);self.assertEqual(b['compatible_pair_count'],2)
        self.assertEqual(sum(r['common_status_durations']['both_overload']*r['pair_count'] for r in a['paired_joint']),1)
        self.assertEqual(sum(r['common_status_durations']['both_overload']*r['pair_count'] for r in b['paired_joint']),0)
        self.assertEqual(projection(a),oracle(fixture()));self.assertEqual(projection(b),oracle(fixture(True)))
    def test_oracle(self):
        rng=random.Random(90561)
        for n in range(20):
            base=dict(window=[0,5],intervals=[dict(id=str(j),start=j,end=j+2,weight=rng.randrange(3)) for j in range(4)])
            a=dict(**base,schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=3),dict(start=3,end=5,min_capacity=0,max_capacity=3)])
            b=dict(**base,schedule=[dict(start=1,end=3,min_capacity=0,max_capacity=3),dict(start=3,end=5,min_capacity=0,max_capacity=3)])
            lc=[dict(schedule_ordinal=i,values=[0,3]) for i in range(2)];rc=copy.deepcopy(lc)
            x=dict(left=side(a,lc),right=side(b,rc),pair_rules=[pair_rule(0,0,sorted(rng.sample([(0,0),(0,3),(3,0),(3,3)],rng.randint(1,4))))])
            y=actual(CLI,x);self.assertEqual(projection(y),oracle(x));self.assertEqual(y['compatible_pair_count'],sum(oracle(x).values()))
            self.assertEqual(y['coverage'],dict(both_known=3,left_only=1,right_only=1,both_unknown=0))
    def test_no_common_and_no_pairs(self):
        r=dict(window=[0,2],intervals=[],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=0)])
        s=dict(r,schedule=[dict(start=1,end=2,min_capacity=0,max_capacity=0)])
        x=dict(left=side(r,[]),right=side(s,[]),pair_rules=[pair_rule(0,0,[(0,0)])]);y=actual(CLI,x)
        self.assertEqual(y['compatible_pair_count'],1);self.assertIsNone(y['paired_joint'][0]['common_status_durations']);self.assertFalse(y['comparison_available'])
        r=dict(window=[0,1],intervals=[],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=2)])
        a=side(r,[dict(schedule_ordinal=0,values=[0,2])],[dict(kind='budget',ordinals=[0],min_unit_time='0',max_unit_time='0')])
        b=side(r,[dict(schedule_ordinal=0,values=[0,2])],[dict(kind='budget',ordinals=[0],min_unit_time='2',max_unit_time='2')])
        x=dict(left=a,right=b,pair_rules=[pair_rule(0,0,[(0,0),(2,2)])]);y=actual(CLI,x)
        self.assertEqual(y['compatible_pair_count'],0);self.assertEqual(y['paired_joint'],[]);self.assertFalse(y['comparison_available'])
    def test_refusals(self):
        x=fixture()
        for mutate in [lambda z:z['left'].update(run_receipt_sha256='0'*64),lambda z:z['pair_rules'].append(z['pair_rules'][0]),lambda z:z['pair_rules'][0].update(left_ordinal=True),lambda z:z['pair_rules'][0].update(allowed_pairs=[dict(left_capacity=1,right_capacity=0)]),lambda z:z['pair_rules'][0].update(allowed_pairs=[]),lambda z:z['pair_rules'][0].update(allowed_pairs=[dict(left_capacity=0,right_capacity=0)]*2),lambda z:z.update(pair_rules=[])]:
            y=copy.deepcopy(x);mutate(y);r=proc(CLI,y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        r=dict(window=[0,1],intervals=[dict(id='y',start=0,end=1,weight=2)],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=2)])
        y=copy.deepcopy(x);y['right']=side(r,[dict(schedule_ordinal=0,values=[0,2])]);self.assertEqual(proc(CLI,y).returncode,2)
    def test_pair_cap(self):
        r=dict(window=[0,6],intervals=[],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(6)])
        a=side(r,[dict(schedule_ordinal=i,values=[0,1]) for i in range(6)])
        x=dict(left=a,right=copy.deepcopy(a),pair_rules=[pair_rule(0,0,[(0,0),(0,1),(1,0),(1,1)])])
        y=actual(CLI,x);self.assertEqual(y['candidate_pair_count'],4096);self.assertEqual(y['compatible_pair_count'],4096)
        self.assertEqual(sum(p['pair_count'] for p in y['paired_joint']),4096)
    def test_wire_and_large(self):
        q=fixture();b=enc(q);self.assertEqual(proc(CLI,b+b' '*(2097152-len(b))).returncode,0);self.assertEqual(proc(CLI,b+b' '*(2097153-len(b))).returncode,2)
        r=dict(window=[-2147483648,2147483647],intervals=[dict(id='x',start=-2147483648,end=2147483647,weight=2147483647)],schedule=[dict(start=-2147483648,end=2147483647,min_capacity=0,max_capacity=0)])
        a=side(r,[]);q=dict(left=a,right=copy.deepcopy(a),pair_rules=[pair_rule(0,0,[(0,0)])]);y=actual(CLI,q)
        row=y['paired_joint'][0];self.assertEqual(row['common_status_durations']['both_overload'],2**32-1)
        self.assertEqual(row['common_deficits']['left_during_both'],str((2**32-1)*(2**31-1)))
    def test_dependency_gate(self):
        import shutil,tempfile
        q=fixture()
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'portable_lattice'/'l09';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for p in (base/'interval_ledger.py',base/'capacity-envelope'/'envelope.py',base/'coupled-capacity'/'coupled_capacity.py',base/'local-coupled-exposure'/'local_exposure.py',base/'coupled-overload-runs'/'overload_runs.py'):
                b=p.read_bytes();marker=base/'MARKER';p.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()+b)
                r=proc(cli,q);self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()
