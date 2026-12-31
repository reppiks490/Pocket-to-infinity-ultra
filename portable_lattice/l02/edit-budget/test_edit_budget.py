import collections,copy,hashlib,itertools,json,math,os,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('edit_budget.py')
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
def budget(side,removed,added,total):return dict(side=side,max_removed=removed,max_added=added,max_total=total)
def sample(n=2):
    keys=[1,True,'1',1.0][:n]
    return dict(base=[{'id':i,'v':'A'} for i in keys],left=[{'id':i,'v':'B'} for i in keys],right=[{'id':i,'v':'C'} for i in keys],key_fields=['id'])
def bind(s,cs,budgets,nominated=()):
    a=get(A,s)
    q=dict(s,snapshot_sha256={k:sha(sorted(s[k],key=cj)) for k in SIDES},receipt_sha256=sha(a),constraints=cs)
    q['feasibility_sha256']=sha(get(C,q));q['cores_sha256']=sha(get(D,q));e=get(E,q)
    q['influence_sha256']=sha(e)
    q['nominations']=[dict(key_sha256=e['groups'][i]['key_sha256'],group_sha256=e['groups'][i]['group_sha256'],choice=v) for i,v in nominated]
    return dict(q,obstruction_sha256=sha(get(F,q)),budgets=budgets)
def typed(v):
    if type(v) is float:return ('real',v.hex())
    return (type(v).__name__,v)
def oracle(q):
    # Independent direct typed identity and row multiset without production JSON tokens.
    def rid(r):return tuple((k,typed(v)) for k,v in sorted(r.items()))
    keys=q['key_fields'];by=[];ref=[]
    for side in SIDES:
        d={}
        for r in q[side]:d.setdefault(tuple(typed(r[k]) for k in keys),[]).append(r)
        by.append(d);ref.append(collections.Counter(rid(r) for r in q[side]))
    fixed=[];groups=[]
    for k in set().union(*(set(x) for x in by)):
        gs=[x.get(k,[]) for x in by];b,l,r=[collections.Counter(rid(v) for v in g) for g in gs]
        if b==l==r:fixed.extend(gs[0])
        elif l==r:fixed.extend(gs[1])
        elif b==l:fixed.extend(gs[2])
        elif b==r:fixed.extend(gs[1])
        else:
            e=next(g[0] for g in gs if g);groups.append((sha([e[x] for x in keys]),gs))
    notes={x['key_sha256']:SIDES.index(x['choice']) for x in q['nominations']}
    kinds={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    def met(rows,c):
        k=c.get('field');m=c['metric']
        if m=='row_count':return len(rows)
        if m=='field_present':return sum(k in r for r in rows)
        if m=='field_nonnull':return sum(k in r and r[k] is not None for r in rows)
        return sum(k in r and kinds[type(r[k])]==c['kind'] for r in rows)
    allc=collections.Counter();nom=collections.Counter()
    for combo in itertools.product(range(3),repeat=len(groups)):
        rows=fixed+[r for g,i in zip(groups,combo) for r in g[1][i]]
        if not all(c['min']<=met(rows,c)<=c['max'] for c in q['constraints']):continue
        result=collections.Counter(rid(r) for r in rows)
        costs=tuple(n for src in ref for n in (sum((src-result).values()),sum((result-src).values())))
        allc[costs]+=1
        if all(g[0] not in notes or notes[g[0]]==i for g,i in zip(groups,combo)):nom[costs]+=1
    return allc,nom
def accepts(v,b):
    i=2*SIDES.index(b['side']);r,a=v[i:i+2]
    return r<=b['max_removed'] and a<=b['max_added'] and r+a<=b['max_total']
class Budget(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);self.assertEqual(x['obstruction_sha256'],q['obstruction_sha256']);self.assertEqual(x['budgets_sha256'],sha(q['budgets']))
        full,nom=oracle(q);self.assertEqual(x['actual_delta_parity_checks'],3*sum(full.values()))
        qualified=sum(n for k,n in nom.items() if all(accepts(k,b) for b in q['budgets']))
        self.assertEqual(x['classification'],'globally_infeasible' if not full else 'nominated_obstruction' if not nom else 'budget_obstruction' if not qualified else 'budget_feasible')
        for label,c in zip(('global','nominated'),(full,nom)):
            v=x[label];self.assertEqual(v['feasible_combination_count'],sum(c.values()))
            self.assertEqual({tuple(z['costs']):z['combination_count'] for z in v['joint_cost_distribution']},c)
            self.assertEqual(v['cost_bounds'],[dict(min=min(k[i] for k in c),max=max(k[i] for k in c)) for i in range(6)] if c else None)
            self.assertEqual(v['individual_budget_counts'],[sum(n for k,n in c.items() if accepts(k,b)) for b in q['budgets']])
            self.assertEqual(v['joint_budget_count'],sum(n for k,n in c.items() if all(accepts(k,b) for b in q['budgets'])))
        self.assertNotIn('rows',x);self.assertNotIn('choices',x);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
    def test_individual_pairs_but_not_triple(self):
        q=bind(sample(),[row(2,2),field('v',2,2,'field_type_count','string')],[budget(s,1,1,2) for s in SIDES])
        x=self.check(q);self.assertEqual(x['global']['joint_budget_count'],0);self.assertEqual(x['global']['individual_budget_counts'],[5,5,5])
        for i in range(3):
            y=self.check(dict(q,budgets=[b for j,b in enumerate(q['budgets']) if j!=i]));self.assertEqual(y['global']['joint_budget_count'],2)
    def test_conditioned_budget(self):
        x=self.check(bind(sample(),[row(2,2)],[budget('base',1,1,2)],[(0,'left')]))
        self.assertEqual(x['nominated']['joint_budget_count'],1)
    def test_duplicate_and_directional_counts(self):
        s=dict(base=[{'id':1,'v':True}]*2,left=[{'id':1,'v':1}],right=[{'id':1,'v':1.0}]*3,key_fields=['id'])
        x=self.check(bind(s,[row(1,3)],[budget('base',2,3,5)]))
        self.assertIn(dict(costs=[2,1,0,0,3,1],combination_count=1),x['global']['joint_cost_distribution'])
    def test_signed_zero_and_null_absent(self):
        s=dict(base=[{'id':-0.0,'v':-0.0},{'id':0.0,'v':None}],left=[{'id':-0.0,'v':0.0},{'id':0.0}],right=[{'id':-0.0,'v':False},{'id':0.0,'v':''}],key_fields=['id'])
        self.check(bind(s,[row(2,2)],[budget('left',1,1,2),budget('right',1,1,2)]))
    def test_fixed_nonconflict_contributes(self):
        s=dict(base=[{'id':1,'v':'A'},{'id':2,'v':1}],left=[{'id':1,'v':'A'},{'id':2,'v':2}],right=[{'id':1,'v':'B'},{'id':2,'v':1}],key_fields=['id'])
        x=self.check(bind(s,[row(2,2)],[budget('base',0,0,0)]));self.assertEqual(x['global']['joint_budget_count'],0);self.assertEqual(x['global']['feasible_combination_count'],1)
    def test_empty_and_global_impossible(self):
        s=dict(base=[],left=[],right=[],key_fields=['id']);self.check(bind(s,[row(0,0)],[budget('base',0,0,0)]))
        self.assertIsNone(self.check(bind(sample(),[row(3,3)],[budget('base',0,0,0)]))['global']['cost_bounds'])
    def test_nomination_obstruction(self):
        s=sample();s['base'][0]['f']=1;s['base'][1]['f']=1
        x=self.check(bind(s,[field('f',1,1)],[budget('base',2,2,4)],[(0,'base'),(1,'base')]))
        self.assertIsNone(x['nominated']['cost_bounds']);self.assertEqual(x['nominated']['joint_budget_count'],0)
    def test_exact_cap(self):
        x=self.check(bind(sample(4),[row(4,4)],[budget('base',4,4,8)]));self.assertEqual(x['global']['feasible_combination_count'],81)
    def test_invalid_budget_and_receipts(self):
        q=bind(sample(),[row(2,2)],[budget('base',1,1,2)])
        for b in ([],[budget('base',1,1,2)]*2,[budget('x',1,1,2)],[budget('base',True,1,2)],[budget('base',301,1,2)],[budget('base',1,1,601)],[budget('base',-1,1,2)],[dict(side='base',max_removed=1,max_added=1)]):self.bad(dict(q,budgets=b))
        for k in ('obstruction_sha256','receipt_sha256','influence_sha256'):self.bad(dict(q,**{k:'0'*64}))
        self.bad(dict(q,extra=1))
    def test_wire(self):
        q=cj(bind(sample(),[row(2,2)],[budget('base',1,1,2)])).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for v in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(v)
    def test_seeded(self):
        rng=random.Random(20261231)
        for _ in range(16):
            n=rng.randrange(1,5);s=sample(n)
            for j,side in enumerate(SIDES):
                for r in s[side]:r['side']=j;r['v']=rng.choice([None,'',1,1.0,True,-0.0,'é'])
            noms=[(i,rng.choice(SIDES)) for i in range(n) if rng.randrange(2)]
            self.check(bind(s,[row(n,n)],[budget(side,rng.randrange(n+1),rng.randrange(n+1),rng.randrange(2*n+1)) for side in SIDES],noms))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l02h-test-') as d:
            t=Path(d);pins=json.loads(CLI.with_name('SOURCE_PINS.json').read_text())
            for p in [CLI]+[ROOT/x['path'] for x in pins]:
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/F.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            q=bind(sample(),[row(2,2)],[budget('base',1,1,2)])
            x=run(t/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
