import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'row_bound_drift.py'
A=P.parent/'version-mass/version_mass.py';D=P.parent/'count-map-drift/count_map_drift.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 return sha(r.stdout)
def make(src,dst,m0,m1,old,new):
 def req(c):
  return dict(source_vocab=src,target_vocab=dst,before_version='v1',after_version='v2',cardinality='many_to_one',edges=[dict(source=s,target=dst[j],version=v) for v,m in [('v1',m0),('v2',m1)] for s,j in zip(src,m)],counts=[dict(category=s,count=n) for s,n in zip(src,c)])
 r0,r1=req(old),req(new);d=dict(earlier=dict(request=r0,stdout_sha256=bind(A,r0)),later=dict(request=r1,stdout_sha256=bind(A,r1)))
 return dict(source_vocab=src,category_field='cat',earlier_rows=[dict(cat=x,ordinal=j) for x,n in zip(src,old) for j in range(n)],later_rows=[dict(cat=x,ordinal=j) for x,n in zip(src,new) for j in range(n)],drift_request=d,drift_stdout_sha256=bind(D,d))
def basic():return make(['secret-a','secret-b'],['secret-x','secret-y'],[0,1],[1,0],[1,0],[0,1])
def withheld():
 return dict(source_vocab=['secret-a'],category_field='cat',earlier_rows=[{},dict(cat=None),dict(cat='secret-outside')],later_rows=[],drift_request=None,drift_stdout_sha256=None)
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'secret-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_ROW_BOUND_DRIFT"}\n'))
 def test_endpoint_wrong_valid(self):
  q=basic();r=self.good(q);self.assertTrue(r['drift_verified']);self.assertEqual([x['net_endpoint_change'] for x in r['targets']],[0,0]);self.assertEqual([x['interaction'] for x in r['targets']],[2,-2])
  z=make(q['source_vocab'],['secret-x','secret-y'],[0,1],[1,0],[0,1],[1,0]);q['drift_request']=z['drift_request'];q['drift_stdout_sha256']=z['drift_stdout_sha256'];self.bad(q)
 def test_reorder_and_occurrences(self):
  q=make(['a','b'],['x','y'],[0,1],[1,0],[2,1],[3,1]);q['earlier_rows'][1]=copy.deepcopy(q['earlier_rows'][0]);r=self.good(q);q['earlier_rows'].reverse();z=self.good(q)
  self.assertNotEqual(r['earlier_rows_sha256'],z['earlier_rows_sha256']);self.assertEqual(r['targets'],z['targets']);self.assertEqual(r['earlier']['counted'],3)
 def test_typed_and_empty(self):
  src=[False,0,0.0,'0'];r=self.good(make(src,src,[0,1,2,3],[3,2,1,0],[0,0,0,0],[1,2,3,4]));self.assertEqual([x['later_counts_earlier_map'] for x in r['targets']],[1,2,3,4]);self.assertEqual(r['earlier']['counted'],0)
 def test_uncovered(self):
  q=withheld();r=self.good(q);self.assertFalse(r['drift_verified']);self.assertFalse(r['drift_invoked']);self.assertEqual(r['earlier'],dict(rows=3,counted=0,absent=1,null=1,outside_vocab=1));self.assertIsNone(r['targets'])
  q['drift_stdout_sha256']='0'*64;self.bad(q)
 def test_shape_and_pin_refusals(self):
  q=basic()
  for f in [lambda x:x['source_vocab'].append(x['source_vocab'][0]),lambda x:x['earlier_rows'].append({'cat':[]}),lambda x:x['earlier_rows'].append({'cat':'secret-a','other':{}}),lambda x:x['earlier_rows'].append({str(i):i for i in range(65)}),lambda x:x.update(category_field=''),lambda x:x.update(drift_stdout_sha256='0'*64),lambda x:x.update(extra=0)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"source_vocab":[],"source_vocab":[]}')
  for literal in (b'-0.0',b'0.'+b'0'*621):
   z=canon(q).replace(b'"ordinal":0',b'"ordinal":'+literal);self.bad(z)
 def test_seeded_independent(self):
  rng=random.Random(808);src=list(range(5));dst=['x','y','z']
  for _ in range(6):
   m0=[0,1,2]+[rng.randrange(3) for _ in range(2)];m1=m0.copy();rng.shuffle(m1);old=[rng.randrange(6) for _ in src];new=[rng.randrange(6) for _ in src];q=make(src,dst,m0,m1,old,new);r=self.good(q)
   for j,t in enumerate(r['targets']):
    values=[sum(1 for row in rows if m[row['cat']]==j) for rows in (q['earlier_rows'],q['later_rows']) for m in (m0,m1)];e0,e1,l0,l1=values
    self.assertEqual([t[k] for k in ('earlier_counts_earlier_map','earlier_counts_later_map','later_counts_earlier_map','later_counts_later_map')],values)
    self.assertEqual(Fraction(t['symmetric_count_effect']),Fraction(l0-e0+l1-e1,2))
    self.assertEqual(Fraction(t['symmetric_map_effect']),Fraction(e1-e0+l1-l0,2))
 def test_row_cap(self):
  q=make(['a'],['x'],[0],[0],[1000],[0]);self.assertEqual(self.good(q)['earlier']['counted'],1000);q['earlier_rows'].append({'cat':'a'});self.bad(q)
 def test_dependency_gates(self):
  q=basic();deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));a=call(entry,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
   # Incomplete data does not activate D even if a dependency has changed.
   x.write_bytes(code+b' '*(len(orig)-len(code)));a=call(entry,withheld());self.assertEqual(a.returncode,0);self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
