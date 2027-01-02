"""Fixed synthetic eligibility-model receipt to declared lineage comparison."""
from pathlib import Path
from fractions import Fraction
from itertools import product
import copy,hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L10='portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py'
L17='portable_lattice/l17/graph-delta/graph_delta.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==5 and {p['path'] for p in PINS}=={L10,L17,'portable_lattice/l10/survey_flow.py','portable_lattice/l10/bounds/eligibility_bounds.py','portable_lattice/l17/provenance_dag.py'}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L10,L17)
  raw=cj(q);p=subprocess.run([sys.executable,'-I','-B',str(ROOT/path)],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected,(label,p.returncode,p.stderr)
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout and p.stderr
   return None
  assert not p.stderr and cj(json.loads(p.stdout))+b'\n'==p.stdout
  return json.loads(p.stdout)
 results={};actuals={};graphs={}
 for name in ('linked','independent'):
  q=Q[name];a=call(L10,q,name+': actual eligibility bounds');actuals[name]=a
  bits=[(False,False),(True,True)] if name=='linked' else list(product((False,True),repeat=2))
  deltas=[]
  for bit in bits:
   rates=[]
   for w,allowed in zip(q['waves'],bit):
    rows=[z for z in w['records'] if z['eligibility']=='eligible' or z['eligibility']=='unknown' and allowed]
    assert rows and all(z['invited'] for z in rows)
    rates.append(Fraction(sum(z['response_status']=='complete' for z in rows),len(rows)))
   deltas.append(rates[1]-rates[0])
  expected=PRE[name]
  assert [str(min(deltas)),str(max(deltas))]==expected['interval']
  assert a['assignment_count']==len(bits)==expected['assignments']
  assert len(a['metrics'])==4
  for m in a['metrics'].values():
   assert m['defined_assignment_count']==len(bits) and m['undefined_assignment_count']==0
   assert m['classification']==expected['classification']
   assert [str(Fraction(m[k]['numerator'],m[k]['denominator'])) for k in ('minimum_delta','maximum_delta')]==expected['interval']
  data={k:q[k] for k in ('roster_ids','waves')}
  model={'shared_unknown_ids':q['shared_unknown_ids'],'other_unknowns':'independent_by_assumption'}
  digests={'supplied-records':sha(cj(data)),'model-assumption':sha(cj(model)),'bound-receipt':ledger[-1]['stdout_sha256']}
  graphs[name]={'datasets':[{'dataset_id':k,'kind':'generated' if k=='bound-receipt' else 'external','sha256':v} for k,v in digests.items()],'steps':[{'step_id':'compute-conditional-bounds','inputs':['supplied-records','model-assumption'],'outputs':['bound-receipt']}]}
  results[name]={'digests':digests,'classification':expected['classification'],'interval':expected['interval'],'oracle_deltas':[str(x) for x in deltas],'assignment_count':len(bits)}
 assert all(actuals['linked']['metrics'][k]['independent_envelope']==actuals['independent']['metrics'][k]['independent_envelope'] for k in actuals['linked']['metrics'])
 assert results['linked']['digests']['supplied-records']==results['independent']['digests']['supplied-records']
 assert results['linked']['digests']['model-assumption']!=results['independent']['digests']['model-assumption']
 assert results['linked']['digests']['bound-receipt']!=results['independent']['digests']['bound-receipt']
 q={'before':graphs['independent'],'after':graphs['linked'],'targets':[{'type':'dataset','id':'bound-receipt'}]}
 d=call(L17,q,'actual declared model-and-receipt graph delta')
 changed=[x['dataset_id'] for x in d['dataset_changes']]
 assert d['graphs_valid'] and changed==PRE['changed_dataset_ids']
 assert all(x['digest_changed'] and not x['kind_changed'] and not x['producer_changed'] for x in d['dataset_changes'])
 assert d['nodes']['added']==d['nodes']['removed']==d['edges']['added']==d['edges']['removed']==d['step_changes']==[]
 t=d['targets'][0];assert t['ancestors_added']==t['ancestors_removed']==t['common_ancestor_path_changes']==[] and t['before']==t['after']
 assert d['before_claims_sha256']!=d['after_claims_sha256']
 bad=dict(Q['linked'],shared_unknown_ids=['a']);call(L10,bad,'known eligibility cannot be coupled',2)
 bad=copy.deepcopy(q);bad['after']['steps'][0]['inputs'][1]='undeclared-model';call(L17,bad,'undeclared model input refusal',2)
 check()
 print(cj({'scope':'Fixed synthetic input only; explicitly declared model, actual bound receipt, declared graph metadata. No observed trend, source truth or execution inference.','results':results,'actual_stage_receipts':ledger,'graph_comparison':{'changed_dataset_ids':changed,'same_edges':True,'same_ancestry':True,'same_supplied_records':True,'same_marginal_envelopes':True},'pre_post_source_exact':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
