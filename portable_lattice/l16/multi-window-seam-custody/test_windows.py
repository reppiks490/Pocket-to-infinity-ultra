import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'window_custody.py'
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
def run(q):
 p=cli(ENTRY,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def oracle(raw,windows,expected):
 positions={};pos=0
 for j,line in enumerate(physical_lines(raw),1):
  for a in range(pos,pos+len(line)):positions[a]=j
  pos+=len(line)
 known=[];ranges=[]
 for cuts,groups in windows:
  scopes=[]
  for a,b,g in zip(cuts,cuts[1:],groups):scopes.append({x for x in range(a,b) if g is not None and positions[x] in g})
  known.append(set.union(*scopes));ranges.append((cuts[0],cuts[-1]))
 statuses=[]
 for i,((a,b),(c,d)) in enumerate(zip(ranges,ranges[1:])):
  if b<c:statuses.append('undeclared_gap');continue
  l=b-1 in known[i];r=b in known[i+1]
  if not l or not r:statuses.append('withheld_both' if not l and not r else 'withheld_left' if not l else 'withheld_right')
  elif positions[b-1]!=positions[b]:statuses.append('physical_line_boundary')
  elif raw[b-1:b+1]==b'\r\n':statuses.append('interior_crlf')
  else:statuses.append('interior_line')
 covered=sum(map(len,known));declared=sum(b-a for a,b in ranges);span=expected[1]-expected[0]
 return covered,declared-covered,span-declared,statuses
class Tests(unittest.TestCase):
 def test_gap_vs_adjacent(self):
  raw=b'{}\n[]\n{}\n'
  x=run(request(raw,[([0,3],[[1]]),([3,6],[[2]])]));y=run(request(raw,[([0,3],[[1]]),([6,9],[[3]])]))
  self.assertEqual(x['covered_bytes'],y['covered_bytes'])
  self.assertEqual(x['undeclared_gap_bytes'],y['undeclared_gap_bytes'])
  self.assertEqual(x['handoffs'][0]['status'],'physical_line_boundary')
  self.assertEqual(y['handoffs'][0]['status'],'undeclared_gap')
 def test_withheld_vs_verified(self):
  raw=b'{}\n[]\n{}\n'
  x=run(request(raw,[([0,6],[[1]]),([6,9],[[3]])]));y=run(request(raw,[([0,6],[[2]]),([6,9],[[3]])]))
  self.assertEqual(x['covered_bytes'],y['covered_bytes'])
  self.assertEqual(x['within_window_unverified_bytes'],y['within_window_unverified_bytes'])
  self.assertEqual(x['handoffs'][0]['status'],'withheld_left');self.assertEqual(y['handoffs'][0]['status'],'physical_line_boundary')
 def test_seeded_direct(self):
  rng=random.Random(1619)
  for _ in range(16):
   raw=b''.join(rng.choice([b'{}\n',b'[]\r\n',b'\xff\n',b'\n']) for i in range(4))+b'{}'
   a,b=sorted(rng.sample(range(1,len(raw)),2))
   windows=[([0,a],[rng.sample(range(1,6),rng.randrange(1,6))]),([b,len(raw)],[rng.sample(range(1,6),rng.randrange(1,6))])]
   if rng.randrange(2):windows[1]=([a,len(raw)],windows[1][1])
   y=run(request(raw,windows));z=oracle(raw,windows,(0,len(raw)))
   self.assertEqual((y['covered_bytes'],y['within_window_unverified_bytes'],y['undeclared_gap_bytes'],[x['status'] for x in y['handoffs']]),z)
 def test_crlf_and_internal(self):
  raw='{"x":"é"}\r\n'.encode()+b'{}';a=raw.index(b'\xc3')+1;b=raw.index(b'\n');c=b+1
  windows=[([0,a,b],[[1],[1]]),([b,c,len(raw)],[[1],[2]])]
  y=run(request(raw,windows));self.assertEqual(y['handoffs'][0]['status'],'interior_crlf')
  self.assertEqual(y['internal_seam_counts']['interior_line'],1);self.assertEqual(y['internal_seam_counts']['physical_line_boundary'],1)
  self.assertTrue(y['full_range_digest_matches_committed_source_hash'])
 def test_no_loan(self):
  raw=b'{}\n[]\n';windows=[([0,1,3],[[1],None]),([3,6],[[2]])]
  y=run(request(raw,windows));self.assertEqual(y['handoffs'][0]['status'],'withheld_left')
  self.assertEqual(y['covered_bytes'],4);self.assertIsNone(y['full_range_digest_matches_committed_source_hash'])
 def test_cross_window_conflict_and_header_mismatch(self):
  raw=b'{}\n[]\n{}\n';ws=[([0,3],[[1]]),([3,6],[[2]]),([6,9],[[3]])]
  q=request(raw,ws,alter=lambda m:m[1].update(offset=2))
  p=cli(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=request(raw,ws,header='0'*64);p=cli(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_refusals(self):
  q=request(b'{}\n[]\n',[([0,3],[[1]]),([3,6],[[2]])])
  for f in [lambda z:z.update(expected_root='0'*64),lambda z:z['windows'][0].update(seam_receipt_sha256='0'*64),lambda z:z['windows'].reverse(),lambda z:z.update(windows=[z['windows'][0]]*2),lambda z:z['expected_range'].update(end_offset_exclusive=5),lambda z:z.update(windows=z['windows']*3)]:
   w=copy.deepcopy(q);f(w);p=cli(ENTRY,w);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"n":1.0}'):
   p=cli(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_subrange_and_no_echo(self):
  raw=b'{}\n[]\n{}\n'
  q=request(raw,[([1,3],[[1]]),([3,5],[[2]])],expected=(1,5));p=cli(ENTRY,q)
  self.assertEqual(p.returncode,0);r=json.loads(p.stdout);self.assertTrue(r['all_expected_bytes_covered'])
  self.assertIsNone(r['full_range_digest_matches_committed_source_hash'])
  for x in (b'selected_raw_lines',b'base64',b'"line"',b'line_sha256',b'covered_runs'):self.assertNotIn(x,p.stdout)
  z=request(b'{}\n{}\n{}\n',[([1,3],[[1]]),([3,5],[[2]])],expected=(1,5))
  q['windows'][1]=z['windows'][1];p=cli(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_bounds(self):
  raw=b'{}\n'*1024;windows=[]
  for w in range(4):
   cuts=[(w*256+i*64)*3 for i in range(5)]
   groups=[list(range(w*256+i*64+1,w*256+(i+1)*64+1)) for i in range(4)]
   windows.append((cuts,groups))
  y=run(request(raw,windows));self.assertTrue(y['full_range_digest_matches_committed_source_hash'])
  self.assertEqual(y['declared_window_count'],4);self.assertEqual(y['internal_seam_counts']['physical_line_boundary'],12)
  raw=b'x'*(2*1024*1024);mid=len(raw)//2
  y=run(request(raw,[([0,mid],[[1]]),([mid,len(raw)],[[1]])]));self.assertTrue(y['full_range_digest_matches_committed_source_hash']);self.assertEqual(y['handoffs'][0]['status'],'interior_line')
 def test_pin_refusal(self):
  q=request(b'{}\n[]\n',[([0,3],[[1]]),([3,6],[[2]])])
  for path in PINS:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [*PINS,str(ENTRY.relative_to(ROOT))]:
     x=d/rel;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes((ROOT/rel).read_bytes())
    (d/path).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=cli(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
