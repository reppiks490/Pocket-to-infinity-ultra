import copy,hashlib,json,pathlib,subprocess,sys,tempfile,unittest,shutil
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent;R=P.parents[2]
I='portable_lattice/l18/named-query-coexistence/coexistence.py'
H='portable_lattice/l18/named-pair-support/named.py'
OWN='portable_lattice/l18/named-candidate-check/candidate.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def call(path,q,root=R):return subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,timeout=120)
def make(x='1',names=('A','B'),common=False):
 q=json.loads((P/('seed-common.json' if common else 'seed-pairwise.json')).read_bytes());q['query_names']=list(names)
 p=call(I,q);assert p.returncode==0,p.stderr
 return dict(coexistence_request=q,coexistence_stdout_sha256=sha(p.stdout),candidate=x)
class Tests(unittest.TestCase):
 def ok(self,q):
  p=call(OWN,q);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
 def bad(self,q):
  p=call(OWN,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_named_not_cardinality(self):
  a,b=self.ok(make('0')),self.ok(make('1'));self.assertEqual(a['paired_support_count'],b['paired_support_count']);self.assertEqual(a['paired_support_count'],2)
  self.assertTrue(a['global_coexistence']);self.assertTrue(b['global_coexistence']);self.assertFalse(a['candidate_all_nominated_supported']);self.assertTrue(b['candidate_all_nominated_supported'])
 def test_outside_and_open(self):
  a=self.ok(make('-0.00000000000000000000000000000001'));self.assertIsNone(a['candidate_all_nominated_supported']);self.assertFalse(a['inside_supplied_hull']);self.assertIsNone(a['paired_support_count'])
  b=self.ok(make('0.5'));self.assertTrue(b['inside_supplied_hull']);self.assertFalse(b['candidate_all_nominated_supported']);self.assertEqual(b['paired_support_count'],0)
 def test_triple(self):
  a=self.ok(make('1',('A','B','C')));b=self.ok(make('1',('A','B','C'),True))
  self.assertFalse(a['global_coexistence']);self.assertFalse(a['candidate_all_nominated_supported']);self.assertTrue(b['global_coexistence']);self.assertTrue(b['candidate_all_nominated_supported'])
 def test_direct_oracle(self):
  groups={'A':{Fraction(0),Fraction(1)},'B':{Fraction(1),Fraction(2)},'C':{Fraction(0),Fraction(2)}}
  for x,names in [('0',('A','C')),('1',('B','C')),('2',('B','C')),('0.5',('A','B')),('2.00000000000000000000000000000000',('A','C')),('-0',('A','C')),('1.00000000000000000000000000000001',('A','B'))]:
   a=self.ok(make(x,names));v=Fraction(x);self.assertEqual(a['candidate_supported_query_count'],sum(v in groups[n] for n in names));self.assertEqual(a['candidate_all_nominated_supported'],all(v in groups[n] for n in names))
 def test_refusal(self):
  q=make()
  for v in (1,'1/2','1e0','', '0.'+'1'*33,'NaN'):
   z=copy.deepcopy(q);z['candidate']=v;self.bad(z)
  z=copy.deepcopy(q);z['coexistence_stdout_sha256']='0'*64;self.bad(z)
  z=copy.deepcopy(q);z['coexistence_request']['query_names']=['A','A'];self.bad(z)
  p=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b'{"x":"1","x":"2"}',capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_ordering(self):
  self.assertEqual(self.ok(make('1',('A','B'))),self.ok(make('1',('B','A'))))
 def test_wire_cap(self):
  q=make();b=canon(q);limit=4*1024*1024+2048
  for n,code in ((limit,0),(limit+1,2)):
   r=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b+b' '*(n-len(b)),capture_output=True,timeout=120);self.assertEqual(r.returncode,code)
   if code:self.assertEqual(r.stdout,b'')
   else:self.assertEqual(json.loads(r.stdout),self.ok(q))
 def test_dependency(self):
  q=make()
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice');self.assertEqual(call(OWN,q,root).returncode,0)
   for rel in (I,H):
    p=root/rel;b=p.read_bytes();marker=root/'marker';p.write_bytes(('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode()+b)
    z=call(OWN,q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(marker.exists());p.write_bytes(b);self.assertEqual(call(OWN,q,root).returncode,0)
if __name__=='__main__':unittest.main()
