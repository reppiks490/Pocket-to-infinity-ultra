import unittest,subprocess,sys,json,hashlib,copy,pathlib,tempfile,shutil,random,collections
P=pathlib.Path(__file__).resolve().parent
ROOT=P.parents[2]
SCRIPT=P/'global_key.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(args,request,root=ROOT,raw=None):
 return subprocess.run([sys.executable,*args],cwd=root,input=canon(request) if raw is None else raw,capture_output=True,timeout=30)
def produce(args,q,root=ROOT):
 p=cli(args,q,root);assert p.returncode==0,p.stderr;return p.stdout
def create(rows,size=2,cols=(0,1),headers=('parent','child')):
 table=dict(headers=list(headers),rows=rows)
 b=json.loads(produce(['-B','-s','-m','portable_lattice.l14.chunks.chunk_transport'],dict(operation='split',table=table,max_chunk_rows=size)))
 pins=[]
 for c in b['chunks']:
  r=rows[c['offset']:c['offset']+c['count']]
  q=dict(parents=[{'id':x[cols[0]]} for x in r],children=[{'ref':x[cols[1]]} for x in r],parent_keys=['id'],child_keys=['ref'])
  pins.append(sha(produce(['-I','-B',str(ROOT/'portable_lattice/l07/foreign_key_audit.py')],q)))
 return dict(bundle=b,expected_table_sha256=b['manifest']['table_sha256'],parent_column=cols[0],child_column=cols[1],local_stdout_sha256=pins)
def run(q):return json.loads(produce(['-I','-B',str(SCRIPT)],q))
def key(x):return (type(x).__name__, x.hex() if type(x) is float else x) if x is not None else None
class Tests(unittest.TestCase):
 def test_identical_local_receipts_different_global(self):
  a=create([[0,0],[False,False],[0.0,0.0],[1,1]])
  b=create([[0,0],[False,False],[0,0],[1,1]])
  self.assertEqual(a['local_stdout_sha256'],b['local_stdout_sha256'])
  x,y=run(a),run(b)
  self.assertTrue(x['local_qualified'] and y['local_qualified'])
  self.assertTrue(x['global_qualified']);self.assertFalse(y['global_qualified'])
  self.assertEqual(y['cross_partition_duplicate_groups'],1)
  self.assertEqual(y['child_transitions']['valid']['ambiguous'],2)
  self.assertEqual(y['parent_transitions']['unique']['duplicate'],2)
  self.assertEqual(y['status'],'global_failed')
 def test_cross_partition_orphans_resolve(self):
  q=create([[1,2],[2,1]],1);r=run(q)
  self.assertFalse(r['local_qualified']);self.assertTrue(r['global_qualified'])
  self.assertEqual(r['child_transitions']['orphan']['valid'],2)
  self.assertEqual(r['status'],'global_qualified')
 def test_typed_null_and_signed_zero(self):
  rows=[[0.0,-0.0],[-0.0,0.0],[None,None],[True,True]]
  r=run(create(rows));self.assertEqual(r['global_counts']['parents']['unique'],3)
  self.assertEqual(r['global_counts']['children']['valid'],3)
  self.assertEqual(r['global_counts']['children']['null'],1);self.assertFalse(r['global_qualified'])
 def test_empty(self):
  r=run(create([]));self.assertEqual(r['status'],'empty')
  self.assertFalse(r['local_qualified']);self.assertFalse(r['global_qualified'])
 def test_explicit_projection(self):
  q=create([['x',0,0],['y',False,False]],1,(2,1),('payload','child','parent'))
  r=run(q);self.assertTrue(r['global_qualified'])
  self.assertNotIn('payload',canon(r).decode())
 def test_refusals(self):
  q=create([[0,0],[False,False]],1)
  cases=[dict(q,expected_table_sha256='0'*64),dict(q,local_stdout_sha256=['0'*64]*2),dict(q,parent_column=True),dict(q,child_column=0),dict(q,child_column=3),dict(q,extra=1)]
  for mutate in ('remove','reorder'):
   x=copy.deepcopy(q)
   if mutate=='remove':x['bundle']['chunks'].pop()
   else:x['bundle']['chunks'].reverse()
   cases.append(x)
  for x in cases:
   p=cli(['-I','-B',str(SCRIPT)],x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'\xff'):
   p=cli(['-I','-B',str(SCRIPT)],None,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_work_limits(self):
  q=create([[i,i] for i in range(256)],16);r=run(q);self.assertTrue(r['global_qualified'])
  self.assertEqual(r['global_counts']['children']['valid'],256)
  for rows,size in [([[i,i] for i in range(257)],257),([[i,i] for i in range(17)],1)]:
   p=cli(['-I','-B',str(SCRIPT)],create(rows,size));self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_independent_small_oracle(self):
  rng=random.Random(140701)
  values=[0,False,0.0,-0.0,1,'1',None]
  for _ in range(12):
   rows=[[rng.choice(values),rng.choice(values)] for _ in range(8)]
   r=run(create(rows,3));p=collections.Counter(key(x[0]) for x in rows if x[0] is not None)
   expected=collections.Counter('null' if x[1] is None else 'orphan' if p[key(x[1])]==0 else 'valid' if p[key(x[1])]==1 else 'ambiguous' for x in rows)
   self.assertTrue(all(r['global_counts']['children'][k]==v for k,v in expected.items()))
 def test_dependency_tamper(self):
  q=create([[0,0]]);rel=['portable_lattice/l07/foreign_key_audit.py','portable_lattice/l14/inert_table.py','portable_lattice/l14/chunks/chunk_transport.py',str(SCRIPT.relative_to(ROOT))]
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d)
   for path in rel:
    dst=root/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,dst)
   for path in rel[:3]:
    dst=root/path;original=dst.read_bytes();dst.write_bytes(original+b'\n# deliberate harmless pin mismatch\n')
    p=cli(['-I','-B',str(root/rel[-1])],q,root);self.assertEqual((p.returncode,p.stdout),(2,b''));dst.write_bytes(original)
if __name__=='__main__':unittest.main()
