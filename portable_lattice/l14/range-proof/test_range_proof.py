"""Independent full-tree oracle and exact range proofs over synthetic inert tokens."""
import copy,hashlib,itertools,json,pathlib,random,struct,subprocess,sys,tempfile,types,unittest
HERE=pathlib.Path(__file__).resolve().parent
# Test fixtures also use only literal reviewed original bytes.
_raw=(HERE.parent/'inert_table.py').read_bytes()
assert len(_raw)==6389 and hashlib.sha256(_raw).hexdigest()=="fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"
inert_table=types.ModuleType("_l14_fixture_pinned")
inert_table.__file__=str(HERE.parent/'inert_table.py')
exec(compile(_raw,inert_table.__file__,"exec"),inert_table.__dict__)
D=b'L14-RANGE-v1\0'
def h(tag,*parts):return hashlib.sha256(D+tag+b'\0'+b''.join(parts)).digest()
def u(x):return struct.pack('>Q',x)
def frame(x):return u(len(x))+x
def line(tokens):return (','.join(tokens)+'\n').encode('ascii')
def bundle(rows,headers=('a','b')):
    return inert_table.encode({'headers':list(headers),'rows':list(rows)})
def tokens(b):
    r=[x.split(',') for x in b['transport'][:-1].split('\n')];return r[0],r[1:]
def full_oracle(b):
    header,rows=tokens(b);n=len(rows);c=len(header)
    hd=h(b'header',u(c),frame(line(header)))
    levels=[[h(b'leaf',hd,u(n),u(i),frame(line(r))) for i,r in enumerate(rows)]]
    if n:
        while len(levels[-1])>1:
            level=len(levels)-1;values=levels[-1];next_level=[]
            for j in range(0,len(values),2):
                part=[u(level+1),u(j//2),values[j]]
                next_level.append(h(b'pair',*part,values[j+1]) if j+1<len(values) else h(b'odd',*part))
            levels.append(next_level)
        tree=levels[-1][0]
    else:tree=h(b'empty',hd,u(0))
    root=h(b'root',hd,u(n),u(c),tree).hex()
    return root,hd.hex(),levels
class ProofTests(unittest.TestCase):
    def setUp(self):
        import range_proof
        self.m=range_proof
    def verify_case(self,b,start,end):
        root,hd,levels=full_oracle(b);header,rows=tokens(b)
        r=self.m.commit(b);self.assertEqual((r['root_sha256'],r['header_sha256']),(root,hd))
        p=self.m.prove(b,start,end)
        self.assertEqual((p['root_sha256'],p['header_sha256']),(root,hd))
        for item in p['siblings']:self.assertEqual(item['sha256'],levels[item['level']][item['index']].hex())
        self.assertEqual(self.m.verify(p,root,header,rows[start:end]),{'schema':'l14-range-verification-v1','verified':True,'root_sha256':root,'start':start,'end':end,'membership_rows':end-start})
        self.assertNotIn('L14_',json.dumps(p));self.assertNotIn('transport',p);self.assertNotIn('rows',p)
        return p
    def test_falsifier_duplicate_rows_distinct_positions(self):
        b=bundle([['same',-0.0],['same',-0.0],['private-hidden',7]])
        p=self.verify_case(b,0,1);q=self.verify_case(b,1,2)
        self.assertNotEqual(p['siblings'],q['siblings'])
        bad=copy.deepcopy(p);bad['start']=1;bad['end']=2
        header,rows=tokens(b)
        with self.assertRaises(ValueError):self.m.verify(bad,p['root_sha256'],header,rows[1:2])
    def test_odd_empty_and_full(self):
        for n in (0,1,2,3,5,7,9):
            b=bundle([[i,True] for i in range(n)])
            p=self.verify_case(b,0,n)
            self.assertEqual(p['siblings'],[])
        b=bundle([[1,2]]);self.verify_case(b,0,1)
        self.assertNotEqual(self.m.commit(bundle([]))['root_sha256'],self.m.commit(bundle([],('b','a')))['root_sha256'])
        self.assertNotEqual(self.m.commit(b)['root_sha256'],self.m.commit(bundle([[1,2],[1,2]]))['root_sha256'])
        with self.assertRaises(ValueError):self.m.prove(b,0,0)
    def test_all_small_ranges(self):
        for n in range(1,10):
            b=bundle([[i,i%2==0] for i in range(n)])
            for start in range(n):
                for end in range(start+1,n+1):
                    p=self.verify_case(b,start,end)
                    self.assertLessEqual(len(p['siblings']),2*((n-1).bit_length()))
    def test_seeded_ranges_and_typed_tokens(self):
        rng=random.Random(144)
        for _ in range(100):
            vals=[None,'',True,1,1.0,-0.0,0.0,2**1023,'=SUM(1)','雪']
            n=rng.randint(1,19);b=bundle([[rng.choice(vals),rng.choice(vals)] for _ in range(n)])
            start=rng.randrange(n);end=rng.randrange(start+1,n+1)
            self.verify_case(b,start,end)
        x=bundle([[-0.0,2**1023],[0.0,2**1023]])
        self.assertNotEqual(self.m.commit(x)['root_sha256'],self.m.commit(bundle([[0.0,2**1023],[-0.0,2**1023]]))['root_sha256'])
    def test_tampered_proof_and_root(self):
        b=bundle([[i,'x'] for i in range(9)]);p=self.verify_case(b,2,5);header,rows=tokens(b);root=p['root_sha256'];sel=rows[2:5]
        self.assertGreater(len(p['siblings']),1)
        bads=[]
        for key,val in [('root_sha256','0'*64),('header_sha256','0'*64),('row_count',10),('columns',3),('start',1),('end',6),('start',True)]:
            bads.append(dict(copy.deepcopy(p),**{key:val}))
        q=copy.deepcopy(p);q['siblings'][0]['sha256']='0'*64;bads.append(q)
        q=copy.deepcopy(p);q['siblings'][0]['index']+=1;bads.append(q)
        q=copy.deepcopy(p);q['siblings'].append(copy.deepcopy(q['siblings'][0]));bads.append(q)
        q=copy.deepcopy(p);q['siblings'].reverse();bads.append(q)
        q=copy.deepcopy(p);q['siblings'].pop();bads.append(q)
        for bad in bads:
            with self.subTest(bad=bad),self.assertRaises(ValueError):self.m.verify(bad,root,header,sel)
        for expected,hdr,data in [('0'*64,header,sel),(root,header[::-1],sel),(root,header,sel[::-1]),(root,header,sel[:-1]),(root,header,[[x.replace('L14_','L14_=',1) for x in sel[0]],*sel[1:]])]:
            with self.assertRaises(ValueError):self.m.verify(p,expected,hdr,data)
    def test_bundle_must_be_fully_verified(self):
        b=bundle([[1,2]])
        for bad in [dict(b,transport=b['transport'].replace('L14_','X14_',1)),dict(b,manifest=dict(b['manifest'],table_sha256='0'*64)),dict(b,extra='x')]:
            with self.assertRaises(ValueError):self.m.commit(bad)
            with self.assertRaises(ValueError):self.m.prove(bad,0,1)
    def test_cap_and_invalid_ranges(self):
        b=bundle([[i,i] for i in range(inert_table.MAX_ROWS)]);p=self.verify_case(b,998,1000)
        self.assertLessEqual(len(p['siblings']),20)
        for start,end in [(-1,3),(2,1),(0,1001),(True,1),(0,1.0),(0,0)]:
            with self.assertRaises(ValueError):self.m.prove(b,start,end)
        header,rows=tokens(b)
        for bad in [dict(p,row_count=1001),dict(p,siblings=p['siblings']*100)]:
            with self.assertRaises(ValueError):self.m.verify(bad,p['root_sha256'],header,rows[998:])
    def test_dependency_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp);q=p/'range-proof';q.mkdir()
            (q/'range_proof.py').write_bytes((HERE/'range_proof.py').read_bytes())
            (p/'inert_table.py').write_bytes((HERE.parent/'inert_table.py').read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
            r=subprocess.run([sys.executable,'-B',str(q/'range_proof.py')],input=self.m.encode({'operation':'commit','bundle':bundle([])}),capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse((p/'marker').exists())
    def test_cli(self):
        cmd=[sys.executable,'-B',str(HERE/'range_proof.py')]
        b=bundle([[1,2],[3,4],[5,6]]);hd,rows=tokens(b)
        c=self.m.commit(b);p=self.m.prove(b,1,2)
        requests=[({'operation':'commit','bundle':b},c),({'operation':'prove','bundle':b,'start':1,'end':2},p),({'operation':'verify','proof':p,'expected_root':c['root_sha256'],'header_tokens':hd,'selected_rows':rows[1:2]},self.m.verify(p,c['root_sha256'],hd,rows[1:2]))]
        for req,expected in requests:
            r=subprocess.run(cmd,input=self.m.encode(req),capture_output=True)
            self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,self.m.encode(expected)+b'\n')
        for bad in [dict(requests[-1][0],expected_root='0'*64),{'operation':'unknown'}]:
            r=subprocess.run(cmd,input=self.m.encode(bad),capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertEqual(r.stderr,b'{"error":{"code":"INVALID_INPUT"}}\n')
        for raw in [b'\xff',b'{"x":1,"x":2}',b' '* (self.m.MAX_INPUT_BYTES+1)]:
            r=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
