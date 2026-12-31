import json,platform
from fractions import Fraction as F
from transform_ops import OPERATIONS
data={'headers':['group','quantity','unitPrice','packSize'],'rows':[['A',3,2.5,1],['B',2,1.25,2],['A',None,8,1],['A',0,2.5,0],['B',4,0.75,0],['A',2,-1.25,2],['B',1,0.125,1]]}
def multiply(t):return OPERATIONS['table.derive_numeric'](dict(table=t,left='quantity',right='unitPrice',op='multiply',output='amount',zero_division='refuse'))['table']
def unit(t,zero):return OPERATIONS['table.derive_numeric'](dict(table=t,left='amount',right='packSize',op='divide',output='perPack',zero_division=zero))['table']
def cumulative(t):return OPERATIONS['table.group_running_sum'](dict(table=t,group_by=['group'],measure='amount',output='running',missing='skip'))['table']
def column(t,k):return [row[t['headers'].index(k)] for row in t['rows']]
# Independently specified spreadsheet-style columns, exact Fraction multiplication, then grouped running totals.
amount=[None if q is None or p is None else F(q)*F(p) for g,q,p,b in data['rows']]
perpack=[None if a is None or row[-1]==0 else a/F(row[-1]) for a,row in zip(amount,data['rows'])]
running=[]; totals={}
for a,row in zip(amount,data['rows']):
    g=row[0]
    if a is not None:totals[g]=totals.get(g,F(0))+a
    running.append(totals.get(g))
expected={'amount':[None if x is None else float(x) for x in amount],'perPack':[None if x is None else float(x) for x in perpack],'running':[None if x is None else float(x) for x in running]}
cases=[]
t=multiply(data);u=unit(t,'null');v=cumulative(u);observed={k:column(v,k) for k in expected}
cases.append(dict(caseId='S12-composition',expected=expected,actual=observed,result='PASS' if expected==observed else 'FAIL'))
# Column reorder must preserve name-bound arithmetic, not use a positional guess.
t2={'headers':data['headers'][::-1],'rows':[r[::-1] for r in data['rows']]}
rr=cumulative(unit(multiply(t2),'null'));a2={k:column(rr,k) for k in expected}
cases.append(dict(caseId='S12-reordered',expected=expected,actual=a2,result='PASS' if a2==expected else 'FAIL'))
try:unit(t,'refuse');a3='unexpected acceptance'
except ValueError:a3='refused'
cases.append(dict(caseId='S12-zero-denominator-refusal',expected='refused',actual=a3,result='REFUSED_AS_EXPECTED' if a3=='refused' else 'FAIL'))
# Wrong positional binding (price / quantity), dropping the missing cell, or treating division-by-zero as 0 differs.
assert expected['amount'][2] is None and expected['perPack'][3] is None
assert expected['amount'][0]!=3+2.5
assert expected['running'][2]==expected['running'][0] and expected['running'][6]==5.625
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetBlob='11c75c0eade0bfd8fb536732b2e9228624a47be2',scope='ordinary table composition, not spreadsheet-parser or workbook-execution claim',python=platform.python_version(),input=data,passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
