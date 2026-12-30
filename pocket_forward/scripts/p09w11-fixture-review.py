import json,sys,pathlib,copy,itertools
from jsonschema import Draft202012Validator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
G='dev.openapi_skeleton';F='dev.openapi_request_fixtures';B='dev.openapi_fixture_regression'
matrix=[];negative=[];oracle_checks=0
def call(route,a):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;return r['result']
def field(n,t,r):return dict(name=n,type=t,required=r)
def ep(t='integer',required=True,second='boolean',method='PATCH'):
 return dict(path='/items/{id}',method=method,operation_id='updateItem',summary='Inventory update',parameters=[dict(**field('id','string',True),**{'in':'path'}),dict(**field('dry','boolean',False),**{'in':'query'})],request_fields=[field('quantity',t,required),field('flag',second,False)] if method=='PATCH' else [],response_status=200,response_fields=[field('id','string',True)])
def api(x):return dict(title='Inventory',version='1.0.0',endpoints=[x])
def document(x):return call(G,api(x))['document']
def oracle(d,req):
 method=req['method'].lower();p=req['path']
 op=d['paths'].get(p,{}).get(method)
 if op is None:return False
 schemas={}
 for loc,key in [('path','path_parameters'),('query','query_parameters')]:
  pars=[x for x in op['parameters'] if x['in']==loc]
  schemas[key]={'type':'object','properties':{x['name']:x['schema'] for x in pars},'required':[x['name'] for x in pars if x['required']],'additionalProperties':False}
 schemas['body']=op['requestBody']['content']['application/json']['schema'] if 'requestBody' in op else {'type':'null'}
 return all(Draft202012Validator(schemas[k]).is_valid(req[k]) for k in schemas)
for typ,req,second in itertools.product(['string','integer','number','boolean'],[False,True],['integer','boolean']):
 d=document(ep(typ,req,second));a=dict(document=d,method='PATCH',path='/items/{id}')
 r=call(F,a);matrix.append([F,a,r])
 assert r['count']==len(r['fixtures']) and len({x['name'] for x in r['fixtures']})==r['count'] and not r['request_dispatched']
 base=r['fixtures'][0]['request'];assert r['fixtures'][0]['name']=='baseline'
 for x in r['fixtures']:
  assert oracle(d,x['request'])==x['expected_valid'],x;oracle_checks+=1
  if not x['expected_valid']:
   diffs=sum(1 for g in ['path_parameters','query_parameters','body'] for name in set(base[g])|set(x['request'][g]) if base[g].get(name)!=x['request'][g].get(name))
   assert diffs==1,(x,diffs)
 for new in [d,document(ep('number',True,second))]:
  a2=dict(document=new,fixtures=r['fixtures']);rr=call(B,a2);matrix.append([B,a2,rr]);want=[x['name'] for x in r['fixtures'] if oracle(new,x['request'])!=x['expected_valid']];oracle_checks+=len(r['fixtures']);assert rr['changed_expectations']==want and rr['all_matched']==(not want)
d=document(ep(method='GET'));a=dict(document=d,method='GET',path='/items/{id}');r=call(F,a);matrix.append([F,a,r])
for x in r['fixtures']:assert oracle(d,x['request'])==x['expected_valid'];oracle_checks+=1
a2=dict(document=d,fixtures=r['fixtures']);rr=call(B,a2);assert rr['all_matched'];matrix.append([B,a2,rr])
# Collision-safe unexpected field, maximum allowed path/query/body declaration count.
row=ep();row['parameters']=[dict(**field('id','string',True),**{'in':'path'})]+[dict(**field('q'+str(i),'number',True),**{'in':'query'}) for i in range(15)];row['request_fields']=[field('pocketUnexpected','string',True)]+[field('f'+str(i),'integer',True) for i in range(23)]
dmax=document(row);a=dict(document=dmax,method='PATCH',path='/items/{id}');rmax=call(F,a);assert rmax['count']==84;matrix.append([F,a,rmax])
for f in rmax['fixtures']:assert oracle(dmax,f['request'])==f['expected_valid'];oracle_checks+=1
# fixture batch max can exceed ingress at maximum declaration count; validate subset of 12, not claim maximum workflow execution.
a2=dict(document=dmax,fixtures=rmax['fixtures'][:12]);rr=call(B,a2);assert rr['all_matched'];matrix.append([B,a2,rr])
base=matrix[0][1];g=matrix[0][2];b=dict(document=base['document'],fixtures=g['fixtures'][:2]);negative.extend([[F,{**base,'method':'TRACE'}],[F,{**base,'path':'/missing'}],[F,{**base,'extra':True}],[B,{**b,'fixtures':[]}],[B,{**b,'fixtures':[g['fixtures'][0]]*2}],[B,{**b,'fixtures':[{**g['fixtures'][0],'expected_valid':1}]}],[B,{**b,'fixtures':[{**g['fixtures'][0],'request':{**g['fixtures'][0]['request'],'document':{}}}]}],[B,{**b,'fixtures':[{**g['fixtures'][0],'name':'x'*101}]}],[B,{**b,'fixtures':[g['fixtures'][0]]*97}],[B,{**b,'document':{**b['document'],'servers':[{'url':'https://example.test'}]}}]])
for route,a in negative:
 for mode in ['plan','execute']:assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
# Actual 5-step workflow creates old fixture pack; same contract passes, changed contract catches stale positive expectations.
old=ep();new=copy.deepcopy(old);new['request_fields'][0]['type']='string'
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'old','route':G,'arguments':api(old)},{'id':'new','route':G,'arguments':api(new)},{'id':'fixtures','route':F,'arguments':{'document':ref('old','/document'),'method':'PATCH','path':'/items/{id}'}},{'id':'before','route':B,'arguments':{'document':ref('old','/document'),'fixtures':ref('fixtures','/fixtures')}},{'id':'after','route':B,'arguments':{'document':ref('new','/document'),'fixtures':ref('fixtures','/fixtures')}}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w
results={x['id']:x['receipt']['result'] for x in w['steps']};assert results['before']['all_matched'];assert 'baseline' in results['after']['changed_expectations'];assert not results['after']['all_matched']
(root/'p09w11-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'jsonschema_oracles':oracle_checks},separators=(',',':')))
print('route positives',len(matrix),'independent JSON Schema checks',oracle_checks,'negative',len(negative),'actual 5-step workflow PASS',results['before']['checked'],results['after']['changed_expectations'])
