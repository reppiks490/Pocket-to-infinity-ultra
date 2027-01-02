from pathlib import Path
from fractions import Fraction
import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];CLI=HERE/'slice_e4.py'
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py';G=ROOT/'portable_lattice/l12/common-eligible-denominators/common_eligible.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';H=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def invoke(p,q):
 r=call(p,q);assert r.returncode==0 and not r.stderr,(p,r.stderr);return json.loads(r.stdout),hashlib.sha256(r.stdout).hexdigest()
def recipe(tr,targets=None,indices=(0,1)):
 n=len(tr[0]) if tr else 2;waves=['w'+str(i) for i in range(n)];ids=['secret-'+str(i) for i in range(len(tr))]
 records=[dict(id=i,wave=w,eligible=t!='I',observed=t=='O') for i,v in zip(ids,tr) for w,t in zip(waves,v) if t!='U']
 targets=targets or [dict(wave=waves[0],mode='repeat',measure='observed_count',op='>=',value='0'),dict(wave=waves[1],mode='repeat',measure='eligible_count',op='>=',value='0')]
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=[]),targets=targets)
 g=dict(joint_request=c,joint_stdout_sha256=invoke(C,c)[1],target_indices=list(indices));gr,gh=invoke(G,g)
 q=dict(panel_request=g,panel_stdout_sha256=gh,compatibility=dict(mode='fully_reported_selected_panel_to_two_boolean_outcomes'),denominator_request=None,denominator_stdout_sha256=None)
 if any('U' in v for v in tr):return q
 rows=[]
 for ident in sorted(ids):
  v=tr[ids.index(ident)];row={}
  for label,tidx in zip(('left_outcome','right_outcome'),indices):
   t=targets[tidx];j=waves.index(t['wave']);p=v[:j+1]
   if t['mode']=='repeat':o,e=p[-1]=='O',p[-1]!='I'
   elif t['mode']=='by_horizon':o,e='O' in p,any(k!='I' for k in p)
   else:o,e=all(k=='O' for k in p),all(k!='I' for k in p)
   if e:row[label]=o
  rows.append(row)
 return bind_den(q,rows)
def bind_den(q,rows):
 a=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('left_outcome','right_outcome')],strata=[dict(stratum_id='known_panel',minimum_complete=0,rows=rows)])
 h=dict(frontier_request=a,frontier_stdout_sha256=invoke(A,a)[1],analyses=[dict(analysis_id=k,outcome_column=k+'_outcome',optional_columns=[k+'_outcome']) for k in ('left','right')])
 q['denominator_request']=h;q['denominator_stdout_sha256']=invoke(H,h)[1]
 return q
class Test(unittest.TestCase):
 def check(self,tr,targets=None,indices=(0,1)):
  q=recipe(tr,targets,indices);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout);self.assertNotIn(b'secret-',p.stdout)
  if any('U' in x for x in tr):
   self.assertEqual(r['classification'],'withheld_unknown_selected_cells');self.assertIsNone(r['denominator']);self.assertEqual(r['actual_families'],['L12']);return r
  rows=q['denominator_request']['frontier_request']['strata'][0]['rows'];a={i for i,x in enumerate(rows) if 'left_outcome' in x};b={i for i,x in enumerate(rows) if 'right_outcome' in x};c=a&b
  self.assertEqual(r['denominator']['membership'],dict(both=len(c),left_only=len(a-b),right_only=len(b-a),neither=len(rows)-len(a|b)))
  for label,own,x in zip(('left_outcome','right_outcome'),(a,b),r['denominator']['analyses']):
   for k,inds in (('own',own),('common',c),('exclusive',own-c)):
    n=sum(rows[i][label] is True for i in inds);d=len(inds)
    self.assertEqual(x[k],dict(denominator=d,true=n,false=d-n,rate=str(Fraction(n,d)) if d else None))
  self.assertEqual(r['actual_families'],['L12','L06']);return r
 def test_common_vs_disjoint(self):
  a=self.check(['OI','IO']);b=self.check(['OO','II']);self.assertEqual(a['denominator']['membership']['both'],0);self.assertEqual(b['denominator']['membership']['both'],1)
 def test_unknown_withheld(self):
  self.check(['OU','IO']);q=recipe(['OU','IO']);q['denominator_request']=recipe(['OO','IO'])['denominator_request'];self.assertEqual(call(CLI,q).returncode,2)
 def test_rebound_incompatible(self):
  q=recipe(['MO','OI']);rows=q['denominator_request']['frontier_request']['strata'][0]['rows']
  for changed in (rows[1:], [dict(x) for x in rows]):
   changed=[dict(x) for x in changed]
   if len(changed)==len(rows):changed[0].pop('left_outcome')
   bad=bind_den(copy.deepcopy(q),changed);p=call(CLI,bad);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_direction_and_mixed_modes(self):
  targets=[dict(wave='w0',mode='repeat',measure='eligible_count',op='>=',value='0'),dict(wave='w1',mode='by_horizon',measure='eligible_ratio',op='>=',value='0'),dict(wave='w1',mode='continuous',measure='observed_count',op='>=',value='0')]
  self.check(['OM','IO','MM'],targets,(2,1))
 def test_seeded_known_panel(self):
  rng=random.Random(47)
  for _ in range(10):
   tr=[''.join(rng.choice('OMI') for _ in range(3)) for i in range(rng.randrange(1,5))]
   targets=[dict(wave='w1',mode=rng.choice(['repeat','by_horizon','continuous']),measure='eligible_ratio',op='>=',value='1/2'),dict(wave='w2',mode=rng.choice(['repeat','by_horizon','continuous']),measure='eligible_count',op='>=',value='1')]
   self.check(tr,targets)
 def test_empty_max_and_unknown_boundary(self):
  self.check([]);r=self.check(['OM' if i%2 else 'IO' for i in range(64)]);self.assertEqual(r['baseline_roster_count'],64)
  r=self.check(['UU']*4);self.assertEqual(r['unknown_selected_cells'],8)
 def test_receipt_and_wire_refusal(self):
  q=recipe(['OM','IO'])
  for k in ('panel_stdout_sha256','denominator_stdout_sha256'):
   z=copy.deepcopy(q);z[k]='0'*64;self.assertEqual(call(CLI,z).returncode,2)
  z=copy.deepcopy(q);z['compatibility']={'mode':'infer'};self.assertEqual(call(CLI,z).returncode,2)
  raw=canon(q);n=1024*1024+2048;self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  for bad in (raw+b' '*(n+1-len(raw)),b'{"panel_request":{},"panel_request":{}}',b'{"x":1.0}',b'\xff'):
   self.assertEqual(call(CLI,bad).returncode,2)
 def test_eight_preactivation_gates(self):
  q=recipe(['OI','IO']);deps=['portable_lattice/l12/attrition.py','portable_lattice/l12/roster-retention-bounds/retention_bounds.py','portable_lattice/l12/coupled-retention/coupled_retention.py','portable_lattice/l12/cross-horizon-joint/cross_horizon.py','portable_lattice/l12/common-eligible-denominators/common_eligible.py','portable_lattice/l06/missingness.py','portable_lattice/l06/observed-frontier/observed_frontier.py','portable_lattice/l06/paired-outcome-denominators/denominators.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td);local=dst/CLI.relative_to(ROOT);local.parent.mkdir(parents=True);shutil.copyfile(CLI,local)
   for dep in deps:
    p=dst/dep;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/dep,p)
   for dep in deps:
    p=dst/dep;orig=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(orig)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    p.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(orig)
if __name__=='__main__':unittest.main(verbosity=2)
