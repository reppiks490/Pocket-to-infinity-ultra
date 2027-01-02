"""Independent synthetic full-tree and actual B proof union comparison."""
import base64,copy,hashlib,json,pathlib,random,struct,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
D=b'L14-RANGE-v1\0'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,separators=(',',':'),allow_nan=False,sort_keys=True).encode()
def h(tag,*parts):return hashlib.sha256(D+tag+b'\0'+b''.join(parts)).digest()
def u(x):return struct.pack('>Q',x)
def frame(x):return u(len(x))+x
def line(tokens):return (','.join(tokens)+'\n').encode()
def token(v):return 'L14_'+base64.urlsafe_b64encode(canon(v)).decode().rstrip('=')
def bundle(rows,headers=('a','b')):
    table=dict(headers=list(headers),rows=list(rows));transport=''.join(','.join(token(v) for v in r)+'\n' for r in [table['headers'],*table['rows']])
    return dict(transport=transport,manifest=dict(schema='l14-inert-table-v1',rows=len(rows),columns=len(headers),transport_sha256=sha(transport.encode()),table_sha256=sha(canon(table))))
def tokens(b):
    lines=[x.split(',') for x in b['transport'][:-1].split('\n')];return lines[0],lines[1:]
def ranges(indices):
    out=[]
    for i in sorted(indices):
        if out and out[-1]['end']==i:out[-1]['end']=i+1
        else:out.append(dict(start=i,end=i+1))
    return out
def independent_proof(b,indices):
    header,rows=tokens(b);n=len(rows);c=len(header);hd=h(b'header',u(c),frame(line(header)))
    levels=[[h(b'leaf',hd,u(n),u(i),frame(line(r))) for i,r in enumerate(rows)]]
    while len(levels[-1])>1:
        l=len(levels);v=levels[-1];levels.append([h(b'pair',u(l),u(i//2),v[i],v[i+1]) if i+1<len(v) else h(b'odd',u(l),u(i//2),v[i]) for i in range(0,len(v),2)])
    tree=levels[-1][0] if n else h(b'empty',hd,u(0));root=h(b'root',hd,u(n),u(c),tree).hex()
    selected=set(indices);frontier=[]
    def descend(level,index):
        lo=index*(1<<level);hi=min(n,(index+1)*(1<<level))
        if not any(lo<=i<hi for i in selected):
            frontier.append(dict(level=level,index=index,sha256=levels[level][index].hex()));return
        if level:
            for child in (index*2,index*2+1):
                if child<len(levels[level-1]):descend(level-1,child)
    if n:descend(len(levels)-1,0)
    return dict(schema='l14-multi-range-proof-v1',root_sha256=root,header_sha256=hd.hex(),row_count=n,columns=c,ranges=ranges(indices),siblings=sorted(frontier,key=lambda x:(x['level'],x['index'])))
class UnionTests(unittest.TestCase):
    def setUp(self):
        import proof_union
        self.m=proof_union
    def parents(self,b,left,right):
        bmod=self.m._dependency();hdr,rows=tokens(b)
        lp=bmod.prove(b,ranges(left));rp=bmod.prove(b,ranges(right))
        req=dict(expected_root=lp['root_sha256'],header_tokens=hdr,
                 left=dict(proof=lp,selected_rows=[rows[i] for i in sorted(left)]),
                 right=dict(proof=rp,selected_rows=[rows[i] for i in sorted(right)]))
        return req
    def verify_case(self,b,left,right):
        q=self.parents(b,left,right);r=self.m.reconcile(q)
        union=sorted(set(left)|set(right));expected=independent_proof(b,union)
        self.assertEqual(r['union_proof'],expected)
        bmod=self.m._dependency();self.assertEqual(r['union_proof'],bmod.prove(b,ranges(union)))
        hdr,rows=tokens(b)
        self.assertEqual(r['union_verification'],bmod.verify(expected,q['expected_root'],hdr,[rows[i] for i in union]))
        self.assertEqual(r['counts']['union_membership_rows'],len(union))
        self.assertEqual(r['counts']['overlapping_membership_rows'],len(set(left)&set(right)))
        self.assertEqual(r['counts']['union_siblings'],len(expected['siblings']))
        self.assertEqual(r['union_proof_sha256'],sha(canon(expected)))
        self.assertEqual(r['union_verification_sha256'],sha(canon(r['union_verification'])))
        self.assertNotIn('L14_',json.dumps(r));self.assertNotIn('selected_rows',json.dumps(r));self.assertNotIn('transport',json.dumps(r))
        return r
    def test_falsifier_redundant_and_coalesced(self):
        b=bundle([['same',-0.0] if i%2==0 else [i,'hidden'] for i in range(9)])
        r=self.verify_case(b,[1,2,3,6,7],[2,3,4,8])
        self.assertEqual(r['union_proof']['ranges'],[dict(start=1,end=5),dict(start=6,end=9)])
        self.assertEqual(r['counts']['overlapping_membership_rows'],2)
        self.assertLess(r['counts']['union_siblings'],r['counts']['left_siblings']+r['counts']['right_siblings'])
    def test_exhaustive_pairs(self):
        for n in range(1,6):
            b=bundle([[i,i%2==0] for i in range(n)])
            sets=[[i for i in range(n) if mask>>i&1] for mask in range(1,1<<n)]
            for left in sets:
                for right in sets:self.verify_case(b,left,right)
    def test_seeded_typed(self):
        rng=random.Random(1414);vals=[None,True,1,1.0,-0.0,0.0,'','0001','=literal','雪',2**1023]
        for _ in range(100):
            n=rng.randrange(1,20);b=bundle([[rng.choice(vals),rng.choice(vals)] for _ in range(n)])
            l=rng.sample(range(n),rng.randint(1,n));r=rng.sample(range(n),rng.randint(1,n))
            self.verify_case(b,l,r)
    def test_empty_full_and_identical(self):
        self.verify_case(bundle([]),[],[])
        b=bundle([[i,i] for i in range(5)])
        self.verify_case(b,[0,1],[2,3,4]);self.verify_case(b,[0,2,4],[0,2,4])
    def test_mismatch_tamper_and_unknown_input(self):
        b=bundle([[i,i] for i in range(9)]);q=self.parents(b,[1,2,3],[2,3,4])
        for kind in ('root','header','count','column','other_root','overlap','missing','sibling','duplicate_sibling','bundle'):
            r=copy.deepcopy(q)
            if kind=='root':r['expected_root']='0'*64
            elif kind=='header':r['header_tokens'].reverse()
            elif kind=='count':r['right']['proof']['row_count']+=1
            elif kind=='column':r['right']['proof']['columns']+=1
            elif kind=='other_root':
                other=bundle([[i,99] for i in range(9)]);r['right']=self.parents(other,[1,2,3],[2,3,4])['right']
            elif kind=='overlap':r['right']['selected_rows'][0][0]=token(77)
            elif kind=='missing':r['right']['selected_rows'].pop()
            elif kind=='sibling':r['right']['proof']['siblings'][0]['sha256']='0'*64
            elif kind=='duplicate_sibling':r['right']['proof']['siblings'].append(r['right']['proof']['siblings'][0])
            else:r['bundle']=b
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.m.reconcile(r)
    def test_node_conflict_guard(self):
        nodes={};self.m._put(nodes,(0,1),b'a'*32);self.m._put(nodes,(0,1),b'a'*32)
        with self.assertRaises(ValueError):self.m._put(nodes,(0,1),b'b'*32)
        self.assertEqual(nodes,{(0,1):b'a'*32})
    def test_union_range_cap(self):
        b=bundle([[i,i] for i in range(65)]);q=self.parents(b,list(range(0,64,4)),list(range(2,64,4)))
        with self.assertRaises(ValueError):self.m.reconcile(q)
    def test_no_full_bundle_prover_used(self):
        b=bundle([[i,i] for i in range(7)]);q=self.parents(b,[0,2],[2,4]);dep=self.m._dependency();a=dep._dependency()
        old_prove=dep.prove;old_prepare=a._prepare
        def forbidden(*args,**kwargs):raise AssertionError("Full bundle route forbidden")
        try:
            dep.prove=forbidden;a._prepare=forbidden
            self.assertTrue(self.m.reconcile(q)['union_verification']['verified'])
        finally:dep.prove=old_prove;a._prepare=old_prepare
    def test_dependency_markers(self):
        b=bundle([[1,2],[3,4]]);q=self.parents(b,[0],[1])
        for rel in ('inert_table.py','range-proof/range_proof.py','multi-range-proof/multi_range.py'):
            with tempfile.TemporaryDirectory() as tmp:
                p=pathlib.Path(tmp);sub=p/'proof-union';sub.mkdir();(p/'range-proof').mkdir();(p/'multi-range-proof').mkdir()
                for path in ('inert_table.py','range-proof/range_proof.py','multi-range-proof/multi_range.py'):(p/path).write_bytes((HERE.parent/path).read_bytes())
                (sub/'proof_union.py').write_bytes((HERE/'proof_union.py').read_bytes())
                dep=p/rel;dep.write_bytes(dep.read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
                r=subprocess.run([sys.executable,'-B',str(sub/'proof_union.py')],input=canon(q),capture_output=True)
                self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse(dep.with_name('marker').exists())
    def test_actual_cli(self):
        cmd=[sys.executable,'-B',str(HERE/'proof_union.py')]
        for q in (self.parents(bundle([[i,i] for i in range(6)]),[0,2,3],[2,4]),self.parents(bundle([]),[],[])):
            r=subprocess.run(cmd,input=canon(q),capture_output=True);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,canon(self.m.reconcile(q))+b'\n')
        for raw in (b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):
            r=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
