import copy,hashlib,itertools,json,os,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('constraint_cores.py')
C=ROOT/'portable_lattice/l02/conflict-feasibility/conflict_feasibility.py'
A=ROOT/'portable_lattice/l02/three-way/three_way.py'
SIDES=('base','left','right')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode()).hexdigest()
def run(path,value):
    flags=['-B'] if path==A else ['-I','-B']
    env=dict(os.environ,PYTHONPATH=str(ROOT)) if path==A else None
    return subprocess.run([sys.executable,*flags,str(path)],input=value if isinstance(value,bytes) else cj(value).encode(),capture_output=True,timeout=60,env=env)
def get(path,value):
    p=run(path,value)
    assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return json.loads(p.stdout)
def bound(s,cs,cap=False):
    a=get(A,s)
    q=dict(s,snapshot_sha256={k:sha(sorted(s[k],key=cj)) for k in SIDES},receipt_sha256=sha(a),constraints=cs)
    return dict(q,feasibility_sha256='0'*64 if cap else sha(get(C,q)))
def r(lo,hi):return dict(metric='row_count',min=lo,max=hi)
def f(field,lo,hi,metric='field_present',kind=None):
    d=dict(metric=metric,field=field,min=lo,max=hi)
    if kind is not None:d['kind']=kind
    return d
def sample():
    return dict(base=[{'id':1,'y':True},{'id':'stable'}],left=[{'id':1,'x':1},{'id':'stable'}],right=[{'id':1,'z':1},{'id':'stable'}],key_fields=['id'])
def oracle(q):
    keys=q['key_fields']; ss=[{} for _ in SIDES]
    for groups,s in zip(ss,SIDES):
        for row in q[s]:groups.setdefault(cj([row[k] for k in keys]),[]).append(cj(row))
        for v in groups.values():v.sort()
    fixed=[];alts=[]
    for key in sorted(set().union(*(set(x) for x in ss))):
        b,l,r=[g.get(key,[]) for g in ss]
        if b==l==r:fixed+=b
        elif l==r:fixed+=l
        elif l==b:fixed+=r
        elif r==b:fixed+=l
        else:alts.append([b,l,r])
    cs=q['constraints']; typed={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    rows=[]
    for selected in itertools.product(*alts):
        merged=[json.loads(tok) for tok in fixed+sum(selected,[])]
        truth=[]
        for c in cs:
            key=c.get('field')
            if c['metric']=='row_count':n=len(merged)
            elif c['metric']=='field_present':n=sum(key in x for x in merged)
            elif c['metric']=='field_nonnull':n=sum(key in x and x[key] is not None for x in merged)
            else:n=sum(key in x and typed[type(x[key])]==c['kind'] for x in merged)
            truth.append(c['min']<=n<=c['max'])
        rows.append(truth)
    counts={}
    for n in range(len(cs)+1):
        for choice in itertools.combinations(range(len(cs)),n):counts[choice]=sum(all(row[i] for i in choice) for row in rows)
    mins=[s for s,v in counts.items() if v==0 and all(counts[s[:k]+s[k+1:]]>0 for k in range(len(s)))]
    maxs=[s for s,v in counts.items() if v>0 and all(counts[tuple(sorted(s+(i,)))]==0 for i in range(len(cs)) if i not in s)]
    return len(alts),counts,mins,maxs
class Cores(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr)
        self.assertTrue(p.stdout,'missing constraint diagnostic receipt');out=json.loads(p.stdout);n,counts,mins,maxs=oracle(q)
        self.assertEqual(out['conflict_group_count'],n);self.assertEqual(out['choice_combination_count'],3**n)
        self.assertEqual({tuple(x['constraint_ordinals']):x['satisfying_combination_count'] for x in out['subset_counts']},counts)
        self.assertEqual([tuple(x['constraint_ordinals']) for x in out['minimal_infeasible_sets']],mins)
        self.assertEqual([tuple(x['constraint_ordinals']) for x in out['maximal_feasible_sets']],maxs)
        for x in out['minimal_infeasible_sets']:
            s=tuple(x['constraint_ordinals']);self.assertEqual(x['proper_neighbor_counts'],[dict(constraint_ordinals=list(s[:k]+s[k+1:]),satisfying_combination_count=counts[s[:k]+s[k+1:]]) for k in range(len(s))])
        self.assertEqual(out['satisfying_combination_count'],counts[tuple(range(len(q['constraints'])))])
        self.assertEqual(out['feasibility_sha256'],q['feasibility_sha256'])
        self.assertNotIn('choices',out);self.assertNotIn('hypothetical_witness',out)
        return out
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_redundancy_and_joint_failure(self):
        q=bound(sample(),[f('x',1,1),f('y',1,1),r(2,2)])
        x=self.check(q);self.assertEqual([a['constraint_ordinals'] for a in x['minimal_infeasible_sets']],[[0,1]])
    def test_three_pairwise_minimal_cores(self):
        q=bound(sample(),[f('x',1,1),f('y',1,1),f('z',1,1),r(2,2)])
        x=self.check(q);self.assertEqual([a['constraint_ordinals'] for a in x['minimal_infeasible_sets']],[[0,1],[0,2],[1,2]])
    def test_singleton_impossible(self):
        x=self.check(bound(sample(),[r(3,3),f('x',0,1)]));self.assertEqual([a['constraint_ordinals'] for a in x['minimal_infeasible_sets']],[[0]])
    def test_all_feasible(self):
        x=self.check(bound(sample(),[f('x',1,1),r(2,2)]));self.assertEqual(x['minimal_infeasible_sets'],[]);self.assertEqual(x['classification'],'feasible')
    def test_no_conflicts(self):
        s=sample();s['left']=copy.deepcopy(s['base']);s['right']=copy.deepcopy(s['base']);self.check(bound(s,[f('x',1,1),r(2,2)]))
    def test_empty_snapshot(self):
        self.check(bound(dict(base=[],left=[],right=[],key_fields=['id']),[r(0,0)]))
    def test_typed_duplicates(self):
        s=dict(base=[{'id':1,'v':False}]*2+[{'id':True,'v':None},{'id':-0.0,'v':0}],left=[{'id':1,'v':1},{'id':True,'v':False},{'id':-0.0,'v':0}],right=[{'id':1,'v':1.0},{'id':True},{'id':-0.0,'v':0}],key_fields=['id'])
        self.check(bound(s,[f('v',1,1,'field_type_count','integer'),f('v',1,2,'field_type_count','boolean'),f('v',1,2,'field_nonnull'),r(3,4)]))
    def test_exact_four_conflicts_and_eight_constraints(self):
        s=dict(zip(SIDES,[[{'id':i,'v':v} for i in range(4)] for v in (0,1,2)]),key_fields=['id'])
        cs=[r(i,4) for i in range(5)]+[f('v',i,4) for i in range(3)]
        x=self.check(bound(s,cs));self.assertEqual(len(x['subset_counts']),256);self.assertEqual(x['choice_combination_count'],81)
        s=dict(zip(SIDES,[[{'id':i,'v':v} for i in range(5)] for v in (0,1,2)]),key_fields=['id']);self.bad(bound(s,[r(0,5)],True))
    def test_stale_and_extra(self):
        q=bound(sample(),[r(2,2)])
        for k in ('receipt_sha256','feasibility_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['snapshot_sha256']['base']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['constraints'][0]['min']=1;self.bad(x)
        x=copy.deepcopy(q);x['extra']=True;self.bad(x)
    def test_invalid_constraints(self):
        q=bound(sample(),[r(2,2)])
        for cs in ([],[r(2,2)]*9,[r(2,2)]*2,[r(True,2)],[r(3,2)],[f('x',0,2,'field_type_count','any')]):
            x=copy.deepcopy(q);x['constraints']=cs;self.bad(x)
    def test_wire(self):
        raw=cj(bound(sample(),[r(2,2)])).encode();self.check(json.loads(raw));self.assertEqual(run(CLI,raw+b' '*(524288-len(raw))).returncode,0);self.bad(raw+b' '*(524289-len(raw)))
        for x in (b'[]',b'\xff',b'{"a":1,"a":2}',b'{"a":NaN}'):self.bad(x)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(24):
            s=dict(zip(SIDES,[[{'id':k,'v':rng.choice([None,False,1,1.0,'1',-0.0,0.0])} for k in (1,True,'1',1.0) for _ in range(rng.randrange(3))] for s in SIDES]),key_fields=['id'])
            self.check(bound(s,[r(0,rng.randrange(6)),f('v',1,3,'field_type_count','integer'),f('v',0,3,'field_nonnull')]))
    def test_dependency_guard(self):
        q=bound(sample(),[r(2,2)])
        with tempfile.TemporaryDirectory(prefix='l02d-test-') as d:
            t=Path(d)
            for p in [CLI,C,A,ROOT/'portable_lattice/l02/resolution-preview/resolution_preview.py',ROOT/'portable_lattice/l02/replay/replay_delta.py',ROOT/'portable_lattice/l02/multiset_delta.py']:
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/C.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            out=run(t/CLI.relative_to(ROOT),q);self.assertEqual(out.returncode,2);self.assertFalse(out.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
