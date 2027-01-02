import collections,copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('coupled_projections.py')
D=ROOT/'portable_lattice/l08/prospective-mass/prospective_mass.py'
C=ROOT/'portable_lattice/l08/common-mass/common_mass.py'
B=ROOT/'portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py'
R=ROOT/'portable_lattice/l08/crosswalk.py'
def cj(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def mapping(src,dst,version,assigned):
    return dict(source_vocab=src,target_vocab=dst,selected_version=version,cardinality='many_to_one',edges=[dict(source=s,target=t,version=version) for s,t in zip(src,assigned)])
def bounds(src,lo=0,hi=1):return [dict(category=k,lower=lo,upper=hi) for k in src]
def totals(dst,counts):return [dict(category=k,count=n) for k,n in zip(dst,counts)]
def condition(src,lo,hi):return dict(category=src,lower=lo,upper=hi)
def common(src,br,ar,bt,at,sb):
    q=dict(source_vocab=src,source_bounds=sb)
    for side,m,t in [('before',br,bt),('after',ar,at)]:
        req=dict(mapping=m,target_totals=t,source_bounds=sb)
        q[side]=dict(mapping=m,target_totals=t,receipt_sha256=sha(get(B,req)))
    return q
def bind(c,p1,p2,conds):
    ch=sha(get(C,c));s=[]
    for p in (p1,p2):
        z=dict(common=c,common_sha256=ch,projection_mapping=p,projection_receipt_sha256=sha(get(R,p)),conditions=conds)
        s.append(dict(request=z,receipt_sha256=sha(get(D,z))))
    return dict(first=s[0],second=s[1])
def sample(conds=(),impossible=False):
    src=['a','b','c','d'];dst=['x','y'];other=['p','q']
    c=common(src,mapping(src,dst,'v1',['x','x','y','y']),mapping(src,other,'v2',['p','q','p','q']),totals(dst,[0,2] if impossible else [1,1]),totals(other,[0,2] if impossible else [1,1]),bounds(src))
    return bind(c,mapping(src,['r','s'],'v3',['r','s','s','r']),mapping(src,['t','u'],'v4',['u','t','t','u']),list(conds))
def typed(v):return (type(v).__name__,v)
def tag(v):return dict(type={'bool':'boolean','int':'integer','float':'real','str':'string'}[v[0]],value=str(v[1]) if v[0]=='int' else v[1])
def tagkey(v):return (tag(v)['type'],v[1])
def oracle(q):
    a=q['first']['request'];b=q['second']['request'];c=a['common']
    limits={typed(z['category']):(z['lower'],z['upper']) for z in c['source_bounds']};src=list(limits)
    def model(m):return {typed(e['source']):typed(e['target']) for e in m['edges']}
    orig=[(model(c[k]['mapping']),{typed(t['category']):t['count'] for t in c[k]['target_totals']}) for k in ('before','after')]
    projections=[model(z['projection_mapping']) for z in (a,b)]
    orders=[sorted(set(m.values()),key=tagkey) for m in projections]
    full=collections.Counter();cond=collections.Counter()
    for v in itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in src)):
        vector=dict(zip(src,v))
        if not all(all(sum(vector[k] for k in src if m[k]==t)==n for t,n in alltot.items()) for m,alltot in orig):continue
        pair=tuple(tuple(sum(vector[k] for k in src if m[k]==t) for t in order) for m,order in zip(projections,orders))
        full[pair]+=1
        if all(z['lower']<=vector[typed(z['category'])]<=z['upper'] for z in a['conditions']):cond[pair]+=1
    return orders,full,cond
class Coupled(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);orders,full,cond=oracle(q)
        self.assertEqual(x['first_target_order'],[tag(k) for k in orders[0]])
        self.assertEqual(x['second_target_order'],[tag(k) for k in orders[1]])
        self.assertEqual(x['first_receipt_sha256'],q['first']['receipt_sha256'])
        self.assertEqual(x['second_receipt_sha256'],q['second']['receipt_sha256'])
        for label,e in [('unconditioned',full),('conditioned',cond)]:
            got=x[label];a=collections.Counter();b=collections.Counter()
            for (f,s),n in e.items():a[f]+=n;b[s]+=n
            self.assertEqual({(tuple(k['first_target_masses']),tuple(k['second_target_masses'])):k['source_vector_count'] for k in got['joint_projection_totals']},e)
            self.assertEqual(got['source_vector_count'],sum(e.values()))
            self.assertEqual(got['first_distinct_projection_count'],len(a));self.assertEqual(got['second_distinct_projection_count'],len(b))
            self.assertEqual(got['cartesian_candidate_pair_count'],len(a)*len(b));self.assertEqual(got['jointly_attainable_pair_count'],len(e))
            self.assertEqual(got['cartesian_unattainable_pair_count'],len(a)*len(b)-len(e))
            self.assertEqual(got['cartesian_product_fully_attainable'],len(a)*len(b)==len(e) if e else None)
            self.assertEqual({tuple(z['target_masses']):z['source_vector_count'] for z in got['first_marginal']},a)
            self.assertEqual({tuple(z['target_masses']):z['source_vector_count'] for z in got['second_marginal']},b)
        self.assertNotIn('source_vectors',x);self.assertNotIn('assignment',x);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
    def test_two_of_four(self):
        x=self.check(sample());self.assertEqual(x['unconditioned']['jointly_attainable_pair_count'],2);self.assertEqual(x['unconditioned']['cartesian_candidate_pair_count'],4)
    def test_condition(self):
        x=self.check(sample([condition('a',1,1)]));self.assertEqual(x['conditioned']['jointly_attainable_pair_count'],1)
    def test_condition_infeasible(self):
        x=self.check(sample([condition('a',1,1),condition('b',1,1)]));self.assertEqual(x['classification'],'condition_infeasible')
    def test_global_infeasible(self):
        x=self.check(sample(impossible=True));self.assertEqual(x['classification'],'globally_infeasible')
    def test_projection_collision(self):
        src=['a','b','c','d'];q=sample();c=q['first']['request']['common']
        x=self.check(bind(c,mapping(src,['all'],'v3',['all']*4),mapping(src,['total'],'v4',['total']*4),[]))
        self.assertEqual(x['unconditioned']['joint_projection_totals'],[dict(first_target_masses=[2],second_target_masses=[2],source_vector_count=2)])
    def test_typed_categories(self):
        src=[1,True,1.0,'1'];dst=[True,1];other=[1.0,'1']
        c=common(src,mapping(src,dst,'a',[True,True,1,1]),mapping(src,other,'b',[1.0,'1',1.0,'1']),totals(dst,[1,1]),totals(other,[1,1]),bounds(src))
        self.check(bind(c,mapping(src,[0,0.0],'c',[0,0.0,0.0,0]),mapping(src,[True,'1'],'d',[True,'1','1',True]),[condition(1,1,1)]))
    def test_cap_and_large(self):
        src=['a','b','c','d'];d=['x'];c=common(src,mapping(src,d,'a',['x']*4),mapping(src,d,'b',['x']*4),totals(d,[6]),totals(d,[6]),bounds(src,0,3))
        self.check(bind(c,mapping(src,['r','s'],'c',['r','r','s','s']),mapping(src,['u','v'],'d',['u','v','u','v']),[]))
        q=sample();q['first']['request']['common']['source_bounds'][0]['upper']=256;self.bad(q)
        src=['a'];n=(1<<63)-1;c=common(src,mapping(src,d,'a',['x']),mapping(src,d,'b',['x']),totals(d,[n]),totals(d,[n]),bounds(src,n-1,n))
        self.check(bind(c,mapping(src,['r'],'c',['r']),mapping(src,['s'],'d',['s']),[]))
    def test_different_valid_receipts_refused(self):
        q=sample();alt=sample([condition('a',1,1)]);x=copy.deepcopy(q);x['second']=alt['second'];self.bad(x)
        alt=sample(impossible=True);x=copy.deepcopy(q);x['second']=alt['second'];self.bad(x)
        x=copy.deepcopy(q);x['second']=x['first'];self.bad(x)
    def test_stale_and_malformed(self):
        q=sample()
        for lane in ('first','second'):
            x=copy.deepcopy(q);x[lane]['receipt_sha256']='0'*64;self.bad(x)
            for k in ('common_sha256','projection_receipt_sha256'):
                x=copy.deepcopy(q);x[lane]['request'][k]='0'*64;self.bad(x)
        self.bad(dict(q,extra=True))
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded(self):
        rng=random.Random(20261231);src=['a','b','c','d'];dst=['x','y']
        for _ in range(16):
            c=common(src,mapping(src,dst,'a',['x','x','y','y']),mapping(src,dst,'b',['x','y','x','y']),totals(dst,[rng.randrange(3),rng.randrange(3)]),totals(dst,[rng.randrange(3),rng.randrange(3)]),bounds(src))
            self.check(bind(c,mapping(src,['r','s'],'c',['r','s','s','r']),mapping(src,['t','u'],'d',['t','t','u','u']),[condition(rng.choice(src),0,rng.randrange(2))]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l08e-test-') as d:
            t=Path(d)
            for p in (CLI,D,C,B,R):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/D.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
