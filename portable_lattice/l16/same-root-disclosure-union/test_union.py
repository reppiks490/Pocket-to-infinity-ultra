import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile,shutil,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent; E=P.parent/'byte-range-cover'/'byte_range_cover.py'; G=P/'disclosure_union.py'
spec=importlib.util.spec_from_file_location('exact_test_E',E);api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def parts(raw):
    z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def cover(raw,ords,a,b,header=None):
    D=api.D;counts,meta=D.metadata(raw);tree=D.levels(meta);source=header or sha(raw)
    root=D.root_hash(source,len(raw),counts,tree[-1][0] if meta else D.h(b'empty'))
    coords=D.frontier(len(meta),[i-1 for i in sorted(ords)])
    proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[meta[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=i,sha256=tree[l][i].hex()) for l,i in coords])
    p=dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=base64.b64encode(parts(raw)[i-1]).decode()) for i in sorted(ords)])
    q=dict(physical_request=p,verification_receipt_sha256=digest(D.verify(p)),ranges=[dict(range_id='target',start_offset=a,end_offset_exclusive=b)])
    return dict(cover_request=q,cover_receipt_sha256=digest(api.audit(q)))
def request(raw,groups,a=0,b=None,header=None):
    b=len(raw) if b is None else b
    d=[cover(raw,g,a,b,header) for g in groups]
    return dict(expected_root=d[0]['cover_request']['physical_request']['expected_root'],target=dict(range_id='target',start_offset=a,end_offset_exclusive=b),disclosures=d)
def run(q,ok=True,path=G):
    v=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=60)
    if ok: assert v.returncode==0,v.stderr;return json.loads(v.stdout)
    assert v.returncode==2 and not v.stdout,(v.returncode,v.stderr)
def oracle(raw,groups,a,b,y):
    sets=[]
    for group in groups:
        pos=0;o=set()
        for i,p in enumerate(parts(raw),1):
            if i in group:o.update(range(pos,pos+len(p)))
            pos+=len(p)
        sets.append(o)
    histogram=[0]*(len(sets)+1);runs=[];gaps=[]
    for i in range(a,b):
        n=sum(i in s for s in sets);histogram[n]+=1
        u=runs if n else gaps
        if u and u[-1][1]==i:u[-1]=(u[-1][0],i+1)
        else:u.append((i,i+1))
    assert y['coverage_multiplicity_bytes']==histogram
    assert y['covered_bytes']==sum(histogram[1:]) and y['unverified_bytes']==histogram[0]
    assert y['duplicate_disclosed_bytes']==sum((i-1)*n for i,n in enumerate(histogram) if i>1)
    assert y['covered_runs']==[dict(start_offset=x,end_offset_exclusive=z,length=z-x,sha256=sha(raw[x:z])) for x,z in runs]
    assert y['unverified_gaps']==[dict(start_offset=x,end_offset_exclusive=z,length=z-x) for x,z in gaps]
    assert y['target_sha256']==(None if histogram[0] else sha(raw[a:b]))
    assert y['full_range_digest_matches_committed_source_hash']==(True if not histogram[0] and (a,b)==(0,len(raw)) else None)
class Tests(unittest.TestCase):
    def test_complement_not_duplicate(self):
        raw=b'{}\n[]\n'
        for groups in [[[1],[2]],[[1],[1]]]:
            y=run(request(raw,groups));oracle(raw,groups,0,len(raw),y)
        self.assertEqual(run(request(raw,[[1],[2]]))['target_sha256'],sha(raw))
        self.assertIsNone(run(request(raw,[[1],[1]]))['target_sha256'])
    def test_seeded(self):
        rng=random.Random(1617)
        for _ in range(16):
            raw=b''.join(rng.choice([b'{}\n',b'[]\r\n',b'\xff\n',b'\n']) for _ in range(4))+b'{}'
            groups=[rng.sample(range(1,6),rng.randint(1,5)) for _ in range(rng.randint(1,4))]
            a=rng.randrange(len(raw));b=rng.randint(a+1,len(raw))
            oracle(raw,groups,a,b,run(request(raw,groups,a,b)))
    def test_empty_and_seam(self):
        oracle(b'',[[]],0,0,run(request(b'',[[]])))
        raw='{"x":"é"}\r\n'.encode()+b'\xff\n{}';a=raw.index(b'\xc3')+1;b=len(raw)-1
        groups=[[1],[1,3],[2],[3]]
        oracle(raw,groups,a,b,run(request(raw,groups,a,b)))
    def test_refusals(self):
        raw=b'{}\n[]\n';q=request(raw,[[1],[2]])
        for action in [lambda z:z.update(expected_root='0'*64),lambda z:z['disclosures'][0].update(cover_receipt_sha256='0'*64),lambda z:z['target'].update(end_offset_exclusive=2),lambda z:z['disclosures'][0]['cover_request']['physical_request'].update(operation='prove'),lambda z:z.update(disclosures=z['disclosures']*3),lambda z:z['disclosures'].__setitem__(1,cover(b'{}\n{}\n',[2],0,6))]:
            w=copy.deepcopy(q);action(w);run(w,False)
        for raw in [b'{"x":1,"x":2}',b'\xff',b' '*(8*1024*1024+1)]:run(raw,False)
    def test_header_mismatch(self):
        # Each partial disclosure is internally valid, but their full union must reject mismatched source header.
        raw=b'{}\n[]\n';q=request(raw,[[1],[2]],header='0'*64);run(q,False)
    def test_max_selection(self):
        raw=b'{}\n'*256;groups=[list(range(i+1,i+65)) for i in (0,64,128,192)]
        oracle(raw,groups,0,len(raw),run(request(raw,groups)))
    def test_max_source(self):
        raw=b"x"*(2*1024*1024)
        y=run(request(raw,[[1]]));self.assertEqual(y["target_sha256"],sha(raw));self.assertEqual(y["covered_bytes"],len(raw))
    def test_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'portable_lattice'/'l16';shutil.copytree(P.parent,d)
            marker=Path(tmp)/'marker';p=d/'cross-root-byte-concordance'/'cross_root_concordance.py'
            p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
            run({},False,d/P.name/G.name);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
