"""Independent typed Counter controls and literal CLI qualification."""
import collections,copy,hashlib,importlib.util,itertools,json,os,pathlib,random,struct,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SPEC=importlib.util.spec_from_file_location('three_way',HERE/'three_way.py')
mod=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(mod)
CLI=HERE/'three_way.py'
def typed(v):
    if type(v) is float:return ('real',struct.pack('>d',v))
    return (type(v).__name__,v)
def trow(r):return tuple((k,typed(v)) for k,v in sorted(r.items()))
def counter(rows):return collections.Counter(trow(r) for r in rows)
def idx(rows,keys):
    d=collections.defaultdict(collections.Counter)
    for row in rows:d[tuple(typed(row[k]) for k in keys)][trow(row)]+=1
    return d
def oracle(b,l,r,keys):
    B,L,R=map(lambda rows:idx(rows,keys),(b,l,r));result=collections.Counter();counts=collections.Counter();unresolved=[]
    for k in B.keys()|L.keys()|R.keys():
        x,y,z=B[k],L[k],R[k]
        # Independent definition: two divergent edits are the sole unresolved case.
        lc=x!=y;rc=x!=z
        if lc and rc and y!=z:counts['conflict']+=1;unresolved.append(k);continue
        if not lc and not rc:counts['unchanged']+=1;chosen=x
        elif lc and rc:counts['same_change']+=1;chosen=y
        elif lc:counts['left_only']+=1;chosen=y
        else:counts['right_only']+=1;chosen=z
        result.update(chosen)
    return None if unresolved else result,dict(counts)
def q(b,l,r,k=['id']):return dict(base=b,left=l,right=r,key_fields=k)
def row(k,v):return {'id':k,'v':v}
def enc(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def cli(req):
    raw=req if isinstance(req,bytes) else enc(req)
    env={'PATH':os.defpath,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'}
    return subprocess.run([sys.executable,'-B',str(CLI)],cwd=ROOT,env=env,input=raw,capture_output=True,timeout=30)
def validate(test,req,out):
    expected,counts=oracle(req['base'],req['left'],req['right'],req['key_fields'])
    test.assertEqual(out['group_counts'],{k:counts.get(k,0) for k in ('unchanged','left_only','right_only','same_change','conflict')})
    test.assertEqual(out['merge_available'],expected is not None)
    test.assertEqual(out['merged_rows'] is None,expected is None)
    test.assertEqual(out['merged_verification'] is None,expected is None)
    if expected is not None:
        test.assertEqual(counter(out['merged_rows']),expected)
        test.assertEqual(set(out['merged_verification']),{'base_to_merged','left_to_merged','right_to_merged'})
        for proof in out['merged_verification'].values():test.assertTrue(proof['inverse_verified'])
    for k in ('base_to_left','base_to_right'):test.assertTrue(out['branch_verification'][k]['inverse_verified'])
    test.assertEqual(sum(out['group_counts'].values()),len(out['groups']))
    # Independently hash each typed key and supplied group, not just summary counts.
    sides={side:collections.defaultdict(list) for side in ('base','left','right')}
    key_values={}
    for side in sides:
        for r in req[side]:
            key=[r[k] for k in req['key_fields']]
            token=enc(key);key_values[token]=key;sides[side][token].append(r)
    expected_groups={}
    for token in key_values:
        rows=[sides[side][token] for side in sides]
        x,y,z=map(counter,rows)
        status='conflict' if x!=y and x!=z and y!=z else 'unchanged' if x==y==z else 'same_change' if y==z else 'left_only' if x!=y else 'right_only'
        selected=None if status=='conflict' else rows[0 if status=='unchanged' else 1 if status in ('left_only','same_change') else 2]
        def dh(seq):return hashlib.sha256(enc(sorted(seq,key=enc))).hexdigest()
        expected_groups[hashlib.sha256(token).hexdigest()]=(status,{side:len(rs) for side,rs in zip(sides,rows)},
            {side:dh(rs) for side,rs in zip(sides,rows)},None if selected is None else len(selected),None if selected is None else dh(selected))
    test.assertEqual(len(expected_groups),len(out['groups']))
    for g in out['groups']:
        test.assertEqual((g['status'],g['counts'],g['row_multiset_sha256'],g['selected_count'],g['selected_multiset_sha256']),expected_groups[g['key_sha256']])
        test.assertEqual(g['duplicate_group'],max(g['counts'].values())>1)
class Tests(unittest.TestCase):
    def check(self,b,l,r,k=['id']):
        req=q(b,l,r,k);out=mod.preview(**req);validate(self,req,out);return out
    def test_disjoint_and_same_change(self):
        b=[row(1,'a'),row(2,'b'),row(3,'c')];l=[row(1,'L'),row(2,'b'),row(3,'X'),row(4,'new')];r=[row(1,'a'),row(2,'R'),row(3,'X'),row(4,'new')]
        out=self.check(b,l,r);self.assertEqual(out['group_counts'],{'unchanged':0,'left_only':1,'right_only':1,'same_change':2,'conflict':0})
        self.assertEqual(len(out['merged_rows']),4)
    def test_divergent_same_key_even_disjoint_fields_withheld(self):
        b=[{'id':1,'a':0,'b':0}];l=[{'id':1,'a':1,'b':0}];r=[{'id':1,'a':0,'b':1}]
        out=self.check(b,l,r);self.assertFalse(out['merge_available'])
    def test_duplicate_conflict_and_identical_add_once(self):
        a,b=row(1,'a'),row(1,'b')
        self.check([a,a],[a,b],[a,a,b])
        out=self.check([a],[a,b,b],[a,b,b]);self.assertEqual(counter(out['merged_rows']),counter([a,b,b]))
    def test_delete_modify_conflict_and_both_delete(self):
        a,b=row(1,'a'),row(1,'b')
        self.assertFalse(self.check([a],[],[b])['merge_available'])
        self.assertEqual(self.check([a],[],[])['merged_rows'],[])
    def test_typed_composite_keys_values_and_absence(self):
        values=[True,1,1.0,'1',-0.0,0.0,False,0,'0']
        b=[{'id':x,'tag':'é','v':None} for x in values]
        l=copy.deepcopy(b);del l[0]['v'];r=copy.deepcopy(b);r[1]['v']=0
        out=self.check(b,l,r,['id','tag']);self.assertEqual(len(out['groups']),len(values))
        self.assertEqual(counter(out['merged_rows']),counter([l[0],r[1],*b[2:]]))
    def test_empty_and_single_side_noop(self):
        self.check([],[],[]);self.check([],[row(1,0)],[]);self.check([row(1,1)],[row(1,1)],[row(1,1)])
    def test_exhaustive_multiplicity(self):
        a,b=row(1,'a'),row(1,'b');states=[[],[a],[b],[a,a],[a,b],[b,b]]
        for x,y,z in itertools.product(states,repeat=3):
            with self.subTest(x=x,y=y,z=z):self.check(x,y,z)
    def test_seeded_and_symmetry(self):
        rng=random.Random(895)
        for i in range(96):
            vals=[True,1,1.0,'1',-0.0,0.0,'a',None]
            def rows():return [row(rng.choice(vals[:-1]),rng.choice(vals)) for _ in range(rng.randrange(9))]
            b,l,r=rows(),rows(),rows();out=self.check(b,l,r);rev=self.check(b,r,l)
            self.assertEqual(out['merge_available'],rev['merge_available'])
            if out['merge_available']:self.assertEqual(counter(out['merged_rows']),counter(rev['merged_rows']))
            self.assertEqual(out['group_counts']['left_only'],rev['group_counts']['right_only'])
            self.assertEqual(out['group_counts']['conflict'],rev['group_counts']['conflict'])
            for x in (b,l,r):rng.shuffle(x)
            self.assertEqual(mod.preview(**q(b,l,r)),out)
    def test_receipt_tamper_exact_types(self):
        req=q([row(1,'a')],[row(1,'b')],[row(1,'a')]);out=mod.preview(**req)
        self.assertEqual(mod.preview(**req,expected_receipt=out),out)
        for bad in (dict(out,merge_available=1),dict(out,groups=[]),dict(out,merged_rows=[row(1,'fake')]),dict(out,group_counts=dict(out['group_counts'],left_only=True))):
            with self.assertRaises(ValueError):mod.preview(**req,expected_receipt=bad)
    def test_invalid_api(self):
        for req in [q([{'id':None}],[],[]),q([],[],[{}]),q([],[],[row(1,[])]) ,q([],[],[row(1,float('nan'))]),q([],[],[row(2**53,0)]),q([],[],[],[]),q([],[],[],['id','id']),q([{'id':1,'v':'a'*4097}],[],[])]:
            with self.subTest(req=req),self.assertRaises(ValueError):mod.preview(**req)
    def test_limit_and_combined_result_refusal(self):
        self.check([], [row(i,0) for i in range(1000)], [])
        for req in [q([], [row(i,0) for i in range(1001)], []),q([], [row(i,0) for i in range(501)], [row(i,0) for i in range(501,1002)]),q([row(0,'x'*4096)]*300,[],[]),q([],[row(i,'x'*4096) for i in range(140)],[])]:
            with self.assertRaises(ValueError):mod.preview(**req)
    def test_actual_cli(self):
        cases=[q([row(1,0)],[row(1,1)],[row(1,0)]),q([row(1,0)],[row(1,1)],[row(1,2)]),q([],[],[]),q([], [row(i,0) for i in range(1000)], [])]
        for req in cases:
            x=cli(req);self.assertEqual((x.returncode,x.stderr),(0,b''));out=json.loads(x.stdout);validate(self,req,out)
            self.assertEqual(out,mod.preview(**req))
        # Exact transport cap via valid whitespace padding.
        raw=enc(cases[2]);limit=4*1024*1024;padded=raw+b' '*(limit-len(raw))
        self.assertEqual(cli(padded).returncode,0)
        refusals=[padded+b' ',b'{}',b'\xff',b'{"base":[],"base":[],"left":[],"right":[],"key_fields":["id"]}',b'{"base":[{"id":NaN}],"left":[],"right":[],"key_fields":["id"]}',enc(q([{'id':None}],[],[])),enc(dict(cases[0],expected_receipt={})),enc(dict(cases[0],extra=True))]
        for r in refusals:
            x=cli(r);self.assertEqual((x.returncode,x.stdout),(2,b''),x.stderr);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
