import json,math
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
def checks(v,w):
 if isinstance(w,dict):
  for k,x in w.items():checks(v[k],x)
 elif isinstance(w,list):
  assert len(v)==len(w)
  for a,b in zip(v,w):checks(a,b)
 elif type(w)is float:assert math.isclose(v,w,rel_tol=1e-9)
 else:assert v==w,(v,w)
prior=json.load(open('benchmarks/p05w10-concept-holdout.json'))[-5:];cases=[]
def add(id,prompt,route,args,expect):cases.append(dict(id=id,prompt=prompt,route=route,arguments=args,expect=expect))
add('N01','Which part of these two labels is shared?','text.common_substring',{'left':'orange tree','right':'green tree'},{'text':' tree','length':5})
add('N02','Make a table of values across these fields for downstream use','data.columnarize',{'rows':[{'a':1,'b':None},{'b':2}],'columns':['a','b']},{'row_count':2,'columns':[{'name':'a','values':[1,None],'missing_indices':[1]},{'name':'b','values':[None,2],'missing_indices':[]}]})
add('N03','Pair these event readings with earlier context','data.asof_lookup',{'left':[{'g':'x','t':7}],'right':[{'g':'x','t':5},{'g':'x','t':9}],'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':3},{'matches':[{'left_index':0,'right_index':0,'distance':2}],'matched':1})
add('N04','How long before this project is done using these tasks?','graph.critical_path',{'durations':[4,2,5],'edges':[[0,1],[0,2]]},{'duration':9,'path':[0,2]})
add('N05','Choose allocations that minimize the worst individual effort','optimize.bottleneck_assignment',{'costs':[[1,7],[5,2]]},{'bottleneck':2,'assignment':[[0,0],[1,1]]})
ex=json.load(open('galaxy/examples.json'));add('N06','Does this example fit the interface?','dev.openapi_request_validate',ex['dev.openapi_request_validate'],{'valid':True,'operation_id':'getItem','request_dispatched':False})
add('N07','What did these two sets of results have in common?','research.query_overlap',ex['research.query_overlap'],{'intersection':['doi:10.1000/demo1'],'jaccard':{'numerator':1,'denominator':2}})
add('N08','Check this old versus new interface contract','dev.openapi_contract_diff',ex['dev.openapi_contract_diff'],{'review_required':False,'compatibility_proven':False})
rows=[]
for c in prior+cases:
 args=c['arguments'];base=recommendation(e,c['prompt'],{'route_arguments':args});fallback=recommendation(e,c['prompt'],{'route_arguments':args,'discover_by_schema':True,'limit':8})
 assert fallback['attempted'] is False
 recovered=any(x['route']==c['route'] for x in fallback['candidates']) if fallback['status']=='SCHEMA_CANDIDATES_NEED_SELECTION' else False
 direct=fallback['status']=='MATCH_READY' and fallback['selected']==c['route']
 if fallback['status']=='SCHEMA_CANDIDATES_NEED_SELECTION':assert fallback['selected'] is None and all(x['explicit_selector']=='route:'+x['route'] for x in fallback['candidates'])
 chosen=recommendation(e,'route:'+c['route'],{'route_arguments':args});assert chosen['selected']==c['route'] and chosen['attempted'] is False
 result=e.run(c['route'],args,'execute');assert result['status']=='EXECUTED';checks(result['result'],c['expect'])
 rows.append({'case':c,'baseline':base,'fallback':fallback,'candidate_recovered':recovered,'direct_match':direct,'explicit_result':result})
controls=[
 ('Whatever fits',{'route_arguments':{},'discover_by_schema':True},'SCHEMA_DISCOVERY_NEEDS_INPUT'),
 ('Whatever fits',{'route_arguments':{'value':{'$ref':'a','path':'/x'}},'discover_by_schema':True},'SCHEMA_DISCOVERY_NEEDS_INPUT'),
 ('Whatever fits',{'route_arguments':{'repo':'octocat/Hello-World'},'discover_by_schema':True},'SCHEMA_NO_VALIDATED_CANDIDATES'),
 ('Whatever fits',{'route_arguments':{'paths':[2]},'discover_by_schema':True},'SCHEMA_NO_VALIDATED_CANDIDATES'),
 ('Whatever fits',{'route_arguments':{'nodes':3,'edges':[[0,1]]},'discover_by_schema':True},'SCHEMA_DISCOVERY_TOO_BROAD'),
 ('Whatever fits',{'route_arguments':{'values':[1,2,3]},'discover_by_schema':True,'limit':2},'SCHEMA_CANDIDATES_NEED_SELECTION'),
 ('Check Windows filename conflicts in bundle then count words and characters',{'route_arguments':{'paths':['a/b']},'discover_by_schema':True},'AMBIGUOUS'),
 ('Do not check these paths',{'route_arguments':{'paths':['a/b']},'discover_by_schema':True},'AMBIGUOUS'),
 ('Send an email',{'route_arguments':{'paths':['a/b']},'discover_by_schema':True},'OUT_OF_SCOPE'),
 ('catalog:skill:Serena',{'route_arguments':{'paths':['a/b']},'discover_by_schema':True},'REFUSED'),
 ('route:math.summary',{'route_arguments':{'values':[1,2]},'discover_by_schema':True},'REFUSED'),
 ('Whatever fits',{'route_arguments':{'values':[1,2]},'discover_by_schema':True,'resolve_by_schema':True},'REFUSED'),
 ('Whatever fits',{'discover_by_schema':True},'REFUSED'),
 ('Whatever fits',{'route_arguments':{'api_key':'inert'},'discover_by_schema':True},'REFUSED'),
 ('Public GitHub repository metadata',{'route_arguments':{'repo':'octocat/Hello-World'},'discover_by_schema':True},'PUBLIC_READ_NOT_SELECTED')]
ctr=[]
for q,o,want in controls:
 r=recommendation(e,q,o);assert r['status']==want,(q,r['status'],want);assert r.get('selected') is None and r['attempted'] is False
 if want=='SCHEMA_DISCOVERY_TOO_BROAD':assert r['schema_discovery']['plan_validations']==0
 if q=='Whatever fits' and o.get('limit')==2:assert r['schema_discovery']['truncated'] and len(r['candidates'])==2
 ctr.append([q,o,want,r])
byid={x['case']['id']:x for x in rows};work=[]
for cid,step2,expect in [('D38',{'id':'inspect','route':'data.json_pointer','arguments':{'value':{'$ref':'artifact','path':'/document'},'pointer':'/info/title'}},{'value':'Products'}),('D39',{'id':'inspect','route':'data.csv_parse','arguments':{'text':{'$ref':'artifact','path':'/text'}}},{'columns':['sku','amount'],'rows':[{'sku':'P','amount':'5'}]})]:
 row=byid[cid];assert row['candidate_recovered'];c=row['case'];steps=[{'id':'artifact','route':c['route'],'arguments':c['arguments']},step2]
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED';checks(r['steps'][-1]['receipt']['result'],expect);work.append({'id':cid,'steps':steps,'expected':expect,'receipt':r})
report={'rows':rows,'controls':ctr,'workflows':work,'summary':{'previous_held_candidates':sum(x['candidate_recovered'] for x in rows[:5]),'new_cases':len(cases),'new_candidate_recovered':sum(x['candidate_recovered'] for x in rows[5:]),'new_direct_matches':sum(x['direct_match'] for x in rows[5:]),'actual_local_outputs':len(rows),'actual_workflows':len(work),'controls':len(ctr)}}
print(json.dumps(report,indent=2))
