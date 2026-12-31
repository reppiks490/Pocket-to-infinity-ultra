import collections,copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('condition_overlap.py')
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
def bind(c,p,first,second):
    ch=sha(get(C,c));ph=sha(get(R,p));s=[]
    for conds in (first,second):
        z=dict(common=c,common_sha256=ch,projection_mapping=p,projection_receipt_sha256=ph,conditions=conds)
        s.append(dict(request=z,receipt_sha256=sha(get(D,z))))
    return dict(first=s[0],second=s[1])
def sample(first=None,second=None,impossible=False,collapse=True):
    src=['a','b','c','d'];dst=['x','y'];other=['p','q']
    c=common(src,mapping(src,dst,'v1',['x','x','y','y']),mapping(src,other,'v2',['p','q','p','q']),totals(dst,[0,2] if impossible else [1,1]),totals(other,[0,2] if impossible else [1,1]),bounds(src))
    p=mapping(src,['all'],'v3',['all']*4) if collapse else mapping(src,['r','s'],'v3',['r','s','s','r'])
    return bind(c,p,[condition('a',1,1)] if first is None else first,[condition('a',0,0)] if second is None else second)
def typed(v):return (type(v).__name__,v)
def tag(v):return dict(type={'bool':'boolean','int':'integer','float':'real','str':'string'}[v[0]],value=str(v[1]) if v[0]=='int' else v[1])
def tagkey(v):return (tag(v)['type'],v[1])
STRATA=('neither','first_only','second_only','both')
def oracle(q):
    a=q['first']['request'];b=q['second']['request'];c=a['common']
    limits={typed(z['category']):(z['lower'],z['upper']) for z in c['source_bounds']};src=list(limits)
    def model(m):return {typed(e['source']):typed(e['target']) for e in m['edges']}
    orig=[(model(c[k]['mapping']),{typed(t['category']):t['count'] for t in c[k]['target_totals']}) for k in ('before','after')]
    p=model(a['projection_mapping']);order=sorted(set(p.values()),key=tagkey)
    # Independent full hypothetical vector set intersections (test-only).
    strata={s:set() for s in STRATA};tuples=collections.defaultdict(collections.Counter)
    all_vectors=set();one=set();two=set()
    for v in itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in src)):
        vector=dict(zip(src,v))
        if not all(all(sum(vector[k] for k in src if m[k]==t)==n for t,n in alltot.items()) for m,alltot in orig):continue
        all_vectors.add(v)
        if all(z['lower']<=vector[typed(z['category'])]<=z['upper'] for z in a['conditions']):one.add(v)
        if all(z['lower']<=vector[typed(z['category'])]<=z['upper'] for z in b['conditions']):two.add(v)
    strata['neither']=all_vectors-(one|two);strata['first_only']=one-two;strata['second_only']=two-one;strata['both']=one&two
    for s,vectors in strata.items():
        for v in vectors:
            vector=dict(zip(src,v));key=tuple(sum(vector[k] for k in src if p[k]==t) for t in order);tuples[key][s]+=1
    return order,{s:len(v) for s,v in strata.items()},tuples
class Overlap(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);order,c,t=oracle(q)
        self.assertEqual(x['target_order'],[tag(k) for k in order])
        self.assertEqual(x['first_receipt_sha256'],q['first']['receipt_sha256']);self.assertEqual(x['second_receipt_sha256'],q['second']['receipt_sha256'])
        self.assertEqual(x['condition_membership_counts'],c)
        self.assertEqual({tuple(k['target_masses']):k['condition_membership_counts'] for k in x['target_tuple_overlap']},{k:{s:v[s] for s in STRATA} for k,v in t.items()})
        first={k for k,v in t.items() if v['first_only']+v['both']};second={k for k,v in t.items() if v['second_only']+v['both']}
        common={k for k,v in t.items() if v['both']}
        self.assertEqual(x['first_feasible_vector_count'],c['first_only']+c['both']);self.assertEqual(x['second_feasible_vector_count'],c['second_only']+c['both'])
        self.assertEqual(x['intersection_vector_count'],c['both']);self.assertEqual(x['union_vector_count'],sum(c.values())-c['neither'])
        self.assertEqual(x['first_projected_tuple_count'],len(first));self.assertEqual(x['second_projected_tuple_count'],len(second));self.assertEqual(x['projected_tuple_overlap_count'],len(first&second))
        self.assertEqual(x['shared_latent_projected_tuple_count'],len(common));self.assertEqual(x['projected_overlap_without_shared_vector_count'],len((first&second)-common))
        self.assertNotIn('source_vectors',x);self.assertNotIn('assignment',x);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
    def test_same_projection_disjoint(self):
        x=self.check(sample());self.assertEqual(x['intersection_vector_count'],0);self.assertEqual(x['projected_tuple_overlap_count'],1);self.assertEqual(x['projected_overlap_without_shared_vector_count'],1);self.assertEqual(x['classification'],'disjoint')
    def test_overlap_and_equal_support(self):
        x=self.check(sample([], [condition('a',1,1)]));self.assertEqual(x['intersection_vector_count'],1);self.assertEqual(x['classification'],'overlap')
        x=self.check(sample([condition('a',1,1)], [condition('d',1,1)]));self.assertEqual(x['condition_membership_counts']['both'],1)
    def test_disjoint_projection(self):
        x=self.check(sample(collapse=False));self.assertEqual(x['projected_tuple_overlap_count'],0)
    def test_one_empty_and_both_empty(self):
        bad=[condition('a',2,2)]
        self.assertEqual(self.check(sample(bad,[]))['classification'],'first_empty')
        self.assertEqual(self.check(sample([],bad))['classification'],'second_empty')
        self.assertEqual(self.check(sample(bad,[condition('b',2,2)]))['classification'],'both_empty')
    def test_global_infeasible(self):self.assertEqual(self.check(sample(impossible=True))['classification'],'globally_infeasible')
    def test_distinct_valid_inputs_mismatch(self):
        q=sample();other=sample(impossible=True);x=copy.deepcopy(q);x['second']=other['second'];self.bad(x)
        x=copy.deepcopy(q);x['second']=sample(collapse=False)['second'];self.bad(x)
        x=copy.deepcopy(q);x['second']=x['first'];self.bad(x)
    def test_typed_categories(self):
        src=[1,True,1.0,'1'];dst=[True,1];other=[1.0,'1']
        c=common(src,mapping(src,dst,'a',[True,True,1,1]),mapping(src,other,'b',[1.0,'1',1.0,'1']),totals(dst,[1,1]),totals(other,[1,1]),bounds(src))
        self.check(bind(c,mapping(src,[0,0.0],'c',[0,0.0,0.0,0]),[condition(1,1,1)],[condition(True,1,1)]))
    def test_cap_large_mass(self):
        src=['a','b','c','d'];d=['x'];c=common(src,mapping(src,d,'a',['x']*4),mapping(src,d,'b',['x']*4),totals(d,[6]),totals(d,[6]),bounds(src,0,3))
        self.check(bind(c,mapping(src,['r','s'],'c',['r','r','s','s']),[condition('a',0,1)],[condition('b',0,2)]))
        q=sample();q['first']['request']['common']['source_bounds'][0]['upper']=256;self.bad(q)
        src=['a'];n=(1<<63)-1;c=common(src,mapping(src,d,'a',['x']),mapping(src,d,'b',['x']),totals(d,[n]),totals(d,[n]),bounds(src,n-1,n))
        self.check(bind(c,mapping(src,['r'],'c',['r']),[condition('a',n,n)],[]))
    def test_stale_malformed(self):
        q=sample()
        for side in ('first','second'):
            x=copy.deepcopy(q);x[side]['receipt_sha256']='0'*64;self.bad(x)
            for k in ('common_sha256','projection_receipt_sha256'):
                x=copy.deepcopy(q);x[side]['request'][k]='0'*64;self.bad(x)
        self.bad(dict(q,extra=True))
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for raw in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(raw)
    def test_seeded(self):
        rng=random.Random(20261231);src=['a','b','c','d'];dst=['x','y']
        for _ in range(16):
            c=common(src,mapping(src,dst,'a',['x','x','y','y']),mapping(src,dst,'b',['x','y','x','y']),totals(dst,[rng.randrange(3),rng.randrange(3)]),totals(dst,[rng.randrange(3),rng.randrange(3)]),bounds(src))
            self.check(bind(c,mapping(src,['r','s'],'c',['r','s','s','r']),[condition('a',0,rng.randrange(2))],[condition('b',0,rng.randrange(2))]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l08f-test-') as d:
            t=Path(d)
            for p in (CLI,D,C,B,R):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/D.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
