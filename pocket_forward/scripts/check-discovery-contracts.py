"""Atlas caller contract regression; no network. Exact Python Executor plus JS route module."""
import json,math,pathlib,sys,subprocess,unittest
from fractions import Fraction
from jsonschema import Draft7Validator
ROOT=pathlib.Path(__file__).resolve().parent
# For standalone lane test, work has isolated patches and source supplies untouched dependencies.
if (ROOT/'work').is_dir():
 sys.path.insert(0,str(ROOT/'work'))
 sys.path.append(str(ROOT.parent/'combined-atlas674/work/execution-bridge'))
 MODULE=ROOT/'work/discovery.module.js'
else:
 SOURCE=ROOT.parent
 sys.path.insert(0,str(SOURCE/'execution-bridge'))
 MODULE=SOURCE/'worker/discovery.module.js'
from discovery import SPECS,input_schema,MAX_SERIES,MAX_WORK
from pocket_executor import Executor
def forbidden(*args,**kw):raise AssertionError('No network authorized')
x=[0,0,1,3];s,p=Fraction(2),Fraction(2);states,variances=[float(s)],[float(p)]
for v in (4,5,3,8):
 prior=p+1;p=1/(1/prior+Fraction(1,2));s=p*(s/prior+Fraction(v,2));states.append(float(s));variances.append(float(p))
EXPECTED={
'signal.hampel':{'values':[10]*9,'indices':[1,4,5,8]},'signal.kalman_scalar':{'values':states,'variance':variances},'signal.phase_fold':{'values':[2,6,10]},'signal.envelope_rms':{'values':[math.sqrt(v/2) for v in (25,16,0,25,169)]},'signal.dtw':{'distance':1},'signal.change_points':{'indices':[3,6],'cost':8,'means':[1,7,2]},'forecast.croston':{'rate':1.4,'event_size':3.5,'interval':2.5},'stats.isotonic':{'values':[1,10/3,10/3,10/3,6,7.5,7.5]},'stats.gini':{'gini':sum(abs(i-j) for i in x for j in x)/(2*len(x)*sum(x))},'stats.empirical_cdf':{'values':[0,.25,.75,.75,1]},'optimize.pareto_front':{'indices':[0,1,4]},'data.gap_runs':{'gaps':[[3,3],[5,7],[10,14]],'missing':9}}
BAD=[]
for route,(_,args) in SPECS.items():
 BAD.append([route,{},True])
 for k,v in args.items():
  BAD.append([route,{**args,k:[] if isinstance(v,list) else 'not-number'},True])
  if isinstance(v,list):
   BAD.append([route,{**args,k:['wrong']},True])
BAD.extend([['signal.phase_fold',{'values':[1,2],'period':1.5},True],['forecast.croston',{'values':[0,0],'alpha':.5},True],['stats.gini',{'values':[1,-1]},True],['data.gap_runs',{'values':[1,2.5]},True],['signal.envelope_rms',{'values':[1]*(MAX_SERIES+1),'window':2},True],['optimize.pareto_front',{'costs':[[1]*33]},True],['signal.change_points',{'values':[1]*1801,'penalty':1},True],['signal.envelope_rms',{'values':[1]*4000,'window':2000},False],['signal.dtw',{'x':[1]*2001,'y':[1]*2000},False],['optimize.pareto_front',{'costs':[[1]*32]*400},False],['optimize.pareto_front',{'costs':[[1],[1,2]]},False],['data.gap_runs',{'values':[2,1]},False],['signal.phase_fold',{'values':[1,2],'period':3},False]])
def compare(self,a,b):
 if isinstance(b,list):
  self.assertEqual(len(a),len(b))
  for x,y in zip(a,b):compare(self,x,y)
 elif isinstance(b,dict):
  self.assertEqual(set(a),set(b))
  for k in b:compare(self,a[k],b[k])
 else:self.assertTrue(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12),(a,b))
class Contract(unittest.TestCase):
 def test_python(self):
  e=Executor(http=forbidden)
  for route,(_,a) in SPECS.items():
   with self.subTest(route=route):
    sc=e.describe(route)['input_schema'];Draft7Validator.check_schema(sc);self.assertTrue(Draft7Validator(sc).is_valid(a));self.assertEqual(e.describe(route)['kind'],'local_compute')
    self.assertEqual(e.run(route,a,'plan')['status'],'READY_TO_TEST');r=e.run(route,a,'execute');self.assertEqual(r['status'],'EXECUTED');compare(self,r['result'],EXPECTED[route]);self.assertFalse(r['paid_call_authorized']);self.assertFalse(r['production_write_authorized'])
  for route,a,declared in BAD:
   with self.subTest(route=route,args=str(a)[:100]):
    if declared:self.assertFalse(Draft7Validator(input_schema(route)).is_valid(a))
    r=e.run(route,a,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_js(self):
  js='''const EXEC_ROUTE_DESCRIPTIONS={};class ExecRefused extends Error{};function execFields(a,required){if(!a||typeof a!=='object'||Array.isArray(a)||Object.keys(a).some(k=>!required.includes(k))||required.some(k=>!Object.hasOwn(a,k))||new TextEncoder().encode(JSON.stringify(a)).length>32768)throw new ExecRefused('fields');}'''
  js+=MODULE.read_text().replace('__DISCOVERY__',json.dumps(SPECS))+'\n'
  js+='''const cases=JSON.parse(await new Promise(resolve=>{let d="";process.stdin.on("data",s=>d+=s);process.stdin.on("end",()=>resolve(d))}));console.log(JSON.stringify(cases.map(([r,a])=>{try{return {result:discoveryCompute(r,a)}}catch(e){if(!(e instanceof ExecRefused))throw e;return {refused:true}}})));'''
  cases=[[k,a] for k,(_,a) in SPECS.items()]+[[r,a] for r,a,_ in BAD]
  out=json.loads(subprocess.check_output(['node','--input-type=module','-e',js],input=json.dumps(cases).encode()))
  for (route,_),r in zip(cases,out):
   if route in EXPECTED and 'result' in r:compare(self,r['result'],EXPECTED[route])
  self.assertEqual(len(out),len(cases));self.assertTrue(all('result' in r for r in out[:len(EXPECTED)]));self.assertTrue(all(r=={'refused':True} for r in out[len(EXPECTED):]))
if __name__=='__main__':unittest.main()
