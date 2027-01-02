"""Fixed synthetic nested occurrence → typed relationship diagnostic."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text());PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected'];Q=json.loads((HERE/'synthetic.json').read_text())
L15='portable_lattice/l15/parent-context/parent_context.py';L07='portable_lattice/l07/foreign_key_audit.py';NEST='portable_lattice/l15/nested_shape.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def check():
 assert len(PINS)==3 and {p['path'] for p in PINS}=={L15,L07,NEST}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink();b=f.read_bytes()
  assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(entry,q,label,exit_code=0):
  assert entry in (L15,L07)
  raw=cj(q);p=subprocess.run([sys.executable,'-I','-B',str(ROOT/entry)],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==exit_code
  ledger.append({'stage':label,'entrypoint':entry,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if exit_code:
   assert not p.stdout
   return None
  assert not p.stderr
  return json.loads(p.stdout)
 shape=call(L15,Q['shape'],'actual nested parent qualifier')
 def fk(rows):return {'parents':Q['catalog'],'children':rows,'parent_keys':['id','group'],'child_keys':['key','category']}
 def typed(v):return (type(v).__name__,v.hex() if type(v) is float else v)
 def direct(rows):
  result=[]
  for r in rows:
   if not all(k in r for k in ('key','category')):result.append(('absent',[]));continue
   hits=[i for i,p in enumerate(Q['catalog']) if (typed(p['id']),typed(p['group']))==(typed(r['key']),typed(r['category']))]
   result.append(('valid' if len(hits)==1 else 'ambiguous' if hits else 'orphan',hits))
  return result
 contrast_digests={};results={}
 for side in ('before','after'):
  rows=[x for d in Q['shape'][side] for x in d['items'] if type(x) is dict]
  ss=shape[side];assert ss['counts']['eligible_parent_occurrences']==PRE['parent_count_each']==len(rows)
  both=sum(all(k in p and p[k] is not None for k in ('key','category')) for p in rows)
  assert ss['co_occurrence']['both_nonnull']==both==PRE[side]['both_nonnull']
  assert ss['counts']['parents_with_violation']==PRE[side]['parents_with_violation']
  exact=call(L07,fk(rows),side+': literal object-occurrence FK audit')
  expected=direct(rows);assert [r['status'] for r in exact['children']]==[s for s,_ in expected]
  for item,(status,hits) in zip(exact['children'],expected):
   if status=='valid':assert item['parent_index']==hits[0]==PRE['valid_parent_index']
  co=exact['counts']['children'];assert co['valid']==PRE[side]['actual_fk_valid'] and co['absent']==PRE[side]['actual_fk_absent']
  # Deliberately lossy counterexample: assemble one record from unique
  # document-level field witnesses, NOT a legitimate occurrence/relationship.
  collapsed=[]
  for d in Q['shape'][side]:
   r={}
   for parent in d['items']:
    for k in ('key','category'):
     if k in parent:
      assert k not in r
      r[k]=parent[k]
   collapsed.append(r)
  wrong=call(L07,fk(collapsed),side+': deliberate lossy composite-key contrast')
  assert wrong['counts']['children']['valid']==PRE['lossy_actual_fk_valid_each'] and wrong['children'][0]['parent_index']==0
  contrast_digests[side]=ledger[-1]['stdout_sha256']
  results[side]={'actual_same_parent_nonnull':both,'actual_parent_violations':ss['counts']['parents_with_violation'],'actual_occurrence_fk_counts':co,
                 'independent_typed_occurrence_matches':[{'status':s,'indices':i} for s,i in expected],
                 'lossy_document_fk_valid':wrong['counts']['children']['valid']}
 assert contrast_digests['before']==contrast_digests['after']
 bad=fk(Q['shape']['after'][0]['items']);bad['child_keys']=['key','key']
 call(L07,bad,'duplicate key declaration refusal',2)
 check();print(cj({'scope':'Fixed supplied synthetic nested occurrence vs deliberate lossy composite projection. No actual join, relationship creation or identity.',
  'case_results':results,'lossy_fk_receipt_identical':True,'lossy_fk_receipt_digests':contrast_digests,'actual_stage_receipts':ledger,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
