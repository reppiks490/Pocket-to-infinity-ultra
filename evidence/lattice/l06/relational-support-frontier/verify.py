"""Fixed synthetic typed relational diagnostic to complete-case support frontier."""
import copy,hashlib,json,os,pathlib,subprocess,sys,tempfile,itertools
CHAIN='portable_lattice/l07/typed-chain/typed_chain.py'
FRONTIER='portable_lattice/l06/observed-frontier/observed_frontier.py'
MISSING='portable_lattice/l06/missingness.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def oracle(q):
 names=sorted(x['column'] for x in q['candidates']);cost={x['column']:x['cost'] for x in q['candidates']};strata=sorted(q['strata'],key=lambda x:x['stratum_id'])
 all_rows=[]
 for k in range(len(names)+1):
  for subset in itertools.combinations(names,k):
   s=[sum(all(c in row and row[c] is not None for c in q['required_columns']+list(subset)) for row in t['rows']) for t in strata]
   all_rows.append(dict(optional_columns=list(subset),optional_cost=sum(cost[c] for c in subset),complete_support=s))
 feasible=[x for x in all_rows if all(a>=b['minimum_complete'] for a,b in zip(x['complete_support'],strata))]
 def dominates(a,b,glob):
  if glob and len(a['optional_columns'])<len(b['optional_columns']):return False
  if not glob and len(a['optional_columns'])!=len(b['optional_columns']):return False
  return a['optional_cost']<=b['optional_cost'] and all(x>=y for x,y in zip(a['complete_support'],b['complete_support'])) and (a['optional_cost']<b['optional_cost'] or a['complete_support']!=b['complete_support'] or (glob and len(a['optional_columns'])>len(b['optional_columns'])))
 def nondominated(xs,glob):return [x for x in xs if not any(dominates(y,x,glob) for y in xs)]
 per=[dict(optional_count=k,feasible_subset_count=len(xs),subsets=nondominated(xs,False)) for k in range(len(names)+1) for xs in [[x for x in feasible if len(x['optional_columns'])==k]]]
 return all_rows,feasible,per,nondominated(feasible,True)
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 raw=(d/'synthetic.json').read_bytes();manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(raw)=='490a4eaa8edab0449b7829161aa88d648cd5091a83ccb1e5d0001cc6cde0f656' and sha(manifest)=='d0bddf252cf710c0de96dc71a3036d1166c169656e17f95756e4900720f5af21' and sha(pre)=='f45aa8ba1c5b38c43e232dc36923b859ea0f5be0b53a72e55b3589e1ba0438b5'
 pins=json.loads(manifest)['runtime'];held={}
 for x in pins:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob' if 'blob' in x else 'git_blob'];held[x['path']]=b
 assert len(held)==4
 exp=json.loads(pre)['expected'];ledger=[];env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
 with tempfile.TemporaryDirectory(prefix='lattice-chain-frontier-') as tmp:
  p=pathlib.Path(tmp)
  for n,b in held.items():
   f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  def actual(entry,q,stage):
   assert entry in (CHAIN,FRONTIER,MISSING);q=q if isinstance(q,bytes) else canon(q)
   z=subprocess.run([sys.executable,'-I','-B',str(p/entry)],cwd=p,env=env,input=q,capture_output=True,timeout=30);assert z.returncode==0 and not z.stderr,(stage,z.returncode,z.stderr)
   x=json.loads(z.stdout);ledger.append(dict(stage=stage,input_sha256=sha(q),stdout_sha256=sha(z.stdout),stdout_bytes=len(z.stdout)));return x
  tr=actual(CHAIN,raw,'actual typed relational chain')
  rows={'resolved':[],'unresolved':[]}
  for i,x in enumerate(tr['child_traces']):
   assert x['child_index']==i
   resolved=x['terminal_status']=='valid'
   row=dict(child_index=i,bridge_index=x['bridge_index'],terminal_parent_index=x['terminal_parent_index'],resolved=resolved)
   rows['resolved' if resolved else 'unresolved'].append(row)
  assert [len(rows[k]) for k in ('resolved','unresolved')]==exp['required_support']
  q=dict(required_columns=['child_index'],candidates=[dict(column='bridge_index',cost=1),dict(column='resolved',cost=0),dict(column='terminal_parent_index',cost=2)],strata=[dict(stratum_id=k,minimum_complete=1,rows=rows[k]) for k in ('resolved','unresolved')])
  results={}
  for label,x in (('literal',q),('drop_false',copy.deepcopy(q))):
   if label=='drop_false':
    for row in x['strata'][1]['rows']:assert row.pop('resolved') is False
   all_rows,feasible,per,glob=oracle(x)
   a=actual(FRONTIER,x,label+' actual frontier')
   assert a['evaluated_subset_count']==8 and a['required_feasible'] and a['required_complete_support']==exp['required_support'] and a['feasible_subset_count']==len(feasible)
   assert a['frontier_by_optional_count']==per and a['global_frontier']==glob
   assert all(a[k] is False for k in ('actual_selection_performed','imputation_performed','population_inference_verified'))
   columns=x['required_columns']+sorted(c['column'] for c in x['candidates'])
   combined=actual(MISSING,dict(rows=[row for s in x['strata'] for row in s['rows']],columns=columns),label+' actual missingness')
   assert a['upstream_combined_report_sha256']==sha(canon(combined))
   by={tuple(z['optional_columns']):z['complete_support'] for z in all_rows}
   assert by[('bridge_index',)]==exp['bridge_index_support'] and by[('terminal_parent_index',)]==exp['terminal_parent_index_support']
   assert by[('resolved',)]==exp['resolved_flag_support' if label=='literal' else 'false_dropped_flag_support']
   assert len(feasible)==exp['feasible_subsets' if label=='literal' else 'false_dropped_feasible_subsets']
   results[label]=dict(required_support=a['required_complete_support'],feasible_subsets=a['feasible_subset_count'],flag_support=by[('resolved',)],bridge_support=by[('bridge_index',)],terminal_support=by[('terminal_parent_index',)],global_frontier=glob)
  assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}==set(held)
  for n,b in held.items():assert (p/n).read_bytes()==b
 for n,b in held.items():assert (root/n).read_bytes()==b
 result=dict(schema='lattice.l06.relational-support-frontier.v1',runtime_files=4,source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),direct_receipts=ledger,results=results,pre_post_source_exact=True,new_functional_credit=0,scope='Fixed supplied synthetic typed-chain diagnosis partitioned by explicit terminal resolution. False observed vs absent contrast verified; eight exhaustive candidate subsets, direct oracle. No identity, population inference, automatic choice, raw rows output, host or deployment.')
 print(canon(result).decode('ascii'))
if __name__=='__main__':run()
