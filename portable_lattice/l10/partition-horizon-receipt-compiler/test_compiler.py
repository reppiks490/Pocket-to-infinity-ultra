import copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];L=P.parent;CLI=P/'receipt_compiler.py'
SP=L/'disposition-partition-rollup/partition_rollup.py';O=L/'disposition-report-reconciliation/disposition_report.py';A=L/'response-field-availability/response_availability.py';S=L/'survey_flow.py';M=L.parent/'l06/missingness.py'
PP=L.parent/'l12/shared-horizon-reporting-contract/horizon_contract.py';N=L.parent/'l12/stratified-panel-coverage-contract/coverage_contract.py';Q=L/'partition-horizon-denominator-bridge/denominator_bridge.py'
DS=('not_invited','invited_none','partial','complete','excluded');AS=('all_observed','absent_only','null_only','absent_and_null')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=720)
def binding(p,q,stage=None,scope=None,ledger=None):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 if ledger is not None:ledger.append(dict(stage=stage,scope=scope,input_sha256=sha(canon(q)),stdout_sha256=sha(r.stdout),stdout_bytes=len(r.stdout)))
 return dict(request=q,stdout_sha256=sha(r.stdout)),json.loads(r.stdout)
def rec(i,e='eligible',iv=True,st='none'):
 x=dict(id='synthetic-survey-'+str(i),eligibility=e,invited=iv,response_status=st)
 if st=='excluded':x['exclusion_reason']='synthetic_reason'
 return x
def ratio(n,d):return str(Fraction(n,d)) if d else None
def report(rs,rows,perm,cols,els,domain,wrong=False):
 m={d:{s:0 for s in AS} for d in DS}
 for i,r in enumerate(rs):
  if r['eligibility'] not in els or domain=='invited_only' and not r['invited']:continue
  row=rows[perm[i]];a=any(c not in row for c in cols);n=any(c in row and row[c] is None for c in cols)
  s=AS[3 if a and n else 1 if a else 2 if n else 0];d='not_invited' if not r['invited'] else 'invited_none' if r['response_status']=='none' else r['response_status'];m[d][s]+=1
 n=sum(sum(x.values()) for x in m.values());c=sum(m['complete'].values());x=dict(metric='complete_over_domain',numerator=c,denominator=n,ratio=ratio(c,n))
 if wrong:x['ratio']='0' if c else '1'
 return dict(eligibilities=els,domain=domain,claimed_domain_count=n,claimed_disposition_matrix=m,metric_claims=[x])
def survey(rs,rows,groups,cols=None,els=None,domain='all_records',wrong=False):
 cols=cols or ['synthetic-field'];els=els or ['eligible'];perm=list(reversed(range(len(rs))));co=[]
 for i,sm in enumerate(groups):
  am=list(reversed([perm[j] for j in sm]));pc=[am.index(perm[j]) for j in sm]
  co.append(dict(survey_ordinals=sm,analysis_ordinals=am,report=report([rs[j] for j in sm],[rows[j] for j in am],pc,cols,els,domain,wrong and i==0)))
 return dict(records=rs,rows=rows,columns=cols,ordinal_pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)],parent_report=report(rs,rows,perm,cols,els,domain),cohorts=co)
def fr(n,d):return dict(numerator=n,denominator=d)
def panel(vectors,strata):
 waves=['synthetic-wave-'+str(i) for i in range(3)];roster=['synthetic-panel-'+str(i) for i in range(len(vectors))]
 records=[dict(id=pid,wave=w,eligible=s!='I',observed=s=='O') for pid,seq in zip(roster,vectors) for w,s in zip(waves,seq) if s!='U']
 ss=[dict(roster_ordinals=g,min_complete_known_history_of_roster=fr(1,2)) for g in strata]
 def scope(sel):return dict(selected_waves=sel,wave_contracts=[dict(wave=w,min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1)) for w in sel])
 return dict(roster=roster,waves=waves,records=records,strata=ss,left=scope(waves[:2]),right=scope(waves[1:]),contract=dict(min_joint_known_count=1,min_joint_known_of_roster=fr(1,2),min_joint_all_observed_of_joint_known=fr(1,1)))
def links(xs):return [dict(survey_ordinal=i,roster_ordinal=j) for i,j in xs]
def example(wrong=False):
 return dict(survey=survey([rec(0,st='complete'),rec(1,st='partial')],[{}, {'synthetic-field':False}],[[0],[1]],wrong=wrong),panel=panel(['OOO','UOU'],[[0],[1]]),links=links([(0,0),(1,1)]))
def partial():
 return dict(survey=survey([rec(0,'eligible',True,'complete'),rec(1,'unknown',True,'partial'),rec(2,'ineligible',False)],[{'a':-0.0,'b':0},{'b':None},{'a':None}],[[0,2],[1]],cols=['a','b'],els=['eligible','unknown']),panel=panel(['OOU','UOO','OOO'],[[0,2],[1]]),links=links([(0,0),(1,1)]))
def empty():return dict(survey=survey([],[],[[],[]]),panel=panel([], [[]]),links=[])
def manual(q):
 s=q['survey'];l=[];p=s['ordinal_pairs'];perm={x['survey']:x['analysis'] for x in p}
 def one(rs,rows,ps,rep,scope):
  a,_=binding(S,dict(records=rs),'survey_flow',scope,l);b,_=binding(M,dict(rows=rows,columns=s['columns']),'missingness',scope,l)
  m=dict(survey=a,analysis=b,ordinal_pairs=ps);v,_=binding(A,m,'response_availability',scope,l)
  return binding(O,dict(availability_request=m,availability_stdout_sha256=v['stdout_sha256'],report=rep),'disposition_report',scope,l)[0]
 parent=one(s['records'],s['rows'],p,s['parent_report'],'parent');cs=[]
 for i,c in enumerate(s['cohorts']):
  sm,am=c['survey_ordinals'],c['analysis_ordinals'];ps=[dict(survey=j,analysis=next(k for k,v in enumerate(am) if v==perm[old])) for j,old in enumerate(sm)]
  co=one([s['records'][j] for j in sm],[s['rows'][j] for j in am],ps,c['report'],i);cs.append(dict(**co,survey_ordinals=sm,analysis_ordinals=am))
 a,_=binding(SP,dict(parent=parent,cohorts=cs),'survey_partition',None,l)
 v=q['panel'];base={k:v[k] for k in ('roster','waves','records','strata')};left,_=binding(N,dict(base,**v['left']),'panel_coverage','left',l);right,_=binding(N,dict(base,**v['right']),'panel_coverage','right',l);b,_=binding(PP,dict(left=left,right=right,contract=v['contract']),'panel_horizon',None,l)
 assembled=dict(survey=a,panel=b,links=q['links']);c,r=binding(Q,assembled,'denominator_bridge',None,l)
 return r,l,assembled
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr)
 assert not any(x in r.stdout for x in (b'synthetic-survey',b'synthetic-panel',b'synthetic-wave',b'synthetic-field',b'synthetic_reason'))
 a=json.loads(r.stdout);assert a['input_sha256']==sha(canon(q));return a
class Tests(unittest.TestCase):
 def test_manual_actual_parity(self):
  q=example();r,ledger,assembled=manual(q);a=good(q);self.assertEqual(a['q_report'],r);self.assertEqual(a['stage_ledger'],ledger);self.assertEqual(a['assembled_q_input_sha256'],sha(canon(assembled)));self.assertEqual(a['direct_stage_count'],17);self.assertNotIn('assembled_q_request',a)
  for stage,p,v in [('survey_flow',S,dict(records=q['survey']['records'])),('missingness',M,dict(rows=q['survey']['rows'],columns=q['survey']['columns']))]:
   rr=call(p,v);self.assertNotEqual(sha(rr.stdout),sha(canon(json.loads(rr.stdout))+b'\n'));self.assertEqual(next(x for x in ledger if x['stage']==stage)['stdout_sha256'],sha(rr.stdout))
 def test_noncommuting_and_invalid(self):
  q=example()
  # Individual arrays and claims can be separately re-bound; exact caller dual maps still do not commute.
  z=copy.deepcopy(q);z['survey']['cohorts'][0]['analysis_ordinals'],z['survey']['cohorts'][1]['analysis_ordinals']=z['survey']['cohorts'][1]['analysis_ordinals'],z['survey']['cohorts'][0]['analysis_ordinals']
  self.assertEqual(call(CLI,z).returncode,2)
  # Fresh individually qualified O receipts with the deliberately swapped analytic projection.
  _,_,assembled=manual(q);badp=copy.deepcopy(assembled['survey']['request'])
  for i,c in enumerate(z['survey']['cohorts']):
   sm,am=c['survey_ordinals'],c['analysis_ordinals'];rs=[z['survey']['records'][j] for j in sm];rows=[z['survey']['rows'][j] for j in am]
   sf,_=binding(S,dict(records=rs));mf,_=binding(M,dict(rows=rows,columns=z['survey']['columns']))
   av=dict(survey=sf,analysis=mf,ordinal_pairs=[dict(survey=0,analysis=0)]);ar,_=binding(A,av)
   obj,_=binding(O,dict(availability_request=av,availability_stdout_sha256=ar['stdout_sha256'],report=c['report']))
   badp['cohorts'][i]=dict(**obj,survey_ordinals=sm,analysis_ordinals=am)
  r=call(SP,badp);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for fn in [lambda x:x['survey']['cohorts'][0].update(survey_ordinals=[1]),lambda x:x['survey']['cohorts'][0].update(survey_ordinals=[True]),lambda x:x['survey']['cohorts'][0].update(analysis_ordinals=[]),lambda x:x['survey']['ordinal_pairs'][0].update(analysis=0),lambda x:x['links'][0].update(roster_ordinal=True),lambda x:x['survey'].update(stdout_sha256='0'*64),lambda x:x['panel']['left'].update(stdout_sha256='0'*64)]:
   z=copy.deepcopy(q);fn(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  self.assertEqual(call(CLI,b'{"x":1,"x":2}').returncode,2)
 def test_claim_mismatch_preserved(self):
  q=example(True);a=good(q);r=a['q_report'];self.assertTrue(r['survey_report_match']['parent_report_matches']);self.assertFalse(r['survey_report_match']['all_cohort_reports_match']);self.assertFalse(r['survey_report_match']['claim_rollup_matches_parent'])
  self.assertEqual(a['claims_sha256'],[sha(canon(q['survey']['parent_report']))]+[sha(canon(c['report'])) for c in q['survey']['cohorts']])
 def test_partial_and_empty(self):
  q=partial();a=good(q);r=a['q_report'];self.assertEqual(r['linked_summary']['jointly_known'],0);self.assertEqual((r['unmatched_survey_count'],r['unmatched_panel_count']),(1,1));self.assertTrue(all(x['availability']=='absent_and_null' for x in r['linked_cube']))
  a=good(empty());self.assertEqual(a['q_report']['linked_summary']['linked_count'],0);self.assertEqual(a['q_report']['panel_contract_disposition'],'withheld')
 def test_max(self):
  n=256;cols=['c'+str(i) for i in range(8)];q=dict(survey=survey([rec(i,st='complete') for i in range(n)],[{c:False for c in cols} for _ in range(n)],[list(range(i,n,4)) for i in range(4)],cols=cols),panel=panel(['OIM']*n,[list(range(i,n,8)) for i in range(8)]),links=links([(i,n-1-i) for i in range(n)]))
  a=good(q);self.assertEqual(a['direct_stage_count'],25);self.assertEqual(a['q_report']['linked_summary']['jointly_known'],256);self.assertEqual(a['q_report']['linked_summary']['joint_all_observed'],0)
 def test_pins(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),10)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);cli=d/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for x in deps:
    f=d/x['path'];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/x['path'],f)
   for x in deps:
    f=d/x['path'];b=f.read_bytes();f.write_bytes(b' '*len(b));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
   f=d/deps[0]['path'];f.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
if __name__=='__main__':unittest.main()
