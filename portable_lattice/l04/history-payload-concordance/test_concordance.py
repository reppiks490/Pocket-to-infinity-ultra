import copy,hashlib,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent
A=P.parent/'asof-surface'/'surface.py'
B=P.parent/'asof-surface-delta'/'surface_delta.py'
C=P.parent/'query-rectangle'/'query_rectangle.py'
F=P/'history_payload_concordance.py'
ENTITY='secret-nominated-entity'
def stamp(i):return f'2026-01-01T00:00:{i:02d}Z'
def row(id,e,k,p,entity=ENTITY):return dict(entity_id=entity,revision_id=id,effective_at=stamp(e),recorded_at=stamp(k),payload=p)
def run(path,v,ok=True):
    raw=v if isinstance(v,bytes) else json.dumps(v).encode()
    r=subprocess.run([sys.executable,'-I','-B',str(path)],input=raw,capture_output=True,timeout=30)
    if ok:
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stdout,r.stderr)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def make(before,after,ba,aa,e=4,k=4):
    q={};b={}
    for side,rows,ids in [('before',before,ba),('after',after,aa)]:
        s=dict(revisions=rows,effective_start=stamp(0),effective_end=stamp(e),known_start=stamp(0),known_end=stamp(k))
        h=digest(run(A,s));b[side]=s;b[side+'_surface_sha256']=h
        c=dict(surface=s,surface_sha256=h,entity_id=ENTITY,allowed_revision_ids=ids)
        q[side+'_query']=c;q[side+'_query_receipt_sha256']=digest(run(C,c))
    q['identity_delta_receipt_sha256']=digest(run(B,b))
    return q
def status(r,ids):return 'no_selection' if r is None else 'allowed_selected' if r['revision_id'] in ids else 'disallowed_selected'
def oracle(q,r):
    counts={c:0 for c in r['concordance_areas']}
    matrix={s:{t:0 for t in r['status_joint_areas'][s]} for s in r['status_joint_areas']}
    a=q['before_query'];b=q['after_query'];e=int(a['surface']['effective_end'][17:19]);k=int(a['surface']['known_end'][17:19])
    for i in range(e):
        for j in range(k):
            picks=[]
            for d in [a,b]:
                valid=[x for x in d['surface']['revisions'] if x['entity_id']==ENTITY and x['effective_at']<=stamp(i) and x['recorded_at']<=stamp(j)]
                picks.append(max(valid,key=lambda x:(x['effective_at'],x['recorded_at'])) if valid else None)
            x,y=picks;s,t=status(x,a['allowed_revision_ids']),status(y,b['allowed_revision_ids']);matrix[s][t]+=1
            if s==t=='allowed_selected':
                c=('same_identity' if x['revision_id']==y['revision_id'] else 'changed_identity')+('_equal_payload' if canon(x['payload'])==canon(y['payload']) else '_different_payload')
            else:c='withheld'
            counts[c]+=1
    assert counts==r['concordance_areas'],(counts,r['concordance_areas'])
    assert matrix==r['status_joint_areas']
class Tests(unittest.TestCase):
    def test_falsifier(self):
        a=[row('private-r',0,0,{'x':True})]
        for p,category in [({'x':True},'same_identity_equal_payload'),({'x':1},'same_identity_different_payload')]:
            q=make(a,[row('private-r',0,0,p)],['private-r'],['private-r']);r=run(F,q)
            self.assertEqual(r['concordance_areas'][category],16);oracle(q,r)
            self.assertNotIn('private-r',str(r));self.assertNotIn(ENTITY,str(r))
        q=make(a,[row('different',0,0,{'x':True})],['private-r'],['different'])
        self.assertEqual(run(F,q)['concordance_areas']['changed_identity_equal_payload'],16)
    def test_typed(self):
        for x,y in [({'x':0.0},{'x':-0.0}),({'x':1},{'x':1.0}),({}, {'x':None}),({'x':False},{'x':0})]:
            q=make([row('a',0,0,x)],[row('a',0,0,y)],['a'],['a'])
            self.assertEqual(run(F,q)['concordance_areas']['same_identity_different_payload'],16)
    def test_withheld(self):
        q=make([row('a',0,0,{})],[row('b',1,2,{})],['a'],[])
        r=run(F,q);self.assertEqual(r['concordance_areas']['withheld'],16);oracle(q,r)
    def test_seeded(self):
        rng=random.Random(124)
        for n in range(12):
            def rows():
                coords=rng.sample([(e,k) for e in range(5) for k in range(5)],4)
                return [row('r'+str(i),e,k,{'v':rng.choice([True,1,1.0,None,0.0,-0.0])}) for i,(e,k) in enumerate(coords)]
            q=make(rows(),rows(),['r0','r1'],['r1','r2']);oracle(q,run(F,q))
    def test_zero(self):
        q=make([],[],[],[],0,4);r=run(F,q)
        self.assertEqual(r['concordance_areas']['withheld'],0);self.assertEqual(r['availability'],'unavailable_zero_area')
    def test_invalid(self):
        q=make([],[],[],[])
        for key in ('before_query_receipt_sha256','after_query_receipt_sha256','identity_delta_receipt_sha256'):
            z=copy.deepcopy(q);z[key]='0'*64;run(F,z,False)
        z=copy.deepcopy(q);z['extra']=1;run(F,z,False)
        for raw in (b'{"x":1,"x":2}',b'\xff',b' '*(4*1024*1024+1)):run(F,raw,False)
    def test_late_future_and_changed(self):
        old=[row('a',1,0,{'x':1}),row('late',0,2,{'x':2}),row('future-only-secret',5,0,{'x':3})]
        new=[row('b',1,0,{'x':2}),row('late2',0,2,{'x':2})]
        q=make(old,new,['a','late','future-only-secret'],['b','late2']);r=run(F,q)
        self.assertEqual(r['concordance_areas']['changed_identity_different_payload'],12)
        self.assertNotIn('future-only-secret',str(r));oracle(q,r)
        z=copy.deepcopy(q);z['after_query']['entity_id']='other';run(F,z,False)
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l04';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'asof-surface-delta'/'surface_delta.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/F.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
