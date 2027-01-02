import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'window_quality.py';J=ROOT/'portable_lattice/l16/multi-window-seam-custody/window_custody.py'
E='portable_lattice/l16/byte-range-cover/byte_range_cover.py'
H='portable_lattice/l16/partition-seam-audit/partition_seam.py'
PINS={
 E:'5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7',
 H:'35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962',
 'portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py':'5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92',
 'portable_lattice/l16/physical-line-proof/physical_proof.py':'1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84',
 'portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py':'1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7',
 'portable_lattice/l16/stream-resume/stream_resume.py':'88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0',
 'portable_lattice/l16/chunk-stream/stream_quarantine.py':'9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d',
 'portable_lattice/l16/quarantine.py':'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def digest(v):return sha(canon(v))
def load_api():
 checked={p:(ROOT/p).read_bytes() for p in PINS}
 assert all(sha(b)==PINS[p] for p,b in checked.items())
 m=ModuleType('reviewed_E');m.__file__=str(ROOT/E);exec(compile(checked[E],m.__file__,'exec'),m.__dict__);return m
def physical_lines(raw):
 z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def cli(path,q=None,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=180)
def request(raw,windows,expected=None,header=None,alter=None):
 api=load_api();D=api.D;counts,meta=D.metadata(raw)
 if alter:alter(meta)
 tree=D.levels(meta);source=header or sha(raw)
 root=D.root_hash(source,len(raw),counts,tree[-1][0] if meta else D.h(b'empty'))
 results=[]
 for cuts,groups in windows:
  parts=[]
  for i,(a,b,ords) in enumerate(zip(cuts,cuts[1:],groups)):
   r=dict(range_id='segment'+str(i+1),start_offset=a,end_offset_exclusive=b);disclosure=None
   if ords is not None:
    coords=D.frontier(len(meta),[i-1 for i in sorted(ords)])
    proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[meta[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=j,sha256=tree[l][j].hex()) for l,j in coords])
    p=dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=base64.b64encode(physical_lines(raw)[i-1]).decode()) for i in sorted(ords)])
    q=dict(physical_request=p,verification_receipt_sha256=digest(D.verify(p)),ranges=[r])
    disclosure=dict(cover_request=q,cover_receipt_sha256=digest(api.audit(q)))
   parts.append(dict(range=r,disclosure=disclosure))
  h=dict(expected_root=root,target=dict(start_offset=cuts[0],end_offset_exclusive=cuts[-1]),partitions=parts)
  receipt=cli(ROOT/H,h);assert receipt.returncode==0,receipt.stderr
  results.append(dict(seam_request=h,seam_receipt_sha256=digest(json.loads(receipt.stdout))))
 a,b=expected if expected is not None else (0,len(raw))
 return dict(expected_root=root,expected_range=dict(start_offset=a,end_offset_exclusive=b),windows=results)
def band(a,b,withheld=3,gap=3,rejected=0):
 return dict(start_offset=a,end_offset_exclusive=b,max_withheld_bytes=withheld,max_undeclared_gap_bytes=gap,max_rejected_bytes=rejected)
def bind(raw,windows,bands,expected=None):
 q=request(raw,windows,expected);z=cli(J,q);assert z.returncode==0,z.stderr
 return dict(window_request=q,window_receipt_sha256=digest(json.loads(z.stdout)),bands=bands)
def cases():
 raw=b'{}\n[]\n{}\n'
 return {'known-rejected':bind(raw,[([0,6],[[2]]),([6,9],[[3]])],[band(0,3),band(3,6),band(6,9)]),
 'unknown-rejected':bind(raw,[([0,6],[[1]]),([6,9],[[3]])],[band(0,3),band(3,6),band(6,9)]),
 'gap':bind(raw,[([0,3],[[1]]),([6,9],[[3]])],[band(0,3),band(3,6,gap=2),band(6,9)]),
 'partial':bind(raw,[([0,4],[[1,2]]),([4,9],[[3]])],[band(0,5),band(5,9)]),
 'full':bind(raw,[([0,3],[[1]]),([3,9],[[2,3]])],[band(0,3),band(3,6,rejected=3),band(6,9)])}
class Tests(unittest.TestCase):
 def good(self,q):
  z=cli(ENTRY,q);self.assertEqual((z.returncode,z.stderr),(0,b''));r=json.loads(z.stdout)
  for x in (b'selected_raw_lines',b'base64',b'"line"',b'line_sha256',b'selected_lines'):self.assertNotIn(x,z.stdout)
  return r
 def bad(self,q):
  z=cli(ENTRY,raw=q) if isinstance(q,bytes) else cli(ENTRY,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_WINDOW_QUALITY_CONTRACT"}\n'))
 def test_known_vs_unknown(self):
  q=cases();a=self.good(q['known-rejected']);b=self.good(q['unknown-rejected'])
  self.assertEqual(a['request_sha256'],digest(q['known-rejected']))
  self.assertEqual(a['totals']['covered_bytes'],b['totals']['covered_bytes'])
  self.assertEqual(a['bands'][1]['rejected_contract_status'],'violated')
  self.assertEqual(b['bands'][1]['rejected_contract_status'],'withheld_unknown')
  self.assertEqual(a['bands'][1]['rejected_lower_bytes'],3);self.assertEqual(b['bands'][1]['rejected_lower_bytes'],0)
 def test_gap_vs_withheld(self):
  q=cases();a=self.good(q['unknown-rejected']);b=self.good(q['gap'])
  self.assertEqual(a['bands'][1]['within_window_unverified_bytes'],3);self.assertEqual(b['bands'][1]['undeclared_gap_bytes'],3)
  self.assertEqual(b['bands'][1]['gap_contract_status'],'violated');self.assertEqual(a['bands'][1]['gap_contract_status'],'satisfied')
  # A declared partition with no receipt is not the same as a
  # verified partition whose selected line list omits these bytes,
  # and neither is an undeclared window gap.
  raw=b'{}\n[]\n{}\n'
  views=[([([0,3,6],[[1],None]),([6,9],[[3]])],q['gap']['bands']),([([0,3],[[1]]),([6,9],[[3]])],q['gap']['bands'])]
  outputs=[]
  for windows,bands in views:
   actual=self.good(bind(raw,windows,bands));outputs.append(actual)
   for z,br in zip(bands,actual['bands']):
    direct=dict(accepted_verified_bytes=0,rejected_verified_bytes=0,within_window_unverified_bytes=0,undeclared_gap_bytes=0)
    for k in range(z['start_offset'],z['end_offset_exclusive']):
     scopes=[g for cuts,groups in windows for lo,hi,g in zip(cuts,cuts[1:],groups) if lo<=k<hi]
     if not scopes:state='undeclared_gap_bytes'
     elif scopes[0] is None or k//3+1 not in scopes[0]:state='within_window_unverified_bytes'
     else:state='rejected_verified_bytes' if 3<=k<6 else 'accepted_verified_bytes'
     direct[state]+=1
    self.assertEqual({k:br[k] for k in direct},direct)
  x,y=outputs
  self.assertEqual(x['totals']['covered_bytes'],y['totals']['covered_bytes'])
  self.assertEqual((x['bands'][1]['within_window_unverified_bytes'],x['bands'][1]['undeclared_gap_bytes']),(3,0))
  self.assertEqual((y['bands'][1]['within_window_unverified_bytes'],y['bands'][1]['undeclared_gap_bytes']),(0,3))
  self.assertEqual(x['bands'][1]['gap_contract_status'],'satisfied')
  self.assertEqual(y['bands'][1]['gap_contract_status'],'violated')
  self.assertEqual(x['bands'][1]['rejected_contract_status'],'withheld_unknown')
 def test_partial_no_borrow(self):
  r=self.good(cases()['partial']);self.assertEqual(r['bands'][0]['rejected_lower_bytes'],1);self.assertEqual(r['bands'][0]['rejected_upper_bytes'],2);self.assertEqual(r['bands'][1]['rejected_lower_bytes'],0);self.assertEqual(r['bands'][1]['rejected_upper_bytes'],1)
 def test_full(self):
  r=self.good(cases()['full']);self.assertEqual(r['qualification'],'satisfied_on_supplied_evidence');self.assertEqual(r['totals']['rejected_verified_bytes'],3);self.assertEqual(r['totals']['accepted_verified_bytes'],6)
 def test_direct_dense_oracle(self):
  raw=b'{}\n[]\r\n{}\n';rng=random.Random(1617)
  loc={}
  for i,l in enumerate(physical_lines(raw),1):
   for v in range(len(l)):loc[len(loc)]=(i,'rejected' if l.startswith(b'[]') else 'accepted')
  for _ in range(5):
   a,b=sorted(rng.sample(range(1,len(raw)),2));windows=[([0,a],[rng.sample([1,2,3],2)]),([b,len(raw)],[rng.sample([1,2,3],2)])]
   if rng.randrange(2):windows[1]=([a,len(raw)],windows[1][1])
   cut=rng.randrange(1,len(raw));bands=[band(0,cut,withheld=cut,gap=cut,rejected=cut),band(cut,len(raw),withheld=len(raw)-cut,gap=len(raw)-cut,rejected=len(raw)-cut)]
   r=self.good(bind(raw,windows,bands))
   for x,y in zip(bands,r['bands']):
    c=dict(accepted=0,rejected=0,withheld=0,gap=0)
    for k in range(x['start_offset'],x['end_offset_exclusive']):
     scope=next((g for cuts,g0 in windows for lo,hi,g in zip(cuts,cuts[1:],g0) if lo<=k<hi),None)
     if scope is None:c['gap']+=1
     elif loc[k][0] in scope:c[loc[k][1]]+=1
     else:c['withheld']+=1
    self.assertEqual([y[k] for k in ('accepted_verified_bytes','rejected_verified_bytes','within_window_unverified_bytes','undeclared_gap_bytes')],list(c.values()))
 def test_exact_eight_bands(self):
  raw=b'{}\n'*8;w=[([0,12],[[1,2,3,4]]),([12,24],[[5,6,7,8]])];r=self.good(bind(raw,w,[band(i,i+3,0,0,0) for i in range(0,24,3)]));self.assertEqual(len(r['bands']),8);self.assertEqual(r['totals']['accepted_verified_bytes'],24)
 def test_refusals(self):
  q=cases()['full']
  for f in (lambda z:z.update(window_receipt_sha256='0'*64),lambda z:z['bands'][1].update(start_offset=2),lambda z:z['bands'][1].update(start_offset=4),lambda z:z['bands'][0].update(max_rejected_bytes=-1),lambda z:z['bands'][0].update(max_rejected_bytes=True),lambda z:z['bands'][0].update(extra=0),lambda z:z.update(bands=z['bands']*3)):
   x=copy.deepcopy(q);f(x);self.bad(x)
  self.bad(b'{"bands":[],"bands":[]}')
 def test_pins(self):
  q=cases()['full']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);entry=root/ENTRY.relative_to(ROOT);entry.parent.mkdir(parents=True);entry.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   pins=json.loads((P/'SOURCE_PINS.json').read_text())
   for x in pins:
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/x['path']).read_bytes())
   for x in pins:
    f=root/x['path'];b=f.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(c+b' '*(len(b)-len(c)));z=cli(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.write_bytes(b)
if __name__=='__main__':unittest.main()
