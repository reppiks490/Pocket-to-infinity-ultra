import base64,copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'dual_binding.py'
G=ROOT/'portable_lattice/l05/detached-payload-membership/verify_witness.py';J=ROOT/'portable_lattice/l05/detached-window-coherence/window_coherence.py'
H=ROOT/'portable_lattice/l16/partition-seam-audit/partition_seam.py';W=ROOT/'portable_lattice/l16/multi-window-seam-custody/window_custody.py';E=ROOT/'portable_lattice/l16/byte-range-cover/byte_range_cover.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return sha(r.stdout)
def frame(i,b,prev):
 e=b'synthetic';r=('r'+str(i)).encode();return sha(b'pocket.lattice.l05.payload-chain.v1\0'+len(e).to_bytes(4,'big')+e+i.to_bytes(8,'big')+len(r).to_bytes(4,'big')+r+len(b).to_bytes(8,'big')+hashlib.sha256(b).digest()+bytes.fromhex(prev))
def chain(payloads,lo,hi,sel,anchor=None):
 prev='1'*64
 for i in range(1,lo+1):prev=frame(i,payloads.get(i,b'x'),prev)
 an=dict(sequence=lo,entry_sha256=anchor or prev);prev=an['entry_sha256'];rows=[];data=[]
 for i in range(lo+1,hi+1):
  b=payloads.get(i,b'x');h=frame(i,b,prev);rows.append(dict(sequence=i,revision_id='r'+str(i),payload_length=len(b),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=h));prev=h
  if i in sel:data.append(dict(sequence=i,payload_base64=base64.b64encode(b).decode()))
 tip=dict(sequence=hi,entry_sha256=prev);w=dict(schema='pocket.lattice.l05.detached_payload_witness.v1',entity_id='synthetic',anchor=an,tip=tip,custody_stdout_sha256='2'*64,selected_sequences=list(sel),entries=rows)
 return dict(witness=w,expected_witness_sha256=sha(canon(w)),expected_anchor=an,expected_tip=tip,expected_selected_sequences=list(sel),selected_payloads=data)
def rev(a,b,sel=(2,)):
 x=chain(a,0,max(sel)+1,sel);y=chain(b,1,max(sel)+2,sel)
 return dict(earlier_request=x,earlier_stdout_sha256=digest(G,x),later_request=y,later_stdout_sha256=digest(G,y))
def physical_lines(raw):
 z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def custody(raw,windows):
 meta=json.loads((P/'SOURCE_PINS.json').read_text())['files'];held={x['path']:(ROOT/x['path']).read_bytes() for x in meta};assert all(sha(held[x['path']])==x['sha256'] for x in meta)
 m=ModuleType('reviewed_E');m.__file__=str(E);exec(compile(held[str(E.relative_to(ROOT))],m.__file__,'exec'),m.__dict__);D=m.D
 counts,lines=D.metadata(raw);tree=D.levels(lines);source=sha(raw);root=D.root_hash(source,len(raw),counts,tree[-1][0]);result=[]
 for cuts,groups in windows:
  parts=[]
  for j,(a,b,ords) in enumerate(zip(cuts,cuts[1:],groups),1):
   z=dict(range_id='p'+str(j),start_offset=a,end_offset_exclusive=b);dis=None
   if ords is not None:
    ix=sorted(ords);coords=D.frontier(len(lines),[i-1 for i in ix]);proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[lines[i-1] for i in ix],siblings=[dict(level=l,index=i,sha256=tree[l][i].hex()) for l,i in coords])
    phys=dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=base64.b64encode(physical_lines(raw)[i-1]).decode()) for i in ix])
    cv=dict(physical_request=phys,verification_receipt_sha256=sha(canon(D.verify(phys))),ranges=[z]);dis=dict(cover_request=cv,cover_receipt_sha256=sha(canon(m.audit(cv))))
   parts.append(dict(range=z,disclosure=dis))
  h=dict(expected_root=root,target=dict(start_offset=cuts[0],end_offset_exclusive=cuts[-1]),partitions=parts);r=call(H,h);assert r.returncode==0,r.stderr
  result.append(dict(seam_request=h,seam_receipt_sha256=sha(canon(json.loads(r.stdout)))))
 return dict(expected_root=root,expected_range=dict(start_offset=0,end_offset_exclusive=len(raw)),windows=result)
def make(raw=b'{}\n',a=None,b=None,windows=None,nom=None):
 if a is None:a={2:raw}
 if b is None:b={2:raw}
 if windows is None:windows=[([0,1],[[1]]),([1,len(raw)],[[1]])]
 if nom is None:nom=[dict(sequence=2,line=1,start_offset=0,length=len(raw))]
 j=rev(a,b,tuple(sorted(x['sequence'] for x in nom)));w=custody(raw,windows)
 return dict(coherence_request=j,coherence_stdout_sha256=digest(J,j),custody_request=w,custody_stdout_sha256=digest(W,w),expected_root=w['expected_root'],nominations=nom)
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'payload_base64',r.stdout);self.assertNotIn(b'"sequence":',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_different_full_payloads_same_own_clips(self):
  q=make(a={2:b'{x\n'},b={2:b'x}\n'});r=self.good(q)
  self.assertEqual(r['nominated_common_selected_different_count'],1);self.assertEqual([x['equal_observed_bytes'] for x in r['sides']],[1,2]);self.assertEqual([x['different_observed_bytes'] for x in r['sides']],[0,0]);self.assertFalse(r['whole_line_equality_verified'])
 def test_missing_no_loan(self):
  q=make(raw=b'[]\n{}\n',a={2:b'{}\n'},b={2:b'{}\n'},windows=[([0,3,4],[[1],None]),([4,6],[[2]])],nom=[dict(sequence=2,line=2,start_offset=3,length=3)]);r=self.good(q);self.assertEqual([x['own_covered_bytes'] for x in r['sides']],[0,2]);self.assertEqual(r['sides'][0]['missing_own_clip_bytes'],1)
 def test_partial_mismatch_and_length(self):
  q=make(raw=b'{}\r\n',a={2:b'x}\r\n'},b={2:b'x'},windows=[([0,1,2],[[1],None]),([2,4],[[1]])]);r=self.good(q)
  self.assertEqual((r['sides'][0]['different_observed_bytes'],r['sides'][0]['missing_own_clip_bytes'],r['sides'][1]['length_incompatible_observed_bytes']),(1,1,2))
 def test_outside_and_wrong_geometry(self):
  raw=b'{}\n[]\n';q=make(raw,a={2:b'{}\n'},b={2:b'{}\n'},windows=[([0,3],[[1]]),([3,6],[[2]])],nom=[dict(sequence=2,line=1,start_offset=0,length=3)]);r=self.good(q)
  self.assertEqual(r['sides'][1]['outside_nominated_count'],1);self.assertEqual(r['sides'][0]['equal_observed_bytes'],3)
  q['nominations'][0]['start_offset']=1;self.bad(q)
 def test_refusals(self):
  q=make()
  for f in [lambda z:z.update(coherence_stdout_sha256='0'*64),lambda z:z.update(custody_stdout_sha256='0'*64),lambda z:z.update(expected_root='0'*64),lambda z:z['nominations'][0].update(sequence=99),lambda z:z.update(nominations=z['nominations']*2),lambda z:z['nominations'][0].update(line=True)]:
   w=copy.deepcopy(q);f(w);self.bad(w)
  self.bad(b'{"nominations":[],"nominations":[]}')
 def test_seeded_byte_oracle(self):
  rng=random.Random(50516)
  for _ in range(8):
   raw=b'x'*rng.randrange(2,10)+b'\n';cut=rng.randrange(1,len(raw));a=bytearray(raw);b=bytearray(raw);a[rng.randrange(len(raw))]=ord('y');b[rng.randrange(len(raw))]=ord('z')
   r=self.good(make(raw,{2:bytes(a)},{2:bytes(b)},[([0,cut],[[1]]),([cut,len(raw)],[[1]])]))
   self.assertEqual([x['equal_observed_bytes'] for x in r['sides']],[sum(x==y for x,y in zip(raw[:cut],a[:cut])),sum(x==y for x,y in zip(raw[cut:],b[cut:]))])
 def test_unverified_geometry_and_16_nominations(self):
  raw=b'{}\n'*3;q=make(raw,a={2:b'{}\n'},b={2:b'{}\n'},windows=[([0,4],[[1]]),([4,9],[[3]])],nom=[dict(sequence=2,line=2,start_offset=3,length=3)]);r=self.good(q);self.assertEqual(r['unverified_nominated_geometry_count'],1);self.assertEqual([x['own_covered_bytes'] for x in r['sides']],[0,0]);self.assertEqual([x['missing_own_clip_bytes'] for x in r['sides']],[1,2])
  raw=b'{}\n'*16;values={i:b'{}\n' for i in range(2,18)};nom=[dict(sequence=i+1,line=i,start_offset=(i-1)*3,length=3) for i in range(1,17)]
  q=make(raw,values,values,[([0,24],[list(range(1,9))]),([24,48],[list(range(9,17))])],nom);r=self.good(q);self.assertEqual(r['nominated_count'],16);self.assertEqual([x['equal_observed_bytes'] for x in r['sides']],[24,24])
 def test_dependency(self):
  q=make();deps=json.loads((P/'SOURCE_PINS.json').read_text())['files']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    x=root/d['path'];v=x.read_bytes();m=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(m+b' '*(len(v)-len(m)));r=call(entry,q)
    self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(v)
if __name__=='__main__':unittest.main()
