import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('prospective_mass.py')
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
def common(src,br,ar,bt,at,sb,skip=False):
    q=dict(source_vocab=src,source_bounds=sb)
    for side,m,t in [('before',br,bt),('after',ar,at)]:
        req=dict(mapping=m,target_totals=t,source_bounds=sb)
        q[side]=dict(mapping=m,target_totals=t,receipt_sha256='0'*64 if skip else sha(get(B,req)))
    return q
def bind(c,p,conds,skip=False):
    return dict(common=c,common_sha256='0'*64 if skip else sha(get(C,c)),projection_mapping=p,projection_receipt_sha256='0'*64 if skip else sha(get(R,p)),conditions=conds)
def sample(conds=None,globally_impossible=False):
    src=['a','b','c','d'];dst=['x','y'];other=['p','q']
    c=common(src,mapping(src,dst,'v1',['x','x','y','y']),mapping(src,other,'v2',['p','q','p','q']),totals(dst,[0,2] if globally_impossible else [1,1]),totals(other,[0,2] if globally_impossible else [1,1]),bounds(src))
    return bind(c,mapping(src,['r','s'],'v3',['r','s','s','r']),[] if conds is None else conds)
def typed(v):
    kind={bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
    return kind,str(v) if kind=='integer' else v
def tag(k):return dict(type=k[0],value=k[1])
def oracle(q):
    c=q['common'];limits={typed(x['category']):(x['lower'],x['upper']) for x in c['source_bounds']};src=list(limits)
    maps=[];targets=[]
    for side in ('before','after'):
        z=c[side];maps.append({typed(x['source']):typed(x['target']) for x in z['mapping']['edges']});targets.append({typed(x['category']):x['count'] for x in z['target_totals']})
    third=q['projection_mapping'];projection={typed(x['source']):typed(x['target']) for x in third['edges']};dst=sorted(typed(x) for x in third['target_vocab'])
    common_count=0;condition_count=0;all_projected={};conditioned={}
    for v in itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in src)):
        ok=True
        for m,t in zip(maps,targets):
            mass=dict.fromkeys(t,0)
            for k,n in zip(src,v):mass[m[k]]+=n
            ok &= mass==t
        if not ok:continue
        common_count+=1;project=dict.fromkeys(dst,0)
        for k,n in zip(src,v):project[projection[k]]+=n
        key=tuple(project[k] for k in dst);all_projected[key]=all_projected.get(key,0)+1
        if all(x['lower']<=v[src.index(typed(x['category']))]<=x['upper'] for x in q['conditions']):
            condition_count+=1;conditioned[key]=conditioned.get(key,0)+1
    return dst,common_count,condition_count,all_projected,conditioned
class Prospective(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing prospective mass receipt')
        x=json.loads(p.stdout);dst,n,c,allproj,cond=oracle(q)
        self.assertEqual(x['common_feasible_vector_count'],n);self.assertEqual(x['conditioned_feasible_vector_count'],c)
        self.assertEqual(x['classification'],'globally_infeasible' if not n else 'condition_infeasible' if not c else 'feasible')
        self.assertEqual(x['common_sha256'],q['common_sha256']);self.assertEqual(x['projection_receipt_sha256'],q['projection_receipt_sha256'])
        self.assertEqual(x['target_order'],[tag(k) for k in dst])
        for label,expected in [('unconditioned',allproj),('conditioned',cond)]:
            actual=x[label]
            self.assertEqual({tuple(k['target_masses']):k['source_vector_count'] for k in actual['joint_projected_totals']},expected)
            for i,row in enumerate(actual['target_bounds']):
                v=[k[i] for k in expected]
                self.assertEqual(row['attainable'],dict(min=min(v),max=max(v)) if v else None)
                if v:
                    for endpoint in ('min','max'):
                        self.assertTrue(any(k[i]==row['attainable'][endpoint] and sha(dict(target_order=x['target_order'],target_masses=list(k)))==row[endpoint+'_projection_sha256'] for k in expected))
        self.assertNotIn('source_vectors',x);self.assertNotIn('assignment',x)
        return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_joint_margins_hide_impossible_middle(self):
        x=self.check(sample());self.assertEqual([r['target_masses'] for r in x['conditioned']['joint_projected_totals']],[[0,2],[2,0]])
        self.assertEqual(x['conditioned']['target_bounds'][0]['attainable'],dict(min=0,max=2))
    def test_source_condition_narrows(self):
        x=self.check(sample([condition('a',1,1)]));self.assertEqual([r['target_masses'] for r in x['conditioned']['joint_projected_totals']],[[2,0]])
    def test_valid_condition_infeasible(self):
        x=self.check(sample([condition('a',1,1),condition('b',1,1)]));self.assertEqual(x['conditioned_feasible_vector_count'],0);self.assertEqual(x['common_feasible_vector_count'],2)
    def test_globally_infeasible(self):
        x=self.check(sample(globally_impossible=True));self.assertEqual(x['classification'],'globally_infeasible')
    def test_projection_collision_count(self):
        q=sample();q['projection_mapping']=mapping(q['common']['source_vocab'],['all'],'v3',['all']*4);q['projection_receipt_sha256']=sha(get(R,q['projection_mapping']))
        x=self.check(q);self.assertEqual(x['unconditioned']['joint_projected_totals'],[dict(target_masses=[2],source_vector_count=2)])
    def test_typed_categories(self):
        src=[1,True,1.0,'1'];dst=[True,1];other=[1.0,'1']
        c=common(src,mapping(src,dst,'a',[True,True,1,1]),mapping(src,other,'b',[1.0,'1',1.0,'1']),totals(dst,[1,1]),totals(other,[1,1]),bounds(src))
        q=bind(c,mapping(src,[0,0.0],'c',[0,0.0,0.0,0]),[condition(1,1,1)]);self.check(q)
    def test_exact_vector_cap_and_large_mass(self):
        src=['a','b','c','d'];dst=['x'];c=common(src,mapping(src,dst,'a',['x']*4),mapping(src,dst,'b',['x']*4),totals(dst,[6]),totals(dst,[6]),bounds(src,0,3));self.check(bind(c,mapping(src,['r','s'],'c',['r','r','s','s']),[]))
        c['source_bounds'][0]['upper']=4;self.bad(bind(c,mapping(src,['r','s'],'c',['r','r','s','s']),[],skip=True))
        src=['a'];n=(1<<63)-1;c=common(src,mapping(src,dst,'a',['x']),mapping(src,dst,'b',['x']),totals(dst,[n]),totals(dst,[n]),bounds(src,n-1,n));x=self.check(bind(c,mapping(src,['r'],'c',['r']),[]));self.assertEqual(x['conditioned']['target_bounds'][0]['attainable']['max'],n)
    def test_source_cap_and_outside_condition(self):
        for n in (6,7):
            src=list(range(n));dst=['x'];c=common(src,mapping(src,dst,'a',['x']*n),mapping(src,dst,'b',['x']*n),totals(dst,[0]),totals(dst,[0]),bounds(src,0,0),skip=n==7)
            q=bind(c,mapping(src,['r'],'c',['r']*n),[condition(src[0],1,1)],skip=n==7)
            if n==6:self.assertEqual(self.check(q)['classification'],'condition_infeasible')
            else:self.bad(q)
    def test_stale_and_invalid_projection(self):
        q=sample()
        for k in ('common_sha256','projection_receipt_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        for field,val in [('selected_version','v1'),('source_vocab',['z','b','c','d']),('cardinality','one_to_one')]:
            x=copy.deepcopy(q);x['projection_mapping'][field]=val;self.bad(x)
        x=copy.deepcopy(q);x['projection_mapping']['edges'].pop();self.bad(x)
    def test_invalid_conditions(self):
        q=sample()
        for conds in ([condition('z',0,1)],[condition('a',1,0)],[condition('a',True,1)],[condition('a',0,1)]*2,[condition('a',0,1),condition('b',0,1),condition('c',0,1)]):
            x=copy.deepcopy(q);x['conditions']=conds;self.bad(x)
    def test_signed_zero_refused_projection(self):
        q=sample();p=q['projection_mapping'];p['target_vocab']=[-0.0,'s'];p['edges'][0]['target']=-0.0;p['edges'][3]['target']=-0.0;q['projection_receipt_sha256']=sha(get(R,p));self.bad(q)
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded_oracle(self):
        rng=random.Random(20261231);src=['a','b','c','d'];dst=['x','y']
        for _ in range(18):
            c=common(src,mapping(src,dst,'a',['x','x','y','y']),mapping(src,dst,'b',['x','y','x','y']),totals(dst,[rng.randrange(3),rng.randrange(3)]),totals(dst,[rng.randrange(3),rng.randrange(3)]),bounds(src))
            self.check(bind(c,mapping(src,['r','s'],'c',['r','s','s','r']),[condition(rng.choice(src),0,rng.randrange(2))]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l08d-test-') as d:
            t=Path(d)
            for p in (CLI,C,B,R):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/C.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
