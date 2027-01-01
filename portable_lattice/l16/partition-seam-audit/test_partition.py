import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'partition_seam.py'
E='portable_lattice/l16/byte-range-cover/byte_range_cover.py'
PINS={
 E:'5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7',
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
def request(raw,cuts,groups,header=None,alter=None):
 api=load_api();D=api.D;counts,meta=D.metadata(raw)
 if alter:alter(meta)
 tree=D.levels(meta);source=header or sha(raw)
 root=D.root_hash(source,len(raw),counts,tree[-1][0] if meta else D.h(b'empty'))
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
 return dict(expected_root=root,target=dict(start_offset=cuts[0],end_offset_exclusive=cuts[-1]),partitions=parts)
def cli(q=None,raw=None,path=ENTRY):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=120)
def run(q):
 p=cli(q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def oracle(raw,cuts,groups):
 lines=physical_lines(raw);positions={}
 pos=0
 for j,line in enumerate(lines,1):
  for a in range(pos,pos+len(line)):positions[a]=j
  pos+=len(line)
 scopes=[]
 for a,b,g in zip(cuts,cuts[1:],groups):
  scopes.append({x for x in range(a,b) if g is not None and positions[x] in g})
 known=sum(map(len,scopes));states=[]
 for i,k in enumerate(cuts[1:-1]):
  l=k-1 in scopes[i];r=k in scopes[i+1]
  if not l or not r:states.append('withheld_both' if not l and not r else 'withheld_left' if not l else 'withheld_right')
  elif positions[k-1]!=positions[k]:states.append('physical_line_boundary')
  elif raw[k-1:k+1]==b'\r\n':states.append('interior_crlf')
  else:states.append('interior_line')
 return known,states
class Tests(unittest.TestCase):
 def test_falsifier(self):
  raw=b'{}\n[]\n{}\n';cuts=[0,6,9]
  good=run(request(raw,cuts,[[2],[3]]));gap=run(request(raw,cuts,[[1],[3]]))
  self.assertEqual(good['aggregate_covered_bytes'],gap['aggregate_covered_bytes'])
  self.assertEqual(good['aggregate_covered_bytes'],6)
  self.assertEqual(good['seams'][0]['status'],'physical_line_boundary')
  self.assertEqual(gap['seams'][0]['status'],'withheld_left')
 def test_direct_oracle(self):
  rng=random.Random(16)
  for _ in range(24):
   raw=b''.join(rng.choice([b'{}\n',b'[]\r\n',b'\xff\n',b'\n']) for _ in range(4))+b'{}'
   cuts=sorted([0,len(raw),*rng.sample(range(1,len(raw)),rng.randrange(1,min(4,len(raw))))])
   groups=[rng.sample(range(1,6),rng.randrange(1,6)) if rng.randrange(3) else None for _ in cuts[1:]]
   if all(x is None for x in groups):groups[0]=[1]
   q=request(raw,cuts,groups);y=run(q);known,seams=oracle(raw,cuts,groups)
   self.assertEqual(y['aggregate_covered_bytes'],known)
   self.assertEqual([x['status'] for x in y['seams']],seams)
 def test_crlf_interior_and_utf8(self):
  raw='{"x":"é"}\r\n'.encode()+b'{}'
  a=raw.index(b'\xc3')+1;b=raw.index(b'\n');c=b+1;cuts=[0,a,b,c,len(raw)]
  y=run(request(raw,cuts,[[1],[1],[1],[2]]))
  self.assertEqual([x['status'] for x in y['seams']],['interior_line','interior_crlf','physical_line_boundary'])
  self.assertTrue(y['full_range_digest_matches_committed_source_hash'])
 def test_missing_not_borrowed(self):
  raw=b'{}\n[]\n';q=request(raw,[0,1,3,6],[[1],None,[2]])
  y=run(q);self.assertEqual(y['aggregate_covered_bytes'],4)
  self.assertEqual([s['status'] for s in y['seams']],['withheld_right','withheld_left'])
  self.assertEqual(y['partitions'][1]['receipt_status'],'missing')
  self.assertIsNone(y['full_range_digest_matches_committed_source_hash'])
 def test_conflicting_commitments(self):
  # Each single selected proof is valid on this internally malformed root;
  # overlapping committed line byte intervals are inconsistent together.
  q=request(b'{}\n[]\n{}\n',[0,3,6,9],[[1],[2],[3]],alter=lambda m:m[1].update(offset=2))
  p=cli(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_wrong_full_hash(self):
  p=cli(request(b'{}\n[]\n',[0,3,6],[[1],[2]],header='0'*64))
  self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_empty_and_subtarget(self):
  y=run(request(b'',[0,0],[[]]));self.assertTrue(y['full_range_digest_matches_committed_source_hash']);self.assertEqual(y['aggregate_covered_bytes'],0)
  y=run(request(b'{}\n[]\n',[1,3,5],[[1],[2]]));self.assertEqual(y['aggregate_covered_bytes'],4)
  self.assertIsNone(y['full_range_digest_matches_committed_source_hash'])
 def test_refusal(self):
  q=request(b'{}\n[]\n',[0,3,6],[[1],[2]])
  for action in [lambda z:z.update(expected_root='0'*64),lambda z:z['partitions'][0]['disclosure'].update(cover_receipt_sha256='0'*64),lambda z:z['partitions'][0]['range'].update(end_offset_exclusive=2),lambda z:z['partitions'].reverse(),lambda z:z['partitions'][1].update(disclosure=None,range=z['partitions'][0]['range']),lambda z:z.update(partitions=z['partitions']*3),lambda z:[x.update(disclosure=None) for x in z['partitions']]]:
   w=copy.deepcopy(q);action(w);p=cli(w);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'{"a":1.0}',b'\xff'):
   p=cli(raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_max_selection_and_source(self):
  raw=b'{}\n'*256;cuts=[0,192,384,576,768];gs=[list(range(i+1,i+65)) for i in (0,64,128,192)]
  r=run(request(raw,cuts,gs));self.assertTrue(r['full_range_digest_matches_committed_source_hash'])
  raw=b'x'*(2*1024*1024);r=run(request(raw,[0,len(raw)//2,len(raw)],[[1],[1]]))
  self.assertEqual(r['aggregate_covered_bytes'],len(raw))
  self.assertEqual(r['seams'][0]['status'],'interior_line')
 def test_pin_refusal_no_activation(self):
  q=request(b'{}\n',[0,3],[[1]])
  for path in PINS:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [*PINS,str(ENTRY.relative_to(ROOT))]:
     x=d/rel;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes((ROOT/rel).read_bytes())
    (d/path).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    r=cli(q,path=d/ENTRY.relative_to(ROOT));self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
