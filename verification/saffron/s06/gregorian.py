import json,platform
from calendar_ops import OPERATIONS
def ordinal(d):
    y,m,day=map(int,d.split('-')); z=y-1
    if not 1<=y<=9999 or not 1<=m<=12:raise ValueError()
    leap=y%4==0 and (y%100!=0 or y%400==0)
    month=[31,28+leap,31,30,31,30,31,31,30,31,30,31]
    if not 1<=day<=month[m-1]:raise ValueError()
    return 365*z+z//4-z//100+z//400+sum(month[:m-1])+day
cases=[]
def check(name,route,args,expected):
    try: result=OPERATIONS[route](args);outcome='PASS' if result==expected else 'FAIL'
    except (ValueError,OverflowError): result={'refused':True};outcome='REFUSED_AS_EXPECTED' if expected==result else 'FAIL'
    cases.append(dict(caseId=name,route=route,args=args,expected=expected,actual=result,result=outcome))
dates=['0001-01-01','0001-01-02','0004-02-28','0004-02-29','0004-03-01','1600-02-28','1600-02-29','1600-03-01','1700-02-28','1700-03-01','1800-02-28','1800-03-01','2100-02-28','2100-03-01','2400-02-28','2400-02-29','2400-03-01','9999-12-30','9999-12-31']
check('extreme-year-and-century-runs','calendar.date_runs',{'dates':dates[::-1]+[dates[3],dates[-1]]},{'runs':[[dates[i],dates[j],j-i+1] for i,j in [(0,1),(2,4),(5,7),(8,9),(10,11),(12,13),(14,16),(17,18)]],'duplicates':2,'longest':3})
for anchor in ['0001-01-01','2000-02-29','9999-12-31']:
    for pattern in [['a','b','c'],['a','b','c','d','e','f','g']]:
        phase=[(ordinal(x)-ordinal(anchor))%len(pattern) for x in dates];labels=[pattern[p] for p in phase]
        check('rotation-'+anchor+'-'+str(len(pattern)),'calendar.rotation',{'anchor':anchor,'pattern':pattern,'dates':dates},{'phase':phase,'shifts':labels,'counts':{l:labels.count(l) for l in set(labels)}})
for d in ['0000-01-01','1700-02-29','1800-02-29','2100-02-29','9999-12-32','2024-13-01']:
    check('invalid-'+d,'calendar.date_runs',{'dates':[d]},{'refused':True})
# Wrong "every divisible by four is leap" would admit 2100-02-29; exact oracle refuses.
try: ordinal('2100-02-29');raise AssertionError('oracle incorrectly accepts nonleap century')
except ValueError: pass
assert ordinal('2400-03-01')-ordinal('2400-02-28')==2
assert ordinal('2100-03-01')-ordinal('2100-02-28')==1
print(json.dumps(dict(targetCommit='08a00aaf03c1af549cb98a051705a03b119e2d3e',targetBlob='80207e04ce4dddf9708fc1208a4acfdd3be46b91',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),wrongLeapRuleDetected=True,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
