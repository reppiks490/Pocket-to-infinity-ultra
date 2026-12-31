"""Fixed CLI tests with independent full multiset enumeration."""
import copy,hashlib,json,os,random,subprocess,sys,unittest,tempfile,shutil
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];CLI=Path(__file__).with_name('conflict_feasibility.py')
OLD=ROOT/'portable_lattice/l02/three-way/three_way.py';B=ROOT/'portable_lattice/l02/resolution-preview/resolution_preview.py'
SIDES=('base','left','right')
def c(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def h(v):return hashlib.sha256(c(v).encode()).hexdigest()
def call(p,q):
    env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
    return subprocess.run([sys.executable,'-B',str(p)],input=c(q).encode() if not isinstance(q,bytes) else q,cwd=ROOT,env=env,capture_output=True,timeout=60)
def bound(s,cons):
    x=call(OLD,s)
    if x.returncode:raise AssertionError(x.stderr)
    return dict(s,snapshot_sha256={k:h(sorted(s[k],key=c)) for k in SIDES},receipt_sha256=h(json.loads(x.stdout)),constraints=cons)
def rowbound(lo,hi):return dict(metric='row_count',min=lo,max=hi)
def fbound(metric,name,lo,hi,kind=None):
    d=dict(metric=metric,field=name,min=lo,max=hi)
    if kind is not None:d['kind']=kind
    return d
def sample():
    return dict(base=[{'id':1,'y':True},{'id':'stable','z':0}],left=[{'id':1,'x':1},{'id':'stable','z':0}],right=[{'id':1},{'id':'stable','z':0}],key_fields=['id'])
def groups(rows,keys):
    g=defaultdict(Counter)
    for r in rows:g[c([r[k] for k in keys])][c(r)]+=1
    return g
def evaluate(rows,co):
    if co['metric']=='row_count':return len(rows)
    key=co['field']
    if co['metric']=='field_present':return sum(key in r for r in rows)
    if co['metric']=='field_nonnull':return sum(key in r and r[key] is not None for r in rows)
    kind={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
    return sum(key in r and kind[type(r[key])]==co['kind'] for r in rows)
def oracle(q):
    gg=[groups(q[s],q['key_fields']) for s in SIDES];fixed=Counter();conf=[]
    for k in sorted(set().union(*(set(g) for g in gg))):
        b,l,r=[g.get(k,Counter()) for g in gg]
        if b==l==r:fixed.update(b)
        elif l==r:fixed.update(l)
        elif l==b:fixed.update(r)
        elif r==b:fixed.update(l)
        else:conf.append((k,(b,l,r)))
    mins=[None]*len(q['constraints']);maxs=mins[:];per=[0]*len(mins);good=0;first=None
    for bits in product(range(3),repeat=len(conf)):
        r=fixed.copy()
        for (_,side),bit in zip(conf,bits):r.update(side[bit])
        rows=[json.loads(t) for t in sorted(r) for _ in range(r[t])]
        vals=[evaluate(rows,x) for x in q['constraints']]
        ok=[x['min']<=v<=x['max'] for x,v in zip(q['constraints'],vals)]
        for i,v in enumerate(vals):
            mins[i]=v if mins[i] is None else min(mins[i],v);maxs[i]=v if maxs[i] is None else max(maxs[i],v);per[i]+=ok[i]
        if all(ok):
            good+=1
            if first is None:first=(bits,vals,h(rows))
    return len(conf),good,per,mins,maxs,first
class Feasible(unittest.TestCase):
    def ok(self,q):
        p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);return json.loads(p.stdout)
    def bad(self,q):
        p=call(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def check(self,q):
        r=self.ok(q);n,g,per,lo,hi,w=oracle(q)
        self.assertEqual((r['conflict_group_count'],r['choice_combination_count'],r['satisfying_combination_count']),(n,3**n,g))
        self.assertEqual(r['classification'],'feasible' if g else 'infeasible')
        self.assertEqual([k['satisfying_combination_count'] for k in r['constraints']],per)
        self.assertEqual([k['minimum'] for k in r['constraints']],lo);self.assertEqual([k['maximum'] for k in r['constraints']],hi)
        if g:
            self.assertEqual(r['hypothetical_witness']['constraint_values'],w[1]);self.assertEqual(r['hypothetical_witness']['merged_multiset_sha256'],w[2])
            self.assertTrue(all(x['inverse_verified'] for x in r['hypothetical_witness']['merged_verification'].values()))
            self.assertNotIn('merged_rows',r['hypothetical_witness'])
        else:self.assertIsNone(r['hypothetical_witness'])
        return r
    def test_jointly_impossible_individually_attainable(self):
        q=bound(sample(),[fbound('field_present','x',1,10),fbound('field_present','y',1,10)])
        r=self.check(q);self.assertTrue(r['each_constraint_individually_attainable_jointly_impossible'])
    def test_actual_replay_witness(self):
        q=bound(sample(),[fbound('field_type_count','x',1,1,'integer'),rowbound(2,2)])
        r=self.check(q);self.assertEqual(r['satisfying_combination_count'],1)
        req={k:q[k] for k in ('base','left','right','key_fields','snapshot_sha256','receipt_sha256')}
        req['choices']=r['hypothetical_witness']['choices']
        p=call(B,req);self.assertEqual((p.returncode,p.stderr),(0,b''))
        self.assertEqual(h(json.loads(p.stdout)),r['hypothetical_witness']['reviewed_b_full_receipt_sha256'])
    def test_no_conflict_fixed(self):
        s=sample();s['right']=copy.deepcopy(s['base']);self.check(bound(s,[rowbound(2,2)]))
    def test_empty_fixed(self):
        s=dict(base=[],left=[],right=[],key_fields=['id']);self.check(bound(s,[rowbound(0,0)]))
    def test_typed_and_duplicates(self):
        s=dict(base=[{'id':1,'v':False},{'id':1,'v':False},{'id':True,'v':None},{'id':-0.0,'v':1}],left=[{'id':1,'v':1},{'id':True,'v':None},{'id':-0.0,'v':1}],right=[{'id':1,'v':1.0},{'id':True},{'id':-0.0,'v':1}],key_fields=['id'])
        self.check(bound(s,[fbound('field_type_count','v',1,2,'boolean'),fbound('field_nonnull','v',0,4)]))
    def test_stale_and_tamper(self):
        for modification in ('source','snapshot','receipt'):
            q=bound(sample(),[rowbound(0,10)])
            if modification=='source':q['left'][0]['x']=2
            elif modification=='snapshot':q['snapshot_sha256']['left']='0'*64
            else:q['receipt_sha256']='0'*64
            self.bad(q)
    def test_malformed_constraints(self):
        for cs in ([],[rowbound(2,1)],[dict(rowbound(0,1),field='x')],[fbound('field_type_count','x',0,1,'any')],[fbound('field_present','x',True,1)],[fbound('field_present','x'*129,0,1)],[rowbound(0,1)]*9):
            self.bad(bound(sample(),cs))
    def test_conflict_cap_exact(self):
        def s(n):return dict(base=[{'id':i,'v':0} for i in range(n)],left=[{'id':i,'v':1} for i in range(n)],right=[{'id':i,'v':2} for i in range(n)],key_fields=['id'])
        r=self.check(bound(s(8),[rowbound(8,8)]));self.assertEqual(r['choice_combination_count'],6561)
        self.bad(bound(s(9),[rowbound(9,9)]))
    def test_row_cap(self):
        s=dict(base=[{'id':1}]*100,left=[{'id':1}]*100,right=[{'id':1}]*100,key_fields=['id'])
        self.check(bound(s,[rowbound(100,100)]))
        s['base'].append({'id':1});self.bad(bound(s,[rowbound(0,300)]))
    def test_wire_boundary(self):
        raw=c(bound(sample(),[rowbound(0,10)])).encode();q=raw+b' '*(524288-len(raw));self.ok(q);self.bad(q+b' ')
    def test_transport(self):
        for x in (b'[]',b'\xff',b'{"a":1,"a":2}',b'{"a":NaN}'):self.bad(x)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(30):
            vals=[None,False,1,1.0,'1',-0.0,0.0]
            ss=[[{'id':i,'v':rng.choice(vals)} for i in (1,True,'1',1.0) for _ in range(rng.randrange(3))] for _ in SIDES]
            s=dict(zip(SIDES,ss),key_fields=['id'])
            self.check(bound(s,[rowbound(0,rng.randrange(7)),fbound('field_type_count','v',rng.randrange(2),3,'integer')]))
    def test_absent_null_nonnull_and_literal_unicode(self):
        s=dict(base=[{'id':1,'é':None}],left=[{'id':1,'é':False}],right=[{'id':1,'e\u0301':1}],key_fields=['id'])
        self.check(bound(s,[fbound('field_present','é',0,1),fbound('field_nonnull','é',0,0),fbound('field_type_count','é',1,1,'null')]))
    def test_canonical_row_byte_budget(self):
        def spec(n):return dict(base=[{'id':1,'v':'a'*4096}]*n,left=[],right=[],key_fields=['id'])
        # Build an exact 262144 canonical-row-byte supplied budget using
        # 63 full rows and one last bounded row of the remaining length.
        s=spec(63);remain=262144-sum(len(c(r).encode()) for r in s['base'])
        self.assertGreater(remain,len(c({'id':1,'v':''})))
        s['base'].append({'id':1,'v':'a'*(remain-len(c({'id':1,'v':''})))})
        self.assertEqual(sum(len(c(r).encode()) for r in s['base']),262144)
        self.check(bound(s,[rowbound(0,300)]))
        s['base'][-1]['v']+='a';self.bad(bound(s,[rowbound(0,300)]))
    def test_tampered_dependency_not_activated(self):
        q=bound(sample(),[rowbound(0,10)])
        with tempfile.TemporaryDirectory(prefix='l02-c-tamper-') as d:
            t=Path(d)
            for n in ('portable_lattice/l02/resolution-preview/resolution_preview.py','portable_lattice/l02/three-way/three_way.py','portable_lattice/l02/multiset_delta.py','portable_lattice/l02/replay/replay_delta.py','portable_lattice/l02/conflict-feasibility/conflict_feasibility.py'):
                p=t/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
            marker=t/'marker';f=t/'portable_lattice/l02/resolution-preview/resolution_preview.py'
            f.write_bytes(f.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            p=subprocess.run([sys.executable,'-I','-B',str(t/'portable_lattice/l02/conflict-feasibility/conflict_feasibility.py')],input=c(q).encode(),capture_output=True,cwd=t,timeout=30)
            self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertFalse(marker.exists());self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
