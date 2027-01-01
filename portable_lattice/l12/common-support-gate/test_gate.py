import copy,hashlib,itertools,json,pathlib,subprocess,sys,tempfile,unittest,shutil
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent;R=P.parents[2]
C='portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
G='portable_lattice/l12/common-eligible-denominators/common_eligible.py'
H='portable_lattice/l12/common-eligible-discordance/discordance.py'
OWN='portable_lattice/l12/common-support-gate/support_gate.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q,root=R):return subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,timeout=100)
def receipt(path,q):
 p=call(path,q);assert p.returncode==0,p.stderr;return sha(p.stdout)
def make(mode='unconstrained',maximum='0',minimum='1',denom=1):
 h=json.loads((P/('seed-disjoint.json' if mode=='disjoint' else 'seed-coupled.json')).read_bytes())
 if mode in ('unconstrained','eight','impossible-original'):
  g=h['common_request'];c=g['joint_request'];c['coupled_request']['equality_groups']=[]
  for t in c['targets']:t.update(measure='observed_count',op='>=',value='0')
  if mode=='impossible-original':c['targets'][0]['value']='2'
  if mode=='eight':c['coupled_request']['panel']['baseline_roster']=['a','b','c','d']
  g['joint_stdout_sha256']=receipt(C,c);h['common_stdout_sha256']=receipt(G,g)
 return dict(discordance_request=h,discordance_stdout_sha256=receipt(H,h),min_common_denominator=denom,max_discordance=maximum,min_signed_difference=minimum)
class Tests(unittest.TestCase):
 def ok(self,q):
  p=call(OWN,q);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
 def bad(self,q):
  p=call(OWN,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_joint_impossible(self):
  o=self.ok(make());self.assertEqual((o['original_satisfying'],o['zero_common'],o['positive_common'],o['joint_passing']),(9,5,4,0))
  self.assertEqual(o['marginal_passing'],{'denominator':4,'discordance':2,'signed_difference':1})
  self.assertTrue(o['individually_attainable_joint_impossible'])
 def test_joint_possible(self):
  o=self.ok(make(maximum='1'));self.assertEqual(o['joint_passing'],1);self.assertFalse(o['individually_attainable_joint_impossible'])
 def test_zero_common_and_low_support(self):
  a=self.ok(make('disjoint'));self.assertEqual((a['zero_common'],a['positive_common'],a['below_minimum_common']),(1,0,0))
  b=self.ok(make(denom=2));self.assertEqual((b['zero_common'],b['positive_common'],b['below_minimum_common']),(5,4,4))
 def test_original_conjunction(self):
  a=self.ok(make('coupled',maximum='1',minimum='-1'))
  self.assertEqual((a['original_satisfying'],a['original_nonsatisfying'],a['original_undefined'],a['joint_passing']),(1,3,1,1))
 def test_no_original_support(self):
  a=self.ok(make('impossible-original'));self.assertEqual((a['original_satisfying'],a['original_nonsatisfying'],a['zero_common'],a['positive_common'],a['classification']),(0,9,0,0,'no_original_satisfying'))
 def test_independent_oracle(self):
  for d,m,s in ((1,'0','0'),(1,'1','1'),(1,'1/2','-1/2'),(2,'1','-1')):
   q=make(maximum=m,minimum=s,denom=d);o=self.ok(q)
   states=list(itertools.product('OMI',repeat=2));counts=[0,0,0];joint=0
   for a,b in states:
    if 'I' in (a,b):continue
    flags=(1>=d,Fraction(a!=b)<=Fraction(m),Fraction((b=='O')-(a=='O'))>=Fraction(s))
    counts=[n+flag for n,flag in zip(counts,flags)];joint+=all(flags)
   self.assertEqual(list(o['marginal_passing'][k] for k in ('denominator','discordance','signed_difference')),counts);self.assertEqual(o['joint_passing'],joint)
 def test_eight_unknown_bound(self):
  o=self.ok(make('eight',maximum='1',minimum='-1'));self.assertEqual(o['original_satisfying'],6561);self.assertEqual(o['zero_common'],625);self.assertEqual(o['joint_passing'],5936)
 def test_refusal(self):
  q=make()
  for k,v in [('min_common_denominator',True),('min_common_denominator',0),('min_common_denominator',65),('max_discordance','2'),('min_signed_difference','-2'),('max_discordance','0/0'),('max_discordance','0.5'),('discordance_stdout_sha256','0'*64)]:
   z=copy.deepcopy(q);z[k]=v;self.bad(z)
  p=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b'{"x":1,"x":2}',capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_dependency(self):
  q=make()
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice');self.assertEqual(call(OWN,q,root).returncode,0)
   for rel in (H,G):
    p=root/rel;before=p.read_bytes();marker=root/'marker';p.write_bytes(('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode()+before)
    z=call(OWN,q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(marker.exists());p.write_bytes(before);self.assertEqual(call(OWN,q,root).returncode,0)
if __name__=='__main__':unittest.main()
