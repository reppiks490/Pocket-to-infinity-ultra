import collections,copy,hashlib,itertools,json,math,os,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('aggregate_invariance.py')
F=ROOT/'portable_lattice/l02/partial-choice-obstruction/partial_choice_obstruction.py'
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
def lit(k,v):return dict(field=k,kind='literal',value=v)
def sample(n=2):
    keys=[1,True,'1',1.0][:n]
    # Every side same type margin, differing row tokens. p can vary on both
    # groups, q differs only for the first typed key.
    return dict(base=[{'id':i,'p':'A','q':'X','side':0} for i in keys],left=[{'id':i,'p':'B','q':'Y' if j==0 else 'X','side':1} for j,i in enumerate(keys)],right=[{'id':i,'p':'A','q':'Y' if j==0 else 'X','side':2} for j,i in enumerate(keys)],key_fields=['id'])
def bound(s,cs,pred,nominated=()):
    a=get(A,s)
    q=dict(s,snapshot_sha256={k:sha(sorted(s[k],key=cj)) for k in SIDES},receipt_sha256=sha(a),constraints=cs)
    q['feasibility_sha256']=sha(get(C,q));q['cores_sha256']=sha(get(D,q));e=get(E,q)
    q['influence_sha256']=sha(e)
    q['nominations']=[dict(key_sha256=e['groups'][i]['key_sha256'],group_sha256=e['groups'][i]['group_sha256'],choice=v) for i,v in nominated]
    return dict(q,obstruction_sha256=sha(get(F,q)),predicates=pred)
def typed(v):
    if isinstance(v,float):return ('real',v.hex())
    return (type(v).__name__,v)
def oracle(q):
    # Test oracle uses direct typed tuple identities, Counter of typed row
    # tuples and direct original-row predicates rather than JSON row tokens.
    def rid(r):return tuple((k,typed(v)) for k,v in sorted(r.items()))
    key=q['key_fields'];by=[]
    for side in SIDES:
        d={}
        for r in q[side]:d.setdefault(tuple(typed(r[k]) for k in key),[]).append(r)
        by.append(d)
    fixed=[];groups=[]
    for k in set().union(*(set(x) for x in by)):
        gs=[x.get(k,[]) for x in by];b,l,r=[collections.Counter(rid(v) for v in g) for g in gs]
        if b==l==r:fixed.extend(gs[0])
        elif l==r:fixed.extend(gs[1])
        elif b==l:fixed.extend(gs[2])
        elif b==r:fixed.extend(gs[1])
        else:
            exemplar=next(g[0] for g in gs if g);groups.append((sha([exemplar[x] for x in key]),gs))
    notes={x['key_sha256']:SIDES.index(x['choice']) for x in q['nominations']}
    kinds={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    def met(rows,c):
        k=c.get('field');m=c['metric']
        if m=='row_count':return len(rows)
        if m=='field_present':return sum(k in r for r in rows)
        if m=='field_nonnull':return sum(k in r and r[k] is not None for r in rows)
        return sum(k in r and kinds[type(r[k])]==c['kind'] for r in rows)
    def count(rows,p):
        k=p['field'];kind=p['kind']
        if kind=='missing':return sum(k not in r for r in rows)
        if kind=='null':return sum(k in r and r[k] is None for r in rows)
        return sum(k in r and typed(r[k])==typed(p['value']) for r in rows)
    a=collections.Counter();b=collections.Counter()
    for combo in itertools.product(range(3),repeat=len(groups)):
        rows=fixed+[r for g,i in zip(groups,combo) for r in g[1][i]]
        if not all(c['min']<=met(rows,c)<=c['max'] for c in q['constraints']):continue
        vals=tuple(count(rows,p) for p in q['predicates']);a[vals]+=1
        if all(g[0] not in notes or notes[g[0]]==i for g,i in zip(groups,combo)):b[vals]+=1
    return a,b
class Invariance(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);self.assertEqual(x['obstruction_sha256'],q['obstruction_sha256'])
        self.assertEqual(x['predicates_sha256'],sha(q['predicates']))
        for label,c in zip(('global','nominated'),oracle(q)):
            v=x[label];self.assertEqual(v['feasible_combination_count'],sum(c.values()))
            self.assertEqual({tuple(z['counts']):z['combination_count'] for z in v['joint_count_distribution']},c)
            self.assertEqual(v['predicate_bounds'],[dict(min=min(k[i] for k in c),max=max(k[i] for k in c),invariant=len({k[i] for k in c})==1) for i in range(len(q['predicates']))] if c else None)
            self.assertEqual(v['joint_invariant'],len(c)==1 if c else None)
        self.assertNotIn('choices',x);self.assertNotIn('predicates',x);self.assertNotIn('rows',x)
        return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_same_margin_different_value_counts(self):
        q=bound(sample(),[row(2,2),field('p',2,2,'field_type_count','string')],[lit('p','A'),lit('q','X')])
        x=self.check(q);self.assertEqual(x['global']['predicate_bounds'][0],dict(min=0,max=2,invariant=False))
    def test_nomination_changes_invariance(self):
        s=sample();a=get(A,s);# nomination group for integer id 1
        q=bound(s,[row(2,2)],[lit('p','A'),lit('q','X')],[(0,'left')])
        x=self.check(q);self.assertTrue(x['nominated']['predicate_bounds'][1]['invariant']);self.assertFalse(x['nominated']['predicate_bounds'][0]['invariant'])
    def test_nominated_impossible(self):
        s=sample();s['base'][0]['flag']=1;s['base'][1]['flag']=1
        q=bound(s,[field('flag',1,1)],[lit('p','A')],[(0,'base'),(1,'base')]);x=self.check(q)
        self.assertGreater(x['global']['feasible_combination_count'],0);self.assertIsNone(x['nominated']['predicate_bounds'])
    def test_global_impossible(self):self.assertIsNone(self.check(bound(sample(),[row(3,3)],[lit('p','A')]))['global']['joint_invariant'])
    def test_empty_and_fixed(self):
        s=dict(base=[],left=[],right=[],key_fields=['id']);self.assertTrue(self.check(bound(s,[row(0,0)],[dict(field='p',kind='missing')]))['global']['joint_invariant'])
    def test_typed_signed_zero_duplicate(self):
        s=dict(base=[{'id':-0.0,'v':-0.0}]*2+[{'id':0.0,'v':True}],left=[{'id':-0.0,'v':0.0},{'id':0.0,'v':1}],right=[{'id':-0.0,'v':1.0},{'id':0.0,'v':None}],key_fields=['id'])
        self.check(bound(s,[row(2,3)],[lit('v',-0.0),lit('v',0.0)]))
        self.check(bound(s,[row(2,3)],[lit('v',True),lit('v',1)]))
    def test_missing_null(self):
        s=dict(base=[{'id':1,'v':None}],left=[{'id':1}],right=[{'id':1,'v':False}],key_fields=['id'])
        self.check(bound(s,[row(1,1)],[dict(field='v',kind='missing'),dict(field='v',kind='null')]))
    def test_exact_cap(self):
        x=self.check(bound(sample(4),[row(4,4)],[lit('p','A'),lit('q','X')]))
        self.assertEqual(x['global']['feasible_combination_count'],81)
    def test_bad_predicates_and_receipts(self):
        q=bound(sample(),[row(2,2)],[lit('p','A')])
        for pred in ([],[lit('p','A')]*2,[lit('p','A'),lit('p','B'),lit('p','C')],[lit('p',None)],[lit('p',[])],[lit('',1)],[lit('x'*129,1)],[lit('x','x'*4097)],[dict(field='p',kind='null',value=1)],[dict(field='p',kind='unknown')]):
            self.bad(dict(q,predicates=pred))
        for k in ('obstruction_sha256','influence_sha256','receipt_sha256'):
            self.bad(dict(q,**{k:'0'*64}))
        self.bad(dict(q,other=1))
    def test_wire(self):
        q=cj(bound(sample(),[row(2,2)],[lit('p','A')])).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded(self):
        rng=random.Random(20261231)
        for _ in range(16):
            s=sample(rng.randrange(1,5));n=len(s['base']);noms=[(i,rng.choice(SIDES)) for i in range(n) if rng.randrange(2)]
            for side in SIDES:
                for r in s[side]:
                    v=rng.choice([None,False,1,1.0,-0.0,'é','A'])
                    if rng.randrange(3):r['p']=v
                    else:r.pop('p')
            self.check(bound(s,[row(n,n)],[lit('p',rng.choice([False,1,1.0,-0.0,'é','A'])),dict(field='p',kind='missing')],noms))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l02g-test-') as d:
            t=Path(d);pins=json.loads(CLI.with_name('SOURCE_PINS.json').read_text())
            for p in [CLI]+[ROOT/x['path'] for x in pins]:
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/F.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),bound(sample(),[row(2,2)],[lit('p','A')]));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
