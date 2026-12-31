import copy,hashlib,itertools,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent;F=P.parent/'paired-coupled-overload'/'paired_overload.py';G=P/'conditioned_support.py'
E=P.parent/'coupled-overload-runs'/'overload_runs.py';D=P.parent/'local-coupled-exposure'/'local_exposure.py';C=P.parent/'coupled-capacity'/'coupled_capacity.py';A=P.parent/'capacity-envelope'/'envelope.py'
S=('both_overload','left_only','right_only','neither_overload')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def run(p,q,ok=True):
    v=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=40)
    if ok:
        assert v.returncode==0,v.stderr;return json.loads(v.stdout)
    assert v.returncode==2 and not v.stdout,(v.returncode,v.stderr)
def side(req,choices,rules=[]):
    u=dict(demand='load',duration='unit');c=dict(units=u,request=req,binding_sha256=sha(dict(units=u,request=req)),receipt_sha256=sha(run(A,req)),choices=choices,rules=rules)
    d=dict(coupled_request=c,coupled_receipt_sha256=sha(run(C,c)),nominated_ordinals=[])
    e=dict(local_request=d,local_receipt_sha256=sha(run(D,d)))
    return dict(run_request=e,run_receipt_sha256=sha(run(E,e)))
def link(i,j,vals):return dict(left_ordinal=i,right_ordinal=j,allowed_pairs=[dict(left_capacity=x,right_capacity=y) for x,y in vals])
def condition(lo=0,hi=100):
    return dict(left_common_deficit_min=str(lo),left_common_deficit_max=str(hi),right_common_deficit_min='0',right_common_deficit_max='100',both_overload_duration_min='0',both_overload_duration_max='100')
def request(f,c,spans):
    return dict(paired_request=f,paired_receipt_sha256=sha(run(F,f)),condition=c,subintervals=[dict(id=str(i),start=a,end=b) for i,(a,b) in enumerate(spans)])
def fixture(two=True):
    n=2 if two else 1
    q=dict(window=[0,n],intervals=[dict(id='a',start=0,end=n,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=2) for i in range(n)])
    ch=[dict(schedule_ordinal=i,values=[0,2]) for i in range(n)]
    rules=[dict(kind='budget',ordinals=[0,1],min_unit_time='2',max_unit_time='2')] if two else []
    a=side(q,ch,rules)
    return dict(left=a,right=copy.deepcopy(a),pair_rules=[link(i,i,[(0,0),(2,2)]) for i in range(n)])
def dense(side):
    c=side['run_request']['local_request']['coupled_request'];q=c['request'];s=q['schedule'];domains={r['schedule_ordinal']:r['values'] for r in c['choices']}
    out=[]
    for v in itertools.product(*(domains.get(i,[r['min_capacity']]) for i,r in enumerate(s))):
        if any((len({v[i] for i in r['ordinals']})>1 if r['kind']=='equal' else not int(r['min_unit_time'])<=sum(v[i]*(s[i]['end']-s[i]['start']) for i in r['ordinals'])<=int(r['max_unit_time'])) for r in c['rules']):continue
        a=[]
        for t in range(*q['window']):
            cap=next((v[i] for i,r in enumerate(s) if r['start']<=t<r['end']),None)
            load=sum(r['weight'] for r in q['intervals'] if r['start']<=t<r['end']);a.append(None if cap is None else max(0,load-cap))
        out.append((v,a))
    return out
def oracle(q,y):
    f=q['paired_request'];c=q['condition'];pairs=[];qualified=[]
    for lv,l in dense(f['left']):
        for rv,r in dense(f['right']):
            if any((lv[p['left_ordinal']],rv[p['right_ordinal']]) not in {(z['left_capacity'],z['right_capacity']) for z in p['allowed_pairs']} for p in f['pair_rules']):continue
            pairs.append((l,r));com=[(a,b) for a,b in zip(l,r) if a is not None and b is not None]
            if not com:continue
            vals=(sum(a for a,b in com),sum(b for a,b in com),sum(bool(a and b) for a,b in com))
            if all(int(c[k+'_min'])<=v<=int(c[k+'_max']) for k,v in zip(('left_common_deficit','right_common_deficit','both_overload_duration'),vals)):qualified.append((l,r))
    assert y['compatible_pair_count']==len(pairs) and y['qualified_pair_count']==len(qualified)
    lo=f['left']['run_request']['local_request']['coupled_request']['request']['window'][0]
    for span in y['subintervals']:
        for group,pop in [('unconditioned',pairs),('conditioned',qualified)]:
            want=Counter()
            for l,r in pop:
                ds=[0]*4;dfs=[0]*4
                for t in range(span['start'],span['end']):
                    a,b=l[t-lo],r[t-lo]
                    if a is None or b is None:continue
                    j=0 if a and b else 1 if a else 2 if b else 3
                    ds[j]+=1;dfs[0]+=a;dfs[1]+=b
                    if j==0:dfs[2]+=a;dfs[3]+=b
                want[(tuple(ds),tuple(dfs)) if sum(ds) else (None,None)]+=1
            got=Counter()
            for z in span[group+'_distribution']:
                d=z['status_durations'];f=z['respective_deficits']
                got[(tuple(d[k] for k in S),tuple(int(f[k]) for k in ('left','right','left_during_both','right_during_both'))) if d is not None else (None,None)]+=z['pair_count']
            assert want==got,(want,got)
        for cell in span['cells']:
            for t in range(cell['start'],cell['end']):
                for key,pop in [('unconditioned',pairs),('conditioned',qualified)]:
                    counts=dict.fromkeys(S,0);known=0
                    for l,r in pop:
                        a,b=l[t-lo],r[t-lo]
                        if a is None or b is None:continue
                        counts[S[0 if a and b else 1 if a else 2 if b else 3]]+=1;known+=1
                    assert cell[key]['state_counts']==counts
class Tests(unittest.TestCase):
    def test_equal_global_different_local(self):
        q=request(fixture(),condition(1,1),[(0,1),(1,2)]);y=run(G,q);oracle(q,y)
        self.assertEqual(y['qualified_pair_count'],2)
        for s in y['subintervals']:
            self.assertEqual(s['cells'][0]['conditioned']['state_counts']['both_overload'],1)
            self.assertEqual(s['cells'][0]['conditioned']['state_counts']['neither_overload'],1)
    def test_filter(self):
        f=fixture(False)
        for lo,expected in [(0,'neither_overload'),(1,'both_overload')]:
            q=request(f,condition(lo,lo),[(0,1)]);y=run(G,q);oracle(q,y)
            self.assertEqual(y['qualified_pair_count'],1)
            self.assertEqual(y['subintervals'][0]['cells'][0]['conditioned']['state_counts'][expected],1)
        q=request(f,condition(2,2),[(0,1)])
        self.assertEqual(run(G,q)['availability'],'no_qualified_pairs')
    def test_unknown_and_no_pair(self):
        a=dict(window=[0,2],intervals=[],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=0)])
        b=dict(a,schedule=[dict(start=1,end=2,min_capacity=0,max_capacity=0)])
        f=dict(left=side(a,[]),right=side(b,[]),pair_rules=[link(0,0,[(0,0)])])
        q=request(f,condition(),[(0,2)]);r=run(G,q);self.assertEqual(r['availability'],'no_common_known_coverage');oracle(q,r)
        a=dict(window=[0,1],intervals=[],schedule=[dict(start=0,end=1,min_capacity=0,max_capacity=2)])
        ch=[dict(schedule_ordinal=0,values=[0,2])]
        f=dict(left=side(a,ch,[dict(kind='budget',ordinals=[0],min_unit_time='0',max_unit_time='0')]),right=side(a,ch,[dict(kind='budget',ordinals=[0],min_unit_time='2',max_unit_time='2')]),pair_rules=[link(0,0,[(0,0),(2,2)])])
        self.assertEqual(run(G,request(f,condition(),[(0,1)]))['availability'],'no_compatible_pairs')
    def test_seeded(self):
        rng=random.Random(109)
        for _ in range(8):
            w=rng.randrange(4);base=dict(window=[0,4],intervals=[dict(id='a',start=0,end=4,weight=w)])
            a=dict(base,schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=3),dict(start=3,end=4,min_capacity=0,max_capacity=3)])
            b=dict(base,schedule=[dict(start=1,end=3,min_capacity=0,max_capacity=3),dict(start=3,end=4,min_capacity=0,max_capacity=3)])
            ch=[dict(schedule_ordinal=i,values=[0,3]) for i in range(2)]
            f=dict(left=side(a,ch),right=side(b,ch),pair_rules=[link(0,0,sorted(rng.sample([(0,0),(0,3),(3,0),(3,3)],rng.randint(1,4))))])
            q=request(f,condition(0,rng.randrange(8)),[(0,2),(3,4)]);oracle(q,run(G,q))
    def test_refusal(self):
        q=request(fixture(False),condition(),[(0,1)])
        for action in [lambda x:x.update(paired_receipt_sha256='0'*64),lambda x:x['condition'].update(left_common_deficit_min='-1'),lambda x:x['condition'].update(left_common_deficit_max='00'),lambda x:x['subintervals'].append(x['subintervals'][0]),lambda x:x['subintervals'][0].update(start=True),lambda x:x['subintervals'][0].update(end=2)]:
            v=copy.deepcopy(q);action(v);run(G,v,False)
        for v in (b'{"x":1,"x":2}',b'\xff',b' '*(3*1024*1024+1)):run(G,v,False)
    def test_pair_limit(self):
        a=dict(window=[0,6],intervals=[],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(6)])
        ch=[dict(schedule_ordinal=i,values=[0,1]) for i in range(6)]
        z=side(a,ch)
        f=dict(left=z,right=copy.deepcopy(z),pair_rules=[link(0,0,[(0,0),(0,1),(1,0),(1,1)])])
        r=run(G,request(f,condition(),[(0,6)]))
        self.assertEqual(r['qualified_pair_count'],4096)
    def test_exact_large(self):
        lo,hi=-2147483648,2147483647;w=2147483647;n=(hi-lo)*w
        a=dict(window=[lo,hi],intervals=[dict(id='x',start=lo,end=hi,weight=w)],schedule=[dict(start=lo,end=hi,min_capacity=0,max_capacity=0)])
        z=side(a,[]);f=dict(left=z,right=copy.deepcopy(z),pair_rules=[link(0,0,[(0,0)])])
        c=dict(left_common_deficit_min=str(n),left_common_deficit_max=str(n),right_common_deficit_min=str(n),right_common_deficit_max=str(n),both_overload_duration_min=str(hi-lo),both_overload_duration_max=str(hi-lo))
        y=run(G,request(f,c,[(lo,hi)]))
        self.assertEqual(y['qualified_pair_count'],1)
        self.assertEqual(y['subintervals'][0]['conditioned_distribution'][0]['respective_deficits']['left'],str(n))
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l09';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'paired-coupled-overload'/'paired_overload.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/G.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
