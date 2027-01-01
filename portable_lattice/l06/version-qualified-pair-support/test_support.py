import copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'support.py'
A=ROOT/'portable_lattice/l08/version-mass/version_mass.py';D=ROOT/'portable_lattice/l08/count-map-drift/count_map_drift.py';E=ROOT/'portable_lattice/l08/row-bound-count-map-drift/row_bound_drift.py'
F=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';H=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr;return sha(r.stdout)
def typed(v):return (type(v).__name__,v)
def pair(groups):
 f=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('left_outcome','right_outcome')],strata=[dict(stratum_id=f'target-{k:02}',minimum_complete=0,rows=rows) for k,rows in enumerate(groups)])
 h=dict(frontier_request=f,frontier_stdout_sha256=bind(F,f),analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')])
 i=dict(denominator_request=h,denominator_stdout_sha256=bind(H,h),weights=[dict(stratum_id=f'target-{k:02}',weight=1) for k in range(len(groups))])
 return dict(request=i,stdout_sha256=bind(I,i))
def make(src,dst,m0,m1,earlier,later,incomplete=False):
 e=dict(source_vocab=src,category_field='cat',earlier_rows=earlier,later_rows=later,drift_request=None,drift_stdout_sha256=None)
 w=None
 if not incomplete:
  def req(rows):
   c=Counter(typed(x['cat']) for x in rows)
   return dict(source_vocab=src,target_vocab=dst,before_version='v1',after_version='v2',cardinality='many_to_one',edges=[dict(source=s,target=dst[j],version=v) for v,m in [('v1',m0),('v2',m1)] for s,j in zip(src,m)],counts=[dict(category=s,count=c[typed(s)]) for s in src])
  r0,r1=req(earlier),req(later);d=dict(earlier=dict(request=r0,stdout_sha256=bind(A,r0)),later=dict(request=r1,stdout_sha256=bind(A,r1)));e.update(drift_request=d,drift_stdout_sha256=bind(D,d))
  w=[]
  for rows in (earlier,later):
   for m in (m0,m1):
    groups=[[] for _ in dst];lookup={typed(s):j for s,j in zip(src,m)}
    for x in rows:
     v={k+'_outcome':x[k] for k in ('left','right') if k in x};groups[lookup[typed(x['cat'])]].append(v)
    w.append(pair(groups))
 return dict(row_bound_request=e,row_bound_stdout_sha256=bind(E,e),left_field='left',right_field='right',projections=w)
def fixture(n):return json.loads((P/(n+'.json')).read_bytes())
def build():
 cases={
 'equal-mass-switch':make(['secret-a','secret-b'],['secret-x','secret-y'],[0,1],[1,0],[dict(cat='secret-a',left=True,right=True),dict(cat='secret-b',left=True)],[dict(cat='secret-a',left=True,right=None),dict(cat='secret-b',left=True,right=True)]),
 'typed-false-zero':make([False,0,'0'],['secret-x','secret-y'],[0,1,1],[1,0,0],[dict(cat=False,left=False,right=False),dict(cat=0,left=True,right=False),dict(cat='0',left=None)],[dict(cat=False,left=False,right=True),dict(cat=0,left=False,right=False),dict(cat='0',right=False)]),
 'category-withheld':make(['secret-a'],['secret-x'],[0],[0],[dict(left=False),dict(cat=None,right=True),dict(cat='secret-outside',left=True,right=False)],[],True),
 'empty-snapshot':make(['secret-a','secret-b'],['secret-x','secret-y'],[0,1],[1,0],[],[dict(cat='secret-a',left=False,right=False)])}
 for n,q in cases.items():(P/(n+'.json')).write_bytes(canon(q)+b'\n')
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);self.assertNotIn(b'secret-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_equal_mass_switch(self):
  r=self.good(fixture('equal-mass-switch'));self.assertTrue(r['all_projections_verified'])
  self.assertEqual([[t['row_count'] for t in p['targets']] for p in r['projections']],[[1,1]]*4)
  self.assertEqual([[t['paired']['denominator'] for t in p['targets']] for p in r['projections']],[[1,0],[0,1],[0,1],[1,0]])
  self.assertIsNone(r['projections'][1]['targets'][0]['paired']['signed_difference'])
  self.assertEqual(r['projections'][0]['targets'][0]['paired']['signed_difference'],'0')
 def test_withheld_and_empty(self):
  a=self.good(fixture('category-withheld'));self.assertFalse(a['all_projections_verified']);self.assertIsNone(a['projections']);self.assertEqual(a['earlier_category_status'],dict(rows=3,counted=0,absent=1,null=1,outside_vocab=1))
  b=self.good(fixture('empty-snapshot'));self.assertEqual(b['projections'][0]['pooled']['denominator'],0);self.assertIsNone(b['projections'][0]['pooled']['signed_difference'])
 def test_independent_typed_and_fraction(self):
  for n in ['equal-mass-switch','typed-false-zero','empty-snapshot']:
   q=fixture(n);r=self.good(q);e=q['row_bound_request'];a=e['drift_request']['earlier']['request'];dst={typed(x):k for k,x in enumerate(a['target_vocab'])}
   maps=[{typed(x['source']):dst[typed(x['target'])] for x in a['edges'] if x['version']==v} for v in ('v1','v2')]
   for p,(rows,m) in zip(r['projections'],[(rs,m) for rs in (e['earlier_rows'],e['later_rows']) for m in maps]):
    for k,t in enumerate(p['targets']):
     z=[x for x in rows if m[typed(x['cat'])]==k];c=Counter(''.join('t' if x[f] else 'f' for f in ('left','right')) for x in z if all(type(x.get(f)) is bool for f in ('left','right')));n=sum(c.values())
     self.assertEqual(t['row_count'],len(z))
     self.assertEqual(t['paired']['cells'],{v:c[v] for v in ('tt','tf','ft','ff')});self.assertEqual(t['paired']['denominator'],n)
     membership=Counter(('both' if l and r else 'left_only' if l else 'right_only' if r else 'neither') for l,r in ((type(x.get('left')) is bool,type(x.get('right')) is bool) for x in z))
     self.assertEqual(t['membership'],{k:membership[k] for k in ('both','left_only','right_only','neither')})
     self.assertEqual(t['paired']['signed_difference'],str(Fraction(c['ft']-c['tf'],n)) if n else None)
     self.assertEqual(t['outcome_states'],[dict(absent=sum(f not in x for x in z),null=sum(f in x and x[f] is None for x in z),observed=sum(type(x.get(f)) is bool for x in z)) for f in ('left','right')])
 def test_rebound_stale_and_shape(self):
  q=fixture('equal-mass-switch')
  for mut in ('reverse','stale','field','bool_weight','bad_outcome','category_order','missing_projection'):
   z=copy.deepcopy(q)
   if mut=='reverse':z['projections'].reverse()
   if mut=='stale':z['projections'][1]['stdout_sha256']='0'*64
   if mut=='field':z['left_field']='cat'
   if mut=='bool_weight':z['projections'][0]['request']['weights'][0]['weight']=True
   if mut=='bad_outcome':z['row_bound_request']['earlier_rows'][0]['left']=1
   if mut=='category_order':z['row_bound_request']['earlier_rows'].reverse()
   if mut=='missing_projection':z['projections'].pop()
   # Reversal would be semantically valid only if all projections equal. Here absent/null disambiguate.
   self.bad(z)
  z=fixture('category-withheld');z['projections']=q['projections'];self.bad(z);self.bad(b'{"row_bound_request":{},"row_bound_request":{}}')
 def test_row_cap(self):
  q=make(['a'],['x'],[0],[0],[dict(cat='a',left=True,right=False)]*256,[])
  self.assertEqual(self.good(q)['projections'][0]['pooled']['denominator'],256)
  q['row_bound_request']['earlier_rows'].append(dict(cat='a',left=True,right=False));self.bad(q)
 def test_input_and_numeric_bounds(self):
  self.bad(b' '*(4*1024*1024+1));self.bad(b'{"row_bound_request":0.0}');self.bad(b'{"row_bound_request":-0}')
  q=fixture('typed-false-zero');q['row_bound_request']['earlier_rows'][1]['cat']=2**53;self.bad(q)
 def test_valid_dependency_gate(self):
  q=fixture('equal-mass-switch');self.good(q);ds=json.loads((P/'SOURCE_PINS.json').read_text())['files'];self.assertEqual(len(ds),8)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for d in ds:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   for d in ds:
    x=root/d['path'];b=x.read_bytes();mark=root/'marker';marker=('open('+repr(str(mark))+').close()\n').encode();x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());x.write_bytes(b)
   self.assertEqual(call(cli,q).returncode,0)
if __name__=='__main__':unittest.main()
