"""Typed coverage for abstract closed-interval operations, no imputation."""
from fractions import Fraction
import re,json,sys
import bounds,enclosure
STATES=("absent","null","blank","invalid","observed")
def state(o,k):
 if k not in o:return "absent"
 v=o[k]
 if v is None:return "null"
 if isinstance(v,str) and not v.strip():return "blank"
 try:bounds.interval(v)
 except ValueError:return "invalid"
 return "observed"
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"items","places"}:raise ValueError("unexpected schema")
 p=o["places"];items=o["items"]
 enclosure.evaluate({"bounds":["0","0"],"places":p})
 if not isinstance(items,list) or not 1<=len(items)<=64:raise ValueError("expected 1..64 records")
 seen=set(); lc=dict.fromkeys(STATES,0);rc=dict.fromkeys(STATES,0);both=good=undefined=0;out=[]
 for r in items:
  if not isinstance(r,dict) or not {"id","op"}<=set(r) or set(r)-{"id","op","left","right"}:raise ValueError("invalid record")
  k=r["id"];op=r["op"]
  if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",k) or k in seen:raise ValueError("invalid/duplicate ID")
  if op not in ("add","subtract","multiply","divide"):raise ValueError("invalid operation")
  seen.add(k);l=state(r,"left");q=state(r,"right");lc[l]+=1;rc[q]+=1
  v=g=None;status="incomplete"
  if l==q=="observed":
   both+=1;v=bounds.evaluate({"op":op,"left":r["left"],"right":r["right"]});status=v["status"]
   if status=="bounded":good+=1;g=enclosure.evaluate({"bounds":v["bounds"],"places":p})
   else:undefined+=1
  x={"id":k,"op":op,"left_state":l,"right_state":q,"status":status,"result":v,"grid":g}
  for side in ("left","right"):
   if side in r:x[side+"_raw"]=r[side]
  out.append(x)
 return {"declared":len(items),"places":p,"left_counts":lc,"right_counts":rc,"both_observed":both,"bounded":good,"undefined":undefined,"incomplete":len(items)-both,
 "both_observed_coverage":str(Fraction(both,len(items))),"bounded_fraction_of_observed":str(Fraction(good,both)) if both else None,"items":out}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True,ensure_ascii=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
