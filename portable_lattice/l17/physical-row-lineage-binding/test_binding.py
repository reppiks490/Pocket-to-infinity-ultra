import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'physical_binding.py'
C=ROOT/'portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py';G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';DAG=ROOT/'portable_lattice/l17/provenance_dag.py';FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v,ascii=True):return sha(canon(v,ascii))
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=120)
def actual(p,q):
 x=call(p,q);assert x.returncode==0,x.stderr;return json.loads(x.stdout)
def chunks(raw,offset=0):
 return [dict(offset=offset,length=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())] if raw else []
def custody(raw):
 b=C.read_bytes();assert sha(b)=='1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7';api=ModuleType('reviewed_c');api.__file__=str(C);exec(compile(b,str(C),'exec'),api.__dict__)
 seams=[]
 for i in sorted({0,len(raw)//2,len(raw)}):
  prefix=dict(total_bytes=i,source_sha256=sha(raw[:i]),chunks=chunks(raw[:i]))
  z=dict(prefix=prefix,checkpoint=api.B.checkpoint(prefix),total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(raw)-i,suffix_sha256=sha(raw[i:]),suffix_chunks=chunks(raw[i:],i))
  seams.append(dict(resume=z,resume_receipt_sha256=digest(api.B.resume(z))))
 q=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=sha(raw),seams=seams)
 return dict(request=q,receipt_sha256=digest(actual(C,q)))
def graph(rows):
 parent=[{'id':1}];g=dict(datasets=[dict(dataset_id='root-secret',kind='external',sha256=digest(parent,False)),dict(dataset_id='child-secret',kind='generated',sha256=digest(rows,False))],steps=[dict(step_id='step-secret',inputs=['root-secret'],outputs=['child-secret'])])
 rel=dict(parent_dataset_id='root-secret',step_id='step-secret',child_dataset_id='child-secret',parent_keys=['id'],child_keys=['ref'],receipt_sha256=digest(actual(FK,dict(parents=parent,children=rows,parent_keys=['id'],child_keys=['ref']))))
 q=dict(graph=g,graph_receipt_sha256=digest(actual(DAG,g)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id='root-secret',rows=parent),dict(dataset_id='child-secret',rows=rows)],relationships=[rel],source_dataset_id='root-secret',target_dataset_id='child-secret')
 return dict(request=q,receipt_sha256=digest(actual(G,q)))
def pair(raw,rows,policy='accepted_only'):return dict(custody=custody(raw),graph=graph(rows),dataset_id='child-secret',rejection_policy=policy)
def sample(reverse=False):
 rows=[{'ref':1,'v':False},{'ref':1,'v':0}];raw=b'{"ref":1,"v":false}\r\n{"ref":1,"v":0}'
 return pair(raw,rows[::-1] if reverse else rows)
def oracle(raw):
 out=[];rejected=0
 for line in raw.split(b'\n'):
  if not line.strip():continue
  try:
   x=json.loads(line);assert type(x) is dict;out.append(x)
  except (ValueError,AssertionError):rejected+=1
 return out,rejected
class Tests(unittest.TestCase):
 def test_order_falsifier(self):
  a=actual(ENTRY,sample());b=actual(ENTRY,sample(True))
  self.assertEqual(a['graph_path_counts'],b['graph_path_counts']);self.assertEqual(a['accepted_rows'],b['accepted_rows']);self.assertEqual(a['disposition'],'bound');self.assertEqual(b['disposition'],'mismatch');self.assertEqual(a['graph_path_counts']['all_checked_pass'],'1')
 def test_policy_and_empty(self):
  raw=b'{"ref":1}\n[]\n';rows=[{'ref':1}]
  a=actual(ENTRY,pair(raw,rows));b=actual(ENTRY,pair(raw,rows,'strict_no_rejected'));self.assertEqual((a['disposition'],b['disposition']),('bound','withheld_rejected'))
  self.assertIsNone(b['ordered_rows_equal']);self.assertEqual(b['rejected_lines'],1)
  for raw in (b'',b'[]\n'):
   c=actual(ENTRY,pair(raw,[]));self.assertEqual(c['disposition'],'withheld_zero_accepted');self.assertTrue(c['ordered_rows_equal'])
 def test_typed_and_duplicate(self):
  raw='{"ref":1,"v":-0.0,"s":"é"}\r\n{"ref":1,"v":null}\n{"ref":1}\n{"ref":1}\n{"ref":1,"v":true}\n{"ref":1,"v":1.0}'.encode()
  rows,_=oracle(raw);q=pair(raw,rows);x=actual(ENTRY,q);self.assertEqual(x['disposition'],'bound');self.assertEqual(x['observed_row_array_sha256'],digest(rows,False));self.assertEqual(x['accepted_rows'],6)
  for i,value in [(0,0.0),(4,1),(5,1)]:
   y=copy.deepcopy(rows);y[i]['v']=value;z=actual(ENTRY,pair(raw,y));self.assertEqual(z['disposition'],'mismatch')
  for tok in (b'root-secret',b'child-secret',b'step-secret',b'"ref"',b'"v"'):self.assertNotIn(tok,canon(x))
 def test_refusal(self):
  q=sample()
  for f in [lambda z:z['custody'].update(receipt_sha256='0'*64),lambda z:z['graph'].update(receipt_sha256='0'*64),lambda z:z.update(dataset_id='unbound'),lambda z:z.update(rejection_policy='unknown'),lambda z:z['graph']['request']['dataset_rows'][1]['rows'].reverse()]:
   z=copy.deepcopy(q);f(z);p=call(ENTRY,z);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":NaN}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_bounds(self):
  raw=b'{"ref":1}\n'*127;r=actual(ENTRY,pair(raw,[{'ref':1}]*127));self.assertEqual(r['accepted_rows'],127)
  raw=b'{"ref":1}\n'*128;z=actual(ENTRY,pair(raw,[{'ref':1}]*127));self.assertEqual((z['accepted_rows'],z['disposition']),(128,'mismatch'))
  raw=b'{"ref":1}\n'*129;p=call(ENTRY,pair(raw,[{'ref':1}]));self.assertEqual((p.returncode,p.stdout),(2,b''))
  raw=b'[]\n'*256;z=actual(ENTRY,pair(raw,[]));self.assertEqual(z['physical_lines'],256)
  raw+=b'[]\n';p=call(ENTRY,pair(raw,[]));self.assertEqual((p.returncode,p.stdout),(2,b''))
  raw=b'{"ref":1,"v":9007199254740992}\n';p=call(ENTRY,pair(raw,[{'ref':1}]));self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_independent_seeded(self):
  rng=random.Random(1706)
  for _ in range(6):
   rows=[dict(ref=1,v=rng.choice([False,0,0.0,-0.0,None,'a'])) for _ in range(4)]
   raw=b'\n'.join(canon(x) for x in rows);alt=list(rows);rng.shuffle(alt);x=actual(ENTRY,pair(raw,alt));actual_rows,_=oracle(raw)
   self.assertEqual(x['ordered_rows_equal'],canon(actual_rows,False)==canon(alt,False))
 def test_pin_refusal(self):
  q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for z in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [x['path'] for x in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/z['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
