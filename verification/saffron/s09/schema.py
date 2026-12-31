import json,platform
from transform_ops import OPERATIONS
cases=[]
def check(id,route,args,expected):
    try:actual=OPERATIONS[route](args); outcome='PASS' if actual==expected else 'FAIL'
    except ValueError as e:actual={'refused':str(e)};outcome='REFUSED_AS_EXPECTED' if expected==actual else 'FAIL'
    cases.append(dict(caseId=id,route=route,args=args,expected=expected,actual=actual,result=outcome))
def quality(headers,rows): return {'table':{'headers':headers,'rows':rows},'key_columns':['id'],'required_columns':['value']}
rows=[[True,'t'],[1,'n'],['1','s'],[1.0,None],[None,'unknown'],[False,'f'],[0,'zero']]
expected={'rows':7,'distinct_complete_keys':5,'missing_key_indices':[4],'duplicate_groups':[{'key':[1],'indices':[1,3]}],'missing_required':[{'index':3,'columns':['value']}],'missing_counts':{'value':1},'valid':False}
check('typed-identity','table.key_quality',quality(['id','value'],rows),expected)
check('semantic-field-reorder','table.key_quality',quality(['value','id'],[r[::-1] for r in rows]),expected)
check('zero-bool-text-distinct','table.key_quality',quality(['id','value'],[[0,'v'],[False,'v'],['0','v']]),{'rows':3,'distinct_complete_keys':3,'missing_key_indices':[],'duplicate_groups':[],'missing_required':[],'missing_counts':{'value':0},'valid':True})
check('nullable-key','table.key_quality',quality(['id','value'],[[None,None]]),{'rows':1,'distinct_complete_keys':0,'missing_key_indices':[0],'duplicate_groups':[],'missing_required':[{'index':0,'columns':['value']}],'missing_counts':{'value':1},'valid':False})
check('empty-string-is-value','table.key_quality',quality(['id','value'],[['','']]),{'rows':1,'distinct_complete_keys':1,'missing_key_indices':[],'duplicate_groups':[],'missing_required':[],'missing_counts':{'value':0},'valid':True})
refused={'refused':'invalid bounded table operation'}
for name,h,rr in [('duplicate-header',['id','id'],[[1,2]]),('missing-required-column',['id'],[[1]]),('extra-cell',['id','value'],[[1,2,3]]),('missing-cell',['id','value'],[[1]]),('blank-header',['id',''],[[1,2]])]:
    check(name,'table.key_quality',quality(h,rr),refused)
check('mixed-numeric-sort-refusal','table.sort_stable',{'table':{'headers':['id'],'rows':[[1],['1']]},'keys':[{'field':'id','type':'number','direction':'asc','nulls':'last'}]},refused)
check('unknown-field-refusal','table.key_quality',{**quality(['id','value'],[[1,2]]),'extra':True},refused)
naive=len(set(x[0] for x in rows if x[0] is not None))
assert naive!=expected['distinct_complete_keys'] # True=1 and False=0 in Python; typed keys differ
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetBlob='11c75c0eade0bfd8fb536732b2e9228624a47be2',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),naiveDistinctKeyCount=naive,expectedDistinctKeyCount=expected['distinct_complete_keys'],cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
