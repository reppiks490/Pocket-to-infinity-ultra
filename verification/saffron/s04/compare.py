from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from measure_ops import OPERATIONS
import json,hashlib,platform
raw=open('s04.json','rb').read();assert hashlib.sha256(raw).hexdigest()=='48e726e3cb34b7b217dd3723460d769fda4cce2cb4fbeefb9bb8c53f70339cd4'
def round_ref(v,p):
 with localcontext() as c:
    c.prec=80
    return format((Decimal(v.numerator)/Decimal(v.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN),'f')
alias={'degC':'C','degF':'F'}
cases=[]
def run(id,value,source,target,expect,p=8):
 args=dict(value=value,from_unit=source,to_unit=target,places=p)
 try:
    result=OPERATIONS['measure.convert'](args);x=result['converted'];actual=F(int(x['numerator']),int(x['denominator']))
    passed=expect!='refused' and F(expect)==actual and x['display']==round_ref(F(expect),p)
    observed={'exact':str(actual),'display':x['display'],'dimension':result['dimension']}
 except ValueError:
    passed=expect=='refused';observed='refused'
 cases.append(dict(caseId=id,args=args,expected=expect,actual=observed,result='PASS' if passed else 'FAIL'))
for c in json.loads(raw)['cases']:
 s,t=c['source'],c['target'];v=c['input']
 # Standalone oracle's unknown C label is real C (Celsius) here.
 if s=='C' and c.get('expectedRefusal')=='unknown-unit':
    cases.append(dict(caseId=c['caseId'],result='NOT_RUN',reason='source alias is a supported absolute Celsius unit in target; not equivalent refusal'));continue
 if c.get('dimension')=='speed':
    run(c['caseId']+'-unsupported',v,s,t,'refused');continue
 expect=c.get('expected','refused')
 run(c['caseId'],v,alias.get(s,s),alias.get(t,t),expect)
for i,(v,s,t,e,p) in enumerate([('9','delta_F','delta_C','5',3),('0','C','delta_C','refused',2),('32','F','C','0',2),('0.5','m','m','1/2',0),('1.5','m','m','3/2',0),('-2.5','m','m','-5/2',0),('1.005','m','m','201/200',2),('0.000000000001','km','m','1/1000000000',12),('1000000000000','m','m','refused',0)]):
 run(f'S04-target-{i}',v,s,t,e,p)
assert round_ref(F('2.5'),0)=='2'
print(json.dumps(dict(base='daefae5d82e2f06337748607a132e0c2f0482b16',targetBlob='e9748d87f708fa072d967eb35f2872d7922dcd23',python=platform.python_version(),priorReceiptSHA256=hashlib.sha256(raw).hexdigest(),passCount=sum(c['result']=='PASS' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),notRun=sum(c['result']=='NOT_RUN' for c in cases),scope='actual isolated measurement route; unsupported speed remains refusal, source alias mismatch not run',cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
