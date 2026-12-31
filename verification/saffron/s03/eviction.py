from fractions import Fraction as F
from transform_ops import OPERATIONS
import json,platform
rows=[[None,None],[0,4],[False,8],[None,2],[0,None],[False,None],[None,6],[0,5],[False,0],[None,4],[0,7],[False,2],[None,None],[0,9],[False,4],[None,8]]
def key(q):return (type(q).__name__,q)
def oracle(window,p,stat,missing,skip_before=False):
    out=[]
    for i,(g,x) in enumerate(rows):
        history=[v for h,v in rows[:i+1] if key(h)==key(g)]
        if skip_before: history=[v for v in history if v is not None]
        latest=history[-window:];present=[F(v) for v in latest if v is not None]
        if len(present)<p or (missing=='propagate' and len(present)!=len(latest)):out.append(None);continue
        out.append(float({'sum':lambda:sum(present),'mean':lambda:sum(present)/len(present),'min':lambda:min(present),'max':lambda:max(present)}[stat]()))
    return out
cases=[]
for missing in ('skip','propagate'):
 for stat in ('sum','mean','min','max'):
  for p in (1,2,3):
    args={'table':{'headers':['g','v'],'rows':rows},'group_by':['g'],'measure':'v','output':'r','missing':missing,'window':3,'min_periods':p,'statistic':stat}
    expected=oracle(3,p,stat,missing)
    r=OPERATIONS['table.group_rolling_summary'](args);actual=[x[-1] for x in r['table']['rows']]
    cases.append(dict(caseId=f'S03-eviction-{missing}-{stat}-{p}',args=args,expected=expected,actual=actual,result='PASS' if expected==actual and r['group_count']==3 else 'FAIL',groupCount=r['group_count']))
assert oracle(3,2,'mean','skip')!=oracle(3,2,'mean','skip',True)
assert oracle(3,1,'sum','propagate')[8] is None and oracle(3,1,'sum','propagate')[14] is not None
print(json.dumps(dict(base='daefae5d82e2f06337748607a132e0c2f0482b16',targetBlob='11c75c0eade0bfd8fb536732b2e9228624a47be2',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),negativeControl='filtering null before truncating window changes expected values',cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
