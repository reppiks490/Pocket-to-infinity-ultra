import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];H=P.parent/'partition-seam-audit'/'partition_seam.py';I=ROOT/'portable_lattice/l05/detached-physical-binding/detached_binding.py';J=P/'seam_binding.py';E=P.parent/'byte-range-cover'/'byte_range_cover.py';D=P.parent/'physical-line-proof'/'physical_proof.py';G=ROOT/'portable_lattice/l05/detached-payload-membership/verify_witness.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(v):return sha(canon(v))
def cli(path,q,ok=True):
 r=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=120)
 if ok:assert r.returncode==0,r.stderr;return json.loads(r.stdout),r.stdout
 assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def lines(raw):
 z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def api():
 b=E.read_bytes();assert sha(b)=='5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7';m=ModuleType('exact_test_E');m.__file__=str(E);exec(compile(b,str(E),'exec'),m.__dict__);return m
def physical(raw,ords):
 d=api().D;counts,meta=d.metadata(raw);tree=d.levels(meta);source=sha(raw);root=d.root_hash(source,len(raw),counts,tree[-1][0] if meta else d.h(b'empty'))
 coords=d.frontier(len(meta),[i-1 for i in sorted(ords)])
 proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[meta[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=j,sha256=tree[l][j].hex()) for l,j in coords])
 return dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=base64.b64encode(lines(raw)[i-1]).decode()) for i in sorted(ords)])
def hreq(raw,cuts,groups):
 parts=[];root=physical(raw,[1])['expected_root']
 for i,(a,b,ords) in enumerate(zip(cuts,cuts[1:],groups)):
  r=dict(range_id='seg'+str(i),start_offset=a,end_offset_exclusive=b);d=None
  if ords is not None:
   p=physical(raw,ords);q=dict(physical_request=p,verification_receipt_sha256=digest(cli(D,p)[0]),ranges=[r]);d=dict(cover_request=q,cover_receipt_sha256=digest(cli(E,q)[0]))
  parts.append(dict(range=r,disclosure=d))
 return dict(expected_root=root,target=dict(start_offset=cuts[0],end_offset_exclusive=cuts[-1]),partitions=parts)
def frame(e,n,r,b,p):
 f=lambda s:len(s.encode()).to_bytes(4,'big')+s.encode()
 return sha(b'pocket.lattice.l05.payload-chain.v1\0'+f(e)+n.to_bytes(8,'big')+f(r)+len(b).to_bytes(8,'big')+hashlib.sha256(b).digest()+bytes.fromhex(p))
def ireq(raw,ords):
 d=physical(raw,ords);lo=10;anchor={'sequence':lo,'entry_sha256':'1'*64};prev=anchor['entry_sha256'];selected=[];rows=[];payloads=[];mapping=[]
 vals=[lines(raw)[i-1] for i in sorted(ords)]
 for i,b in enumerate(vals+[b'undisclosed synthetic'],lo+1):
  rid='revision-'+str(i);h=frame('synthetic',i,rid,b,prev);rows.append(dict(sequence=i,revision_id=rid,payload_length=len(b),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=h));prev=h
  if i-lo<=len(vals):
   selected.append(i);payloads.append(dict(sequence=i,payload_base64=base64.b64encode(b).decode()));mapping.append(dict(line=sorted(ords)[i-lo-1],sequence=i))
 tip=dict(sequence=lo+len(rows),entry_sha256=prev);w=dict(schema='pocket.lattice.l05.detached_payload_witness.v1',entity_id='synthetic',anchor=anchor,tip=tip,custody_stdout_sha256='2'*64,selected_sequences=selected,entries=rows)
 g=dict(witness=w,expected_witness_sha256=digest(w),expected_anchor=anchor,expected_tip=tip,expected_selected_sequences=selected,selected_payloads=payloads)
 return dict(physical_request=d,chain_request=g,physical_stdout_sha256=sha(cli(D,d)[1]),chain_stdout_sha256=sha(cli(G,g)[1]),expected_root=d['expected_root'],expected_anchor=anchor,expected_tip=tip,mapping=mapping)
def assertions(raw,cuts,groups):
 pos={};k=0
 for j,b in enumerate(lines(raw),1):
  for i in range(k,k+len(b)):pos[i]=j
  k+=len(b)
 out=[]
 for j,k in enumerate(cuts[1:-1],1):
  a,b=groups[j-1:j+1];l,r=pos[k-1],pos[k]
  out.append(dict(seam_ordinal=j,left_line=l if a is not None and l in a else None,right_line=r if b is not None and r in b else None))
 return out
def request(raw,cuts,groups,ords):
 h=hreq(raw,cuts,groups);i=ireq(raw,ords);return dict(seam_request=h,seam_receipt_sha256=digest(cli(H,h)[0]),binding_request=i,binding_stdout_sha256=sha(cli(I,i)[1]),expected_root=h['expected_root'],nominations=assertions(raw,cuts,groups))
def oracle(raw,cuts,groups,ords,y):
 a=assertions(raw,cuts,groups);counts=dict(bound=0,not_bound=0,withheld=0);whole=dict(both_bound=0,left_only_bound=0,right_only_bound=0,neither_bound=0,withheld=0)
 for x in a:
  l,r=x['left_line'],x['right_line'];ls='withheld' if l is None else 'bound' if l in ords else 'not_bound';rs='withheld' if r is None else 'bound' if r in ords else 'not_bound'
  counts[ls]+=1;counts[rs]+=1
  whole['withheld' if 'withheld' in (ls,rs) else 'both_bound' if ls==rs=='bound' else 'left_only_bound' if ls=='bound' else 'right_only_bound' if rs=='bound' else 'neither_bound']+=1
 assert y['side_counts']==counts and y['seam_binding_counts']==whole
class Tests(unittest.TestCase):
 def test_same_seam_different_binding(self):
  raw=b'{}\n[]\n{}\n';cuts=[0,6,9];groups=[[2],[3]]
  for ords in ([2,3],[2]):
   y,_=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y)
  self.assertEqual(y['seam_binding_counts']['left_only_bound'],1)
 def test_no_borrow_missing(self):
  raw=b'{}\n[]\n{}\n';cuts=[0,6,9];groups=[[1],[3]];ords=[2,3]
  y,_=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y);self.assertEqual(y['seam_binding_counts']['withheld'],1)
 def test_same_line_crlf_and_three(self):
  raw=b'{}\r\n[]\n{}';cuts=[0,3,4,7,len(raw)];groups=[[1],[1],[2],[3]];ords=[1,2,3]
  y,_=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y);self.assertEqual(y['seam_binding_counts']['both_bound'],3)
 def test_seeded(self):
  rng=random.Random(1618)
  for _ in range(12):
   raw=b''.join(rng.choice([b'{}\n',b'[]\r\n',b'\xff\n',b'\n']) for _ in range(3))+b'{}';cuts=sorted([0,len(raw),*rng.sample(range(1,len(raw)),2)])
   groups=[rng.sample(range(1,5),rng.randrange(1,5)) if rng.randrange(3) else None for _ in cuts[1:]]
   if all(x is None for x in groups):groups[0]=[1]
   ords=rng.sample(range(1,5),rng.randrange(1,5));y,_=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y)
 def test_refusals(self):
  raw=b'{}\n[]\n';q=request(raw,[0,3,6],[[1],[2]],[1,2])
  for f in [lambda z:z.update(expected_root='0'*64),lambda z:z.update(binding_stdout_sha256='0'*64),lambda z:z.update(seam_receipt_sha256='0'*64),lambda z:z['nominations'][0].update(left_line=None),lambda z:z['nominations'][0].update(left_line=True),lambda z:z['nominations'].append(z['nominations'][0]),lambda z:z.update(nominations=[])]:
   z=copy.deepcopy(q);f(z);cli(J,z,False)
  z=request(raw,[0,3,6],[[1],[2]],[1]);i=ireq(b'{}\n{}\n',[1]);z['binding_request']=i;z['binding_stdout_sha256']=sha(cli(I,i)[1]);cli(J,z,False)
 def test_duplicate_bytes_distinct_line(self):
  raw=b'{}\n{}\n';cuts=[0,3,6];groups=[[1],[2]];ords=[1]
  y,_=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y);self.assertEqual(y['seam_binding_counts']['left_only_bound'],1)
 def test_64_mapped_three_seams(self):
  raw=b'{}\n'*64;cuts=[0,48,96,144,192];groups=[list(range(j+1,j+17)) for j in (0,16,32,48)];ords=list(range(1,65))
  y,o=cli(J,request(raw,cuts,groups,ords));oracle(raw,cuts,groups,ords,y);self.assertEqual(y['seam_binding_counts']['both_bound'],3);self.assertNotIn(b'sequence',o);self.assertNotIn(b'base64',o)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)/'portable_lattice';shutil.copytree(ROOT/'portable_lattice',d);marker=Path(td)/'marker';p=d/'l05/detached-physical-binding/detached_binding.py';p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
   cli(d/'l16'/P.name/J.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
