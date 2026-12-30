"""Independent exact rational small-case numerical oracles; local/Worker fixture only."""
import argparse,itertools,json,math,random,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--python-only',action='store_true');args=p.parse_args();root=args.root.resolve()
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
R=random.Random(1515);cases=[]
def add(route,a,w):cases.append((route,a,w))
def segments(n):
 for mask in range(1<<(n-1)):
  cuts=[i+1 for i in range(n-1) if mask>>i&1];idx=[0]+cuts+[n];yield cuts,list(zip(idx,idx[1:]))
def sse(y,l,h):
 x=y[l:h];mean=sum(x)/len(x);return sum((v-mean)**2 for v in x),mean
def cpoint(x,penalty):
 y=list(map(F,x));p=F(penalty);best=None;winners=[]
 for cuts,parts in segments(len(y)):
  vals=[sse(y,l,h) for l,h in parts];cost=p*len(cuts)+sum(x[0] for x in vals)
  if best is None or cost<best:best=cost;winners=[]
  if cost==best:winners.append({'indices':cuts,'means':[float(x[1]) for x in vals]})
 return {'cost':float(best),'winners':winners}
def iso(x):
 y=list(map(F,x));best=None;out=None
 for _,parts in segments(len(y)):
  vals=[sse(y,l,h) for l,h in parts];means=[x[1] for x in vals]
  if any(a>b for a,b in zip(means,means[1:])):continue
  cost=sum(x[0] for x in vals)
  if best is None or cost<best:
   best=cost;out=[float(m) for m,(l,h) in zip(means,parts) for _ in range(h-l)]
 return {'values':out}
def phase(x,w):return {'values':[float(sum(map(F,x[i::w]))/len(x[i::w])) for i in range(w)]}
def gini(x):
 y=list(map(F,x));return {'gini':float(sum(abs(a-b) for a in y for b in y)/(2*len(y)*sum(y)))}
ulp=2**-13
x=[1e12,1e12-ulp,1e12-2*ulp,1e12-ulp]
for penalty in [1e-9,5e-9,1e-8,2e-8,5e-8,1e-7]:add('signal.change_points',{'values':x,'penalty':penalty},cpoint(x,penalty))
for j in range(35):
 values=[1e12+R.randint(-10,0)*ulp for _ in range(R.randint(3,7))]
 if j%3==0:values=[-1e12]+values
 penalty=ulp**2*R.randint(1,50)/4
 add('signal.change_points',{'values':values,'penalty':penalty},cpoint(values,penalty))
for j in range(20):
 values=[R.randint(-9,9) for _ in range(R.randint(2,7))];penalty=R.randint(1,20)/3
 add('signal.change_points',{'values':values,'penalty':penalty},cpoint(values,penalty))
for x,w in [([1e12,1e-5,-1e12],1),([1e12,-1e12,1e-4,2e-5,-1e12,1e12],2),([1e12,1e-4,-1e12,1e-4],1),([1e12,1e-5,-1e12,1e-7],3)]:
 add('signal.phase_fold',{'values':x,'period':w},phase(x,w))
for j in range(20):
 x=[1e12,10**(-R.randrange(1,8)),-1e12,R.random()*1e-5];R.shuffle(x);w=R.randint(1,3);add('signal.phase_fold',{'values':x,'period':w},phase(x,w))
for n in range(2,17):
 x=[1e12-ulp]+[1e12]*(n-1);add('stats.gini',{'values':x},gini(x))
for j in range(20):
 x=[R.randint(0,10) for _ in range(R.randint(2,10))];x[0]=max(1,x[0]);add('stats.gini',{'values':x},gini(x))
for x in ([1e12,1e-5,-1e12],[1e12,1e-4,-1e12,3e-5],[1e12,1e12-ulp,1e12-2*ulp],[1e12,1e-5,-1e12,1e-5,-1e12]):
 add('stats.isotonic',{'values':x},iso(x))
for j in range(30):
 x=[R.randint(-8,8) for _ in range(R.randint(2,7))];add('stats.isotonic',{'values':x},iso(x))
def close(a,b):return math.isfinite(a) and math.isclose(a,b,rel_tol=1e-10,abs_tol=max(1e-30,4*math.ulp(b)))
def verify(route,a,w,receipt):
 assert receipt['status']=='EXECUTED',(route,a,receipt)
 r=receipt['result']
 if route=='signal.change_points':
  assert close(r['cost'],w['cost']),(route,a,r,w)
  matches=[x for x in w['winners'] if r['indices']==x['indices']]
  assert matches,(route,a,r,w)
  assert all(close(v,z) for v,z in zip(r['means'],matches[0]['means'])),(route,a,r,w)
 elif route=='stats.gini':assert math.isclose(r['gini'],w['gini'],rel_tol=1e-12,abs_tol=1e-35),(route,a,r,w)
 else:assert len(r['values'])==len(w['values']) and all(close(v,z) for v,z in zip(r['values'],w['values'])),(route,a,r,w)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
for route,a,w in cases:verify(route,a,w,e.run(route,a,'execute'))
counts={k:sum(k==x[0] for x in cases) for k in sorted(set(x[0] for x in cases))}
print('Python exact rational controls:',counts,'PASS',flush=True)
if not args.python_only:
 js="""import fs from 'node:fs';import worker from './dist/server/index.js';
 const cases=JSON.parse(fs.readFileSync(0,'utf8')),native=globalThis.fetch;let dispatch=0;globalThis.fetch=async()=>{dispatch++;throw Error('network forbidden')};
 const out=[];for(const [route,a]of cases){const body={jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:a}}};const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'fixture@example.test','oai-authenticated-user-id':'fixture'},body:JSON.stringify(body)}),{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'fixture@example.test'});out.push(JSON.parse((await r.json()).result.content[0].text))}if(dispatch)throw Error('unexpected network');console.log(JSON.stringify(out));globalThis.fetch=native;"""
 receipts=json.loads(subprocess.check_output(['node','--input-type=module','-e',js],input=json.dumps(cases).encode(),cwd=root))
 assert len(receipts)==len(cases)
 for (route,a,w),receipt in zip(cases,receipts):verify(route,a,w,receipt)
 print('Worker same exact rational controls:',counts,'PASS, zero fetch dispatch')
