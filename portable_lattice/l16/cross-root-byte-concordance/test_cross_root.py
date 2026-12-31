import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile,shutil,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent;E=P.parent/'byte-range-cover'/'byte_range_cover.py';F=P/'cross_root_concordance.py'
spec=importlib.util.spec_from_file_location('exact_test_E',E);api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def b64(b):return base64.b64encode(b).decode()
def run(p,q,ok=True):
    v=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=60)
    if ok:
        assert v.returncode==0,v.stderr;return json.loads(v.stdout)
    assert v.returncode==2 and not v.stdout,(v.returncode,v.stderr)
def parts(raw):
    z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def cover(raw,ords,ranges,header=None):
    # Synthetic fixture generation only; consumer never invokes prove.
    D=api.D;counts,meta=D.metadata(raw);tree=D.levels(meta);source=header or sha(raw)
    root=D.root_hash(source,len(raw),counts,tree[-1][0] if meta else D.h(b'empty'))
    coords=D.frontier(len(meta),[i-1 for i in sorted(ords)])
    proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[meta[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=i,sha256=tree[l][i].hex()) for l,i in coords])
    p=dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=b64(parts(raw)[i-1])) for i in sorted(ords)])
    q=dict(physical_request=p,verification_receipt_sha256=digest(D.verify(p)),ranges=[dict(range_id=i,start_offset=a,end_offset_exclusive=b) for i,a,b in ranges])
    return dict(cover_request=q,cover_receipt_sha256=digest(api.audit(q)))
def req(l,r,lp,rp):return dict(left=l,right=r,range_pairs=[dict(left_range_id=a,right_range_id=b) for a,b in zip(lp,rp)])
def dense(raw,ords):
    out={};pos=0
    for i,p in enumerate(parts(raw),1):
        if i in ords:out.update({pos+j:b for j,b in enumerate(p)})
        pos+=len(p)
    return out
def oracle(q,y,a,b,ao,bo):
    L,R=dense(a,ao),dense(b,bo)
    left={r['range_id']:r for r in q['left']['cover_request']['ranges']};right={r['range_id']:r for r in q['right']['cover_request']['ranges']}
    for p,x in zip(q['range_pairs'],y['pairs']):
        l=left[p['left_range_id']];r=right[p['right_range_id']]
        n=l['end_offset_exclusive']-l['start_offset'];cov=dict(both_known=0,left_only=0,right_only=0,both_unknown=0);eq=diff=0;fe=fd=None
        for j in range(n):
            v=L.get(l['start_offset']+j);w=R.get(r['start_offset']+j)
            if v is not None and w is not None:
                cov['both_known']+=1
                if v==w:eq+=1;fe=j if fe is None else fe
                else:diff+=1;fd=j if fd is None else fd
            elif v is not None:cov['left_only']+=1
            elif w is not None:cov['right_only']+=1
            else:cov['both_unknown']+=1
        assert x['coverage']==cov and x['equal_observed_bytes']==eq and x['different_observed_bytes']==diff
        assert x['first_equal_relative_offset']==fe and x['first_difference_relative_offset']==fd
class Tests(unittest.TestCase):
    def test_full_falsifier(self):
        a=b'{}\r\n\xff\n{}';b=b'{}\r\n\xfe\n{}'
        q=req(cover(a,[1,2,3],[('a',0,len(a))]),cover(b,[1,2,3],[('b',0,len(b))]),['a'],['b'])
        y=run(F,q);oracle(q,y,a,b,[1,2,3],[1,2,3]);self.assertEqual(y['pairs'][0]['whole_pair_comparison'],'different');self.assertEqual(y['pairs'][0]['different_observed_bytes'],1)
        # Distinct roots can still contain explicitly equivalent shifted slices.
        c=b'\n'+a
        q=req(cover(a,[1,2,3],[('a',0,len(a))]),cover(c,[2,3,4],[('b',1,len(c))]),['a'],['b'])
        y=run(F,q);oracle(q,y,a,c,[1,2,3],[2,3,4]);self.assertEqual(y['pairs'][0]['whole_pair_comparison'],'equal')
    def test_partial_hidden_and_difference(self):
        a=b'{}\r\n\xff\n{}';b=b'{}\r\n\xfe\n[]'
        for ao,bo in [([1],[1]),([1,2],[1,2]),([1],[3])]:
            q=req(cover(a,ao,[('a',0,len(a))]),cover(b,bo,[('b',0,len(b))]),['a'],['b'])
            y=run(F,q);oracle(q,y,a,b,ao,bo)
            self.assertEqual(y['pairs'][0]['whole_pair_comparison'],'withheld_incomplete')
            self.assertEqual(y['pairs'][0]['observed_difference'],ao==[1,2])
    def test_seeded(self):
        rng=random.Random(1616)
        for _ in range(20):
            a=b''.join(rng.choice([b'{}\n',b'[]\n',b'\xff\n',b'\r\n']) for _ in range(4))
            b=b''.join(rng.choice([b'{}\n',b'[]\n',b'\xfe\n',b'\r\n']) for _ in range(4))+b'!'
            if a==b:continue
            ao=rng.sample(range(1,len(parts(a))+1),rng.randint(1,len(parts(a))));bo=rng.sample(range(1,len(parts(b))+1),rng.randint(1,len(parts(b))))
            n=min(len(a),len(b))-1;l=rng.randint(0,len(a)-n);r=rng.randint(0,len(b)-n)
            q=req(cover(a,ao,[('a',l,l+n)]),cover(b,bo,[('b',r,r+n)]),['a'],['b'])
            oracle(q,run(F,q),a,b,ao,bo)
    def test_multiple_and_utf8_seams(self):
        a='{"x":"é"}\r\n'.encode()+b'\xff\n';b=b'\n'+a
        i=a.index(b'\xc3')+1;j=a.index(b'\r')+1
        q=req(cover(a,[1,2],[('a',i,j),('c',j,len(a))]),cover(b,[2,3],[('d',j+1,len(b)),('b',i+1,j+1)]),['a','c'],['b','d'])
        y=run(F,q);oracle(q,y,a,b,[1,2],[2,3]);self.assertEqual([p['whole_pair_comparison'] for p in y['pairs']],['equal','equal'])
    def test_refusal(self):
        a=b'{}\n';b=b'[]\n';q=req(cover(a,[1],[('a',0,3)]),cover(b,[1],[('b',0,3)]),['a'],['b'])
        for action in [lambda x:x['left'].update(cover_receipt_sha256='0'*64),lambda x:x['range_pairs'].append(x['range_pairs'][0]),lambda x:x['range_pairs'][0].update(left_range_id='unknown'),lambda x:x.update(right=copy.deepcopy(x['left'])),lambda x:x['left']['cover_request']['physical_request'].update(operation='prove')]:
            z=copy.deepcopy(q);action(z);run(F,z,False)
        z=req(cover(a,[1],[('a',0,2)]),cover(b,[1],[('b',0,3)]),['a'],['b']);run(F,z,False)
        for raw in (b'{"x":1,"x":2}',b'\xff',b' '*(16*1024*1024+1)):run(F,raw,False)
    def test_max_selected_ranges(self):
        a=b'{}\n'*65;b=b'[]\n'*65;ords=list(range(1,65))
        ar=[('a'+str(i),i*24,(i+1)*24) for i in range(8)]
        br=[('b'+str(i),i*24,(i+1)*24) for i in range(8)]
        q=req(cover(a,ords,ar),cover(b,ords,br),[x[0] for x in ar],[x[0] for x in br])
        y=run(F,q);oracle(q,y,a,b,ords,ords)
        self.assertEqual(y['pair_count'],8);self.assertEqual(y['aggregate_coverage']['both_known'],192)
    def test_large_disclosed_and_empty_refusal(self):
        n=2*1024*1024;a=b'x'*n;b=b'y'*n
        q=req(cover(a,[1],[('a',0,n)]),cover(b,[1],[('b',0,n)]),['a'],['b'])
        y=run(F,q);self.assertEqual(y['aggregate_different_observed_bytes'],n)
        z=req(cover(b'',[],[('a',0,0)]),cover(b'',[],[('b',0,0)]),['a'],['b'])
        run(F,z,False)
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l16';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'byte-range-cover'/'byte_range_cover.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
            run(d/P.name/F.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
