import collections,copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('cross_root_comparison.py')
B=ROOT/'portable_lattice/l14/multi-range-proof/multi_range.py'
A=ROOT/'portable_lattice/l14/range-proof/range_proof.py'
I=ROOT/'portable_lattice/l14/inert_table.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def ranges(indices):
    out=[]
    for i in sorted(indices):
        if out and out[-1]['end']==i:out[-1]['end']=i+1
        else:out.append(dict(start=i,end=i+1))
    return out
def side(t,ids):
    b=get(I,dict(operation='encode',table=t));lines=[x.split(',') for x in b['transport'][:-1].split('\n')]
    p=get(B,dict(operation='prove',bundle=b,ranges=ranges(ids)))
    q=dict(proof=p,expected_root=p['root_sha256'],header_tokens=lines[0],selected_rows=[lines[i+1] for i in sorted(ids)])
    return dict(request=q,receipt_sha256=sha(get(B,dict(operation='verify',**q))))
def bind(t,u,pairs,ls=None,rs=None):
    l=side(t,[a for a,b in pairs] if ls is None else ls);r=side(u,[b for a,b in pairs] if rs is None else rs)
    return dict(left=l,right=r,pairs=[dict(left_index=a,right_index=b) for a,b in pairs])
def sample():
    t=dict(headers=['name','value','flag'],rows=[['=literal',-0.0,None],['é',1,True],['hidden-left',0,'']])
    u=dict(headers=t['headers'],rows=[['é',1,True],['hidden-right',2,''],['=literal',0.0,'']])
    return t,u,[(0,2),(1,0)]
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
def typed(v):return KINDS[type(v)],v.hex() if type(v) is float else v
def oracle(t,u,pairs):
    equal=changed=0;tot=collections.Counter();types=collections.Counter();w=[]
    for a,b in pairs:
        count=collections.Counter()
        for x,y in zip(t['rows'][a],u['rows'][b]):
            k,v=typed(x);j,z=typed(y)
            if (k,v)==(j,z):count['unchanged']+=1
            else:
                count['same_type_changed' if k==j else 'type_changed']+=1;types[k,j]+=1
        same=count['unchanged']==len(t['headers']);equal+=same;changed+=not same
        tot.update(count);w.append((a,b,same,count))
    return equal,changed,tot,types,w
class CrossRoot(unittest.TestCase):
    def check(self,t,u,pairs):
        q=bind(t,u,pairs);p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);x=json.loads(p.stdout)
        a,b,c,types,w=oracle(t,u,pairs)
        self.assertEqual(x['left_root_sha256'],q['left']['request']['expected_root']);self.assertEqual(x['right_root_sha256'],q['right']['request']['expected_root'])
        self.assertEqual(x['left_receipt_sha256'],q['left']['receipt_sha256']);self.assertEqual(x['right_receipt_sha256'],q['right']['receipt_sha256'])
        self.assertEqual(x['counts'],dict(paired_rows=len(pairs),unchanged_rows=a,changed_rows=b,compared_cells=len(pairs)*len(t['headers']),unchanged_cells=c['unchanged'],same_type_changed_cells=c['same_type_changed'],type_changed_cells=c['type_changed']))
        self.assertEqual({(z['left_kind'],z['right_kind']):z['changed_count'] for z in x['changed_cell_type_counts']},types)
        for z,(l,r,same,n) in zip(x['row_witnesses'],w):
            self.assertEqual((z['left_index'],z['right_index'],z['unchanged']), (l,r,same))
            self.assertEqual(z['cell_counts'],dict(unchanged=n['unchanged'],same_type_changed=n['same_type_changed'],type_changed=n['type_changed']))
            for k,i in [('left',l),('right',r)]:
                rq=q[k]['request'];ids=[i for a in rq['proof']['ranges'] for i in range(a['start'],a['end'])]
                self.assertEqual(z[k+'_content_sha256'],sha(rq['selected_rows'][ids.index(i)]))
            self.assertEqual(z['left_content_sha256']==z['right_content_sha256'],same)
        self.assertNotIn(b'L14_',p.stdout);self.assertNotIn(b'=literal',p.stdout);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout);self.assertEqual(json.loads(x.stderr)['error']['code'],'INVALID_INPUT')
    def test_reorder_signed_zero_null_empty(self):
        x=self.check(*sample());self.assertEqual(x['counts']['same_type_changed_cells'],1);self.assertEqual(x['counts']['type_changed_cells'],1)
    def test_equal_selected_hidden_different(self):
        a=dict(headers=['x'],rows=[[1],[2]]);b=dict(headers=['x'],rows=[[1],[3]])
        x=self.check(a,b,[(0,0)]);self.assertEqual(x['counts']['changed_rows'],0)
    def test_typed_values(self):
        a=dict(headers=['a','b','c','d','e','f'],rows=[[True,1,1.0,None,'1',-0.0]])
        b=dict(headers=a['headers'],rows=[[1,1.0,'1','',True,0.0]])
        x=self.check(a,b,[(0,0)]);self.assertEqual(x['counts']['type_changed_cells'],5)
    def test_duplicate_rows_positions_not_inferred(self):
        a=dict(headers=['x'],rows=[[1],[1],[2]]);b=dict(headers=['x'],rows=[[2],[1],[1],[9]])
        self.check(a,b,[(1,1),(0,2)])
    def test_same_root_refused(self):
        t,_,pairs=sample();self.bad(bind(t,t,[(0,0)]))
    def test_different_headers_valid_proof_refused(self):
        t,u,pairs=sample();u['headers']=['different','value','flag'];self.bad(bind(t,u,pairs))
    def test_bad_pairs(self):
        t,u,pairs=sample();q=bind(t,u,pairs)
        for p in ([],[dict(left_index=0,right_index=2)],[dict(left_index=0,right_index=2),dict(left_index=0,right_index=0)],[dict(left_index=0,right_index=2),dict(left_index=1,right_index=2)],[dict(left_index=0,right_index=1),dict(left_index=1,right_index=0)],[dict(left_index=False,right_index=2),dict(left_index=1,right_index=0)]):
            self.bad(dict(q,pairs=p))
    def test_stale_and_tamper(self):
        q=bind(*sample())
        for side_name in ('left','right'):
            x=copy.deepcopy(q);x[side_name]['receipt_sha256']='0'*64;self.bad(x)
            for k in ('expected_root','header_tokens','selected_rows'):
                x=copy.deepcopy(q);r=x[side_name]['request']
                if k=='expected_root':r[k]='0'*64
                elif k=='header_tokens':r[k][0]=r[k][1]
                else:r[k][0][0]=r[k][0][1]
                self.bad(x)
            x=copy.deepcopy(q);x[side_name]['request']['proof']['siblings'][0]['sha256']='0'*64;self.bad(x)
    def test_exact_cap_and_1000(self):
        a=dict(headers=['x'],rows=[[i] for i in range(1000)]);b=dict(headers=['x'],rows=[[i+1] for i in range(1000)])
        self.check(a,b,[(i,i) for i in range(128)]);self.bad(bind(a,b,[(i,i) for i in range(129)]))
        self.check(a,b,[(999,998)])
    def test_wire(self):
        q=cj(bind(*sample())).encode();self.assertEqual(run(CLI,q+b' '*(1048576-len(q))).returncode,0);self.bad(q+b' '*(1048577-len(q)))
        for raw in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(raw)
    def test_seeded(self):
        rng=random.Random(20261231);v=[None,'',False,True,1,1.0,0.0,-0.0,'é','=literal']
        for _ in range(20):
            n=rng.randrange(1,16);a=dict(headers=['a','b','c'],rows=[[rng.choice(v) for _ in range(3)] for i in range(n)])
            b=copy.deepcopy(a);rng.shuffle(b['rows']);b['rows'].append(['different',0,False])
            ids=list(range(n));ls=rng.sample(ids,rng.randrange(1,n+1));rs=rng.sample(ids,len(ls));self.check(a,b,list(zip(ls,rs)))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l14e-test-') as d:
            t=Path(d)
            for p in (CLI,B,A,I):
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),bind(*sample()));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
