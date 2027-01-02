import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest,base64,struct
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent/'multi-range-proof'/'multi_range.py';I=P.parent/'inert_table.py';G=P/'proof_partition.py'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q,ok=True):
    r=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else enc(q),capture_output=True,timeout=30)
    if ok:
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def ranges(xs):
    out=[]
    for x in sorted(xs):
        if out and out[-1]['end']==x:out[-1]['end']=x+1
        else:out.append(dict(start=x,end=x+1))
    return out
def fixture(rows,parent,groups,residual):
    bundle=run(I,dict(operation='encode',table=dict(headers=['a','b'],rows=rows)))
    tokens=[x.split(',') for x in bundle['transport'].strip().split('\n')]
    proof=run(B,dict(operation='prove',bundle=bundle,ranges=ranges(parent)))
    q=dict(proof=proof,expected_root=proof['root_sha256'],header_tokens=tokens[0],selected_rows=[tokens[i+1] for i in sorted(parent)])
    v=run(B,dict(operation='verify',**q))
    req=dict(parent_request=q,parent_receipt_sha256=sha(enc(v)),groups=[dict(group_id='g'+str(i),ranges=ranges(g)) for i,g in enumerate(groups)],residual_ranges=ranges(residual))
    return req,bundle,tokens
def oracle_tree(tokens):
    # Independent full tree from original exact token lines, struct.pack.
    n=len(tokens)-1;c=len(tokens[0]);u=lambda x:struct.pack('>Q',x)
    def frame(b):return u(len(b))+b
    def H(tag,*fields):return hashlib.sha256(b'L14-RANGE-v1\0'+tag+b'\0'+b''.join(fields)).digest()
    def line(x):return (','.join(x)+'\n').encode('ascii')
    h=H(b'header',u(c),frame(line(tokens[0])));levels=[[H(b'leaf',h,u(n),u(i),frame(line(row))) for i,row in enumerate(tokens[1:])]]
    while len(levels[-1])>1:
        src=levels[-1];lev=len(levels);dst=[]
        for j in range(0,len(src),2):
            dst.append(H(b'pair',u(lev),u(j//2),src[j],src[j+1]) if j+1<len(src) else H(b'odd',u(lev),u(j//2),src[j]))
        levels.append(dst)
    return H(b'root',h,u(n),u(c),levels[-1][0]).hex(),levels
def oracle(q,bundle,tokens,out):
    root,levels=oracle_tree(tokens);assert root==q['parent_request']['expected_root']
    union=[]
    for g,y in zip(q['groups'],out['groups']):
        actual=run(B,dict(operation='prove',bundle=bundle,ranges=g['ranges']))
        assert actual==y['proof']
        indices=[i for r in g['ranges'] for i in range(r['start'],r['end'])];union+=indices
        for s in y['proof']['siblings']:assert levels[s['level']][s['index']].hex()==s['sha256']
        vv=run(B,dict(operation='verify',proof=y['proof'],expected_root=root,header_tokens=tokens[0],selected_rows=[tokens[i+1] for i in indices]))
        assert vv==y['verification']
    assert out['covered_union']['proof']==run(B,dict(operation='prove',bundle=bundle,ranges=ranges(union)))
    assert out['covered_membership_rows']==len(union)
class Tests(unittest.TestCase):
    def test_partial_duplicate(self):
        q,b,t=fixture([['same',-0.0]]*5,[0,2,4],[[0],[4]],[2])
        y=run(G,q);oracle(q,b,t,y)
        self.assertEqual(y['residual_membership_rows'],1);self.assertFalse(y['complete_parent_partition'])
        self.assertNotEqual(y['groups'][0]['proof'],y['groups'][1]['proof'])
        self.assertNotIn('L14_',str(y))
    def test_full(self):
        q,b,t=fixture([[True,0],[False,1],[None,''],['x',0.0]],[0,1,2,3],[[0,3],[1,2]],[])
        y=run(G,q);oracle(q,b,t,y)
        self.assertTrue(y['complete_parent_partition'])
        self.assertEqual(y['covered_union']['proof'],q['parent_request']['proof'])
    def test_seeded(self):
        rng=random.Random(1407)
        for _ in range(14):
            n=rng.randint(3,10);rows=[[rng.choice([True,1,1.0,None,'=literal']),rng.choice([-0.0,0.0,'',0])] for i in range(n)]
            p=sorted(rng.sample(range(n),rng.randint(2,n)));groups=[p[::2],p[1::2]]
            q,b,t=fixture(rows,p,groups,[]);oracle(q,b,t,run(G,q))
    def test_invalid(self):
        q,b,t=fixture([['s',1]]*5,[0,2,4],[[0],[4]],[2])
        for f in [lambda x:x.update(parent_receipt_sha256='0'*64),lambda x:x['groups'][0].update(ranges=ranges([1])),lambda x:x['groups'][0].update(ranges=ranges([2])),lambda x:x.update(residual_ranges=[]),lambda x:x['groups'][1].update(group_id='g0'),lambda x:x['groups'][0]['ranges'][0].update(start=True),lambda x:x['parent_request']['selected_rows'][0].__setitem__(0,'L14_Im8i')]:
            z=copy.deepcopy(q);f(z);run(G,z,False)
        for raw in (b'{"x":1,"x":2}',b'\xff',b' '*(1024*1024+1)):run(G,raw,False)
    def test_actual_1000_rows_eight_groups(self):
        rows=[['same',0]]*1000;parent=list(range(1000));groups=[list(range(i*125,(i+1)*125)) for i in range(8)]
        q,b,t=fixture(rows,parent,groups,[]);y=run(G,q)
        self.assertTrue(y['complete_parent_partition']);self.assertEqual(len(y['groups']),8)
        oracle(q,b,t,y)
        z=copy.deepcopy(q);z['groups'].append(z['groups'][0]);run(G,z,False)
    def test_union_range_limit(self):
        # Each group <=16 ranges, residual <=16, but combined selected
        # union has 17 separate ranges, so B union cap refuses.
        p=list(range(33));g=list(range(0,33,2));rr=list(range(1,33,2))
        q,b,t=fixture([['x',0]]*33,p,[g[:8],g[8:]],rr)
        run(G,q,False)
    def test_wire_and_empty(self):
        q,b,t=fixture([['x',0]]*3,[0,1,2],[[0],[1,2]],[])
        raw=enc(q);self.assertEqual(run(G,raw+b' '*(1024*1024-len(raw))),run(G,q))
        z,b,t=fixture([],[],[],[]);run(G,z,False)
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l14';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'multi-range-proof'/'multi_range.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+",'w').close()\n").encode())
            run(d/P.name/G.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
