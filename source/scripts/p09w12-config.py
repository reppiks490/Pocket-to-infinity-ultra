import json,sys,pathlib,itertools,collections
from jsonschema import Draft202012Validator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
M='dev.config_profile_merge';V='dev.config_contract_validate'
matrix=[];negative=[]
def call(route,a):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;return r['result']
fields=[dict(name='workers',type='integer',required=True,min=1,max=16,allowed=[]),dict(name='cache',type='boolean',required=False,min=None,max=None,allowed=[]),dict(name='mode',type='string',required=True,min=None,max=None,allowed=['development','production'])]
rules=[dict(when_key='mode',when_value='production',require_key='cache',allowed_values=[True])]
schema={'type':'object','properties':{'workers':{'type':'integer','minimum':1,'maximum':16},'cache':{'type':'boolean'},'mode':{'type':'string','enum':['development','production']}},'required':['mode','workers'],'additionalProperties':False,'if':{'properties':{'mode':{'const':'production'}},'required':['mode']},'then':{'required':['cache'],'properties':{'cache':{'const':True}}}}
for workers,cache,mode,unknown in itertools.product([None,1,16,17,'4',True],[None,True,False,'true'],[None,'development','production','other'],[False,True]):
 config={k:v for k,v in [('workers',workers),('cache',cache),('mode',mode)] if v is not None}
 if unknown:config['other']=1
 a=dict(config=config,fields=fields,rules=rules);r=call(V,a);assert r['valid']==Draft202012Validator(schema).is_valid(config) and not r['applied']
 matrix.append([V,a,r])
for i in range(24):
 layers=[dict(name='defaults',values=dict(workers=2,cache=False,mode='development')),dict(name='site',values=dict(workers=i%16+1,cache=bool(i%2))),dict(name='production',values=dict(mode='production',cache=True))]
 values=dict(collections.ChainMap(*(x['values'] for x in reversed(layers))))
 origins={k:next(x['name'] for x in reversed(layers) if k in x['values']) for k in values}
 r=call(M,{'layers':layers});assert r['merged']==values and r['origins']==origins and not r['applied'];assert [x['key'] for x in r['overrides']]==['cache','workers','cache','mode'];matrix.append([M,{'layers':layers},r])
a={'layers':[{'name':'a','values':{'workers':1,'cache':False}},{'name':'b','values':{'workers':1,'cache':0}}]};r=call(M,a);assert r['overrides']==[dict(key='cache',**{'from':'a','to':'b'},changed=True),dict(key='workers',**{'from':'a','to':'b'},changed=False)];matrix.append([M,a,r])
good=dict(config={'workers':2,'cache':True,'mode':'production'},fields=fields,rules=rules)
for bad in [{'layers':[]},{'layers':[{'name':'a','values':{}},{'name':'a','values':{}}]},{'layers':[{'name':'a','values':{'password':'fixture'}}]},{'layers':[{'name':'a','values':{'x':{'nested':1}}}]},{'layers':[{'name':'a','values':{'x':1e13}}]},{'layers':[{'name':'a','values':{'constructor':1}}]}]:negative.append([M,bad])
for bad in [{**good,'extra':1},{**good,'fields':fields+[fields[0]]},{**good,'fields':[{**fields[0],'min':10,'max':1}]+fields[1:]},{**good,'rules':[dict(when_key='mode',when_value='production',require_key='unknown',allowed_values=[True])]},{**good,'rules':[dict(when_key='mode',when_value='production',require_key='cache',allowed_values=[1])]},{**good,'config':{'access_token':'fixture'}},{**good,'fields':[{**fields[0],'allowed':[1,1]}]+fields[1:]}]:negative.append([V,bad])
for route,a in negative:
 for mode in ['plan','execute']:assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
layers=[dict(name='defaults',values={'workers':2,'cache':False,'mode':'development'}),dict(name='production',values={'workers':8,'mode':'production'})]
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'before','route':M,'arguments':{'layers':layers}},{'id':'review','route':V,'arguments':dict(config=ref('before','/merged'),fields=fields,rules=rules)},{'id':'patched','route':M,'arguments':{'layers':layers+[dict(name='reviewed',values={'cache':True})]}},{'id':'verify','route':V,'arguments':dict(config=ref('patched','/merged'),fields=fields,rules=rules)}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w;results={x['id']:x['receipt']['result'] for x in w['steps']};assert results['review']['issues']==[dict(key='cache',code='CONDITIONAL',rule_index=0)] and results['verify']['valid'] and results['patched']['origins']['cache']=='reviewed'
(root/'p09w12-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'jsonschema_oracles':192},separators=(',',':')))
print('positives',len(matrix),'independent JSON Schema oracles',192,'ChainMap oracles 24, exact override 1; negative',len(negative),'actual 4-step workflow PASS')
