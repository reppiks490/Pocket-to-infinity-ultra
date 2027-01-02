"""Fixed actual panel-selected cohort to paired outcome denominator distinction."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,os,subprocess,sys,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text());PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected'];Q=json.loads((HERE/'synthetic.json').read_text())
L12='portable_lattice/l12/balanced/balanced_panel.py';A='portable_lattice/l06/observed-frontier/observed_frontier.py';H='portable_lattice/l06/paired-outcome-denominators/denominators.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==5 and {p['path'] for p in PINS}=={L12,A,H,'portable_lattice/l12/attrition.py','portable_lattice/l06/missingness.py'}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L12,A,H)
  args=['-B','-s','-m','portable_lattice.l12.balanced.balanced_panel'] if path==L12 else ['-I','-B',str(ROOT/path)]
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=30)
  assert p.returncode==expected,(label,p.returncode,p.stderr)
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout and p.stderr
   return None
  assert not p.stderr
  return json.loads(p.stdout)
 receipts={};requests={}
 analyses=[{'analysis_id':'left','outcome_column':'left_y','optional_columns':['a']},{'analysis_id':'right','outcome_column':'right_y','optional_columns':['b']}]
 for name in ('early','late'):
  waves=Q['selected_contexts'][name];q={k:Q[k] for k in ('roster','waves','records')};q['selected_waves']=waves
  s=call(L12,q,name+': actual panel selection');assert s['selected_waves']==waves
  # Direct independent roster intersection of supplied observed+eligible records.
  sets=[{r['id'] for r in Q['records'] if r['wave']==w and r['eligible'] and r['observed']} for w in waves]
  ids=sorted(set.intersection(*sets));assert ids==s['cohorts']['balanced_observed_ids']==PRE[name]['selected']
  assert s['counts']['all_observed']==s['counts']['all_eligible']==len(ids)==PRE['balanced_count']
  assert s['cohorts']['never_reported_ids']==['unreported']
  # Explicit selection projection of existing synthetic outcomes, not an inferred join.
  rows=[Q['outcomes'][i] for i in ids]
  f={'required_columns':['left_y','right_y'],'candidates':[{'column':'a','cost':1},{'column':'b','cost':1}],'strata':[{'stratum_id':'selected','minimum_complete':0,'rows':rows}]}
  a=call(A,f,name+': actual projected frontier');pin=ledger[-1]['stdout_sha256']
  req={'frontier_request':f,'frontier_stdout_sha256':pin,'analyses':analyses};requests[name]=req
  h=call(H,req,name+': actual paired outcome denominator');r=h['strata'][0]
  assert h['frontier_stdout_sha256']==pin and h['snapshot_sha256']==sha(cj(f))
  diff=Fraction(sum(z['right_y'] is True for z in rows)-sum(z['left_y'] is True for z in rows),len(rows))
  assert str(diff)==PRE[name]['delta']==r['common_rate_difference_right_minus_left']==r['own_rate_difference_right_minus_left']
  assert r['common_direction']==PRE[name]['direction'] and r['membership']['both']==PRE['common_count']
  assert r['membership']=={'both':len(ids),'left_only':0,'right_only':0,'neither':0}
  receipts[name]={'panel_full_audit_sha256':s['l12_full_audit_sha256'],'selected_scope_sha256':sha(cj({'waves':waves,'ids':ids})),'selected_ids':ids,'balanced_count':len(ids),'frontier_stdout_sha256':pin,'actual_outcome_snapshot_sha256':h['snapshot_sha256'],'actual_outcome_receipt_sha256':ledger[-1]['stdout_sha256'],'actual_common_delta':str(diff),'actual_common_direction':r['common_direction']}
 x,y=receipts['early'],receipts['late']
 assert x['panel_full_audit_sha256']==y['panel_full_audit_sha256'] and x['frontier_stdout_sha256']==y['frontier_stdout_sha256']
 assert x['selected_scope_sha256']!=y['selected_scope_sha256'] and x['actual_outcome_snapshot_sha256']!=y['actual_outcome_snapshot_sha256']
 bad=copy.deepcopy(requests['late']);bad['frontier_stdout_sha256']='0'*64;call(H,bad,'invalid frontier pin refusal',2)
 check()
 print(cj({'scope':'Caller-selected synthetic panel and supplied Boolean outcomes, no population inference, causal trend, imputation or real data.','actual_stage_receipts':ledger,'cohorts':receipts,'same_full_panel_audit':True,'same_frontier_receipt':True,'same_denominator':True,'opposite_common_outcome_difference':True,'actual_snapshot_differs':True,'pre_post_source_exact':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
