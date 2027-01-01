"""Typed weighted binning of supplied abstract numeric values, no imputation."""
import json,re,sys
from fractions import Fraction as F
import binning,edges
STATES=("absent","null","blank","invalid","observed")
def field(row,k):
 if k not in row:return "absent",None
 v=row[k]
 if v is None:return "null",None
 if isinstance(v,str) and not v.strip():return "blank",None
 try:
  q=binning.literal(v,24 if k=="weight" else 100)
  if k=="weight" and q<0:raise ValueError("negative weight")
 except ValueError:return "invalid",None
 return "observed",q
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"grid","items"} or not isinstance(o["grid"],dict):raise ValueError("invalid schema")
 g=o["grid"];mode=g.get("mode")
 if mode=="explicit" and set(g)=={"mode","edges"}:
  e=binning.edges(g["edges"]);grid={"mode":mode,"edges":[str(x) for x in e],"display":None,"display_collisions":None}
 elif mode=="uniform":
  grid={"mode":mode,**edges.evaluate({k:v for k,v in g.items() if k!="mode"})};e=binning.edges(grid["edges"])
 else:raise ValueError("invalid grid mode")
 items=o["items"]
 if not isinstance(items,list) or not 1<=len(items)<=64:raise ValueError("1..64 items required")
 vc=dict.fromkeys(STATES,0);wc=dict.fromkeys(STATES,0);keys=["below",*range(len(e)-1),"above"]
 counts=dict.fromkeys(keys,0);paired=dict.fromkeys(keys,0);mass=dict.fromkeys(keys,F(0));seen=set();records=[]
 for row in items:
  if not isinstance(row,dict) or "id" not in row or set(row)-{"id","value","weight"}:raise ValueError("invalid row")
  k=row["id"]
  if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",k) or k in seen:raise ValueError("invalid/duplicate ID")
  seen.add(k);vs,v=field(row,"value");ws,w=field(row,"weight");vc[vs]+=1;wc[ws]+=1
  a=binning.locate(e,v) if v is not None else None
  if a is not None:
   counts[a]+=1
   if w is not None:paired[a]+=1;mass[a]+=w
  rec={"id":k,"value_state":vs,"weight_state":ws,"value":str(v) if v is not None else None,"weight":str(w) if w is not None else None,"assignment":a,"paired":v is not None and w is not None}
  for k in ("value","weight"):
   if k in row:rec[k+"_raw_json"]=json.dumps(row[k],sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
  records.append(rec)
 interior=range(len(e)-1);total=sum((mass[i] for i in interior),F(0))
 def cell(i):return {"count":counts[i],"paired_count":paired[i],"weight":str(mass[i]) if paired[i] else None}
 bins=[{"index":i,"lower":str(e[i]),"upper":str(e[i+1]),"upper_closed":i==len(e)-2,**cell(i),"weight_share":str(mass[i]/total) if total and paired[i] else None} for i in interior]
 return {"grid":grid,"declared":len(items),"value_states":vc,"weight_states":wc,"values_observed":vc["observed"],"paired_observed":sum(paired.values()),"in_range_count":sum(counts[i] for i in interior),"in_range_paired":sum(paired[i] for i in interior),"in_range_weight":str(total) if sum(paired[i] for i in interior) else None,"paired_weight":str(sum(mass.values())) if sum(paired.values()) else None,"below":cell("below"),"above":cell("above"),"bins":bins,"records":records,"boundary":"left_closed_right_open_last_closed"}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True,ensure_ascii=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
