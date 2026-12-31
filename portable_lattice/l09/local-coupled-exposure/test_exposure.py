import copy,hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'local_exposure.py'
C=HERE.parent/'coupled-capacity'/'coupled_capacity.py'
A=HERE.parent/'capacity-envelope'/'envelope.py'
METRICS=('overload_duration','deficit_unit_time','unused_unit_time','capacity_unit_time')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def proc(path,v):
    return subprocess.run([sys.executable,'-I','-B',str(path)],input=v if type(v) is bytes else canon(v),capture_output=True)
def actual(path,v):
    r=proc(path,v)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def wrapper(q,nominated):
    return dict(coupled_request=q,coupled_receipt_sha256=sha(actual(C,q)),nominated_ordinals=nominated)
def make(request,choices,rules,nominations):
    units=dict(duration='tick',demand='units')
    q=dict(units=units,request=request,binding_sha256=sha(dict(units=units,request=request)),receipt_sha256=sha(actual(A,request)),choices=choices,rules=rules)
    return wrapper(q,nominations)
def fixture():
    q=json.loads((HERE.parent/'coupled-capacity'/'example.json').read_text()) if (HERE.parent/'coupled-capacity'/'example.json').exists() else dict(binding_sha256='c665fe192a14144177d0075265afa0410a6869f332e0b0c97d981c3f3eba7355',choices=[dict(schedule_ordinal=0,values=[0,8]),dict(schedule_ordinal=1,values=[0,8])],receipt_sha256='0bc8a3514cffe406fc8a4f20e5bf3ffb065cf1958c1207cc0ac69b458426b8db',request=dict(intervals=[dict(end=3,id='load',start=0,weight=4)],schedule=[dict(end=1,max_capacity=8,min_capacity=0,start=0),dict(end=2,max_capacity=8,min_capacity=0,start=1)],window=[0,3]),rules=[dict(kind='budget',max_unit_time='8',min_unit_time='8',ordinals=[0,1])],units=dict(demand='units',duration='hour'))
    return wrapper(q,[0,1])
def oracle(q):
    # Independent tiny integer-unit enumeration, not production event cells or C helpers.
    r=q['request'];s=r['schedule'];choices={c['schedule_ordinal']:c['values'] for c in q['choices']}
    cases=[]
    for v in itertools.product(*[choices.get(i,[p['min_capacity']]) for i,p in enumerate(s)]):
        good=True
        for rule in q['rules']:
            ids=rule['ordinals']
            if rule['kind']=='equal':good &= len(set(v[i] for i in ids))==1
            else:good &= int(rule['min_unit_time'])<=sum(v[i]*(s[i]['end']-s[i]['start']) for i in ids)<=int(rule['max_unit_time'])
        if not good:continue
        local=[];events=[]
        for i,p in enumerate(s):
            loads=[sum(z['weight'] for z in r['intervals'] if z['start']<=t<z['end']) for t in range(p['start'],p['end'])]
            ev=tuple(l>v[i] for l in loads);events.append(ev)
            local.append((sum(ev),sum(max(0,l-v[i]) for l in loads),sum(max(0,v[i]-l) for l in loads),len(loads)*v[i]))
        glob=tuple(sum(m[i] for m in local) for i in range(4)) if s else (None,)*4
        cases.append((local,glob,events))
    return cases
def key(m):return tuple(None if m[k] is None else int(m[k]) for k in METRICS)
class Tests(unittest.TestCase):
    def test_budget_falsifier(self):
        y=actual(CLI,fixture());self.assertEqual(y['feasible_combination_count'],2)
        self.assertEqual(y['possible_union_duration'],2);self.assertEqual(y['global_max_overload_duration'],'1')
        self.assertEqual(y['unknown_duration'],1);self.assertEqual(y['unknown_demand_unit_time'],'4')
        for s in y['spans']:
            self.assertEqual(s['exposure']['guaranteed_duration'],0);self.assertEqual(s['exposure']['possible_only_duration'],1);self.assertEqual(s['exposure']['never_duration'],0)
            self.assertEqual(s['overload_event_count'],1)
        p=y['pair_events'][0];self.assertEqual(p['counts'],dict(both=0,first_only=1,second_only=1,neither=0))
        self.assertEqual(p['classification'],'both_possible_never_joint')
        self.assertEqual(len(y['nominated_support'][0]['joint_local_global']),2)
    def test_infeasible_and_unknown(self):
        x=fixture();q=x['coupled_request'];q['rules'].append(dict(kind='equal',ordinals=[0,1]))
        y=actual(CLI,wrapper(q,[0,1]));self.assertEqual(y['feasible_combination_count'],0);self.assertIsNone(y['possible_union_duration'])
        self.assertTrue(all(s['exposure'] is None for s in y['spans']));self.assertIsNone(y['pair_events'][0]['counts'])
        r=dict(window=[0,3],intervals=[dict(id='x',start=0,end=3,weight=2)],schedule=[])
        y=actual(CLI,make(r,[],[],[]));self.assertEqual(y['unknown_duration'],3);self.assertEqual(y['spans'],[]);self.assertIsNone(y['possible_union_duration']);self.assertIsNone(y['global_max_overload_duration'])
    def test_oracle(self):
        rng=random.Random(95204)
        for n in range(40):
            r=dict(window=[0,7],intervals=[dict(id=str(i),start=i,end=i+2,weight=rng.randrange(5)) for i in range(5)],
                schedule=[dict(start=2*i,end=2*i+2,min_capacity=0,max_capacity=4) for i in range(3)])
            choices=[dict(schedule_ordinal=i,values=sorted(rng.sample(list(range(5)),2))) for i in range(3)]
            target=rng.randrange(25);rules=[dict(kind='budget',ordinals=[0,1,2],min_unit_time=str(target),max_unit_time=str(target+3))]
            x=make(r,choices,rules,[0,1,2]);cases=oracle(x['coupled_request']);y=actual(CLI,x)
            self.assertEqual(y['feasible_combination_count'],len(cases))
            for s in y['spans']:
                i=s['schedule_ordinal']
                if not cases:self.assertIsNone(s['exposure']);continue
                ms=[c[0][i] for c in cases];es=[c[2][i] for c in cases]
                guar=sum(all(e[t] for e in es) for t in range(len(es[0])));poss=sum(any(e[t] for e in es) for t in range(len(es[0])))
                self.assertEqual(s['exposure'],dict(guaranteed_duration=guar,possible_only_duration=poss-guar,never_duration=len(es[0])-poss,possible_duration=poss))
                self.assertEqual(s['overload_event_count'],sum(m[0]>0 for m in ms))
                self.assertEqual(s['metric_bounds'],{k:dict(min=str(min(m[j] for m in ms)),max=str(max(m[j] for m in ms))) for j,k in enumerate(METRICS)})
            for p in y['pair_events']:
                i,j=p['ordinals']
                if not cases:self.assertIsNone(p['counts']);continue
                pairs=[(c[0][i][0]>0,c[0][j][0]>0) for c in cases]
                self.assertEqual(p['counts'],dict(both=pairs.count((True,True)),first_only=pairs.count((True,False)),second_only=pairs.count((False,True)),neither=pairs.count((False,False))))
            for p in y['nominated_support']:
                i=p['schedule_ordinal'];exp={}
                for l,g,_ in cases:exp[(l[i],g)]=exp.get((l[i],g),0)+1
                got={(key(t['local_metrics']),key(t['global_metrics'])):t['combination_count'] for t in p['joint_local_global']}
                self.assertEqual(got,exp)
    def test_refusals(self):
        x=fixture()
        for mutate in [lambda q:q.update(coupled_receipt_sha256='0'*64),lambda q:q.update(nominated_ordinals=[0,0]),lambda q:q.update(nominated_ordinals=[2]),lambda q:q.update(nominated_ordinals=[True]),lambda q:q['coupled_request'].update(receipt_sha256='0'*64),lambda q:q['coupled_request']['request']['intervals'][0].update(weight=5)]:
            y=copy.deepcopy(x);mutate(y);r=proc(CLI,y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in (b'{"x":1,"x":2}',b'\xff',b'[]',b' '*524289):self.assertEqual(proc(CLI,b).returncode,2)
    def test_order(self):
        x=fixture();y=copy.deepcopy(x);y['nominated_ordinals'].reverse()
        self.assertEqual(proc(CLI,x).stdout,proc(CLI,y).stdout)
    def test_fixed_equality_and_zero(self):
        r=dict(window=[0,4],intervals=[dict(id='x',start=0,end=4,weight=2)],schedule=[dict(start=0,end=1,min_capacity=2,max_capacity=2),dict(start=1,end=4,min_capacity=0,max_capacity=3)])
        x=make(r,[dict(schedule_ordinal=1,values=[0,2,3])],[],[0,1]);y=actual(CLI,x)
        self.assertEqual(y['spans'][0]['exposure']['never_duration'],1)
        self.assertEqual(y['spans'][1]['exposure']['possible_duration'],3);self.assertEqual(y['spans'][1]['overload_event_count'],1)
        self.assertEqual(y['pair_events'][0]['counts']['both'],0)
        r=dict(window=[1,1],intervals=[],schedule=[]);y=actual(CLI,make(r,[],[],[]));self.assertEqual(y['known_duration'],0)
    def test_caps(self):
        r=dict(window=[0,8],intervals=[dict(id='x',start=0,end=8,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1 if i<6 else 0) for i in range(8)])
        x=make(r,[dict(schedule_ordinal=i,values=[0,1]) for i in range(6)],[],list(range(8)));y=actual(CLI,x);self.assertEqual(y['feasible_combination_count'],64);self.assertEqual(len(y['pair_events']),28)
        r=dict(window=[0,9],intervals=[],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=0) for i in range(9)])
        x=make(r,[],[],list(range(9)));self.assertEqual(proc(CLI,x).returncode,2)
        r=dict(window=[-2147483648,2147483647],intervals=[dict(id='huge',start=-2147483648,end=2147483647,weight=2147483647)],schedule=[dict(start=-2147483648,end=2147483647,min_capacity=0,max_capacity=0)])
        y=actual(CLI,make(r,[],[],[0]));self.assertEqual(y['spans'][0]['metric_bounds']['deficit_unit_time']['max'],str((2**32-1)*(2**31-1)))
        b=canon(fixture());self.assertEqual(proc(CLI,b+b' '*(524288-len(b))).returncode,0);self.assertEqual(proc(CLI,b+b' '*(524289-len(b))).returncode,2)
    def test_dependency_gate(self):
        import shutil,tempfile
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'l09';shutil.copytree(HERE.parent,base);cli=base/HERE.name/CLI.name
            for target in (base/'interval_ledger.py',base/'capacity-envelope'/'envelope.py',base/'coupled-capacity'/'coupled_capacity.py'):
                b=target.read_bytes();marker=base/'MARKER'
                target.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('unsafe')\n").encode()+b)
                r=proc(cli,fixture());self.assertEqual(r.returncode,2);self.assertFalse(marker.exists());self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr)
                target.write_bytes(b)
if __name__=='__main__':unittest.main()
