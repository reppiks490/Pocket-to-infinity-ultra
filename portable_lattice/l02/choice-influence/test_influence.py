import copy,hashlib,itertools,json,os,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('choice_influence.py')
D=ROOT/'portable_lattice/l02/constraint-cores/constraint_cores.py'
C=ROOT/'portable_lattice/l02/conflict-feasibility/conflict_feasibility.py'
A=ROOT/'portable_lattice/l02/three-way/three_way.py'
SIDES=('base','left','right')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode()).hexdigest()
def run(path,v):
    flags=['-B'] if path==A else ['-I','-B']
    env=dict(os.environ,PYTHONPATH=str(ROOT)) if path==A else None
    return subprocess.run([sys.executable,*flags,str(path)],input=v if isinstance(v,bytes) else cj(v).encode(),capture_output=True,timeout=60,env=env)
def get(path,v):
    p=run(path,v);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr);return json.loads(p.stdout)
def bound(s,cs,cap=False):
    a=get(A,s)
    q=dict(s,snapshot_sha256={k:sha(sorted(s[k],key=cj)) for k in SIDES},receipt_sha256=sha(a),constraints=cs)
    q['feasibility_sha256']='0'*64 if cap else sha(get(C,q))
    return dict(q,cores_sha256='0'*64 if cap else sha(get(D,q)))
def row(lo,hi):return dict(metric='row_count',min=lo,max=hi)
def fld(field,lo,hi,metric='field_present',kind=None):
    d=dict(metric=metric,field=field,min=lo,max=hi)
    if kind is not None:d['kind']=kind
    return d
def sample():
    return dict(base=[{'id':1,'flag':1},{'id':True,'flag':True}],left=[{'id':1,'aux':1},{'id':True,'aux':1}],right=[{'id':1,'tag':'r'},{'id':True,'tag':'r'}],key_fields=['id'])
def oracle(q):
    keys=q['key_fields'];by=[]
    for side in SIDES:
        d={}
        for r in q[side]:d.setdefault(cj([r[k] for k in keys]),[]).append(cj(r))
        by.append({k:sorted(v) for k,v in d.items()})
    fixed=[];groups=[]
    for k in sorted(set().union(*(set(x) for x in by))):
        b,l,r=[x.get(k,[]) for x in by]
        if b==l==r:fixed+=b
        elif l==r:fixed+=l
        elif b==l:fixed+=r
        elif b==r:fixed+=l
        else:groups.append((sha(json.loads(k)),[b,l,r]))
    n=len(groups);cs=q['constraints'];states=[]
    kind={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    for combo in itertools.product(range(3),repeat=n):
        rr=[json.loads(t) for t in fixed+sum([g[1][c] for g,c in zip(groups,combo)],[])]
        vals=[]
        for c in cs:
            key=c.get('field')
            if c['metric']=='row_count':v=len(rr)
            elif c['metric']=='field_present':v=sum(key in x for x in rr)
            elif c['metric']=='field_nonnull':v=sum(key in x and x[key] is not None for x in rr)
            else:v=sum(key in x and kind[type(x[key])]==c['kind'] for x in rr)
            vals.append(v)
        if all(c['min']<=v<=c['max'] for c,v in zip(cs,vals)):states.append((combo,vals))
    return [x[0] for x in groups],states
class Influence(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing group-choice influence receipt')
        x=json.loads(p.stdout);keys,states=oracle(q);n=len(keys)
        self.assertEqual(x['conflict_group_count'],n);self.assertEqual(x['choice_combination_count'],3**n);self.assertEqual(x['satisfying_combination_count'],len(states))
        self.assertEqual(x['cores_sha256'],q['cores_sha256']);self.assertEqual(x['classification'],'feasible' if states else 'infeasible')
        self.assertEqual([g['key_sha256'] for g in x['groups']],keys)
        for i,g in enumerate(x['groups']):
            for side,bits in zip(SIDES,range(3)):
                vv=[v for c,v in states if c[i]==bits];actual=g['sides'][side]
                self.assertEqual(actual['satisfying_combination_count'],len(vv))
                expected=[dict(min=min(t[j] for t in vv),max=max(t[j] for t in vv)) for j in range(len(q['constraints']))] if vv else None
                self.assertEqual(actual['conditional_metric_bounds'],expected)
        self.assertEqual(len(x['group_pairs']),n*(n-1)//2)
        for (i,j),p in zip(itertools.combinations(range(n),2),x['group_pairs']):
            self.assertEqual(p['first_key_sha256'],keys[i]);self.assertEqual(p['second_key_sha256'],keys[j])
            want=[[sum(c[i]==a and c[j]==b for c,v in states) for b in range(3)] for a in range(3)]
            self.assertEqual(p['globally_feasible_pair_counts'],want)
            self.assertEqual(sum(map(sum,want)),len(states))
        self.assertNotIn('choices',x);self.assertNotIn('merged_rows',x)
        return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_each_side_possible_pair_impossible(self):
        q=bound(sample(),[fld('flag',1,1),fld('aux',0,2),row(2,2)])
        x=self.check(q);self.assertTrue(all(v['satisfying_combination_count']>0 for g in x['groups'] for v in g['sides'].values()))
        self.assertEqual(x['group_pairs'][0]['globally_feasible_pair_counts'],[[0,1,1],[1,0,0],[1,0,0]])
        self.assertEqual(x['groups'][0]['sides']['base']['conditional_metric_bounds'][1],dict(min=0,max=1))
    def test_globally_infeasible(self):
        x=self.check(bound(sample(),[fld('flag',3,3)]));self.assertEqual(x['satisfying_combination_count'],0)
    def test_no_conflicts(self):
        s=sample();s['left']=copy.deepcopy(s['base']);s['right']=copy.deepcopy(s['base']);x=self.check(bound(s,[row(2,2)]));self.assertEqual(x['groups'],[])
    def test_empty(self):self.check(bound(dict(base=[],left=[],right=[],key_fields=['id']),[row(0,0)]))
    def test_typed_duplicate_group_and_signed_zero(self):
        s=dict(base=[{'id':1,'v':False}]*2+[{'id':True,'v':None},{'id':-0.0,'v':1}],left=[{'id':1,'v':1},{'id':True,'v':False},{'id':-0.0,'v':1.0}],right=[{'id':1,'v':1.0},{'id':True},{'id':-0.0,'v':'1'}],key_fields=['id'])
        self.check(bound(s,[row(2,4),fld('v',1,3,'field_nonnull'),fld('v',0,2,'field_type_count','integer')]))
    def test_exact_four_groups(self):
        s=dict(zip(SIDES,[[{'id':i,'v':v} for i in range(4)] for v in (0,1,2)]),key_fields=['id']);x=self.check(bound(s,[row(4,4)]));self.assertEqual(x['choice_combination_count'],81)
        s=dict(zip(SIDES,[[{'id':i,'v':v} for i in range(5)] for v in (0,1,2)]),key_fields=['id']);self.bad(bound(s,[row(0,5)],True))
    def test_exact_eight_constraints(self):
        cs=[row(i,2) for i in range(3)]+[fld('flag',i,2) for i in range(3)]+[fld('aux',i,2) for i in range(2)]
        self.check(bound(sample(),cs))
    def test_stale_receipts_and_snapshots(self):
        q=bound(sample(),[row(2,2)])
        for k in ('receipt_sha256','feasibility_sha256','cores_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['snapshot_sha256']['base']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['base'][0]['flag']=2;self.bad(x)
        x=copy.deepcopy(q);x['extra']=True;self.bad(x)
    def test_invalid_constraints(self):
        q=bound(sample(),[row(2,2)])
        for cs in ([],[row(0,2)]*9,[row(0,2)]*2,[row(True,2)],[row(3,2)]):
            x=copy.deepcopy(q);x['constraints']=cs;self.bad(x)
    def test_wire(self):
        b=cj(bound(sample(),[row(2,2)])).encode();self.assertEqual(run(CLI,b+b' '*(524288-len(b))).returncode,0);self.bad(b+b' '*(524289-len(b)))
        for b in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(b)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(24):
            s=dict(zip(SIDES,[[{'id':k,'v':rng.choice([None,False,1,1.0,'1',-0.0,0.0])} for k in (1,True,'1',1.0) for _ in range(rng.randrange(3))] for ss in SIDES]),key_fields=['id'])
            self.check(bound(s,[row(0,rng.randrange(6)),fld('v',0,3,'field_type_count','integer'),fld('v',0,3,'field_nonnull')]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l02e-test-') as d:
            t=Path(d);paths=[CLI,D,C,A,ROOT/'portable_lattice/l02/resolution-preview/resolution_preview.py',ROOT/'portable_lattice/l02/replay/replay_delta.py',ROOT/'portable_lattice/l02/multiset_delta.py']
            for p in paths:
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/D.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),bound(sample(),[row(2,2)]));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
