import json,sys,math,pathlib
import numpy as np
from scipy.optimize import brentq
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
rng=np.random.default_rng(1414);rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
def interval(f,N,c,s):
 # Independent paraxial ray cone: lens image distance v0, reciprocal
 # defocused image distance 1/f - diopter; solve blur threshold by bisection.
 v0=f*s/(s-f);D=f/N
 def blur(p):return D*abs(v0*(1/f-p)-1)-c
 q=1/s;hi=brentq(blur,q,1/f,xtol=1e-18);lo=0 if blur(0)<=0 else brentq(blur,0,q,xtol=1e-18)
 return 1/hi,1/lo if lo else None
def cover(f,N,c,n,h,focus):
 # Partition target at exact optical interval endpoints; classify each segment
 # by its midpoint, then coalesce adjacent uncovered intervals.
 bounds=[n,h];intervals=[]
 for s in focus:
  lo,hi=interval(f,N,c,s);lo=max(n,lo);hi=min(h,hi) if hi is not None else h
  if hi>lo:intervals.append((lo,hi));bounds.extend([lo,hi])
 bounds=sorted(set(bounds));gaps=[]
 for a,b in zip(bounds,bounds[1:]):
  if b-a<=1e-10*max(1,a,b):continue
  safe=any(lo<=(a+b)/2<=hi for lo,hi in intervals)
  if not safe:
   if gaps and abs(gaps[-1][1]-a)<=1e-10*max(1,gaps[-1][1],a):gaps[-1][1]=b
   else:gaps.append([a,b])
 return dict(coverage_complete=not gaps,gaps_mm=gaps,frame_count=len(focus),target_near_mm=n,target_far_mm=h)
for i in range(22):
 f=float(rng.uniform(25,100));N=float(rng.uniform(2,12));c=.025;s=float(rng.uniform(600,1500));n,h=interval(f,N,c,s)
 args=dict(focal_length_mm=f,f_number=N,circle_of_confusion_mm=c)
 add('optics.depth_of_field',{**args,'focus_distance_mm':s},dict(near_mm=n,far_mm=h,far_is_infinite=h is None,hyperfocal_mm=f+f*f/(N*c)))
 w=36;hg=24;v=1/(1/f-1/s)
 # Similar-triangle projected shape via independent image magnification.
 add('optics.sensor_field_of_view',dict(focal_length_mm=f,focus_distance_mm=s,sensor_width_mm=w,sensor_height_mm=hg),dict(horizontal_fov_deg=math.degrees(2*math.atan2(w/2,v)),vertical_fov_deg=math.degrees(2*math.atan2(hg/2,v)),subject_width_mm=w/(v/s),subject_height_mm=hg/(v/s),image_distance_mm=v))
 near=s;far=s+float(rng.uniform(200,500));focus=[near+(far-near)*j/3 for j in range(4)]
 add('optics.focus_stack_verify',{**args,'near_target_mm':near,'far_target_mm':far,'focus_distances_mm':focus},cover(f,N,c,near,far,focus))
# Explicit finite/infinite, coverage cap controls from analytic construction.
add('optics.depth_of_field',dict(focal_length_mm=50,f_number=8,circle_of_confusion_mm=.03,focus_distance_mm=20000),dict(near_mm=interval(50,8,.03,20000)[0],far_mm=None,far_is_infinite=True,hyperfocal_mm=50+2500/(8*.03)))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y),(x,y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,bool):assert x is y
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-7),(x,y)
 else:assert x==y
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
# Exact stack plan independent ray-cone/root solve. Each generated interval
# checked at near/far target and union, including intentionally insufficient caps.
for i in range(24):
 f=float(rng.uniform(35,85));N=float(rng.uniform(3,10));c=.03;near=float(rng.uniform(500,1000));far=near+float(rng.uniform(100,500));overlap=.2 if i%2 else 0;cap=2 if i%3==0 else 128
 args=dict(focal_length_mm=f,f_number=N,circle_of_confusion_mm=c,near_target_mm=near,far_target_mm=far,overlap_fraction=overlap,max_frames=cap)
 current=1/near;focus=[];far_reach=near
 for j in range(cap):
  def near_inverse(s):return 1/interval(f,N,c,s)[0]
  target=current
  s=far if near_inverse(far)>=target else brentq(lambda s:near_inverse(s)-target,near,far,xtol=1e-10)
  focus.append(s);lo,hi=interval(f,N,c,s)
  far_reach=far if hi is None else max(far_reach,hi)
  if far_reach>=far-1e-8:break
  lower=1/hi;upper=1/lo;current=lower+overlap*(upper-lower)
 complete=far_reach>=far-1e-8
 add('optics.focus_stack_plan',args,dict(focus_distances_mm=focus,frame_count=len(focus),coverage_complete=complete,covered_far_mm=far if complete else far_reach))
 oracle=cover(f,N,c,near,far,focus);assert oracle['coverage_complete']==complete,(oracle,complete)
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]
for x in cases:invalid.extend([dict(route=x['route'],args={**x['args'],'extra':1}),dict(route=x['route'],args={**x['args'],next(iter(x['args'])):True})])
invalid.extend([dict(route='optics.focus_stack_plan',args={**cases[1]['args'],'max_frames':129}),dict(route='optics.focus_stack_plan',args={**cases[1]['args'],'overlap_fraction':.7}),dict(route='optics.focus_stack_verify',args={**cases[2]['args'],'focus_distances_mm':[2000]*129}),dict(route='optics.depth_of_field',args={**cases[0]['args'],'circle_of_confusion_mm':0})])
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04n-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
args=dict(focal_length_mm=60,f_number=5.6,circle_of_confusion_mm=.02,near_target_mm=450,far_target_mm=600)
wf={'photo_stack':[{'id':'plan','route':'optics.focus_stack_plan','arguments':{**args,'overlap_fraction':.25,'max_frames':128}},{'id':'verify','route':'optics.focus_stack_verify','arguments':{**args,'focus_distances_mm':ref('plan','/focus_distances_mm')}},{'id':'frame','route':'optics.sensor_field_of_view','arguments':{'focal_length_mm':60,'focus_distance_mm':ref('plan','/focus_distances_mm/0'),'sensor_width_mm':36,'sensor_height_mm':24}}]}
results={}
for name,steps in wf.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
assert results['photo_stack']['plan']['coverage_complete'] and results['photo_stack']['verify']['coverage_complete']
assert results['photo_stack']['plan']['frame_count']>1
(root/'p04n-workflows.json').write_text(json.dumps({'workflows':wf,'expected':results},separators=(',',':')))
print(len(rows),'independent ray cone, image geometry and focus root-solve positives;',len(invalid),'negative; actual 3-step workflow PASS',results['photo_stack']['plan']['frame_count'],results['photo_stack']['frame'])
