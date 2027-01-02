import collections,copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'exclusion_disclosure.py';S=P.parent/'survey_flow.py';M=P.parent.parent/'l06/missingness.py'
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
ELIG=('eligible','ineligible','unknown')
def cells(e=0,o=0,i=0,j=0,u=0,v=0):
 return dict(eligible=dict(excluded=e,all_observed=o),ineligible=dict(excluded=i,all_observed=j),unknown=dict(excluded=u,all_observed=v))
def bind_contract(m,groups,unmapped=None,policy='disclose'):
 return dict(availability_request=m,availability_stdout_sha256=bind(A,m)['stdout_sha256'],reason_groups=[dict(codes=cs,claimed=c) for cs,c in groups],unmapped_policy=policy,unmapped_claim=cells() if unmapped is None else unmapped)
def sample():
 r=[record(0,status='excluded'),record(1,status='excluded'),record(2,'unknown',True,'excluded'),record(3,'eligible',True,'complete'),record(4,'ineligible',True,'excluded')]
 for x,c in zip(r[:3],['synthetic_alpha','synthetic_beta','synthetic_alpha']):x['exclusion_reason']=c
 r[4]['exclusion_reason']='synthetic_beta'
 return make(r,[{'secret-field':False},{},{'secret-field':None},{'secret-field':1},{'secret-field':0}])
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic_',r.stdout);self.assertNotIn(b'synthetic-private',r.stdout);self.assertNotIn(b'secret-field',r.stdout);return json.loads(r.stdout)
 def test_disclosure_scope_and_claim(self):
  m=sample();q=bind_contract(m,[(['synthetic_alpha'],cells(1,1,u=1)),(['synthetic_beta'],cells(1,0,i=1,j=1))])
  a=self.good(q);self.assertEqual(a['disposition'],'matched');self.assertEqual(a['denominators']['eligible']['invited'],3)
  q['reason_groups'][0]['claimed']['eligible']['all_observed']=0
  b=self.good(q);self.assertEqual(b['disposition'],'mismatched');self.assertEqual(b['groups'][0]['by_eligibility']['eligible']['actual']['all_observed'],1)

 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_strict_unmapped_vs_disclosed(self):
  m=sample();q=bind_contract(m,[(['synthetic_alpha'],cells(1,1,u=1))],unmapped=cells(1,0,i=1,j=1))
  a=self.good(q);self.assertEqual(a['unmapped_excluded_count'],2);self.assertEqual(a['disposition'],'matched')
  q['unmapped_policy']='strict';b=self.good(q);self.assertEqual(b['disposition'],'withheld_unmapped');self.assertTrue(b['all_claimed_counts_match'])
  q['unmapped_policy']='disclose';q['unmapped_claim']['ineligible']['excluded']=0;q['unmapped_claim']['ineligible']['all_observed']=0
  c=self.good(q);self.assertEqual(c['disposition'],'mismatched')
 def test_static_eligibility_and_denominator_zero(self):
  r=self.good(bind_contract(make([record(0,'unknown',True,'excluded'),record(1,'eligible',False),record(2,'ineligible',True,'none')],[{'secret-field':False},{},{}]),[(['synthetic_reason'],cells(u=1,v=1))]))
  self.assertEqual(r['denominators']['eligible']['excluded_over_invited'],dict(numerator=0,denominator=0,ratio=None))
  self.assertEqual(r['denominators']['unknown']['excluded_over_invited'],dict(numerator=1,denominator=1,ratio='1'))
  self.assertEqual(r['denominators']['ineligible']['excluded_over_invited'],dict(numerator=0,denominator=1,ratio='0'))
 def test_typed_categories_and_explicit_ordinal_relation(self):
  rs=[record(i,status='excluded') for i in range(5)]
  for i in (0,1,2):rs[i]['exclusion_reason']='synthetic_alpha'
  rows=[{'secret-field':False,'second':0},{'secret-field':'','second':-0.0},{'second':False},{'secret-field':None,'second':0},{'secret-field':None}]
  m=make(rs,rows,['secret-field','second'],pairs=[dict(survey=i,analysis=j) for i,j in enumerate([0,2,4,1,3])])
  q=bind_contract(m,[(['synthetic_alpha'],cells(3,1)),(['synthetic_reason'],cells(2,1))]);a=self.good(q)
  self.assertEqual(a['groups'][0]['by_eligibility']['eligible']['availability'],dict(all_observed=1,absent_only=1,null_only=0,absent_and_null=1));self.assertEqual(a['groups'][1]['by_eligibility']['eligible']['availability'],dict(all_observed=1,absent_only=0,null_only=1,absent_and_null=0))
 def test_empty_and_boundary(self):
  a=self.good(bind_contract(make([],[]),[(['synthetic_reason'],cells())],policy='strict'));self.assertEqual(a['disposition'],'matched');self.assertEqual(a['denominators']['eligible']['excluded_over_invited']['ratio'],None)
  rs=[record(i,status='excluded') for i in range(256)];m=make(rs,[{'secret-field':0}]*256)
  groups=[(['synthetic_reason']+[f'synthetic_code_{i}' for i in range(15)],cells(256,256))]
  for j in range(1,8):groups.append(([f'synthetic_code_{j*16+i}' for i in range(16)],cells()))
  a=self.good(bind_contract(m,groups));self.assertEqual(a['disposition'],'matched');self.assertEqual(a['denominators']['eligible']['excluded'],256)
 def test_seeded_direct_reason_oracle(self):
  rng=random.Random(1010)
  for _ in range(4):
   records=[record(i,rng.choice(ELIG),True,rng.choice(['none','partial','complete','excluded'])) for i in range(10)]
   for x in records:
    if x['response_status']=='excluded':x['exclusion_reason']=rng.choice(['synthetic_alpha','synthetic_beta','synthetic_other'])
   rows=[rng.choice([{}, {'secret-field':None},{'secret-field':0}]) for _ in records];perm=list(range(len(rows)));rng.shuffle(perm)
   m=make(records,rows,pairs=[dict(survey=i,analysis=j) for i,j in enumerate(perm)])
   def oracle(code):
    d=cells()
    for i,r in enumerate(records):
     if r['response_status']=='excluded' and r['exclusion_reason']==code:
      z=d[r['eligibility']];z['excluded']+=1;z['all_observed']+=int('secret-field' in rows[perm[i]] and rows[perm[i]]['secret-field'] is not None)
    return d
   q=bind_contract(m,[(['synthetic_alpha'],oracle('synthetic_alpha')),(['synthetic_beta'],oracle('synthetic_beta'))],unmapped=oracle('synthetic_other'))
   r=self.good(q);self.assertEqual(r['disposition'],'matched')
   for i,g in enumerate(q['reason_groups']):
    self.assertEqual({e:v['actual'] for e,v in r['groups'][i]['by_eligibility'].items()},g['claimed'])
 def test_malformed_groups_claims_stale(self):
  q=bind_contract(sample(),[(['synthetic_alpha'],cells(1,1,u=1))],unmapped=cells(1,0,i=1,j=1))
  for f in [lambda x:x['reason_groups'].append(copy.deepcopy(x['reason_groups'][0])),lambda x:x['reason_groups'][0]['codes'].append('synthetic_alpha'),lambda x:x['reason_groups'][0].update(codes=['BAD']),lambda x:x['reason_groups'][0].update(codes=[]),lambda x:x['reason_groups'][0]['claimed']['eligible'].update(excluded=True),lambda x:x['unmapped_claim']['eligible'].update(all_observed=3),lambda x:x.update(unmapped_policy='ignore'),lambda x:x.update(availability_stdout_sha256='0'*64),lambda x:x['availability_request']['ordinal_pairs'].reverse()]:
   y=copy.deepcopy(q);f(y);self.bad(y)
  self.bad(b'{"reason_groups":[],"reason_groups":[]}');self.bad(b' '* (3*1048576+4097))
 def test_three_valid_input_pin_gates(self):
  q=bind_contract(sample(),[(['synthetic_alpha'],cells(1,1,u=1))],unmapped=cells(1,0,i=1,j=1));deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),3)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b' '*(len(b)-len(code)));r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()

