import json, platform
from transform_ops import OPERATIONS as ops
def table(rows,headers=('g','x')): return {'headers':list(headers),'rows':rows}
def window(rows,missing='skip',**extra): return dict(table=table(rows),group_by=['g'],measure='x',output='out',missing=missing,**extra)
def values(r): return [x[-1] for x in r['table']['rows']]
cases=[]
def check(case,route,args,expected,select=values):
    try:
        actual=select(ops[route](args)); status='PASS' if actual==expected else 'FAIL'
    except ValueError as e:
        actual={'refused':str(e)}; status='REFUSED_AS_EXPECTED' if expected==actual else 'FAIL'
    cases.append(dict(caseId=case,route=route,args=args,expected=expected,actual=actual,result=status))
refused={'refused':'invalid bounded table operation'}
r=[['A',None],['A',0],['A',6],['A',None],['A',-6],['A',None]]
check('leading-null-zero-gap','table.group_running_sum',window(r),[None,0,6,6,0,0])
check('propagate-not-impute','table.group_running_sum',window(r,'propagate'),[None]*6)
check('rolling-mean-denominator','table.group_rolling_summary',window(r,window=3,min_periods=1,statistic='mean'),[None,0,3,3,0,-6])
check('rolling-min-periods','table.group_rolling_summary',window(r,window=3,min_periods=2,statistic='mean'),[None,None,3,3,0,None])
check('rolling-propagate','table.group_rolling_summary',window(r,'propagate',window=3,min_periods=1,statistic='sum'),[None]*6)
check('interleaved-groups','table.group_running_sum',window([['A',None],['B',4],['A',0],['B',None],['A',2]]),[None,4,0,4,2])
for name,rr in [('empty-text',[['A','']]),('bool-is-not-number',[['A',False]]),('nan-like-text',[['A','NaN']]),('missing-cell',[['A']]),('extra-cell',[['A',1,2]])]:
    check(name,'table.group_running_sum',window(rr),refused)
check('missing-measure-column','table.group_running_sum',{**window([]),'table':table([],('g','y'))},refused)
check('no-rows','table.group_running_sum',window([]),[])
d={'table':table([[None,0],[0,5],[5,0],[3,2]],('x','y')),'left':'x','right':'y','op':'divide','output':'q','zero_division':'null'}
check('null-vs-zero-denominator','table.derive_numeric',d,{'values':[None,0,None,1.5],'missing_inputs':1,'zero_denominators':1},lambda x:dict(values=values(x),missing_inputs=x['missing_inputs'],zero_denominators=x['zero_denominators']))
check('zero-policy-refuse','table.derive_numeric',{**d,'zero_division':'refuse'},refused)
# Counterfactual: imputation treats a leading missing slot as zero, wrong for skip.
wrong=[0,0,6,6,0,0]
assert wrong!=cases[0]['expected'] and wrong!=cases[0]['actual']
result={'targetCommit':'0514b5150bba9eefd13c2379d87964d62e39334a','targetBlob':'11c75c0eade0bfd8fb536732b2e9228624a47be2','python':platform.python_version(),'cases':cases,'pass':sum(x['result']=='PASS' for x in cases),'refusals':sum(x['result']=='REFUSED_AS_EXPECTED' for x in cases),'fail':sum(x['result']=='FAIL' for x in cases),'negativeControlDetected':True}
print(json.dumps(result,indent=2,allow_nan=False))
if result['fail']: raise SystemExit(1)
