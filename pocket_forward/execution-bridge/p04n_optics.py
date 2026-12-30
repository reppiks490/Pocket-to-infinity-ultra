"""Planning-only ideal paraxial photographic optics, no physical device control."""
import math
from pocket_executor import fields,canonical
from science_compute import scalar,vec,check
NAMES={
'optics.depth_of_field':['focal_length_mm','f_number','circle_of_confusion_mm','focus_distance_mm'],
'optics.focus_stack_plan':['focal_length_mm','f_number','circle_of_confusion_mm','near_target_mm','far_target_mm','overlap_fraction','max_frames'],
'optics.focus_stack_verify':['focal_length_mm','f_number','circle_of_confusion_mm','near_target_mm','far_target_mm','focus_distances_mm'],
'optics.sensor_field_of_view':['focal_length_mm','focus_distance_mm','sensor_width_mm','sensor_height_mm'],
}
def optics_args(a):
 f,N,c=[scalar(a[k]) for k in ('focal_length_mm','f_number','circle_of_confusion_mm')]
 check(1<=f<=2000 and .5<=N<=128 and .00001<=c<=1 and c<f/N)
 return f,N,c,c*N/f**2
def distances(a,f):
 n,h=[scalar(a[k]) for k in ('near_target_mm','far_target_mm')];check(1.001*f<=n<h<=1e9);return n,h
def depth(f,k,s):
 p=1/s;d=k*(1-f*p);lo=p-d;hi=p+d
 return 1/hi,1/lo if s<f+1/k and lo>0 else None
def compute(route,a):
 fields(a,NAMES[route])
 if route=='optics.sensor_field_of_view':
  f,s,w,h=[scalar(a[k]) for k in NAMES[route]];check(1<=f<=2000 and 1.001*f<=s<=1e9 and .1<=w<=200 and .1<=h<=200)
  v=f*s/(s-f);r={'horizontal_fov_deg':math.degrees(2*math.atan(w/(2*v))),'vertical_fov_deg':math.degrees(2*math.atan(h/(2*v))),'subject_width_mm':w*(s-f)/f,'subject_height_mm':h*(s-f)/f,'image_distance_mm':v}
 else:
  f,N,c,k=optics_args(a)
  if route=='optics.depth_of_field':
   s=scalar(a['focus_distance_mm']);check(1.001*f<=s<=1e9);n,h=depth(f,k,s);r={'near_mm':n,'far_mm':h,'far_is_infinite':h is None,'hyperfocal_mm':f+1/k}
  elif route=='optics.focus_stack_plan':
   n,h=distances(a,f);overlap=scalar(a['overlap_fraction']);cap=scalar(a['max_frames']);check(0<=overlap<=.5 and int(cap)==cap and 1<=cap<=128)
   qhi,qlo=1/n,1/h;tol=1e-12*qlo;current=qhi;focus=[];reached=qhi
   for _ in range(int(cap)):
    p=max(qlo,(current-k)/(1-k*f));s=1/p;focus.append(min(h,max(n,s)));d=k*(1-f/focus[-1]);lower=1/focus[-1]-d;reached=min(reached,lower)
    if reached<=qlo+tol:break
    new=lower+overlap*2*d;check(new<current,'Focus interval too narrow for stable planning');current=new
   r={'focus_distances_mm':focus,'frame_count':len(focus),'coverage_complete':reached<=qlo+tol,'covered_far_mm':h if reached<=qlo+tol else 1/reached}
  else:
   n,h=distances(a,f);focus=vec(a['focus_distances_mm'],128);check(all(1.001*f<=s<=1e9 for s in focus))
   intervals=[]
   for s in focus:
    lo,hi=depth(f,k,s);lo=max(n,lo);hi=min(h,hi) if hi is not None else h
    if hi>=lo:intervals.append((lo,hi))
   intervals.sort();current=n;gaps=[];tol=1e-10*max(1,h)
   for lo,hi in intervals:
    if lo>current+1e-10*max(1,lo,current):gaps.append([current,lo])
    current=max(current,hi)
   if current<h-tol:gaps.append([current,h])
   r={'coverage_complete':not gaps,'gaps_mm':gaps,'frame_count':len(focus),'target_near_mm':n,'target_far_mm':h}
 canonical(r);return r
