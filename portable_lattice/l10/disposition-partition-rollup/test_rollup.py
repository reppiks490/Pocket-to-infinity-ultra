import copy,hashlib,json,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'partition_rollup.py';O=P.parent/'disposition-report-reconciliation/disposition_report.py';A=P.parent/'response-field-availability/response_availability.py';S=P.parent/'survey_flow.py';M=P.parent.parent/'l06/missingness.py'
DS=('not_invited','invited_none','partial','complete','excluded');AS=('all_observed','absent_only','null_only','absent_and_null');ES=('eligible','ineligible','unknown')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 return dict(request=q,stdout_sha256=sha(r.stdout))
def rec(i,e='eligible',iv=True,st='none'):
 x=dict(id='synthetic-id-'+str(i),eligibility=e,invited=iv,response_status=st)
 if st=='excluded':x['exclusion_reason']='synthetic_reason'
 return x
def matrix():return {d:{s:0 for s in AS} for d in DS}
def frac(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def report(rs,rows,perm,cols,els,domain,metric_names):
 m=matrix();selected=[]
 for i,r in enumerate(rs):
  if r['eligibility'] not in els or (domain=='invited_only' and not r['invited']):continue
  row=rows[perm[i]];a=any(c not in row for c in cols);n=any(c in row and row[c] is None for c in cols)
  state=AS[3 if a and n else 1 if a else 2 if n else 0]
  d='not_invited' if not r['invited'] else 'invited_none' if r['response_status']=='none' else r['response_status'];m[d][state]+=1
  selected.append((r,state))
 n=len(selected);v=[(r,s) for r,s in selected if r['invited']];c=[(r,s) for r,s in selected if r['response_status']=='complete'];u=[(r,s) for r,s in selected if r['response_status'] in ['complete','partial']]
 ms=dict(invited_over_domain=frac(len(v),n),complete_over_domain=frac(len(c),n),nonexcluded_recorded_over_invited=frac(len(u),len(v)),complete_all_observed_over_complete=frac(sum(s==AS[0] for r,s in c),len(c)),nonexcluded_recorded_all_observed_over_nonexcluded_recorded=frac(sum(s==AS[0] for r,s in u),len(u)),excluded_over_invited=frac(sum(r['response_status']=='excluded' for r,s in v),len(v)))
 return dict(eligibilities=els,domain=domain,claimed_domain_count=n,claimed_disposition_matrix=m,metric_claims=[dict(metric=k,**ms[k]) for k in metric_names])
def oq(rs,rows,perm,cols,els,domain,metrics):
 m=dict(survey=bind(S,dict(records=rs)),analysis=bind(M,dict(rows=rows,columns=cols)),ordinal_pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)])
 return dict(availability_request=m,availability_stdout_sha256=bind(A,m)['stdout_sha256'],report=report(rs,rows,perm,cols,els,domain,metrics))
def build(rs,rows,perm,groups,cols=None,els=None,domain='all_records',metrics=None,swap=False,incoherent=False):
 cols=cols or ['synthetic-field'];els=els or ['eligible'];metrics=metrics or ['complete_over_domain']
 parent=oq(rs,rows,perm,cols,els,domain,metrics);cohorts=[]
 for sm in groups:
  am=list(reversed([perm[i] for i in sm]));p=[am.index(perm[i]) for i in sm]
  q=oq([rs[i] for i in sm],[rows[i] for i in am],p,cols,els,domain,metrics)
  cohorts.append(dict(survey_ordinals=sm,analysis_ordinals=am,request=q,stdout_sha256=''))
 if swap:
  a,b=cohorts[:2];a['request']['report']['metric_claims'],b['request']['report']['metric_claims']=b['request']['report']['metric_claims'],a['request']['report']['metric_claims']
  a['request']['report']['claimed_disposition_matrix'],b['request']['report']['claimed_disposition_matrix']=b['request']['report']['claimed_disposition_matrix'],a['request']['report']['claimed_disposition_matrix']
 if incoherent:cohorts[0]['request']['report']['metric_claims'][0]['ratio']='0'
 for x in cohorts:x['stdout_sha256']=bind(O,x['request'])['stdout_sha256']
 return dict(parent=bind(O,parent),cohorts=cohorts)
def scenario(kind):
 if kind in ('swap','matched','incoherent'):
  return build([rec(0,st='complete'),rec(1)],[{}, {'synthetic-field':False}],[1,0],[[0],[1]],swap=kind=='swap',incoherent=kind=='incoherent')
 if kind=='scoped':
  return build([rec(0,'eligible',False),rec(1,'unknown',True,'partial'),rec(2,'ineligible',True,'excluded'),rec(3,'eligible',True,'complete')],[{}, {'synthetic-field':None},{'synthetic-field':False},{}],[3,2,1,0],[[2,0],[3,1],[]],els=['eligible','unknown'],domain='invited_only',metrics=['complete_all_observed_over_complete','excluded_over_invited'])
 if kind=='empty':return build([],[],[],[[],[]])
 raise ValueError()
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-id',r.stdout);self.assertNotIn(b'synthetic-field',r.stdout);self.assertNotIn(b'synthetic_reason',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_cancellation(self):
  a=self.good(scenario('swap'));self.assertTrue(a['parent_report_matches']);self.assertTrue(a['claim_rollup_matches_parent']);self.assertFalse(a['all_cohort_reports_match']);m=a['metric_rollup'][0];self.assertEqual(m['numerator_error'],dict(signed_sum=0,absolute_sum=2));self.assertEqual(m['pooled_cohort_claim'],frac(1,2));self.assertGreater(sum(v['absolute_sum'] for row in a['matrix_errors'].values() for v in row.values()),0)
 def test_matched(self):
  a=self.good(scenario('matched'));self.assertTrue(a['all_cohort_reports_match']);self.assertTrue(a['claim_rollup_matches_parent'])
 def test_scope_residual_and_zero(self):
  a=self.good(scenario('scoped'));self.assertEqual(a['actual_rollup']['actual_domain_count'],2);self.assertEqual(a['actual_rollup']['outside_eligibility']['count'],1);self.assertEqual(a['actual_rollup']['outside_invitation_domain']['count'],1);self.assertEqual(a['actual_rollup']['static_eligibility_ledgers']['unknown']['included_count'],1);self.assertEqual(a['metric_rollup'][0]['actual_pooled'],frac(0,1));self.assertIsNone(a['metric_rollup'][0]['cohort_actual'][0]['ratio'])
  a=self.good(scenario('empty'));self.assertEqual(a['actual_rollup']['total_supplied_records'],0);self.assertIsNone(a['metric_rollup'][0]['actual_pooled']['ratio'])
 def test_incoherent_claim(self):
  a=self.good(scenario('incoherent'));self.assertFalse(a['claim_rollup_matches_parent']);self.assertIsNone(a['metric_rollup'][0]['pooled_cohort_claim'])
 def test_maps_and_scope_and_pin(self):
  q=scenario('matched')
  for fn in [lambda x:x['cohorts'][0].update(survey_ordinals=[1]),lambda x:x['cohorts'][0].update(analysis_ordinals=[0]),lambda x:x['cohorts'][0].update(survey_ordinals=[True]),lambda x:x['cohorts'].pop(),lambda x:x['cohorts'][0].update(stdout_sha256='0'*64),lambda x:x['parent'].update(stdout_sha256='0'*64),lambda x:x['cohorts'][0]['request']['report'].update(domain='invited_only')]:
   a=copy.deepcopy(q);fn(a);self.bad(a)
  self.bad(b'{"parent":{},"parent":{}}')
 def test_typed_and_commuting(self):
  rs=[rec(0),rec(1)];rows=[{'synthetic-field':-0.0},{'synthetic-field':0.0}];q=build(rs,rows,[1,0],[[0,1],[]]);self.good(q)
  x=copy.deepcopy(q);x['cohorts'][0]['analysis_ordinals'].reverse();self.bad(x)
  equal=build(rs,[{'synthetic-field':False},{'synthetic-field':False}],[1,0],[[0,1],[]]);self.good(equal);equal['cohorts'][0]['analysis_ordinals'].reverse();self.bad(equal) # exact content still equal, explicit pairing fails
  x=copy.deepcopy(q);t=x['cohorts'][0];m=t['request']['availability_request'];m['analysis']['request']['rows'][0]['synthetic-field']=0.0 # local first maps parent 0 (-0)
  m['analysis']=bind(M,m['analysis']['request']);t['request']['availability_stdout_sha256']=bind(A,m)['stdout_sha256'];t['stdout_sha256']=bind(O,t['request'])['stdout_sha256'];self.bad(x)
 def test_cap_and_exact_dependencies(self):
  cols=['c'+str(i) for i in range(8)];rs=[rec(i,st='complete') for i in range(256)];rows=[{k:False for k in cols} for _ in rs];q=build(rs,rows,list(range(256)),[list(range(0,256,2)),list(range(1,256,2)),[],[]],cols=cols);a=self.good(q);self.assertEqual(a['actual_rollup']['total_supplied_records'],256)
  x=copy.deepcopy(q);x['cohorts'].append(copy.deepcopy(x['cohorts'][-1]));self.bad(x)
  deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),4)
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);entry=p/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
   for d in deps:
    f=p/d['path'];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],f)
   z=scenario('matched')
   for d in deps:
    f=p/d['path'];b=f.read_bytes();f.write_bytes(b' '*len(b));r=call(entry,z);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
   f=p/deps[0]['path'];f.unlink();r=call(entry,z);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
if __name__=='__main__':unittest.main()
