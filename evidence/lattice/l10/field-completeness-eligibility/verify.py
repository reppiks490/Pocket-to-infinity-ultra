"""Fixed field-presence gate and coupled denominator contrast, synthetic only."""
from pathlib import Path
from itertools import product
from fractions import Fraction
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
FIX=json.loads((HERE/'synthetic.json').read_text())
L06='portable_lattice/l06/missingness.py'
L10='portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py'
METRICS={'eligible_complete','eligible_nonexcluded_recorded_response','invited_eligible_complete','invited_eligible_nonexcluded_recorded_response'}
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def check():
 assert set(p['path'] for p in PINS)=={L06,L10,'portable_lattice/l10/bounds/eligibility_bounds.py','portable_lattice/l10/survey_flow.py'} and len(PINS)==4
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes()
  assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check()
 receipts=[];results={};gate_digests={}
 def call(path,q,label,expected=0):
  assert path in (L06,L10)
  raw=cj(q);p=subprocess.run([sys.executable,'-I','-B',str(ROOT/path)],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected
  receipts.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout
   return None
  assert not p.stderr
  return json.loads(p.stdout)
 for name in ('shared','independent','known','missing_field','invalid_categorical'):
  q=FIX[name];rows=[r for w in q['waves'] for r in w['records']]
  cols=['id','eligibility','invited','response_status']
  gate=call(L06,{'rows':rows,'columns':cols},name+': field presence')
  assert gate['row_count']==2 and gate['columns']==cols
  gate_digests[name]=receipts[-1]['stdout_sha256']
  complete=sum(p['count'] for p in gate['patterns'] if p['states']==['OBSERVED']*4)
  independent_complete=sum(all(k in r and r[k] is not None for k in cols) for r in rows)
  assert complete==independent_complete
  if name=='missing_field':
   assert complete==PRE[name]['observed_rows']
   results[name]={'complete_rows':complete,'gate':'withheld','L10_invocations':0}
   continue
  assert complete==2
  if name=='invalid_categorical':
   call(L10,q,name+': invalid observed categorical text',PRE[name]['L10_exit'])
   results[name]={'complete_rows':complete,'gate':'passes_presence_only','L10_exit':2,'stdout_bytes':0}
   continue
  actual=call(L10,q,name+': unchanged literal survey input')
  assert actual['roster_count']==2 and actual['unreported_roster_counts']==[1,1]
  assert set(actual['metrics'])==METRICS
  # Independent literal eligibility assignments. Same ID is NOT automatic coupling.
  assignments=[(b,b) for b in [False,True]] if name=='shared' else list(product((False,True),repeat=2)) if name=='independent' else [(True,True)]
  before_undef=after_undef=both_undef=0;deltas=[]
  for a,b in assignments:
   den=(int(a),int(b));num=(int(a and rows[0]['invited'] and rows[0]['response_status']=='complete'),int(b and rows[1]['invited'] and rows[1]['response_status']=='complete'))
   before_undef+=not den[0];after_undef+=not den[1];both_undef+=not den[0] and not den[1]
   if all(den):deltas.append(Fraction(num[1],den[1])-Fraction(num[0],den[0]))
  oracle={'assignments':len(assignments),'defined':len(deltas),'undefined':len(assignments)-len(deltas),'before_undefined':before_undef,'after_undefined':after_undef,'both_undefined':both_undef}
  assert oracle==PRE[name] and actual['assignment_count']==oracle['assignments']
  assert deltas==[Fraction(-1)]
  for metric in actual['metrics'].values():
   assert metric['classification']=='guaranteed_less' and metric['conditional_on_both_positive_denominators']
   assert metric['minimum_delta']==metric['maximum_delta']==PRE['defined_delta']
   for key in ('defined','undefined','before_undefined','after_undefined','both_undefined'):
    assert metric[key+'_assignment_count']==oracle[key]
  results[name]={'complete_rows':complete,'gate':'passes_presence_only','actual_assignment_counts':oracle,'defined_delta':PRE['defined_delta'],'metrics_checked':sorted(METRICS)}
 assert len({gate_digests[n] for n in PRE['same_L06_receipt']})==1
 check()
 print(cj({'scope':'Fixed synthetic rows, exact hypothetical assignment counts only. No actual eligibility, implied likelihood, population rate, real trend or completeness inference.',
  'actual_stage_receipts':receipts,'case_results':results,'field_presence_receipt_sha256':gate_digests,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode('ascii'))
if __name__=='__main__':main()
