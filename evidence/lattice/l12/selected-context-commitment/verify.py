"""Fixed L12 selected panel context → L14 selected row commitment comparison."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
FIX=json.loads((HERE/'synthetic.json').read_text())
BAL='portable_lattice/l12/balanced/balanced_panel.py';ATTR='portable_lattice/l12/attrition.py'
TABLE='portable_lattice/l14/inert_table.py';RANGE='portable_lattice/l14/range-proof/range_proof.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(v):return json.dumps(v,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def check():
 assert len(PINS)==4 and set(x['path'] for x in PINS)=={BAL,ATTR,TABLE,RANGE}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(entry,q,label,expected=0):
  assert entry in (BAL,TABLE,RANGE)
  args=['-B','-s','-m','portable_lattice.l12.balanced.balanced_panel'] if entry==BAL else ['-I','-B',str(ROOT/entry)]
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=30)
  assert p.returncode==expected
  ledger.append({'stage':label,'entrypoint':entry,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout
   return None
  assert not p.stderr and cj(json.loads(p.stdout))+b'\n'==p.stdout
  return json.loads(p.stdout)
 produced={};projected={}
 for name,q in FIX.items():
  b=call(BAL,q,name+': actual selected panel')
  assert b['selected_waves']==PRE[name+'_selected']
  eligible=set.intersection(*[{x['id'] for x in q['records'] if x['wave']==w and x['eligible']} for w in q['selected_waves']])
  observed=set.intersection(*[{x['id'] for x in q['records'] if x['wave']==w and x['observed']} for w in q['selected_waves']])
  assert sorted(eligible)==sorted(observed)==['b']
  assert b['cohorts']['all_eligible_ids']==sorted(eligible) and b['cohorts']['balanced_observed_ids']==sorted(observed)
  assert b['fractions']['balanced_of_all_eligible']['ratio']==PRE['same_balanced_ratio']
  assert b['cohorts']['never_reported_ids']==['unreported']
  produced[name]=b
  # Explicit ordinal synthetic table and actual scope string. No raw IDs exported.
  headers=['ordinal','full_audit_sha256','selected_scope','eligible','observed','classification']
  rows=[[i,b['l12_full_audit_sha256'],cj(b['selected_waves']).decode(),r['all_eligible'],r['all_observed'],r['classification']] for i,r in enumerate(b['id_states'])]
  projected[name]={'headers':headers,'rows':rows}
 assert produced['full']['l12_full_audit_sha256']==produced['middle']['l12_full_audit_sha256']
 full=projected['full'];mid=projected['middle']
 def drop_scope(t):return {'headers':[x for i,x in enumerate(t['headers']) if i!=2],'rows':[[x for i,x in enumerate(r) if i!=2] for r in t['rows']]}
 assert cj(drop_scope(full))==cj(drop_scope(mid)) and cj(full)!=cj(mid)
 commits={};bundles={};lossy={}
 for name,t in projected.items():
  b=call(TABLE,{'operation':'encode','table':t},name+': bound inert encode')
  assert call(TABLE,dict(operation='decode',**b),name+': exact bound decode')==t
  bundles[name]=b;commits[name]=call(RANGE,{'operation':'commit','bundle':b},name+': bound root')
  b=call(TABLE,{'operation':'encode','table':drop_scope(t)},name+': lossy no-context encode')
  lossy[name]=call(RANGE,{'operation':'commit','bundle':b},name+': lossy root')['root_sha256']
 assert lossy['full']==lossy['middle']
 assert commits['full']['root_sha256']!=commits['middle']['root_sha256']
 start,end=PRE['selected_range'];assert full['rows'][start][3:5]==[True,True]
 f=call(RANGE,{'operation':'prove','bundle':bundles['full'],'start':start,'end':end},'actual full selected proof')
 lines={k:[x.split(',') for x in v['transport'][:-1].split('\n')] for k,v in bundles.items()}
 q=dict(operation='verify',proof=f,expected_root=commits['full']['root_sha256'],header_tokens=lines['full'][0],selected_rows=lines['full'][1+start:1+end])
 v=call(RANGE,q,'actual full selected row verify');assert v['verified'] is True and v['membership_rows']==1
 bad=copy.deepcopy(q);alt=lines['middle'][1+start:1+end];assert len(alt)==1
 assert bad['selected_rows'][0][:2]==alt[0][:2] and bad['selected_rows'][0][3:]==alt[0][3:] and bad['selected_rows'][0][2]!=alt[0][2]
 bad['selected_rows'][0][2]=alt[0][2]
 call(RANGE,bad,'substitute only different selected scope token',2)
 check()
 print(cj({'scope':'Fixed synthetic context membership only, not source authenticity, real participant state or observed population.','actual_stage_receipts':ledger,
  'full_source_audit_same':True,'same_cohorts_and_ratio':True,'cohort_count':1,'lossy_roots_equal':True,'lossy_root_sha256':lossy['full'],
  'context_bound_roots':{k:v['root_sha256'] for k,v in commits.items()},'context_bound_roots_distinct':True,'selected_membership_rows':1,
  'scope_substitution_refused':True,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
