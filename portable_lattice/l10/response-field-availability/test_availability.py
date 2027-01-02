import copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'response_availability.py';S=P.parent/'survey_flow.py';M=P.parent.parent/'l06/missingness.py'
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
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-private',r.stdout);self.assertNotIn(b'secret-field',r.stdout);self.assertNotIn(b'synthetic_reason',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_RESPONSE_AVAILABILITY"}\n'))
 def test_equal_root_margins_different_pairing(self):
  q=example();a=self.good(q);self.assertEqual(a['input_sha256'],sha(canon(q)));self.assertEqual(a['survey_stdout_sha256'],q['survey']['stdout_sha256']);self.assertEqual(a['analysis_stdout_sha256'],q['analysis']['stdout_sha256'])
  q['ordinal_pairs']=[dict(survey=0,analysis=1),dict(survey=1,analysis=0)];b=self.good(q);self.assertEqual(b['input_sha256'],sha(canon(q)));self.assertNotEqual(a['input_sha256'],b['input_sha256']);self.assertEqual(a['survey_stdout_sha256'],b['survey_stdout_sha256']);self.assertEqual(a['analysis_stdout_sha256'],b['analysis_stdout_sha256'])
  self.assertEqual(a['denominators']['eligible_complete']['denominator'],1);self.assertEqual(a['denominators']['eligible_complete']['fields_observed'],0);self.assertEqual(b['denominators']['eligible_complete']['fields_observed'],1)
 def test_typed_absent_null(self):
  rows=[{'secret-field':False,'second':0},{'secret-field':'','second':-0.0},{'second':False},{'secret-field':None,'second':0},{'secret-field':None}]
  r=self.good(make([record(i,status='complete') for i in range(5)],rows,['secret-field','second']))
  c=next(x for x in r['strata'] if x['eligibility']=='eligible' and x['invited'] and x['response_status']=='complete')
  self.assertEqual(c['row_availability'],dict(all_observed=2,absent_only=1,null_only=1,absent_and_null=1))
 def test_unknown_excluded(self):
  records=[record(0,'unknown',True,'complete'),record(1,'ineligible',True,'complete'),record(2,'eligible',True,'excluded'),record(3,'eligible',False)]
  r=self.good(make(records,[{'secret-field':1}]*4));d=r['denominators'];self.assertEqual(d['eligible_complete']['ratio'],None);self.assertEqual(d['eligible_invited']['fields_observed'],1);self.assertEqual(d['eligible_all']['fields_observed'],2);self.assertEqual(d['eligible_nonexcluded_recorded_response']['denominator'],0)
 def test_empty(self):
  r=self.good(make([],[]));self.assertEqual(len(r['strata']),15);self.assertEqual(r['denominators']['eligible_all']['ratio'],None)
 def test_seeded_independent(self):
  rng=random.Random(1006)
  for _ in range(4):
   rs=[record(i,rng.choice(['eligible','ineligible','unknown']),True,rng.choice(['none','partial','complete','excluded'])) for i in range(8)]
   rows=[rng.choice([{}, {'secret-field':None},{'secret-field':0}]) for _ in rs];perm=list(range(len(rs)));rng.shuffle(perm)
   q=make(rs,rows,pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)]);r=self.good(q)
   sel=[i for i,x in enumerate(rs) if x['eligibility']=='eligible' and x['response_status']=='complete'];want=sum('secret-field' in rows[perm[i]] and rows[perm[i]]['secret-field'] is not None for i in sel)
   self.assertEqual(r['denominators']['eligible_complete']['fields_observed'],want);self.assertEqual(r['denominators']['eligible_complete']['ratio'],str(Fraction(want,len(sel))) if sel else None)
 def test_pair_and_pin_refusals(self):
  q=example()
  for f in [lambda x:x['ordinal_pairs'].pop(),lambda x:x['ordinal_pairs'][0].update(analysis=1),lambda x:x['ordinal_pairs'][1].update(survey=0),lambda x:x['ordinal_pairs'][0].update(survey=True),lambda x:x['survey'].update(stdout_sha256='0'*64),lambda x:x['analysis'].update(stdout_sha256='0'*64),lambda x:x.update(extra=1)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"survey":{},"survey":{}}')
 def test_bounds(self):
  q=make([record(i,status='complete') for i in range(256)],[{'secret-field':0}]*256);self.assertEqual(self.good(q)['denominators']['eligible_complete']['fields_observed'],256)
  self.bad(make([record(i) for i in range(257)],[{}]*257))
 def test_dependency_gates(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));a=call(entry,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
