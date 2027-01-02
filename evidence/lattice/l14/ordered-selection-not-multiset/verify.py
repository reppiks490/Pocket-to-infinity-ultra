"""Fixed actual multiset delta versus ordered selected-table commitment."""
from pathlib import Path
from collections import Counter
import hashlib,json,os,subprocess,sys,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L02='portable_lattice/l02/multiset_delta.py'
L14='portable_lattice/l14/inert_table.py'
R='portable_lattice/l14/range-proof/range_proof.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==3 and {x['path'] for x in PINS}=={L02,L14,R}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L02,L14,R)
  raw=cj(q);p=subprocess.run([sys.executable,'-I','-B',str(ROOT/path)],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected,(label,p.returncode,p.stderr)
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout and p.stderr
   return None
  assert not p.stderr
  return json.loads(p.stdout)
 b,a=Q['before'],Q['after'];h=Q['headers'];s,t=Q['start'],Q['end']
 assert Counter(cj(q) for q in b)==Counter(cj(q) for q in a) and cj(b)!=cj(a) and cj(b[s:t])!=cj(a[s:t])
 records=lambda rows:[dict(zip(h,z)) for z in rows]
 delta=call(L02,{'key_fields':['id'],'before':records(b),'after':records(a)},'actual keyed multiset')
 assert all(delta[k]==PRE[k] for k in ('unchanged_rows','removed_rows','added_rows','duplicate_key_groups'))
 requests={};roots={};selected={}
 for name,rows in [('before',b),('after',a)]:
  bundle=call(L14,{'operation':'encode','table':{'headers':h,'rows':rows}},name+': actual inert table')
  commit=call(R,{'operation':'commit','bundle':bundle},name+': actual ordered root')
  proof=call(R,{'operation':'prove','bundle':bundle,'start':s,'end':t},name+': actual selected proof')
  tokens=[line.split(',') for line in bundle['transport'].splitlines()]
  req={'operation':'verify','proof':proof,'expected_root':commit['root_sha256'],'header_tokens':tokens[0],'selected_rows':tokens[1+s:1+t]}
  verify=call(R,req,name+': actual fixed caller-root verification')
  assert verify['verified'] and verify['membership_rows']==PRE['selected_rows']
  requests[name]=req;roots[name]=commit['root_sha256'];selected[name]=sha(cj(req['selected_rows']))
 assert roots['before']!=roots['after'] and selected['before']!=selected['after']
 wrong=copy.deepcopy(requests['after']);wrong['expected_root']=roots['before'];call(R,wrong,'wrong ordered root refusal',2)
 wrong=copy.deepcopy(requests['after']);wrong['selected_rows']=requests['before']['selected_rows'];call(R,wrong,'old ordered selection refusal',2)
 check()
 print(cj({'scope':'Supplied synthetic records only. Exact keyed multiset identity is not ordered positional membership. No authentication, actual raw data, deployment or host claim.','counter_oracle':{'same_typed_row_multiset':True,'same_order':False,'same_selected_rows':False},'actual_delta':{k:delta[k] for k in ('unchanged_rows','removed_rows','added_rows','duplicate_key_groups')},'roots':roots,'selected_token_digests':selected,'actual_stage_receipts':ledger,'source_exact_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
