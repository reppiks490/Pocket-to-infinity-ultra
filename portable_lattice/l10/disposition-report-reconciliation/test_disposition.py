import collections,copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'disposition_report.py';S=P.parent/'survey_flow.py';M=P.parent.parent/'l06/missingness.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=120)
def bind(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),r.stderr
 return dict(request=q,stdout_sha256=sha(r.stdout))
def record(i,eligibility='eligible',invited=True,status='none'):
 d=dict(id=f'synthetic-private-{i}',eligibility=eligibility,invited=invited,response_status=status)
 if status=='excluded':d['exclusion_reason']='synthetic_reason'
 return d
def make(records,rows,columns=None,pairs=None):
 return dict(survey=bind(S,dict(records=records)),analysis=bind(M,dict(rows=rows,columns=columns or ['secret-field'])),ordinal_pairs=pairs if pairs is not None else [dict(survey=i,analysis=i) for i in range(len(records))])
def example():return make([record(0,status='complete'),record(1)], [{},{'secret-field':False}])

A=P.parent/'response-field-availability/response_availability.py'
DISP=('not_invited','invited_none','partial','complete','excluded')
STATES=('all_observed','absent_only','null_only','absent_and_null')
ELIG=('eligible','ineligible','unknown')
def matrix():
 return {k:{a:0 for a in STATES} for k in DISP}
def metric(name,n,d):
 return dict(metric=name,numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def bind_report(m,mat,den,metrics,els=None,domain='all_records'):
 return dict(availability_request=m,availability_stdout_sha256=bind(A,m)['stdout_sha256'],report=dict(eligibilities=['eligible'] if els is None else els,domain=domain,claimed_domain_count=den,claimed_disposition_matrix=mat,metric_claims=metrics))
def sample():
 rs=[record(0,status='complete'),record(1,status='none'),record(2,'unknown',True,'excluded'),record(3,'ineligible',False)]
 return make(rs,[{'secret-field':False},{},{'secret-field':None},{'secret-field':0}])
def example():
 a=matrix();a['complete']['all_observed']=1;a['invited_none']['absent_only']=1
 return bind_report(sample(),a,2,[metric('complete_over_domain',1,2)])
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-private',r.stdout);self.assertNotIn(b'secret-field',r.stdout);self.assertNotIn(b'synthetic_reason',r.stdout);return json.loads(r.stdout)
 def test_ratio_equal_wrong_denominator(self):
  q=example();a=self.good(q);self.assertEqual(a['disposition'],'matched');self.assertEqual(a['metric_results'][0]['actual'],dict(numerator=1,denominator=2,ratio='1/2'))
  q['report']['metric_claims'][0]=metric('complete_over_domain',2,4)
  b=self.good(q);self.assertEqual(b['disposition'],'mismatched');self.assertTrue(b['metric_results'][0]['claim_arithmetic_matches']);self.assertTrue(b['metric_results'][0]['ratio_matches']);self.assertFalse(b['metric_results'][0]['denominator_matches'])

 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_conserved_wrong_matrix_and_incoherent_arithmetic(self):
  q=example();x=q['report']['claimed_disposition_matrix'];x['complete']['all_observed']=0;x['partial']['all_observed']=1
  r=self.good(q);self.assertTrue(r['claimed_matrix_conserves']);self.assertEqual(len(r['matrix_mismatch_cells']),2);self.assertEqual(r['disposition'],'mismatched')
  q=example();q['report']['metric_claims'][0]['ratio']='0';r=self.good(q);self.assertFalse(r['metric_results'][0]['claim_arithmetic_matches']);self.assertTrue(r['metric_results'][0]['denominator_matches'])
  q=example();q['report']['claimed_domain_count']=3;r=self.good(q);self.assertFalse(r['claimed_matrix_conserves']);self.assertFalse(r['domain_count_matches'])
 def test_undefined_not_zero(self):
  m=make([record(0,status='none')],[{}]);a=matrix();a['invited_none']['absent_only']=1
  q=bind_report(m,a,1,[metric('complete_all_observed_over_complete',0,0),metric('excluded_over_invited',0,1)])
  r=self.good(q);self.assertEqual(r['disposition'],'matched');self.assertIsNone(r['metric_results'][0]['actual']['ratio']);self.assertEqual(r['metric_results'][1]['actual']['ratio'],'0')
  q['report']['metric_claims'][0]['ratio']='0';r=self.good(q);self.assertEqual(r['disposition'],'mismatched');self.assertFalse(r['metric_results'][0]['claim_arithmetic_matches'])
 def test_explicit_domain_and_outside_ledgers(self):
  rs=[record(0,'eligible',False),record(1,'eligible',True,'partial'),record(2,'unknown',True,'complete'),record(3,'ineligible',True,'excluded'),record(4,'unknown',False)]
  rows=[{'secret-field':False,'b':0},{'secret-field':'','b':-0.0},{'b':False},{'secret-field':None,'b':0},{'secret-field':None}]
  m=make(rs,rows,['secret-field','b'],pairs=[dict(survey=i,analysis=j) for i,j in enumerate([0,2,4,1,3])])
  x=matrix();x['partial']['absent_only']=1;x['complete']['absent_and_null']=1
  q=bind_report(m,x,2,[metric('nonexcluded_recorded_over_invited',2,2),metric('nonexcluded_recorded_all_observed_over_nonexcluded_recorded',0,2)],els=['eligible','unknown'],domain='invited_only')
  r=self.good(q);self.assertEqual(r['disposition'],'matched');self.assertEqual(r['outside_eligibility']['count'],1);self.assertEqual(r['outside_invitation_domain']['count'],2);self.assertEqual(r['outside_eligibility']['matrix']['excluded']['all_observed'],1)
  self.assertEqual(r['static_eligibility_ledgers']['unknown']['included_count'],1);self.assertEqual(r['static_eligibility_ledgers']['ineligible']['included_count'],0)
 def test_seeded_direct_cube_fraction_oracle(self):
  rng=random.Random(1015)
  for _ in range(4):
   rs=[]
   for i in range(12):
    iv=bool(rng.randrange(2));rs.append(record(i,rng.choice(ELIG),iv,rng.choice(['none','partial','complete','excluded']) if iv else 'none'))
   rows=[rng.choice([{}, {'secret-field':None},{'secret-field':False}]) for _ in rs];perm=list(range(len(rs)));rng.shuffle(perm)
   els=rng.sample(ELIG,2);domain=rng.choice(['all_records','invited_only']);m=make(rs,rows,pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)])
   a=matrix();chosen=[]
   for i,x in enumerate(rs):
    if x['eligibility'] not in els or domain=='invited_only' and not x['invited']:continue
    d='not_invited' if not x['invited'] else 'invited_none' if x['response_status']=='none' else x['response_status']
    row=rows[perm[i]];s='absent_only' if 'secret-field' not in row else 'null_only' if row['secret-field'] is None else 'all_observed'
    a[d][s]+=1;chosen.append((x,s))
   n=len(chosen);iv=[x for x,s in chosen if x['invited']];co=[(x,s) for x,s in chosen if x['response_status']=='complete'];nr=[(x,s) for x,s in chosen if x['response_status'] in ('complete','partial')]
   ms=[metric('invited_over_domain',len(iv),n),metric('complete_over_domain',len(co),n),metric('nonexcluded_recorded_over_invited',len(nr),len(iv)),metric('complete_all_observed_over_complete',sum(s=='all_observed' for x,s in co),len(co)),metric('nonexcluded_recorded_all_observed_over_nonexcluded_recorded',sum(s=='all_observed' for x,s in nr),len(nr)),metric('excluded_over_invited',sum(x['response_status']=='excluded' for x in iv),len(iv))]
   r=self.good(bind_report(m,a,n,ms,els,domain));self.assertEqual(r['disposition'],'matched');self.assertEqual(r['actual_disposition_matrix'],a);self.assertEqual(r['actual_domain_count']+r['outside_eligibility']['count']+r['outside_invitation_domain']['count'],len(rs))
 def test_empty_and_actual_256_records_8_columns(self):
  r=self.good(bind_report(make([],[]),matrix(),0,[metric('invited_over_domain',0,0)]));self.assertEqual(r['disposition'],'matched')
  cols=['c'+str(i) for i in range(8)];m=make([record(i,status='complete') for i in range(256)],[{c:False for c in cols} for _ in range(256)],cols);a=matrix();a['complete']['all_observed']=256
  r=self.good(bind_report(m,a,256,[metric('complete_all_observed_over_complete',256,256)]));self.assertEqual(r['disposition'],'matched');self.assertEqual(r['actual_domain_count'],256)
 def test_malformed_claims_scope_and_stale(self):
  q=example()
  for fn in [lambda x:x['report'].update(eligibilities=[]),lambda x:x['report'].update(eligibilities=['eligible','eligible']),lambda x:x['report'].update(domain='guess'),lambda x:x['report']['claimed_disposition_matrix']['complete'].update(all_observed=True),lambda x:x['report']['metric_claims'].append(copy.deepcopy(x['report']['metric_claims'][0])),lambda x:x['report']['metric_claims'][0].update(ratio='2/4'),lambda x:x['report']['metric_claims'][0].update(numerator=257),lambda x:x['report']['metric_claims'][0].update(metric='guess'),lambda x:x.update(availability_stdout_sha256='0'*64)]:
   a=copy.deepcopy(q);fn(a);self.bad(a)
  self.bad(b'{"report":{},"report":{}}');self.bad(b' '*(3*1048576+4097))
 def test_three_exact_dependency_gates(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),3)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b' '*(len(b)-len(code)));r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()

