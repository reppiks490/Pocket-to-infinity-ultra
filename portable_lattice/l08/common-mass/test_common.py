import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('common_mass.py')
B=ROOT/'portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py'
def cj(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr)
    return json.loads(x.stdout)
def mapping(src,dst,version,assigned):
    return dict(source_vocab=src,target_vocab=dst,selected_version=version,cardinality='many_to_one',edges=[dict(source=s,target=t,version=version) for s,t in zip(src,assigned)])
def bounds(src,lo=0,hi=1):return [dict(category=k,lower=lo,upper=hi) for k in src]
def totals(dst,counts):return [dict(category=k,count=n) for k,n in zip(dst,counts)]
def make(src,br,ar,bt,at,limits,cap=False):
    q=dict(source_vocab=src,source_bounds=limits)
    for side,m,t in [('before',br,bt),('after',ar,at)]:
        req=dict(mapping=m,target_totals=t,source_bounds=limits)
        q[side]=dict(mapping=m,target_totals=t,receipt_sha256='0'*64 if cap else sha(get(B,req)))
    return q
def sample(impossible=False):
    if impossible:
        src=['a','b','c'];dst=['x','y']
        return make(src,mapping(src,dst,'v1',['x','x','y']),mapping(src,dst,'v2',['x','y','x']),totals(dst,[0,1]),totals(dst,[0,1]),bounds(src))
    src=['a','b','c','d'];dst=['x','y'];other=['p','q']
    return make(src,mapping(src,dst,'v1',['x','x','y','y']),mapping(src,other,'v2',['p','q','p','q']),totals(dst,[1,1]),totals(other,[1,1]),bounds(src))
def typed(v):
    k={bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
    return k,str(v) if k=='integer' else v
def tag(k):return dict(type=k[0],value=k[1])
def oracle(q):
    # Independent explicit integer enumeration and target projection.
    limits={typed(x['category']):(x['lower'],x['upper']) for x in q['source_bounds']}
    keys=list(limits);vectors=list(itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in keys)))
    sides=[]
    for side in ('before','after'):
        s=q[side];m={typed(x['source']):typed(x['target']) for x in s['mapping']['edges']}
        wanted={typed(x['category']):x['count'] for x in s['target_totals']}
        feasible=[]
        for v in vectors:
            actual=dict.fromkeys(wanted,0)
            for k,n in zip(keys,v):actual[m[k]]+=n
            if actual==wanted:feasible.append(v)
        sides.append(feasible)
    common=[v for v in sides[0] if v in sides[1]]
    return keys,vectors,sides,common
class Common(unittest.TestCase):
    def check(self,q):
        x=run(CLI,q);self.assertEqual((x.returncode,x.stderr),(0,b''),x.stderr);self.assertTrue(x.stdout,'missing simultaneous mass receipt')
        r=json.loads(x.stdout);keys,vectors,sides,common=oracle(q)
        self.assertEqual(r['candidate_vector_count'],len(vectors));self.assertEqual(r['common_feasible_vector_count'],len(common))
        self.assertEqual(r['classification'],'feasible' if common else 'infeasible')
        self.assertEqual([r['versions'][k]['feasible_vector_count'] for k in ('before','after')],list(map(len,sides)))
        self.assertEqual([r['versions'][k]['receipt_sha256'] for k in ('before','after')],[q[k]['receipt_sha256'] for k in ('before','after')])
        for source in r['source_bounds']:
            i=keys.index((source['category']['type'],source['category']['value']))
            for label,vv in [('before',sides[0]),('after',sides[1]),('common',common)]:
                expected=dict(min=min(v[i] for v in vv),max=max(v[i] for v in vv)) if vv else None
                self.assertEqual(source[label+'_attainable'],expected)
        self.assertNotIn('assignment',r);self.assertNotIn('vectors',r)
        return r
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_crossing_two_common_vectors(self):
        x=self.check(sample());self.assertEqual(x['common_feasible_vector_count'],2);self.assertEqual(x['versions']['before']['feasible_vector_count'],4)
    def test_equal_total_separately_feasible_incompatible(self):
        x=self.check(sample(True));self.assertTrue(x['both_versions_individually_feasible']);self.assertEqual(x['common_feasible_vector_count'],0);self.assertTrue(all(v['common_attainable'] is None for v in x['source_bounds']))
    def test_individual_infeasible(self):
        q=sample();q['before']['target_totals'][0]['count']=3
        q['before']['receipt_sha256']=sha(get(B,dict(mapping=q['before']['mapping'],target_totals=q['before']['target_totals'],source_bounds=q['source_bounds'])))
        x=self.check(q);self.assertFalse(x['both_versions_individually_feasible'])
    def test_typed_categories_and_reordered(self):
        src=[1,True,1.0,'1'];dst=[True,1];other=[1.0,'1']
        q=make(src,mapping(src,dst,'x',[True,True,1,1]),mapping(list(reversed(src)),other,'y',['1',1.0,'1',1.0]),totals(dst,[1,1]),totals(other,[1,1]),bounds(src))
        self.check(q)
    def test_exact_cap(self):
        src=['a','b','c','d'];dst=['x'];br=mapping(src,dst,'a',['x']*4);ar=mapping(src,dst,'b',['x']*4)
        q=make(src,br,ar,totals(dst,[6]),totals(dst,[6]),bounds(src,0,3));x=self.check(q);self.assertEqual(x['candidate_vector_count'],256)
        q['source_bounds'][0]['upper']=4;self.bad(q)
    def test_six_sources_and_seven_refusal(self):
        for n in (6,7):
            src=list(range(n));dst=['x'];q=make(src,mapping(src,dst,'a',['x']*n),mapping(src,dst,'b',['x']*n),totals(dst,[0]),totals(dst,[0]),bounds(src,0,0))
            if n==6:self.check(q)
            else:self.bad(q)
    def test_different_total_mass_no_common(self):
        q=sample();q['after']['target_totals'][0]['count']=0
        q['after']['receipt_sha256']=sha(get(B,dict(mapping=q['after']['mapping'],target_totals=q['after']['target_totals'],source_bounds=q['source_bounds'])))
        x=self.check(q);self.assertTrue(x['both_versions_individually_feasible']);self.assertEqual(x['common_feasible_vector_count'],0)
    def test_large_integer_mass(self):
        src=['a'];dst=['x'];n=(1<<63)-1
        q=make(src,mapping(src,dst,'a',['x']),mapping(src,dst,'b',['x']),totals(dst,[n]),totals(dst,[n]),bounds(src,n-1,n))
        x=self.check(q);self.assertEqual(x['source_bounds'][0]['common_attainable'],dict(min=n,max=n))
    def test_invalid_mismatch_and_versions(self):
        q=sample();x=copy.deepcopy(q);x['after']['mapping']['source_vocab'][0]='other';self.bad(x)
        x=copy.deepcopy(q);x['after']['mapping']['selected_version']='v1';self.bad(x)
        x=copy.deepcopy(q);x['source_bounds'].append(x['source_bounds'][0]);self.bad(x)
        x=copy.deepcopy(q);x['before']['mapping']['edges'].append(x['before']['mapping']['edges'][0]);self.bad(x)
        x=copy.deepcopy(q);x['before']['mapping']['edges'].pop();self.bad(x)
    def test_signed_zero_refused(self):
        src=[-0.0];dst=['x']
        self.bad(make(src,mapping(src,dst,'a',['x']),mapping(src,dst,'b',['x']),totals(dst,[0]),totals(dst,[0]),bounds(src,0,0)))
    def test_stale_receipt(self):
        q=sample()
        for k in ('before','after'):
            x=copy.deepcopy(q);x[k]['receipt_sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['extra']=True;self.bad(x)
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded_oracle(self):
        rng=random.Random(20261231);src=['a','b','c','d'];dst=['x','y']
        for _ in range(30):
            order=src[:];rng.shuffle(order)
            br=mapping(src,dst,'a',['x','x','y','y']);ar=mapping(order,dst,'b',['x','x','y','y'])
            self.check(make(src,br,ar,totals(dst,[rng.randrange(3),rng.randrange(3)]),totals(dst,[rng.randrange(3),rng.randrange(3)]),bounds(src)))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l08c-test-') as d:
            t=Path(d)
            for p in (CLI,B,ROOT/'portable_lattice/l08/crosswalk.py'):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
