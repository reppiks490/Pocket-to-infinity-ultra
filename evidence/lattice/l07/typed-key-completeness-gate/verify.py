"""Fixed synthetic L06 presence gate → L07 exact typed impact."""
from pathlib import Path
from collections import Counter
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L06='portable_lattice/l06/missingness.py';L07='portable_lattice/l07/impact/impact_audit.py';FK='portable_lattice/l07/foreign_key_audit.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(v):return json.dumps(v,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def check():
 assert len(PINS)==3 and {x['path'] for x in PINS}=={L06,L07,FK}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();receipts=[]
 def call(path,q,label,exit_code=0):
  assert path in (L06,L07)
  args=['-I','-B',str(ROOT/L06)] if path==L06 else ['-B','-s','-m','portable_lattice.l07.impact.impact_audit']
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==exit_code and not p.stderr
  receipts.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stdout_bytes':len(p.stdout),'stderr_sha256':sha(p.stderr),'exit':p.returncode})
  return json.loads(p.stdout)
 presence={}
 for label,key,columns in [('before','parents_before',Q['parent_keys']),('after','parents_after',Q['parent_keys']),('child','children',Q['child_keys'])]:
  v=call(L06,{'rows':Q[key],'columns':columns},label+' required field presence')
  assert v['row_count']==4 and v['patterns']==[{'states':['OBSERVED','OBSERVED'],'count':4}]
  presence[label]=receipts[-1]['stdout_sha256']
 assert presence['before']==presence['after']
 # Gate verifies required fields present, not relational correctness.
 baseline=dict(Q,parents_after=Q['parents_before'])
 control=call(L07,baseline,'complete identical parent control')
 impact=call(L07,Q,'complete type-collision parent snapshot')
 def typ(v):
  if type(v) is float:return ('binary64',v.hex())
  return (type(v).__name__,v)
 def classify(parents):
  labels=[];matches=[]
  for ch in Q['children']:
   target=tuple(typ(ch[k]) for k in Q['child_keys'])
   hits=[i for i,p in enumerate(parents) if tuple(typ(p[k]) for k in Q['parent_keys'])==target]
   labels.append('valid' if len(hits)==1 else 'orphan' if not hits else 'ambiguous');matches.append(hits)
  return labels,matches
 old,oldhits=classify(Q['parents_before']);new,newhits=classify(Q['parents_after'])
 assert old==['valid']*4 and new==['orphan','ambiguous','valid','valid']
 assert control['matrix']['valid']['valid']==PRE['control']['valid_to_valid'] and control['counts']['changed']==0
 counts=Counter(zip(old,new))
 for a,row in impact['matrix'].items():
  for b,n in row.items():assert n==counts[a,b]
 assert impact['matrix']['valid']['valid']==PRE['collision']['valid_to_valid']
 assert impact['indices']['valid']['orphan']==[PRE['collision']['orphan_child_index']]
 assert impact['indices']['valid']['ambiguous']==[PRE['collision']['ambiguous_child_index']]
 assert impact['indices']['valid']['valid']==PRE['collision']['surviving_child_indices']
 assert impact['counts']['changed']==PRE['collision']['changed']
 assert [r['status'] for r in impact['after']['receipt']['children']]==new
 # Required fields present, but duplicate declaration invalid. B fixed error on stdout.
 bad=dict(Q,parent_keys=['key','key'])
 err=call(L07,bad,'repeated declared key refusal',PRE['malformed_declaration']['exit'])
 assert err=={'error':PRE['malformed_declaration']['stdout_error']}
 check()
 print(cj({'scope':'Fixed synthetic composite keys; field observation separate from typed identity; no join, edit, actual identity or external validity.',
  'presence_digest':presence,'control':control['counts'],'actual_collision_matrix':impact['matrix'],'actual_changed_indices':impact['changed_indices'],
  'independent_match_indices_before':oldhits,'independent_match_indices_after':newhits,'oracle_status_before':old,'oracle_status_after':new,
  'actual_stage_receipts':receipts,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
