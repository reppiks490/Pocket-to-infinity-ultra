import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('proof_subsets.py')
C=ROOT/'portable_lattice/l14/proof-union/proof_union.py'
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
def table(n=9):
    return dict(headers=['name','value','flag'],rows=[['=literal' if i%2 else 'é',-0.0 if i%3 else 0,True] for i in range(n)])
def bound(t,l,r):
    bundle=get(I,dict(operation='encode',table=t));lines=[x.split(',') for x in bundle['transport'][:-1].split('\n')];header=lines[0];rows=lines[1:]
    lp=get(B,dict(operation='prove',bundle=bundle,ranges=ranges(l)));rp=get(B,dict(operation='prove',bundle=bundle,ranges=ranges(r)))
    q=dict(expected_root=lp['root_sha256'],header_tokens=header,left=dict(proof=lp,selected_rows=[rows[i] for i in sorted(l)]),right=dict(proof=rp,selected_rows=[rows[i] for i in sorted(r)]))
    q['union_sha256']=sha(get(C,q))
    return q,bundle,rows
def oracle_tree(rows,hdr):
    def u(n):return n.to_bytes(8,'big')
    def frame(b):return u(len(b))+b
    def h(tag,*parts):return hashlib.sha256(b'L14-RANGE-v1\0'+tag+b'\0'+b''.join(parts)).digest()
    n=len(rows);c=len(hdr);hd=h(b'header',u(c),frame((','.join(hdr)+'\n').encode('ascii')))
    lv=[[h(b'leaf',hd,u(n),u(i),frame((','.join(x)+'\n').encode('ascii'))) for i,x in enumerate(rows)]]
    while len(lv[-1])>1:
        cur=lv[-1];z=[];l=len(lv)
        for i in range(0,len(cur),2):
            if i+1==len(cur):z.append(h(b'odd',u(l),u(i//2),cur[i]))
            else:z.append(h(b'pair',u(l),u(i//2),cur[i],cur[i+1]))
        lv.append(z)
    root=h(b'root',hd,u(n),u(c),lv[-1][0] if n else h(b'empty',hd,u(0)))
    return lv,hd.hex(),root.hex()
def oracle_frontier(levels,indices):
    # Independent recursive full tree coverage; maximal hidden sibling nodes.
    if not indices:return []
    n=len(levels[0]);out=[]
    def walk(level,i):
        a=i*(1<<level);b=min(n,(i+1)*(1<<level))
        if not any(a<=x<b for x in indices):out.append(dict(level=level,index=i,sha256=levels[level][i].hex()));return
        if level:
            walk(level-1,i*2)
            if i*2+1<len(levels[level-1]):walk(level-1,i*2+1)
    walk(len(levels)-1,0)
    return sorted(out,key=lambda x:(x['level'],x['index']))
class Subsets(unittest.TestCase):
    def check(self,t,l,r):
        q,b,rows=bound(t,l,r);p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing proof subset receipt')
        x=json.loads(p.stdout);lv,hd,root=oracle_tree(rows,q['header_tokens'])
        self.assertEqual(x['expected_root'],root);self.assertEqual(x['union_sha256'],q['union_sha256'])
        self.assertEqual(x['counts'],dict(left=len(l),right=len(r),union=len(set(l)|set(r)),intersection=len(set(l)&set(r)),left_minus_right=len(set(l)-set(r))))
        for name,ids in [('intersection',set(l)&set(r)),('left_minus_right',set(l)-set(r))]:
            v=x[name];self.assertEqual(v['membership_rows'],len(ids));self.assertEqual(v['ranges'],ranges(ids))
            if not ids and rows:
                self.assertEqual(v['status'],'empty_subset_withheld');self.assertIsNone(v['proof']);self.assertIsNone(v['verification']);continue
            self.assertEqual(v['status'],'verified')
            want=get(B,dict(operation='prove',bundle=b,ranges=ranges(ids)));self.assertEqual(v['proof'],want)
            self.assertEqual(want['header_sha256'],hd);self.assertEqual(want['siblings'],oracle_frontier(lv,ids))
            vv=get(B,dict(operation='verify',proof=v['proof'],expected_root=root,header_tokens=q['header_tokens'],selected_rows=[rows[i] for i in sorted(ids)]))
            self.assertEqual(v['verification'],vv);self.assertEqual(v['proof_sha256'],sha(want));self.assertEqual(v['verification_sha256'],sha(vv))
        self.assertNotIn(b'L14_',p.stdout);return x
    def bad(self,q):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
    def test_odd_tree_overlap_duplicate_positions(self):
        r=self.check(table(9),[0,1,2,6,7],[1,2,3,4,7,8]);self.assertEqual(r['intersection']['membership_rows'],3);self.assertEqual(r['left_minus_right']['membership_rows'],2)
    def test_disjoint_withheld_intersection(self):
        self.check(table(7),[0,2,4],[1,3,5])
    def test_identical_withheld_difference(self):
        self.check(table(7),[0,1,5],[0,1,5])
    def test_empty_table_both_verified(self):self.check(table(0),[],[])
    def test_single_row(self):self.check(table(1),[0],[0])
    def test_all_rows_and_subset(self):self.check(table(12),list(range(12)),[1,3,8,11])
    def test_false_membership_and_tamper(self):
        q,_,rows=bound(table(9),[0,1,2],[1,2,3])
        x=copy.deepcopy(q);x['left']['selected_rows'][0]=rows[5];self.bad(x)
        x=copy.deepcopy(q);x['left']['proof']['ranges']=[dict(start=1,end=4)];self.bad(x)
        x=copy.deepcopy(q);x['left']['proof']['siblings'][0]['sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['expected_root']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['union_sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['header_tokens'][0]=rows[0][0];self.bad(x)
        x=copy.deepcopy(q);x['right']['selected_rows'][0]=rows[8];self.bad(x)
    def test_derived_range_cap(self):
        q,_,_=bound(table(34),list(range(34)),list(range(1,32,2)));self.bad(q)
    def test_exact_1000_rows(self):
        self.check(table(1000),[0,998,999],[1,998])
        q,_,_=bound(table(5),[1,2],[2,3]);q['left']['proof']['row_count']=1001;self.bad(q)
    def test_wire(self):
        q,_,_=bound(table(9),[0,1,2],[1,2,3]);raw=cj(q).encode();self.assertEqual(run(CLI,raw+b' '*(1048576-len(raw))).returncode,0);self.bad(raw+b' '*(1048577-len(raw)))
        for b in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(b)
    def test_seeded_full_tree_oracle(self):
        rng=random.Random(20261231)
        for _ in range(24):
            n=rng.randrange(1,18);l=[i for i in range(n) if rng.randrange(2)] or [0];r=[i for i in range(n) if rng.randrange(2)] or [n-1]
            self.check(table(n),l,r)
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l14d-test-') as d:
            t=Path(d)
            for p in (CLI,C,B,A,I):
                dst=t/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
            marker=t/'marker';p=t/C.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            q,_,_=bound(table(5),[1,2],[2,3]);x=run(t/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
