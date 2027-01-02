import base64,copy,hashlib,json,random,subprocess,sys,unittest,tempfile
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'covered_schema.py'
E=ROOT/'portable_lattice/l16/byte-range-cover/byte_range_cover.py'
H=ROOT/'portable_lattice/l16/partition-seam-audit/partition_seam.py'
J=ROOT/'portable_lattice/l16/multi-window-seam-custody/window_custody.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def dig(v):return sha(canon(v))
def call(path,q=None,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=180)
def actual(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def physical_lines(raw):
 z=raw.split(b'\n');return [p+b'\n' for p in z[:-1]]+([z[-1]] if z[-1] else [])
def request(raw,windows):
 b=E.read_bytes();assert sha(b)=='5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7';api=ModuleType('reviewed_E');api.__file__=str(E);exec(compile(b,str(E),'exec'),api.__dict__);D=api.D
 counts,meta=D.metadata(raw);tree=D.levels(meta);source=sha(raw);root=D.root_hash(source,len(raw),counts,tree[-1][0] if meta else D.h(b'empty'))
 results=[]
 for cuts,groups in windows:
  parts=[]
  for i,(a,b,ords) in enumerate(zip(cuts,cuts[1:],groups)):
   r=dict(range_id='segment'+str(i+1),start_offset=a,end_offset_exclusive=b);disclosure=None
   if ords is not None:
    coords=D.frontier(len(meta),[i-1 for i in sorted(ords)])
    proof=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=source,total_bytes=len(raw),counts=counts,selected_lines=[meta[i-1] for i in sorted(ords)],siblings=[dict(level=l,index=j,sha256=tree[l][j].hex()) for l,j in coords])
    p=dict(operation='verify',expected_root=root,proof=proof,selected_raw_lines=[dict(line=i,base64=base64.b64encode(physical_lines(raw)[i-1]).decode()) for i in sorted(ords)])
    q=dict(physical_request=p,verification_receipt_sha256=dig(D.verify(p)),ranges=[r])
    disclosure=dict(cover_request=q,cover_receipt_sha256=dig(api.audit(q)))
   parts.append(dict(range=r,disclosure=disclosure))
  h=dict(expected_root=root,target=dict(start_offset=cuts[0],end_offset_exclusive=cuts[-1]),partitions=parts)
  results.append(dict(seam_request=h,seam_receipt_sha256=dig(actual(H,h))))
 q=dict(expected_root=root,expected_range=dict(start_offset=0,end_offset_exclusive=len(raw)),windows=results)
 return dict(request=q,receipt_sha256=dig(actual(J,q)))
def pair(raw,left,right,fields=['x']):return dict(left=request(raw,left),right=request(raw,right),fields=fields)
def sample():
 raw=b'{"x":1}  \n{"x":"a"}\n';return pair(raw,[([0,5],[[1]]),([5,10],[[1]])],[([10,15],[[2]]),([15,20],[[2]])])
def one(covered,raw,fields):
 # Dense independent byte oracle, based on declared source and clips, not receipt output.
 pos=0;rows=[];accepted=0;rejected=0;partial=0
 for line in physical_lines(raw):
  n=len(line);k=sum(i in covered for i in range(pos,pos+n));pos+=n
  if k==n:
   try:
    data=json.loads(line);assert type(data) is dict;rows.append(data);accepted+=1
   except (ValueError,AssertionError):rejected+=1
  elif k:partial+=1
 states=[]
 for f in fields:
  s=dict.fromkeys(['absent','null','boolean','integer','real','string'],0)
  for r in rows:
   t='absent' if f not in r else {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(r[f])]
   s[t]+=1
  states.append(s)
 return accepted,rejected,partial,states
def coverage(raw,windows):
 z=physical_lines(raw);pos=0;ids={}
 for i,line in enumerate(z,1):
  for x in range(pos,pos+len(line)):ids[x]=i
  pos+=len(line)
 return {x for cuts,groups in windows for a,b,g in zip(cuts,cuts[1:],groups) for x in range(a,b) if g is not None and ids[x] in g}
class Tests(unittest.TestCase):
 def test_schema_switch(self):
  r=actual(ENTRY,sample());self.assertEqual(r['left']['covered_bytes'],r['right']['covered_bytes']);self.assertEqual(r['left']['fully_covered_accepted'],1);self.assertEqual(r['right']['fully_covered_accepted'],1)
  self.assertEqual(r['fields'][0]['left']['integer'],1);self.assertEqual(r['fields'][0]['right']['string'],1)
 def test_partial_no_loan(self):
  raw=b'{}\n{}\n';l=[([0,1],[[1]]),([1,3],[[1]])];r=[([0,1],[[1]]),([3,5],[[2]])];z=actual(ENTRY,pair(raw,l,r))
  self.assertEqual(z['left']['covered_bytes'],z['right']['covered_bytes']);self.assertEqual(z['left']['fully_covered_accepted'],1);self.assertEqual(z['right']['fully_covered_accepted'],0);self.assertEqual(z['right']['partially_covered_lines'],2);self.assertFalse(z['comparison_available'])
 def test_typed_oracle(self):
  lines=[b'{"x":false}\r\n',b'{"x":0}\n',b'{"x":0.0}\n',b'{"x":null}\n',b'{}\n',b'[]\n',b'{"x":"a"}'];raw=b''.join(lines);end=len(raw);m=sum(map(len,lines[:3]));l=[([0,m],[[1,2,3]]),([m,end],[[4,6,7]])];r=[([0,m],[[1,3]]),([m,end],[[4,5,6]])];fields=['x','never'];z=actual(ENTRY,pair(raw,l,r,fields))
  for side,w in [('left',l),('right',r)]:
   a,b,c,counts=one(coverage(raw,w),raw,fields);self.assertEqual((z[side]['fully_covered_accepted'],z[side]['fully_covered_rejected'],z[side]['partially_covered_lines']),(a,b,c));self.assertEqual([x[side] for x in z['fields']],counts)
  self.assertNotIn(b'"never"',canon(z));self.assertNotIn(b'"x"',canon(z))
 def test_refusal(self):
  q=sample()
  for f in [lambda v:v['left'].update(receipt_sha256='0'*64),lambda v:v.update(fields=['x','x']),lambda v:v.update(fields=[]),lambda v:v['right']['request']['expected_range'].update(start_offset=1),lambda v:v.update(fields=['x']*9)]:
   r=copy.deepcopy(q);f(r);p=call(ENTRY,r);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in [b'{"x":1,"x":2}',b'\xff',b'{"v":1.0}']:
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_supported_limit(self):
  raw=b'{"x":9007199254740992}\n{}\n';cut=raw.index(b'\n')+1;l=[([0,cut],[[1]]),([cut,len(raw)],[[2]])];q=pair(raw,l,l);p=call(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_bound_and_cross_root(self):
  for n in (128,129):
   raw=b'{}\n'*n;cuts=[0,192,384]
   left=[(cuts[:2],[list(range(1,65))]),(cuts[1:],[list(range(65,129))])]
   if n==129:left.append(([384,387],[[129]]))
   q=pair(raw,left,left);p=call(ENTRY,q)
   if n==128:self.assertEqual(json.loads(p.stdout)['left']['fully_covered_accepted'],128)
   else:self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=sample();other=sample();raw=b'{"x":2}  \n{"x":"b"}\n';other['right']=request(raw,[([10,15],[[2]]),([15,20],[[2]])])
  p=call(ENTRY,dict(left=q['left'],right=other['right'],fields=['x']));self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_dense(self):
  rng=random.Random(1601);raw=b'{"x":true}\n{}\n{"x":null}\n[]\n{"x":1.0}'
  for _ in range(4):
   ws=[]
   for side in range(2):
    cut=rng.randrange(1,len(raw));ws.append([([0,cut],[rng.sample(range(1,6),rng.randrange(1,6))]),([cut,len(raw)],[rng.sample(range(1,6),rng.randrange(1,6))])])
   r=actual(ENTRY,pair(raw,*ws))
   for side,w in zip(('left','right'),ws):
    a,b,c,states=one(coverage(raw,w),raw,['x']);self.assertEqual((r[side]['fully_covered_accepted'],r[side]['fully_covered_rejected'],r[side]['partially_covered_lines']),(a,b,c));self.assertEqual(r['fields'][0][side],states[0])
 def test_dependency(self):
  q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for x in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [v['path'] for v in pins]+[str(ENTRY.relative_to(ROOT))]:
     new=d/rel;new.parent.mkdir(parents=True,exist_ok=True);new.write_bytes((ROOT/rel).read_bytes())
    (d/x['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
