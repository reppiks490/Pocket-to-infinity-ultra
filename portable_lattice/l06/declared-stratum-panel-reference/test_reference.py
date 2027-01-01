import copy,hashlib,json,pathlib,subprocess,sys,tempfile,unittest,shutil
from collections import Counter
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent;R=P.parents[2]
E='portable_lattice/l20/compositional-acceptance-v2/slice-e5/slice_e5.py'
A='portable_lattice/l06/observed-frontier/observed_frontier.py'
H='portable_lattice/l06/paired-outcome-denominators/denominators.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
C='portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
G='portable_lattice/l12/common-eligible-denominators/common_eligible.py'
D='portable_lattice/l12/common-eligible-discordance/discordance.py'
OWN='portable_lattice/l06/declared-stratum-panel-reference/reference.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q,root=R):return subprocess.run([sys.executable,'-I','-B',str(root/p)],input=canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return sha(r.stdout)
def analyses():return [dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
def ordinary(strata,weights):
 a=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('left_outcome','right_outcome')],strata=[dict(stratum_id=s,minimum_complete=0,rows=rows) for s,rows in strata])
 h=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=analyses())
 i=dict(denominator_request=h,denominator_stdout_sha256=digest(H,h),weights=[dict(stratum_id=s,weight=weights[s]) for s,_ in strata])
 return dict(request=i,stdout_sha256=digest(I,i))
def core(e):
 g=e['panel_request']['common_request'];c=g['joint_request'];return c,g,e['panel_request']
def project(e,groups):
 c,_,_=core(e);p=c['coupled_request']['panel'];ix=e['panel_request']['common_request']['target_indices'];waves=[c['targets'][j]['wave'] for j in ix];rec={(x['id'],x['wave']):x for x in p['records']}
 out=[]
 for s,ids in groups:
  rows=[]
  for n in sorted(ids):
   r={}
   for k,w in zip(('left_outcome','right_outcome'),waves):
    v=rec[n,w]
    if v['eligible']:r[k]=v['observed']
   rows.append(r)
  out.append((s,rows))
 return out
def make(seed='discordant',weights=(3,1),groups=None,large=False):
 e=json.loads((P/f'seed-{seed}.json').read_bytes())
 if large:
  c,g,h=core(e);panel=c['coupled_request']['panel'];ids=['synthetic-hidden-'+str(i) for i in range(64)];panel['baseline_roster']=ids
  panel['records']=[dict(id=n,wave=w,eligible=True,observed=(i+j)%2==0) for i,n in enumerate(ids) for j,w in enumerate(panel['selected_waves'])]
  g['joint_stdout_sha256']=digest(C,c);h['common_stdout_sha256']=digest(G,g);e['panel_stdout_sha256']=digest(D,h)
  i=ordinary(project(e,[('known_panel',ids)]),{'known_panel':1});e['ordinary_request']=i['request'];e['ordinary_stdout_sha256']=i['stdout_sha256']
 c,_,_=core(e);ids=c['coupled_request']['panel']['baseline_roster']
 groups=groups if groups is not None else [('a',ids[::2]),('b',ids[1::2])]
 w={s:v for (s,_),v in zip(groups,weights)}
 return dict(e5_request=e,e5_stdout_sha256=digest(E,e),strata=[dict(stratum_id=s,roster_ids=members,weight=w[s]) for s,members in groups],
   weighted=None if seed=='unknown' else ordinary(project(e,groups),w))
class Tests(unittest.TestCase):
 def ok(self,q):
  p=call(OWN,q);self.assertEqual(p.returncode,0,p.stderr);o=json.loads(p.stdout);self.assertEqual(o['request_sha256'],sha(canon(q)));self.assertNotIn(b'synthetic-hidden-',p.stdout);return o
 def bad(self,q):
  p=call(OWN,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_same_e5_different_weight(self):
  a,b=self.ok(make()),self.ok(make(weights=(1,3)));self.assertEqual(a['pooled'],b['pooled']);self.assertEqual(a['pooled']['signed_difference'],'0');self.assertEqual(a['weighted_reference']['signed_difference'],'-1/2');self.assertEqual(b['weighted_reference']['signed_difference'],'1/2')
 def test_empty_positive_weight_and_zero(self):
  ids=['synthetic-hidden-0','synthetic-hidden-1'];groups=[('a',ids),('b',[])]
  a=self.ok(make(groups=groups));b=self.ok(make(groups=groups,weights=(1,0)))
  self.assertIsNone(a['weighted_reference']['signed_difference']);self.assertEqual(a['weighted_reference']['unavailable_positive_weight_strata_count'],1)
  self.assertEqual(b['weighted_reference']['signed_difference'],'0');self.assertEqual(a['pooled'],b['pooled'])
 def test_unknown_and_disjoint(self):
  a=self.ok(make('unknown'));self.assertEqual(a['actual_families'],['L12']);self.assertIsNone(a['weighted_reference']);self.assertFalse(a['weighted_consumer_invoked'])
  b=self.ok(make('disjoint'));self.assertEqual(b['actual_families'],['L12','L06']);self.assertTrue(b['weighted_consumer_invoked']);self.assertIsNone(b['weighted_reference']['discordance_rate']);self.assertEqual(b['pooled']['denominator'],0)
 def test_membership_and_weights_refusals(self):
  q=make()
  for f in [lambda z:z['strata'][0]['roster_ids'].append(z['strata'][1]['roster_ids'][0]),lambda z:z['strata'][0]['roster_ids'].clear(),lambda z:z['strata'][0]['roster_ids'].append('other'),lambda z:z['strata'][0].update(weight=True),lambda z:z['strata'][0].update(weight=-1),lambda z:z['strata'][0].update(weight=1000001),lambda z:z['strata'][0].update(stratum_id='b'),lambda z:z['strata'][1].update(weight=0) or z['strata'][0].update(weight=0)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
 def test_rebound_wrong_projection(self):
  q=make();wrong=ordinary([('a',[{'left_outcome':True,'right_outcome':True}]),('b',[{'left_outcome':False,'right_outcome':True}])],{'a':3,'b':1})
  q['weighted']=wrong;self.bad(q)
  q=make('unknown');q['weighted']=wrong;self.bad(q)
 def test_direct_oracle_and_64(self):
  for weights in ((2,7),(0,5),(4,0)):
   q=make(weights=weights);o=self.ok(q);want=Fraction(-weights[0]+weights[1],sum(weights));self.assertEqual(o['weighted_reference']['signed_difference'],str(want))
  q=make(large=True);a=self.ok(q);self.assertEqual(a['pooled']['denominator'],64);self.assertEqual(a['weighted_reference']['signed_difference'],'-1/2')
 def test_stale_and_lexical(self):
  q=make();z=copy.deepcopy(q);z['e5_stdout_sha256']='0'*64;self.bad(z);z=copy.deepcopy(q);z['weighted']['stdout_sha256']='0'*64;self.bad(z)
  p=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b'{"x":1,"x":2}',capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_dependency(self):
  q=make()
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice');self.assertEqual(call(OWN,q,root).returncode,0)
   for rel in (E,I):
    p=root/rel;b=p.read_bytes();mark=root/'mark';p.write_bytes(('from pathlib import Path\nPath('+repr(str(mark))+').touch()\n').encode()+b)
    z=call(OWN,q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(mark.exists());p.write_bytes(b);self.assertEqual(call(OWN,q,root).returncode,0)
if __name__=='__main__':unittest.main()
