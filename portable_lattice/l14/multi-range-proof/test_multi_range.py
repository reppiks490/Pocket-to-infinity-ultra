"""Independent full-tree oracle and actual A separate-range parity; synthetic only."""
import base64,copy,hashlib,json,pathlib,random,struct,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
D=b'L14-RANGE-v1\0'
def h(tag,*parts):return hashlib.sha256(D+tag+b'\0'+b''.join(parts)).digest()
def u(x):return struct.pack('>Q',x)
def frame(x):return u(len(x))+x
def line(tokens):return (','.join(tokens)+'\n').encode()
def token(v):return 'L14_'+base64.urlsafe_b64encode(json.dumps(v,ensure_ascii=True,separators=(',',':'),allow_nan=False,sort_keys=True).encode()).decode().rstrip('=')
def bundle(rows,headers=('a','b')):
    table=dict(headers=list(headers),rows=list(rows));transport=''.join(','.join(token(v) for v in r)+'\n' for r in [table['headers'],*table['rows']])
    return dict(transport=transport,manifest=dict(schema='l14-inert-table-v1',rows=len(rows),columns=len(headers),transport_sha256=hashlib.sha256(transport.encode()).hexdigest(),table_sha256=hashlib.sha256(json.dumps(table,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()))
def tokens(b):
    lines=[x.split(',') for x in b['transport'][:-1].split('\n')];return lines[0],lines[1:]
def full_oracle(b):
    header,rows=tokens(b);n=len(rows);c=len(header);hd=h(b'header',u(c),frame(line(header)))
    levels=[[h(b'leaf',hd,u(n),u(i),frame(line(r))) for i,r in enumerate(rows)]]
    while len(levels[-1])>1:
        l=len(levels);v=levels[-1];levels.append([h(b'pair',u(l),u(i//2),v[i],v[i+1]) if i+1<len(v) else h(b'odd',u(l),u(i//2),v[i]) for i in range(0,len(v),2)])
    tree=levels[-1][0] if n else h(b'empty',hd,u(0))
    return h(b'root',hd,u(n),u(c),tree).hex(),levels
def ranges(indices):
    out=[]
    for i in sorted(indices):
        if out and out[-1]['end']==i:out[-1]['end']=i+1
        else:out.append(dict(start=i,end=i+1))
    return out
class MultiTests(unittest.TestCase):
    def setUp(self):
        import multi_range
        self.m=multi_range
    def verify_case(self,b,rs):
        hdr,rows=tokens(b);root,levels=full_oracle(b)
        indices=[i for r in rs for i in range(r['start'],r['end'])]
        p=self.m.prove(b,rs);self.assertEqual(p['root_sha256'],root)
        a=self.m._dependency();separate=[]
        for r in rs or [dict(start=0,end=0)]:
            one=a.prove(b,r['start'],r['end']);self.assertEqual(one['root_sha256'],root)
            self.assertTrue(a.verify(one,root,hdr,rows[r['start']:r['end']])['verified'])
            separate.extend(one['siblings'])
        # Independent top-down oracle: emit maximal subtrees disjoint
        # from selected absolute indices. Explicit odd shapes from full tree.
        frontier=[];chosen=set(indices);n=len(rows)
        def descend(level,index):
            lo=index*(1<<level);hi=min(n,(index+1)*(1<<level))
            if not any(lo<=i<hi for i in chosen):
                frontier.append(dict(level=level,index=index,sha256=levels[level][index].hex()));return
            if level:
                for child in (index*2,index*2+1):
                    if child<len(levels[level-1]):descend(level-1,child)
        if n:descend(len(levels)-1,0)
        self.assertEqual(p['siblings'],sorted(frontier,key=lambda x:(x['level'],x['index'])))
        for item in p['siblings']:
            self.assertEqual(item['sha256'],levels[item['level']][item['index']].hex())
            self.assertIn(item,separate)
        self.assertLessEqual(len(p['siblings']),len({(x['level'],x['index']) for x in separate}))
        verified=self.m.verify(p,root,hdr,[rows[i] for i in indices])
        self.assertTrue(verified['verified']);self.assertEqual(verified['membership_rows'],len(indices));self.assertEqual(verified['ranges'],rs)
        self.assertNotIn('L14_',json.dumps(p));self.assertNotIn('L14_',json.dumps(verified))
        return p
    def test_falsifier_disjoint_duplicates(self):
        b=bundle([['same',-0.0],['hidden',1],['same',-0.0],['hidden',2],['same',-0.0]])
        p=self.verify_case(b,[dict(start=0,end=1),dict(start=2,end=3),dict(start=4,end=5)])
        self.assertLess(len(p['siblings']),sum(len(self.m._dependency().prove(b,i,i+1)['siblings']) for i in (0,2,4)))
        q=self.m.prove(b,[dict(start=0,end=1)]);q['ranges']=[dict(start=2,end=3)]
        hdr,rows=tokens(b)
        with self.assertRaises(ValueError):self.m.verify(q,p['root_sha256'],hdr,[rows[2]])
    def test_exhaustive_subset(self):
        for n in range(1,8):
            b=bundle([[i,i%2==0] for i in range(n)])
            for mask in range(1,1<<n):self.verify_case(b,ranges(i for i in range(n) if mask>>i&1))
    def test_seeded_typed(self):
        rng=random.Random(148)
        vals=[None,True,1,1.0,-0.0,0.0,'','0001','=literal','雪',2**1023]
        for _ in range(100):
            n=rng.randint(1,20);b=bundle([[rng.choice(vals),rng.choice(vals)] for _ in range(n)])
            selected=rng.sample(range(n),rng.randint(1,n));self.verify_case(b,ranges(selected))
    def test_empty_odd_full_and_caps(self):
        self.verify_case(bundle([]),[])
        for n in (1,3,5,9,1000):
            b=bundle([[i,True] for i in range(n)])
            p=self.verify_case(b,[dict(start=0,end=n)]);self.assertEqual(p['siblings'],[])
        b=bundle([[i,i] for i in range(100)])
        with self.assertRaises(ValueError):self.m.prove(b,[dict(start=2*i,end=2*i+1) for i in range(self.m.MAX_RANGES+1)])
    def test_bad_ranges(self):
        b=bundle([[i,i] for i in range(5)])
        for rs in [[],[dict(start=0,end=0)],[dict(start=0,end=6)],[dict(start=True,end=2)],[dict(start=2,end=3),dict(start=0,end=1)],[dict(start=0,end=2),dict(start=1,end=3)],[dict(start=0,end=2),dict(start=2,end=3)]]:
            with self.assertRaises(ValueError):self.m.prove(b,rs)
        with self.assertRaises(ValueError):self.m.prove(bundle([]),[dict(start=0,end=0)])
    def test_tamper(self):
        b=bundle([[i,'x'] for i in range(9)]);rs=[dict(start=1,end=3),dict(start=5,end=7)]
        p=self.verify_case(b,rs);hdr,rows=tokens(b);selected=rows[1:3]+rows[5:7];root=p['root_sha256']
        for k,v in [('root_sha256','0'*64),('header_sha256','0'*64),('row_count',10),('columns',3),('ranges',[dict(start=0,end=2),dict(start=5,end=7)])]:
            with self.assertRaises(ValueError):self.m.verify(dict(p,**{k:v}),root,hdr,selected)
        for mod in ('duplicate','reorder','missing','digest','index'):
            q=copy.deepcopy(p)
            if mod=='duplicate':q['siblings'].append(q['siblings'][0])
            elif mod=='reorder':q['siblings'].reverse()
            elif mod=='missing':q['siblings'].pop()
            elif mod=='digest':q['siblings'][0]['sha256']='0'*64
            else:q['siblings'][0]['index']+=1
            with self.assertRaises(ValueError):self.m.verify(q,root,hdr,selected)
        for rt,header,data in [('0'*64,hdr,selected),(root,hdr[::-1],selected),(root,hdr,selected[::-1]),(root,hdr,selected[:-1])]:
            with self.assertRaises(ValueError):self.m.verify(p,rt,header,data)
    def test_dependency_marker_and_bundle(self):
        b=bundle([[1,2]])
        with self.assertRaises(ValueError):self.m.prove(dict(b,manifest=dict(b['manifest'],table_sha256='0'*64)),[dict(start=0,end=1)])
        for rel in ('inert_table.py','range-proof/range_proof.py'):
            with tempfile.TemporaryDirectory() as tmp:
                p=pathlib.Path(tmp);q=p/'multi-range-proof';q.mkdir();(p/'range-proof').mkdir()
                for path in ('inert_table.py','range-proof/range_proof.py'):(p/path).write_bytes((HERE.parent/path).read_bytes())
                (q/'multi_range.py').write_bytes((HERE/'multi_range.py').read_bytes())
                dep=p/rel;dep.write_bytes(dep.read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
                r=subprocess.run([sys.executable,'-B',str(q/'multi_range.py')],input=self.m.encode(dict(operation='prove',bundle=b,ranges=[dict(start=0,end=1)])),capture_output=True)
                self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse(dep.with_name('marker').exists())
    def test_cli(self):
        b=bundle([[i,i] for i in range(5)]);rs=[dict(start=0,end=1),dict(start=2,end=4)]
        p=self.m.prove(b,rs);hdr,rows=tokens(b)
        cmd=[sys.executable,'-B',str(HERE/'multi_range.py')]
        q=dict(operation='verify',proof=p,expected_root=p['root_sha256'],header_tokens=hdr,selected_rows=rows[:1]+rows[2:4])
        for req,expected in [(dict(operation='prove',bundle=b,ranges=rs),p),(q,self.m.verify(p,p['root_sha256'],hdr,rows[:1]+rows[2:4]))]:
            r=subprocess.run(cmd,input=self.m.encode(req),capture_output=True)
            self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,self.m.encode(expected)+b'\n')
        for raw in [b'\xff',b'{"x":1,"x":2}',self.m.encode(dict(q,expected_root='0'*64))]:
            r=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
