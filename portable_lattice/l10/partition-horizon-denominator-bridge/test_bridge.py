import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];L=P.parent;CLI=P/'denominator_bridge.py'
SP=L/'disposition-partition-rollup/partition_rollup.py';O=L/'disposition-report-reconciliation/disposition_report.py';A=L/'response-field-availability/response_availability.py';S=L/'survey_flow.py';M=L.parent/'l06/missingness.py'
PP=L.parent/'l12/shared-horizon-reporting-contract/horizon_contract.py';N=L.parent/'l12/stratified-panel-coverage-contract/coverage_contract.py'
DS=('not_invited','invited_none','partial','complete','excluded');AS=('all_observed','absent_only','null_only','absent_and_null')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=360)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 return dict(request=q,stdout_sha256=sha(r.stdout))
def rec(i,e='eligible',iv=True,st='none'):
 x=dict(id='synthetic-survey-'+str(i),eligibility=e,invited=iv,response_status=st)
 if st=='excluded':x['exclusion_reason']='synthetic_reason'
 return x
def ratio(n,d):return str(Fraction(n,d)) if d else None
def survey_oq(rs,rows,perm,cols,els,domain,wrong=False):
 m={d:{s:0 for s in AS} for d in DS}
 for i,r in enumerate(rs):
  if r['eligibility'] not in els or (domain=='invited_only' and not r['invited']):continue
  row=rows[perm[i]];a=any(c not in row for c in cols);n=any(c in row and row[c] is None for c in cols)
  s=AS[3 if a and n else 1 if a else 2 if n else 0];d='not_invited' if not r['invited'] else 'invited_none' if r['response_status']=='none' else r['response_status'];m[d][s]+=1
 n=sum(sum(x.values()) for x in m.values());c=sum(m['complete'].values());x=dict(metric='complete_over_domain',numerator=c,denominator=n,ratio=ratio(c,n))
 if wrong:x['ratio']='0' if c else '1'
 a=dict(survey=bind(S,dict(records=rs)),analysis=bind(M,dict(rows=rows,columns=cols)),ordinal_pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)])
 return dict(availability_request=a,availability_stdout_sha256=bind(A,a)['stdout_sha256'],report=dict(eligibilities=els,domain=domain,claimed_domain_count=n,claimed_disposition_matrix=m,metric_claims=[x]))
def survey(rs,rows,groups,els=None,domain='all_records',wrong=False,cols=None):
 els=els or ['eligible'];cols=cols or ['synthetic-field'];perm=list(reversed(range(len(rs))))
 par=bind(O,survey_oq(rs,rows,perm,cols,els,domain));co=[]
 for i,sm in enumerate(groups):
  am=list(reversed([perm[j] for j in sm]));q=survey_oq([rs[j] for j in sm],[rows[j] for j in am],[am.index(perm[j]) for j in sm],cols,els,domain,wrong=i==0 and wrong)
  co.append(dict(**bind(O,q),survey_ordinals=sm,analysis_ordinals=am))
 return bind(SP,dict(parent=par,cohorts=co))
def fr(n,d):return dict(numerator=n,denominator=d)
def panel(vectors,strata):
 waves=['synthetic-wave-'+str(i) for i in range(3)];roster=['synthetic-panel-'+str(i) for i in range(len(vectors))]
 records=[dict(id=pid,wave=w,eligible=s!='I',observed=s=='O') for pid,seq in zip(roster,vectors) for w,s in zip(waves,seq) if s!='U']
 ss=[dict(roster_ordinals=g,min_complete_known_history_of_roster=fr(1,2)) for g in strata]
 def side(sel):
  return bind(N,dict(roster=roster,waves=waves,records=records,strata=ss,selected_waves=sel,wave_contracts=[dict(wave=w,min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1)) for w in sel]))
 return bind(PP,dict(left=side(waves[:2]),right=side(waves[1:]),contract=dict(min_joint_known_count=1,min_joint_known_of_roster=fr(1,2),min_joint_all_observed_of_joint_known=fr(1,1))))
def links(xs):return [dict(survey_ordinal=i,roster_ordinal=j) for i,j in xs]
def example(swap=False):
 return dict(survey=survey([rec(0,st='complete'),rec(1,st='partial')],[{}, {'synthetic-field':False}],[[0],[1]]),panel=panel(['OOO','UOU'],[[0],[1]]),links=links([(0,1),(1,0)] if swap else [(0,0),(1,1)]))
def residual():
 return dict(survey=survey([rec(0,'unknown',True,'complete'),rec(1,'eligible',False),rec(2,'ineligible',True,'excluded'),rec(3,'eligible',True,'partial')],[{}, {'synthetic-field':None},{'synthetic-field':False},{}],[[2,0],[1,3]],els=['unknown','eligible'],domain='invited_only',wrong=True),panel=panel(['OIM','UUU','OOO'],[[0,2],[1]]),links=links([(0,0),(1,1)]))
def empty():return dict(survey=survey([],[],[[],[]]),panel=panel([], [[]]),links=[])
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 assert not any(x in r.stdout for x in (b'synthetic-survey',b'synthetic-panel',b'synthetic-wave',b'synthetic-field',b'synthetic_reason'));a=json.loads(r.stdout);assert a['input_sha256']==sha(canon(q));return a
class Tests(unittest.TestCase):
 def test_same_margins_changed_link_overlap(self):
  q=example();a=good(q);z=copy.deepcopy(q);z['links']=links([(0,1),(1,0)]);b=good(z)
  self.assertEqual(a['survey_stdout_sha256'],b['survey_stdout_sha256']);self.assertEqual(a['panel_stdout_sha256'],b['panel_stdout_sha256']);self.assertEqual(a['survey_margins'],b['survey_margins']);self.assertEqual(a['panel_margins'],b['panel_margins'])
  self.assertEqual(a['linked_summary']['included_complete_and_jointly_known'],1);self.assertEqual(b['linked_summary']['included_complete_and_jointly_known'],0);self.assertEqual(a['linked_summary']['linked_count'],2)
  self.assertEqual(a['linked_summary']['jointly_known'],b['linked_summary']['jointly_known'])
  # Literal independently expected every populated cell; no inferred identities.
  co=dict(cohort_ordinal=0,eligibility='eligible',scope='included',disposition='complete',availability='all_observed')
  pa=dict(cohort_ordinal=1,eligibility='eligible',scope='included',disposition='partial',availability='absent_only')
  known=dict(stratum_ordinal=1,left_history='all_observed',right_history='all_observed',count=1)
  unknown=dict(stratum_ordinal=2,left_history='unknown_in_history',right_history='unknown_in_history',count=1)
  self.assertEqual(a['linked_cube'],[dict(co,**known),dict(pa,**unknown)])
  self.assertEqual(b['linked_cube'],[dict(co,**unknown),dict(pa,**known)])
  self.assertEqual(a['unmatched_survey_cube']+a['unmatched_panel_cube'],[])

 def test_residual_scopes_and_known_nonobserved(self):
  a=good(residual());s=a['linked_summary'];self.assertEqual((s['linked_count'],s['included_survey'],s['jointly_known'],s['joint_all_observed'],s['included_complete_and_jointly_known']),(2,1,1,0,1))
  self.assertEqual(a['unmatched_survey_count'],2);self.assertEqual(a['unmatched_panel_count'],1);self.assertFalse(a['survey_report_match']['all_cohort_reports_match']);self.assertTrue(a['survey_report_match']['parent_report_matches'])
  self.assertEqual({(x['scope'],x['eligibility']) for x in a['linked_cube']},{('included','unknown'),('outside_invitation_domain','eligible')})
  self.assertEqual({x['scope'] for x in a['unmatched_survey_cube']},{'included','outside_eligibility'})
  self.assertEqual(a['unmatched_panel_cube'][0]['left_history'],'all_observed')
 def test_empty_and_zero_links(self):
  a=good(empty());self.assertEqual((a['linked_summary']['linked_count'],a['unmatched_survey_count'],a['unmatched_panel_count']),(0,0,0))
  z=example();z['links']=[];a=good(z);self.assertEqual((a['linked_summary']['linked_count'],a['unmatched_survey_count'],a['unmatched_panel_count']),(0,2,2));self.assertEqual(a['linked_cube'],[])
 def test_bad_links_and_stale(self):
  q=example()
  for fn in [lambda x:x['links'].append(copy.deepcopy(x['links'][0])),lambda x:x['links'][0].update(roster_ordinal=1),lambda x:x['links'][0].update(survey_ordinal=True),lambda x:x['links'][0].update(roster_ordinal=1.0),lambda x:x['links'][0].update(roster_ordinal=2),lambda x:x['links'][0].update(key='x'),lambda x:x['survey'].update(stdout_sha256='0'*64),lambda x:x['panel'].update(stdout_sha256='0'*64)]:
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  self.assertEqual(call(CLI,b'{"x":1,"x":2}').returncode,2)
 def test_256_rows_and_strata(self):
  cols=['c'+str(i) for i in range(8)];n=256;rs=[rec(i,st='complete') for i in range(n)];rows=[{c:False for c in cols} for _ in rs];co=[list(range(j,n,4)) for j in range(4)];ps=[list(range(j,n,8)) for j in range(8)]
  q=dict(survey=survey(rs,rows,co,cols=cols),panel=panel(['OIM']*n,ps),links=links([(j,n-1-j) for j in range(n)]));a=good(q);self.assertEqual(a['linked_summary']['linked_count'],256);self.assertEqual(a['linked_summary']['jointly_known'],256);self.assertEqual(a['linked_summary']['joint_all_observed'],0);self.assertEqual((len(a['survey_margins']),len(a['panel_margins'])),(4,8))
 def test_asymmetric_horizons_and_two_column_residual(self):
  rs=[rec(0,'eligible',True,'complete'),rec(1,'unknown',True,'partial'),rec(2,'ineligible',False)]
  rows=[{'a':False,'b':0},{'b':None},{'a':None}]
  q=dict(survey=survey(rs,rows,[[0,2],[1]],els=['eligible','unknown'],cols=['a','b']),panel=panel(['OOU','UOO','OOO'],[[0,2],[1]]),links=links([(0,0),(1,1)]))
  a=good(q)
  expected=[dict(cohort_ordinal=0,eligibility='eligible',scope='included',disposition='complete',availability='absent_and_null',stratum_ordinal=1,left_history='all_observed',right_history='unknown_in_history',count=1),
   dict(cohort_ordinal=1,eligibility='unknown',scope='included',disposition='partial',availability='absent_and_null',stratum_ordinal=2,left_history='unknown_in_history',right_history='all_observed',count=1)]
  self.assertEqual(a['linked_cube'],expected)
  self.assertEqual(a['unmatched_survey_cube'],[dict(cohort_ordinal=0,eligibility='ineligible',scope='outside_eligibility',disposition='not_invited',availability='all_observed',count=1)])
  self.assertEqual(a['unmatched_panel_cube'],[dict(stratum_ordinal=1,left_history='all_observed',right_history='all_observed',count=1)])
  self.assertEqual((a['linked_summary']['linked_count'],a['linked_summary']['included_survey'],a['linked_summary']['jointly_known'],a['linked_summary']['joint_all_observed'],a['unmatched_survey_count'],a['unmatched_panel_count']),(2,2,0,0,1,1))
  self.assertEqual(a['panel_margins'][0]['left_known_count'],2);self.assertEqual(a['panel_margins'][0]['right_known_count'],1);self.assertEqual(a['panel_margins'][1]['left_known_count'],0);self.assertEqual(a['panel_margins'][1]['right_known_count'],1)
  self.assertEqual(a['survey_margins'][0]['actual_disposition_matrix']['complete']['absent_and_null'],1);self.assertEqual(a['survey_margins'][1]['actual_disposition_matrix']['partial']['absent_and_null'],1)
 def test_literal_pins(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),9)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);cli=d/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for x in deps:
    f=d/x['path'];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/x['path'],f)
   for x in deps:
    f=d/x['path'];b=f.read_bytes();f.write_bytes(b' '*len(b));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
   f=d/deps[0]['path'];f.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
if __name__=='__main__':unittest.main()
