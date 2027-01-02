"""Fixed synthetic parent-level and document-level presence/observation comparison."""
from pathlib import Path
from collections import Counter
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L15='portable_lattice/l15/parent-context/parent_context.py';NEST='portable_lattice/l15/nested_shape.py';L06='portable_lattice/l06/missingness.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert {p['path'] for p in PINS}=={L15,NEST,L06} and len(PINS)==3
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L15,L06)
  raw=cj(q);p=subprocess.run([sys.executable,'-I','-B',str(ROOT/path)],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout
   return None
  assert not p.stderr;return json.loads(p.stdout)
 shape=call(L15,Q,'actual parent-context before/after')
 assert shape['parent_path']==Q['parent_path'] and shape['co_occurrence_keys']==['a','b']
 parent_reports={};doc_digests={};comparison={}
 for side in ('before','after'):
  docs=Q[side]
  parents=[x for d in docs for x in d['items'] if type(x) is dict]
  report=shape[side];cnt=report['counts']
  assert cnt['documents']==PRE['documents_each'] and cnt['eligible_parent_occurrences']==len(parents)==PRE['eligible_parent_occurrences_each']
  assert cnt['null_parent_occurrences']==PRE['null_parent_occurrences_each'] and cnt['documents_with_eligible_parent']==PRE['documents_with_eligible_parent_each']
  assert all(report['conservation'].values())
  # Actual L06 receives literal eligible object parent rows only.
  v=call(L06,{'rows':parents,'columns':['a','b']},side+': actual parent-level observation')
  parent_reports[side]=v
  direct=Counter(('MISSING' if 'a' not in p else 'NULL' if p['a'] is None else 'OBSERVED',
                  'MISSING' if 'b' not in p else 'NULL' if p['b'] is None else 'OBSERVED') for p in parents)
  states=v['pairs'][0]['states']
  assert all(states[x][y]==direct[x,y] for x in states for y in states[x])
  both_present=sum(n for (x,y),n in direct.items() if x!='MISSING' and y!='MISSING')
  both_nonnull=direct['OBSERVED','OBSERVED']
  assert both_present==report['co_occurrence']['both_present']==PRE[side]['both_present']
  assert both_nonnull==report['co_occurrence']['both_nonnull']==PRE[side]['both_nonnull']
  for cc,m in zip(report['children'],v['column_counts']):
   assert cc['key']==m['column'] and [cc['absent'],cc['null'],cc['nonnull']]==[m['absent'],m['null'],m['observed']]
  # Deliberate document-level ANY projection: booleans indicate existence of
  # a non-null witness only, never raw value or same-parent relationship.
  document_rows=[{k:True for k in ('a','b') if any(type(p) is dict and k in p and p[k] is not None for p in d['items'])} for d in docs]
  doc=call(L06,{'rows':document_rows,'columns':['a','b']},side+': actual document-level OR observation')
  doc_digests[side]=ledger[-1]['stdout_sha256']
  assert doc['row_count']==2 and doc['pairs'][0]['both_observed']==PRE['document_both_observed_each']
  comparison[side]={'eligible_parent_count':len(parents),'document_count':len(docs),'actual_parent_both_present':both_present,'actual_parent_both_nonnull':both_nonnull,'actual_document_both_observed':doc['pairs'][0]['both_observed']}
 assert parent_reports['before']['column_counts']==parent_reports['after']['column_counts']
 assert doc_digests['before']==doc_digests['after']
 wrong=dict(Q,co_occurrence=['a','a']);call(L15,wrong,'duplicate declared co-occurrence pair refusal',2)
 check()
 print(cj({'scope':'Fixed supplied synthetic documents only. Document-level observation is not same-parent co-occurrence. No raw values, inferred array identity, external completeness, actual selection or adoption.',
             'parent_marginals_identical':True,'document_receipts_identical':True,'document_receipt_digests':doc_digests,'comparison':comparison,'actual_stage_receipts':ledger,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
