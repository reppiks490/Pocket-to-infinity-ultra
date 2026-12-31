import copy,hashlib,itertools,json,os,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('partial_choice_obstruction.py')
E=ROOT/'portable_lattice/l02/choice-influence/choice_influence.py'
D=ROOT/'portable_lattice/l02/constraint-cores/constraint_cores.py'
C=ROOT/'portable_lattice/l02/conflict-feasibility/conflict_feasibility.py'
A=ROOT/'portable_lattice/l02/three-way/three_way.py'
SIDES=('base','left','right')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode()).hexdigest()
def run(path,v):
    flags=['-B'] if path==A else ['-I','-B'];env=dict(os.environ,PYTHONPATH=str(ROOT)) if path==A else None
    return subprocess.run([sys.executable,*flags,str(path)],input=v if isinstance(v,bytes) else cj(v).encode(),capture_output=True,timeout=60,env=env)
def get(path,v):
    p=run(path,v);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr);return json.loads(p.stdout)
def row(lo,hi):return dict(metric='row_count',min=lo,max=hi)
def field(name,lo,hi,metric='field_present',kind=None):
    d=dict(metric=metric,field=name,min=lo,max=hi)
    if kind is not None:d['kind']=kind
    return d
def sample(n=3):
    keys=[1,True,'1',1.0][:n]
    return dict(base=[{'id':i,'flag':True} for i in keys],left=[{'id':i,'tag':'L'} for i in keys],right=[{'id':i,'tag':'R'} for i in keys],key_fields=['id'])
def bound(s,cs,nominated=None,cap=False):
    a=get(A,s)
    q=dict(s,snapshot_sha256={k:sha(sorted(s[k],key=cj)) for k in SIDES},receipt_sha256=sha(a),constraints=cs)
    q['feasibility_sha256']='0'*64 if cap else sha(get(C,q))
    q['cores_sha256']='0'*64 if cap else sha(get(D,q))
    e=None if cap else get(E,q)
    groups=[] if cap else e['groups']
    notes=[] if nominated is None else [dict(key_sha256=groups[i]['key_sha256'],group_sha256=groups[i]['group_sha256'],choice=side) for i,side in nominated]
    return dict(q,influence_sha256='0'*64 if cap else sha(e),nominations=notes)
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
    n=len(groups);cs=q['constraints'];good=[]
    kind={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    for combo in itertools.product(range(3),repeat=n):
        rows=[json.loads(t) for t in fixed+sum([g[1][c] for g,c in zip(groups,combo)],[])]
        vals=[]
        for c in cs:
            key=c.get('field')
            if c['metric']=='row_count':v=len(rows)
            elif c['metric']=='field_present':v=sum(key in x for x in rows)
            elif c['metric']=='field_nonnull':v=sum(key in x and x[key] is not None for x in rows)
            else:v=sum(key in x and kind[type(x[key])]==c['kind'] for x in rows)
            vals.append(v)
        if all(c['min']<=v<=c['max'] for c,v in zip(cs,vals)):good.append(combo)
    nominations=[([g[0] for g in groups].index(d['key_sha256']),SIDES.index(d['choice'])) for d in q['nominations']]
    counts={}
    for k in range(len(nominations)+1):
        for sub in itertools.combinations(range(len(nominations)),k):
            counts[sub]=sum(all(combo[nominations[i][0]]==nominations[i][1] for i in sub) for combo in good)
    cores=[s for s,v in counts.items() if not v and all(counts[s[:i]+s[i+1:]]>0 for i in range(len(s)))]
    return n,good,counts,cores
class Obstruction(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing partial-choice obstruction receipt')
        x=json.loads(p.stdout);n,good,counts,cores=oracle(q)
        self.assertEqual(x['conflict_group_count'],n);self.assertEqual(x['choice_combination_count'],3**n)
        self.assertEqual(x['globally_feasible_combination_count'],len(good))
        self.assertEqual({tuple(r['nomination_ordinals']):r['satisfying_combination_count'] for r in x['subset_counts']},counts)
        self.assertEqual([tuple(r['nomination_ordinals']) for r in x['minimal_infeasible_nomination_sets']],cores)
        for r in x['minimal_infeasible_nomination_sets']:
            s=tuple(r['nomination_ordinals'])
            self.assertEqual(r['proper_neighbor_counts'],[dict(nomination_ordinals=list(s[:i]+s[i+1:]),satisfying_combination_count=counts[s[:i]+s[i+1:]]) for i in range(len(s))])
        self.assertEqual(x['influence_sha256'],q['influence_sha256'])
        full=counts[tuple(range(len(q['nominations'])))]
        self.assertEqual(x['nominated_feasible_combination_count'],full)
        self.assertEqual(x['classification'],'globally_infeasible' if not good else 'nominated_feasible' if full else 'nominated_obstruction')
        self.assertNotIn('nominations',x);self.assertNotIn('choices',x);self.assertNotIn('merged_rows',x)
        return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_every_pair_feasible_triple_impossible(self):
        x=self.check(bound(sample(),[field('flag',1,1)],[(0,'left'),(1,'left'),(2,'left')]))
        self.assertEqual([r['nomination_ordinals'] for r in x['minimal_infeasible_nomination_sets']],[[0,1,2]])
        self.assertTrue(all(r['satisfying_combination_count']>0 for r in x['subset_counts'] if len(r['nomination_ordinals'])<3))
    def test_global_empty_core(self):
        x=self.check(bound(sample(),[field('flag',4,4)],[(0,'left')]))
        self.assertEqual(x['classification'],'globally_infeasible');self.assertEqual(x['minimal_infeasible_nomination_sets'],[dict(nomination_ordinals=[],satisfying_combination_count=0,proper_neighbor_counts=[])])
    def test_pair_core_with_redundant(self):
        x=self.check(bound(sample(),[field('flag',1,1)],[(0,'base'),(1,'base'),(2,'left')]))
        self.assertEqual([r['nomination_ordinals'] for r in x['minimal_infeasible_nomination_sets']],[[0,1]])
    def test_positive_partial_not_full_choice(self):
        x=self.check(bound(sample(),[field('flag',1,1)],[(0,'left'),(1,'right')]))
        self.assertEqual(x['nominated_feasible_combination_count'],1)
    def test_empty_nominations(self):self.check(bound(sample(),[field('flag',1,1)]))
    def test_no_conflicts(self):
        s=sample();s['left']=copy.deepcopy(s['base']);s['right']=copy.deepcopy(s['base']);self.check(bound(s,[row(3,3)]))
    def test_exact_four_group_cap(self):
        x=self.check(bound(sample(4),[row(4,4)],[(i,'base') for i in range(4)]));self.assertEqual(x['choice_combination_count'],81);self.assertEqual(len(x['subset_counts']),16)
        s=dict(zip(SIDES,[[{'id':i,'v':j} for i in range(5)] for j in range(3)]),key_fields=['id']);self.bad(bound(s,[row(0,5)],cap=True))
    def test_signed_zero_duplicate(self):
        s=dict(base=[{'id':-0.0,'v':1}]*2+[{'id':0.0,'v':False}],left=[{'id':-0.0,'v':1.0},{'id':0.0,'v':None}],right=[{'id':-0.0,'v':True},{'id':0.0}],key_fields=['id'])
        self.check(bound(s,[row(2,3),field('v',1,2,'field_nonnull')],[(0,'left')]))
    def test_stale_hashes_nominations(self):
        q=bound(sample(),[field('flag',1,1)],[(0,'left')])
        for k in ('receipt_sha256','feasibility_sha256','cores_sha256','influence_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        for k in ('key_sha256','group_sha256'):
            x=copy.deepcopy(q);x['nominations'][0][k]='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['nominations'][0]['choice']='other';self.bad(x)
        x=copy.deepcopy(q);x['nominations'].append(x['nominations'][0]);self.bad(x)
        x=copy.deepcopy(q);x['nominations'][0]['extra']=True;self.bad(x)
    def test_wire(self):
        q=cj(bound(sample(),[row(3,3)])).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(18):
            s=sample(rng.randrange(1,5));n=len(s['base'])
            ids=list(range(n));rng.shuffle(ids);noms=[(i,rng.choice(SIDES)) for i in ids[:rng.randrange(n+1)]]
            self.check(bound(s,[field('flag',0,rng.randrange(n+1)),row(n,n)],noms))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l02f-test-') as d:
            t=Path(d)
            for p in (CLI,E,D,C,A,ROOT/'portable_lattice/l02/resolution-preview/resolution_preview.py',ROOT/'portable_lattice/l02/replay/replay_delta.py',ROOT/'portable_lattice/l02/multiset_delta.py'):
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/E.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),bound(sample(),[row(3,3)]));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
