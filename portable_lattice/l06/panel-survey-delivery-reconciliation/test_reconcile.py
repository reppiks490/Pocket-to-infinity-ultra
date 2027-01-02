import copy,functools,hashlib,json,subprocess,sys,tempfile,unittest,random
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
ENTRY=P/'reconcile.py'
T=ROOT/'portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py'
S=ROOT/'portable_lattice/l06/quality-contract-regression/regression.py'
R=ROOT/'portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py'
PO=ROOT/'portable_lattice/l12/panel-reporting-regression/panel_regression.py'
N=ROOT/'portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
O=ROOT/'portable_lattice/l10/disposition-report-reconciliation/disposition_report.py'
M=ROOT/'portable_lattice/l10/response-field-availability/response_availability.py'
SF=ROOT/'portable_lattice/l10/survey_flow.py'
MS=ROOT/'portable_lattice/l06/missingness.py'
C='synthetic-field'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q),capture_output=True,timeout=900)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 return dict(request=q,stdout_sha256=sha(r.stdout))
def fr(n,d):return dict(numerator=n,denominator=d)
def quality(rows):
 return dict(rows=rows,columns=[dict(name=C,max_absent_fraction=fr(1,1),max_null_fraction=fr(1,1),allowed_observed_types=['integer'])],strata=[dict(row_ordinals=list(range(len(rows))),min_rows=1,min_joint_conforming_fraction=fr(1,1))])
def panel(n,extra,unknown=0):
 roster=['synthetic-person-'+str(i) for i in range(n+extra+unknown)]
 return dict(roster=roster,waves=['synthetic-wave'],selected_waves=['synthetic-wave'],records=[dict(id=x,wave='synthetic-wave',eligible=True,observed=True) for x in roster[:n+extra]],strata=[dict(roster_ordinals=list(range(len(roster))),min_complete_known_history_of_roster=fr(0,1))],wave_contracts=[dict(wave='synthetic-wave',min_reported_of_roster=fr(0,1),min_known_eligible_rows=1,min_observed_of_known_eligible=fr(0,1))])
def reg(p,src,a,b):return bind(p,dict(before=bind(src,a),after=bind(src,b),stratum_pairs=[dict(before_stratum_ordinal=1,after_stratum_ordinal=1)]))
def delivery(a,b,extra=0,unknown=0):
 q=dict(quality=reg(S,R,quality(a),quality(b)),panel=reg(PO,N,panel(len(a),extra,unknown),panel(len(b),extra,unknown)),selected_wave_ordinal=1,pair_map=[dict(quality_pair_ordinal=1,panel_pair_ordinal=1)],before_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(len(a))],after_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(len(b))],contract=dict(min_observed_count=1,min_delivered_rows=1,min_delivery_of_observed=fr(0,1),min_joint_conforming_of_observed=fr(0,1)))
 return bind(T,q)
DS=('not_invited','invited_none','partial','complete','excluded');AV=('all_observed','absent_only','null_only','absent_and_null')
def record(i,st,el='eligible',iv=True):
 d=dict(id='synthetic-survey-'+str(i),eligibility=el,invited=iv,response_status=st)
 if st=='excluded':d['exclusion_reason']='synthetic_reason'
 return d
def assertion(rows,records,perm,scope='all_records',cols=None):
 cols=cols or [C]
 m=dict(survey=bind(SF,dict(records=records)),analysis=bind(MS,dict(rows=rows,columns=cols)),ordinal_pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)])
 # A claimed report constructed independently from actual supplied rows.
 cube={d:dict.fromkeys(AV,0) for d in DS};count=0
 for i,r in enumerate(records):
  if r['eligibility']!='eligible' or scope=='invited_only' and not r['invited']:continue
  d='not_invited' if not r['invited'] else 'invited_none' if r['response_status']=='none' else r['response_status'];row=rows[perm[i]];absent=any(k not in row for k in cols);null=any(k in row and row[k] is None for k in cols);a='absent_and_null' if absent and null else 'absent_only' if absent else 'null_only' if null else 'all_observed';cube[d][a]+=1;count+=1
 k=sum(cube['complete'].values());q=dict(availability_request=m,availability_stdout_sha256=bind(M,m)['stdout_sha256'],report=dict(eligibilities=['eligible'],domain=scope,claimed_domain_count=count,claimed_disposition_matrix=cube,metric_claims=[dict(metric='complete_over_domain',numerator=k,denominator=count,ratio=str(Fraction(k,count)) if count else None)]))
 return bind(O,q)
def links(seq):return [dict(flat_row_ordinal=i,analytic_ordinal=j) for i,j in enumerate(seq)]
@functools.lru_cache(None)
def case(kind='swap'):
 rows=[{C:1},{C:'x'}];a=rows;b=rows;extra=0
 if kind=='residual':
  extra=1;sr=rows+[{}, {C:False}];rs=[record(0,'complete'),record(1,'none','unknown'),record(2,'none','eligible',False),record(3,'partial')];before=assertion(sr,rs,[0,1,2,3],'invited_only');after=assertion(sr,rs,[1,0,2,3],'invited_only')
 elif kind=='empty':
  a=b=[];extra=1;before=after=assertion([],[],[])
 elif kind=='typed':
  a=b=[{C:False},{C:0},{C:-0.0},{C:None},{},{C:0.0}];rs=[record(i,'complete') for i in range(len(a))];before=after=assertion(a,rs,list(range(len(a))))
 else:
  rs=[record(0,'complete'),record(1,'partial')];before=assertion(rows,rs,[0,1]);after=assertion(rows,rs,[1,0])
 return dict(delivery=delivery(a,b,extra,1 if kind=='residual' else 0),before_survey=before,after_survey=after,before_links=links(range(len(a))),after_links=links(range(len(b))))
class Tests(unittest.TestCase):
 def good(self,q):
  from collections import Counter
  r=call(ENTRY,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-',r.stdout);v=json.loads(r.stdout)
  self.assertEqual(v['request_sha256'],sha(canon(q)))
  for side in ('before','after'):
   x=v['sides'][side];f=q['delivery']['request']['quality']['request'][side]['request'];m=q[side+'_survey']['request']['availability_request'];report=q[side+'_survey']['request']['report'];rs=m['survey']['request']['records'];ar=m['analysis']['request']['rows']
   linked={z['analytic_ordinal']:z['flat_row_ordinal'] for z in q[side+'_links']};cube=Counter();res=Counter()
   for row in m['ordinal_pairs']:
    i,j=row['survey'],row['analysis'];sv=rs[i];av=ar[j];sc='outside_eligibility' if sv['eligibility'] not in report['eligibilities'] else 'outside_invitation_domain' if report['domain']=='invited_only' and not sv['invited'] else 'included'
    d='not_invited' if not sv['invited'] else 'invited_none' if sv['response_status']=='none' else sv['response_status'];cols=m['analysis']['request']['columns'];absent=any(k not in av for k in cols);null=any(k in av and av[k] is None for k in cols);a='absent_and_null' if absent and null else 'absent_only' if absent else 'null_only' if null else 'all_observed'
    if j in linked:
     b=f['rows'][linked[j]];self.assertEqual(canon(b),canon(av));kind={int:'integer',str:'string',bool:'boolean',float:'real'};quality='conforming' if all(c['name'] in b and b[c['name']] is not None and kind[type(b[c['name']])] in c['allowed_observed_types'] for c in f['columns']) else 'nonconforming';cube[sc,sv['eligibility'],d,a,quality]+=1
    else:res[sc,sv['eligibility'],d,a,'survey_only']+=1
   def to_counter(rows):return Counter({tuple(z[k] for k in ('scope','eligibility','disposition','availability','quality')):z['count'] for z in rows})
   self.assertEqual(to_counter(x['linked_cube']),cube);self.assertEqual(to_counter(x['survey_only_cube']),res)
   self.assertEqual(x['delivered'],len(f['rows']));self.assertEqual(x['survey_total'],len(rs));self.assertEqual(x['survey_only_rows'],len(rs)-len(f['rows']))
   n=sum(k for st,k in cube.items() if st[0]=='included' and st[2]=='complete');k=sum(k for st,k in cube.items() if st[0]=='included' and st[2]=='complete' and st[-1]=='conforming')
   self.assertEqual(x['linked_conforming_complete'],dict(numerator=k,denominator=n,ratio=str(Fraction(k,n)) if n else None))
  return v
 def bad(self,q):
  r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_equal_marginals(self):
  q=case();o=self.good(q);t=json.loads(call(T,q['delivery']['request']).stdout);a=json.loads(call(O,q['before_survey']['request']).stdout);b=json.loads(call(O,q['after_survey']['request']).stdout);self.assertEqual(t['pairs'][0]['before'],t['pairs'][0]['after']);self.assertEqual(a['actual_disposition_matrix'],b['actual_disposition_matrix']);self.assertEqual(o['sides']['before']['linked_conforming_complete']['numerator'],1);self.assertEqual(o['sides']['after']['linked_conforming_complete']['numerator'],0)
 def test_residual_domains(self):
  o=self.good(case('residual'));b=o['sides']['before'];self.assertEqual(b['panel_unreceived_observed'],1);self.assertEqual(b['panel_unknown'],1);self.assertEqual(b['survey_only_rows'],2);self.assertEqual(b['survey_included'],2);self.assertTrue(any(r['scope']=='outside_eligibility' for r in b['linked_cube']));self.assertTrue(any(r['scope']=='outside_invitation_domain' for r in b['survey_only_cube']))
 def test_zero_denominator_not_zero(self):
  o=self.good(case('empty'));b=o['sides']['before'];self.assertEqual(b['panel_unreceived_observed'],1);self.assertIsNone(b['linked_conforming_complete']['ratio']);self.assertIsNone(o['metric_deltas']['linked_conforming_complete']['ratio_delta'])
 def test_typed_mismatch_links(self):
  q=case('typed');self.good(q)
  for i,j in [(0,1),(1,2),(3,4),(2,5)]:
   x=copy.deepcopy(q);x['before_links'][i]['analytic_ordinal']=j;x['before_links'][j]['analytic_ordinal']=i;self.bad(x)
  x=copy.deepcopy(q);x['before_links'][0]['analytic_ordinal']=1;self.bad(x)
 def test_missing_stale_scope(self):
  for mutate in [lambda x:x['before_links'].pop(),lambda x:x['after_links'][0].update(flat_row_ordinal=True),lambda x:x['delivery'].update(stdout_sha256='0'*64),lambda x:x['after_survey']['request']['report'].update(domain='invited_only')]:
   x=copy.deepcopy(case());mutate(x);self.bad(x)
 def test_reordered_links_and_wrong_report(self):
  x=copy.deepcopy(case());x['before_links'].reverse();q=x['after_survey']['request'];q['report']['claimed_domain_count']=1;x['after_survey']=bind(O,q);o=self.good(x);self.assertEqual(o['sides']['after']['survey_report_disposition'],'mismatched')
 def test_actual_maximum(self):
  rows=[{C:i if i%2 else False} for i in range(256)];rs=[record(i,'complete' if i%2 else 'partial') for i in range(256)]
  s=assertion(rows,rs,list(range(256)));q=dict(delivery=delivery(rows,rows),before_survey=s,after_survey=s,before_links=links(range(256)),after_links=links(range(256)));o=self.good(q);self.assertEqual(o['sides']['before']['delivered'],256);self.assertEqual(o['sides']['before']['joint_conforming'],128)
 def test_seeded_two_explicit_strata(self):
  rng=random.Random(10625);n=12;rows=[{C:rng.choice([0,False,0.0,None,'x'])} if i%4 else {} for i in range(n)]
  q=quality(rows);q['strata']=[dict(row_ordinals=list(range(i,n,2)),min_rows=1,min_joint_conforming_fraction=fr(1,1)) for i in range(2)]
  p=panel(n,0);p['strata']=[dict(roster_ordinals=list(range(i,n,2)),min_complete_known_history_of_roster=fr(0,1)) for i in range(2)]
  pp=[dict(before_stratum_ordinal=i+1,after_stratum_ordinal=i+1) for i in range(2)]
  def r(entry,src,x):return bind(entry,dict(before=bind(src,x),after=bind(src,x),stratum_pairs=pp))
  t=dict(quality=r(S,R,q),panel=r(PO,N,p),selected_wave_ordinal=1,pair_map=[dict(quality_pair_ordinal=i+1,panel_pair_ordinal=i+1) for i in (1,0)],before_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(n)],after_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(n)],contract=dict(min_observed_count=1,min_delivered_rows=1,min_delivery_of_observed=fr(0,1),min_joint_conforming_of_observed=fr(0,1)))
  records=[record(i,rng.choice(['none','partial','complete','excluded']) if i%3 else 'none',rng.choice(['eligible','unknown','ineligible']),bool(i%3)) for i in range(n)]
  perm=list(range(n));rng.shuffle(perm);a=assertion(rows,records,perm,'invited_only');rng.shuffle(perm);b=assertion(rows,records,perm,'invited_only')
  got=self.good(dict(delivery=bind(T,t),before_survey=a,after_survey=b,before_links=links(range(n)),after_links=links(range(n))))
  for side in ('before','after'):
   groups=got['sides'][side]['groups'];self.assertEqual(len(groups),2)
   self.assertEqual([g['joint_conforming'] for g in groups],[sum(C in rows[i] and type(rows[i][C]) is int for i in range(j,n,2)) for j in (1,0)])
 def test_selected_wave_two_multifield_joint_and_full_typed_rows(self):
  c2='synthetic-second-field';cols=[C,c2]
  rows=[{C:0,c2:'ok'},{C:0},{C:0,c2:None},{C:False,c2:'ok'},{C:0,c2:False},{C:0,c2:0}]
  # Both fields individually can be acceptable on some rows, but only the
  # first row jointly conforms. Missing and null must remain distinct.
  q=quality(rows);q['columns'].append(dict(name=c2,max_absent_fraction=fr(1,1),max_null_fraction=fr(1,1),allowed_observed_types=['string']))
  n=len(rows);p=panel(n,1);p['waves']=['synthetic-wave','synthetic-wave-two'];p['selected_waves']=p['waves'].copy()
  p['wave_contracts'].append(dict(p['wave_contracts'][0],wave=p['waves'][1]))
  p['records']=[dict(id=p['roster'][-1],wave=p['waves'][0],eligible=True,observed=True)]+[dict(id=x,wave=p['waves'][1],eligible=True,observed=True) for x in p['roster'][:-1]]
  t=dict(quality=reg(S,R,q,q),panel=reg(PO,N,p,p),selected_wave_ordinal=2,pair_map=[dict(quality_pair_ordinal=1,panel_pair_ordinal=1)],before_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(n)],after_links=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(n)],contract=dict(min_observed_count=1,min_delivered_rows=1,min_delivery_of_observed=fr(0,1),min_joint_conforming_of_observed=fr(0,1)))
  a=assertion(rows,[record(i,'complete') for i in range(n)],list(range(n)),cols=cols)
  req=dict(delivery=bind(T,t),before_survey=a,after_survey=a,before_links=links(range(n)),after_links=links(range(n)))
  got=self.good(req)
  for label in ('before','after'):
   b=got['sides'][label];self.assertEqual((b['panel_observed'],b['panel_unknown'],b['joint_conforming']),(n,1,1));self.assertEqual(b['linked_conforming_complete']['ratio'],'1/6')
   self.assertEqual({z['availability'] for z in b['linked_cube']},{'all_observed','absent_only','null_only'})
  for i,j in ((1,2),(0,3),(4,5)):
   x=copy.deepcopy(req);x['before_links'][i]['analytic_ordinal']=j;x['before_links'][j]['analytic_ordinal']=i;self.bad(x)
  # The additional roster member was observed only at wave1; actual T must
  # refuse if linked to that member in the nominated wave2 request.
  bad_t=copy.deepcopy(t);bad_t['before_links'][0]['panel_roster_ordinal']=n;r=call(T,bad_t);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_all_pins_pre_activation(self):
  q=case();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as td:
    d=Path(td);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
