import copy,hashlib,itertools,json,pathlib,subprocess,sys,tempfile,unittest,shutil
from fractions import Fraction
from collections import Counter
P=pathlib.Path(__file__).resolve().parent;R=P.parents[2]
A='portable_lattice/l06/observed-frontier/observed_frontier.py'
H='portable_lattice/l06/paired-outcome-denominators/denominators.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
J='portable_lattice/l06/paired-unknown-sensitivity/sensitivity.py'
OWN='portable_lattice/l06/paired-reference-sensitivity/reference.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def call(path,q,root=R):return subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,timeout=120)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return sha(r.stdout)
def row(l,r):
 x=dict(a=0,b=False)
 if l!='absent':x['l']=l
 if r!='absent':x['r']=r
 return x
def make(groups,weights):
 a=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('a','b','l','r')],strata=[dict(stratum_id=s,minimum_complete=0,rows=rows) for s,rows in groups])
 h=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id='left',outcome_column='l',optional_columns=['a','l']),dict(analysis_id='right',outcome_column='r',optional_columns=['b','r'])])
 i=dict(denominator_request=h,denominator_stdout_sha256=digest(H,h),weights=[dict(stratum_id=s,weight=weights[s]) for s,_ in groups])
 u=[]
 for s,rows in groups:
  for j,x in enumerate(rows):
   if all(k in x and x[k] is not None for k in ('a','b')):
    for side,k in [('left','l'),('right','r')]:
     if k not in x or x[k] is None:u.append(dict(stratum_id=s,row_ordinal=j,side=side,kind='absent' if k not in x else 'null'))
 j=dict(discordance_request=i,discordance_stdout_sha256=digest(I,i),unresolved_cells=u,mode='explicit_unknown_boolean_context_sensitivity')
 return dict(sensitivity_request=j,sensitivity_stdout_sha256=digest(J,j))
def groups(which='a'):
 return [(s,[row(True,True),row('absent' if s==which else True,True)]) for s in ('a','b')]
def oracle(g,w):
 rs=[(s,[dict(x) for x in rows if all(x.get(k) is not None for k in ('a','b'))]) for s,rows in g]
 unknown=[(i,j,k) for i,(s,rows) in enumerate(rs) for j,x in enumerate(rows) for k in ('l','r') if x.get(k) is None]
 if any(w[s] and not rows for s,rows in rs):return None
 hist=Counter();total=sum(w.values())
 for bits in itertools.product((False,True),repeat=len(unknown)):
  data=copy.deepcopy(rs)
  for (i,j,k),bit in zip(unknown,bits):data[i][1][j][k]=bit
  d=sig=Fraction(0)
  for s,rows in data:
   if not w[s]:continue
   d+=Fraction(w[s]*sum(x['l']!=x['r'] for x in rows),total*len(rows))
   sig+=Fraction(w[s]*sum(int(x['r'])-int(x['l']) for x in rows),total*len(rows))
  hist[(str(d),str(sig))]+=1
 return hist
class Tests(unittest.TestCase):
 def ok(self,q):
  p=call(OWN,q);self.assertEqual(p.returncode,0,p.stderr);o=json.loads(p.stdout);self.assertEqual(o['request_sha256'],sha(canon(q)));self.assertEqual(o['sensitivity_stdout_sha256'],q['sensitivity_stdout_sha256']);self.assertIn('not probabilities',o['scope']);return o
 def bad(self,q):
  p=call(OWN,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def check(self,g,w):
  o=self.ok(make(g,w));expected=oracle(g,w)
  if expected is None:self.assertIsNone(o['hypothetical_reference']['joint_support'])
  else:self.assertEqual(Counter({(r['discordance_rate'],r['signed_difference']):r['completion_count'] for r in o['hypothetical_reference']['joint_support']}),expected)
  return o
 def test_same_pooled_weighted_different(self):
  a=self.check(groups('a'),{'a':1,'b':3});b=self.check(groups('b'),{'a':1,'b':3})
  self.assertEqual(a['pooled_scenario'],b['pooled_scenario'])
  self.assertEqual(a['hypothetical_reference']['signed_difference_bounds'],['0','1/8']);self.assertEqual(b['hypothetical_reference']['signed_difference_bounds'],['0','3/8'])
  self.assertEqual(a['observed_reference'],b['observed_reference'])
 def test_positive_empty_and_zero_weight(self):
  g=[('a',[]),('b',[row(None,True)])]
  a=self.check(g,{'a':1,'b':1});self.assertEqual(a['hypothetical_reference']['unavailable_positive_weight_strata_count'],1)
  b=self.check(g,{'a':0,'b':1});self.assertEqual(b['hypothetical_reference']['completion_count'],2)
  self.assertIsNone(b['observed_reference']['discordance_rate'])
 def test_observed_through_hypothetical(self):
  g=[('a',[row(None,True)]),('b',[row(False,False)])];o=self.check(g,{'a':1,'b':1});self.assertIsNone(o['observed_reference']['signed_difference']);self.assertTrue(o['hypothetical_reference']['available'])
 def test_zero_weight_multiplicity(self):
  g=[('a',[row(None,None)]),('b',[row(False,True)])];o=self.check(g,{'a':0,'b':1});self.assertEqual(o['hypothetical_reference']['joint_support'],[dict(discordance_rate='1',signed_difference='1',completion_count=4)])
 def test_oracle(self):
  for g,w in [([('a',[row(None,False),row(True,True)]),('b',[row(False,None)])],{'a':7,'b':2}),([('a',[row('absent',None),{'a':0,'l':True}]),('b',[row(True,False)])],{'a':2,'b':3}),([('a',[row(True,False)]),('b',[row(False,True)])],{'a':1,'b':1})]:self.check(g,w)
 def test_boundary(self):
  o=self.check([('a',[row(None,None)]*3),('b',[row(None,None)]*3)],{'a':1,'b':3});self.assertEqual(o['hypothetical_reference']['completion_count'],4096)
 def test_refusal(self):
  q=make(groups(),{'a':1,'b':3})
  for key,value in [('sensitivity_stdout_sha256','0'*64),('extra',True)]:
   z=copy.deepcopy(q);z[key]=value;self.bad(z)
  z=copy.deepcopy(q);z['sensitivity_request']['discordance_request']['weights'][0]['weight']=True;self.bad(z)
  p=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b'{"x":1,"x":2}',capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_dependency(self):
  q=make(groups(),{'a':1,'b':3})
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice');self.assertEqual(call(OWN,q,root).returncode,0)
   for rel in (J,I):
    p=root/rel;b=p.read_bytes();marker=root/'marker';p.write_bytes(('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode()+b)
    z=call(OWN,q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(marker.exists());p.write_bytes(b);self.assertEqual(call(OWN,q,root).returncode,0)
if __name__=='__main__':unittest.main()
