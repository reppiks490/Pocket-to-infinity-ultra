"""Fixed typed reparenting through chain, reverse-degree contract and declared row lineage."""
from pathlib import Path
from collections import Counter
import hashlib,json,os,subprocess,sys,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text());PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected'];Q=json.loads((HERE/'synthetic.json').read_text())
C='portable_lattice/l07/typed-chain/typed_chain.py';I='portable_lattice/l07/impact/impact_audit.py';R='portable_lattice/l07/reverse-cardinality-contract/reverse_contract.py';G='portable_lattice/l17/graph-delta/graph_delta.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==6 and {p['path'] for p in PINS}=={C,I,R,G,'portable_lattice/l07/foreign_key_audit.py','portable_lattice/l17/provenance_dag.py'}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (C,I,R,G)
  args=['-B','-s','-m','portable_lattice.l07.impact.impact_audit'] if path==I else ['-I','-B',str(ROOT/path)]
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=60)
  assert p.returncode==expected,(label,p.returncode,p.stderr)
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout and p.stderr
   return None
  assert not p.stderr
  return json.loads(p.stdout)
 receipts={};graphs={};requests={};projections={}
 keys={k:Q[k] for k in ('child_keys','bridge_keys','bridge_parent_keys','parent_keys')}
 for name in ('before','after'):
  q={**keys,'children':Q[name],'bridges':Q['bridges'],'parents':Q['parents']}
  c=call(C,q,name+': actual typed chain');assert c['counts']['terminal_resolved']==PRE['resolved'] and c['counts']['terminal_unresolved']==0
  # Strict typed direct row identity from supplied exact keys.
  def ident(v):return type(v).__name__,v
  lookup={ident(b['b']):i for i,b in enumerate(q['bridges'])}
  direct=[lookup[ident(x['c'])] for x in q['children']]
  assert [x['bridge_index'] for x in c['child_traces']]==direct
  projection=[[x['child_index'],x['terminal_status'],x['terminal_parent_index']] for x in c['child_traces']]
  assert all(x[1:] == ['valid',0] for x in projection)
  projections[name]=sha(cj(projection))
  idx=PRE['changed_child'];t=c['child_traces'][idx];assert t['bridge_index']==PRE[name+'_bridge_index']
  impact={'child_keys':['c'],'parent_keys':['b'],'children':q['children'],'parents_before':q['bridges'],'parents_after':q['bridges']}
  b=call(I,impact,name+': actual impact on bridge keys');pin=ledger[-1]['stdout_sha256']
  assert b['matrix']['valid']['valid']==4
  req={'impact_request':impact,'impact_stdout_sha256':pin,'min_observed_valid_references':2,'max_observed_valid_references':2};requests[name]=req
  a=call(R,req,name+': actual reverse bridge degree contract')
  count=Counter(direct);hist=dict(Counter(str(count[i]) for i in range(len(q['bridges']))))
  assert hist==PRE[name+'_degree_histogram']==a['after']['degree_histogram']
  assert a['before']==a['after'] and a['after']['contract_counts']['within']==PRE[name+'_contract_satisfied']
  bridge=['bridge-false','bridge-zero'][t['bridge_index']]
  # Fixed row-level declared provenance from exact actual child trace, not inferred execution.
  values={'child-row':q['children'][idx],'bridge-false':q['bridges'][0],'bridge-zero':q['bridges'][1],'terminal':q['parents'][0],'key-spec':keys,'selected-child-trace':t,'selected-terminal-projection':projection[idx]}
  graph={'datasets':[{'dataset_id':k,'kind':'generated' if k.startswith('selected-') else 'external','sha256':sha(cj(v))} for k,v in values.items()],'steps':[{'step_id':'trace-declared-child','inputs':['child-row',bridge,'terminal','key-spec'],'outputs':['selected-child-trace']},{'step_id':'project-declared-terminal','inputs':['selected-child-trace'],'outputs':['selected-terminal-projection']}]}
  graphs[name]=graph;receipts[name]={'actual_reference_degree_histogram':hist,'actual_contract_counts':a['after']['contract_counts'],'actual_qualification':a['after']['qualification'],'selected_bridge':bridge,'terminal_projection_sha256':projections[name]}
 assert projections['before']==projections['after']
 q={'before':graphs['before'],'after':graphs['after'],'targets':[{'type':'dataset','id':'selected-terminal-projection'}]}
 g=call(G,q,'actual declared selected-child lineage delta');assert g['graphs_valid']
 t=g['targets'][0];assert t['ancestors_added']==[{'type':'dataset','id':x} for x in PRE['ancestry_added']] and t['ancestors_removed']==[{'type':'dataset','id':x} for x in PRE['ancestry_removed']]
 assert len(g['edges']['added'])==len(g['edges']['removed'])==1
 assert [x['dataset_id'] for x in g['dataset_changes']]==['child-row','selected-child-trace']
 bad=copy.deepcopy(requests['after']);bad['impact_stdout_sha256']=requests['before']['impact_stdout_sha256'];call(R,bad,'wrong actual impact receipt refusal',2)
 check()
 print(cj({'scope':'Supplied synthetic typed relation and explicitly declared selected-child graph, not payload mutation, inferred identity, actual graph execution or source truth.','actual_stage_receipts':ledger,'results':receipts,'same_terminal_projection':True,'actual_changed_ancestry':{'added':t['ancestors_added'],'removed':t['ancestors_removed']},'pre_post_source_exact':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
