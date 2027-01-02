import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'compile_input.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=1500)
def good(q):
 r=call(q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);return json.loads(r.stdout)
class Tests(unittest.TestCase):
 def parity(self,name):
  q=load(name);v=good(q);refs=json.loads((P/'MANUAL_REFERENCE.json').read_bytes());r=refs[name]
  self.assertEqual(v['compiled_U_request_sha256'],r['manual_compiled_request_sha256']);self.assertEqual(v['U_stdout_sha256'],r['manual_U_stdout_sha256']);self.assertEqual(sha(canon(v['report'])+b'\n'),r['manual_U_stdout_sha256'])
  self.assertEqual(len(v['stages']),16);self.assertEqual(v['direct_producer_call_count'],16);self.assertEqual([{k:x[k] for k in ('stage','input_sha256','stdout_sha256')} for x in v['stages']],r['stages'])
  self.assertEqual(v['request_sha256'],sha(canon(q)));self.assertEqual(v['stages'][-1]['stdout_bytes'],r['manual_U_stdout_bytes']);self.assertTrue(all(type(x['stdout_bytes'])is int and x['stdout_bytes']>0 for x in v['stages']));self.assertNotIn(b'synthetic-person-',canon(v));self.assertNotIn(b'synthetic-survey-',canon(v));self.assertNotIn(b'synthetic-field',canon(v));return v
 def test_exact_manual_swap(self):
  v=self.parity('swap');self.assertEqual(v['report']['sides']['before']['linked_conforming_complete']['numerator'],1);self.assertEqual(v['report']['sides']['after']['linked_conforming_complete']['numerator'],0)
 def test_manual_residual_empty_typed(self):
  a=self.parity('residual')['report'];self.assertEqual(a['sides']['before']['panel_unknown'],1);self.assertEqual(a['sides']['before']['survey_only_rows'],2)
  b=self.parity('empty')['report'];self.assertIsNone(b['sides']['before']['linked_conforming_complete']['ratio'])
  c=self.parity('typed')['report'];self.assertEqual(c['sides']['before']['joint_conforming'],1)
 def refused(self,q,stage=None):
  r=call(q);self.assertEqual((r.returncode,r.stdout),(2,b''))
  want={'error':'COMPILER_STAGE_REFUSED','stage':stage} if stage else {'error':'INVALID_COMPILER_INPUT'};self.assertEqual(json.loads(r.stderr),want)
 def test_invalid_typed_link_fresh_hashes(self):
  q=load('typed')
  for i,j in ((0,1),(2,5),(3,4)):
   z=copy.deepcopy(q);z['before_survey_links'][i]['analytic_ordinal']=j;z['before_survey_links'][j]['analytic_ordinal']=i;self.refused(z,'reconciliation')
 def test_wrong_wave_or_member(self):
  q=load('residual');z=copy.deepcopy(q);z['before_panel_links'][0]['panel_roster_ordinal']=3;self.refused(z,'delivery')
  z=copy.deepcopy(q);z['selected_wave_ordinal']=2;self.refused(z,'delivery')
 def test_mismatched_claim_not_repaired(self):
  q=load('swap');q['before_survey']['report']['claimed_domain_count']=1;v=good(q);self.assertEqual(v['report']['sides']['before']['survey_report_disposition'],'mismatched');self.assertEqual(v['report']['sides']['after']['survey_report_disposition'],'matched');self.assertFalse(v['claims_modified']);self.assertEqual(v['direct_producer_call_count'],16)
 def test_extra_digest_path_duplicate_and_caps(self):
  q=load('swap')
  for mutate in (lambda z:z.update(path='unknown'),lambda z:z['quality'].update(stdout_sha256='0'*64),lambda z:z['before_survey'].update(availability_stdout_sha256='0'*64),lambda z:z['panel']['before'].update(digest='x'),lambda z:z['before_survey']['analysis_request'].update(rows=[{}]*257)):
   z=copy.deepcopy(q);mutate(z);self.refused(z)
  self.refused(b'{"path":"a","path":"b"}');self.refused(b'{"x":NaN}');self.refused(b' '* (10*1048576+65537))
  z=load('swap');z['before_survey']['survey_request']['records'][0]['eligibility']='synthetic-secret-invalid';self.refused(z,'before_survey_flow')
  z=load('swap');z['before_survey']['analysis_request']['rows'][0]['synthetic-field']={'synthetic-secret-invalid':1};self.refused(z,'before_missingness')
  z=load('swap');z['before_survey']['report']['domain']='synthetic-secret-invalid';self.refused(z,'before_disposition')
 def test_all_thirteen_exact_pin_refusals(self):
  q=load('swap');pins=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(pins),13)
  for row in pins:
   with tempfile.TemporaryDirectory() as td:
    d=Path(td);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    f=d/row['path'];f.write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    r=call(q,d/ENTRY.relative_to(ROOT));self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
    f.unlink();r=call(q,d/ENTRY.relative_to(ROOT));self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
 def test_actual_256_multifield(self):
  q=load('swap');n=256;cols=['synthetic-a','synthetic-b'];rows=[{cols[0]:i,cols[1]:'ok'} if i%2 else {cols[0]:i,cols[1]:None} for i in range(n)]
  for side in ('before','after'):
   a=q['quality'][side];a['rows']=rows;a['columns']=[dict(name=c,max_absent_fraction=dict(numerator=1,denominator=1),max_null_fraction=dict(numerator=1,denominator=1),allowed_observed_types=[typ]) for c,typ in zip(cols,['integer','string'])];a['strata'][0]['row_ordinals']=list(range(n))
   b=q['panel'][side];w=b['selected_waves'][0];b['roster']=['anon-'+str(i) for i in range(n)];b['records']=[dict(id=x,wave=w,eligible=True,observed=True) for x in b['roster']];b['strata'][0]['roster_ordinals']=list(range(n))
   q[side+'_panel_links']=[dict(flat_row_ordinal=i,panel_roster_ordinal=i) for i in range(n)]
   q[side+'_survey_links']=[dict(flat_row_ordinal=i,analytic_ordinal=i) for i in range(n)]
   z=q[side+'_survey'];z['analysis_request']=dict(rows=rows,columns=cols);z['survey_request']=dict(records=[dict(id='survey-'+str(i),eligibility='eligible',invited=True,response_status='complete') for i in range(n)]);z['ordinal_pairs']=[dict(survey=i,analysis=i) for i in range(n)]
   report=z['report'];report['claimed_domain_count']=n;report['claimed_disposition_matrix']={k:{a:0 for a in ('all_observed','absent_only','null_only','absent_and_null')} for k in ('not_invited','invited_none','partial','complete','excluded')};report['claimed_disposition_matrix']['complete']['all_observed']=n//2;report['claimed_disposition_matrix']['complete']['null_only']=n//2;report['metric_claims']=[dict(metric='complete_over_domain',numerator=n,denominator=n,ratio='1')]
  v=good(q);self.assertEqual(v['direct_producer_call_count'],16);self.assertEqual(v['report']['sides']['before']['joint_conforming'],128);self.assertEqual(v['report']['sides']['before']['linked_conforming_complete']['ratio'],'1/2')
if __name__=='__main__':unittest.main()
