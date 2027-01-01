"""Independent v49 typed CSV benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_rounded_label_coverage_csv"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="49.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
import csv,io,hashlib
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
fields="kind,id,state,raw_json,display,places,mode,quantum,lower,upper,lower_closed,upper_closed,lower_binding,upper_binding,detail".split(",")
cases=checks=refusals=0
for j in range(12):
 items=[];expected=[];observed=[]
 for i in range(64):
  x=dict(id=str(i));t=(i+j)%8
  if t==0:s="absent"
  elif t==1:s="null";x["label"]=None
  elif t==2:s="blank";x["label"]=" "
  elif t==3:s="invalid";x["label"]="=literal,🧪\r\n"
  elif t==4:s="invalid";x["label"]=False
  else:
   s="observed";p=[0,2,32][i%3];m=["half_even","half_up"][i%2];v=F(j,2)+(F(i%3,5) if j%2 else 0);display=fmt(v,p,m);x["label"]=dict(display=display,places=p,mode=m);q=F(display);h=F(1,2*10**p);lo,hi=q-h,q+h;lc=fmt(lo,p,m)==display;hc=fmt(hi,p,m)==display
   observed.append((str(i),lo,hi,lc,hc))
  items.append(x);expected.append((x,s,observed[-1] if s=="observed" else None))
 for transport in ('cli','stdio'):
  result=call(dict(items=items),transport);data=result['csv'];assert result['bytes']==len(data.encode()) and result['sha256']==hashlib.sha256(data.encode()).hexdigest() and result['rows']==80 and result['columns']==15
  assert data.endswith("\r\n") and "\n" not in data.replace("\r\n","")
  raw=list(csv.reader(io.StringIO(data,newline=""),strict=True));assert raw[0]==fields and len(raw)==81
  rows=[]
  for row in raw[1:]:
   assert len(row)==15 and all(len(x)<=4096 for x in row);v=[json.loads(x) for x in row];assert [json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")) for x in v]==row
   rows.append(dict(zip(fields,v)));checks+=15
  lo=max(z[1] for z in observed);hi=min(z[2] for z in observed);lc=all(z[3] for z in observed if z[1]==lo);hc=all(z[4] for z in observed if z[2]==hi);st="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
  summary={x["id"]:x["detail"] for x in rows[:16]};assert summary["declared"]==64 and summary["observed"]==len(observed) and summary["unavailable"]==64-len(observed) and summary["complete_status"]==("empty" if st=="empty" else "unknown") and summary["observed_status"]==st and summary["observed_lower"]==str(lo) and summary["observed_upper"]==str(hi)
  for row,(x,s,z) in zip(rows[16:],expected):
   assert row["kind"]=="record" and row["id"]==x["id"] and row["state"]==s and row["raw_json"]==(json.dumps(x["label"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "label" in x else None)
   if z is None:assert all(row[k] is None for k in fields[4:14])
   else:assert row["lower"]==str(z[1]) and row["upper"]==str(z[2]) and row["lower_closed"]==z[3] and row["upper_closed"]==z[4] and row["lower_binding"]==(z[1]==lo) and row["upper_binding"]==(z[2]==hi)
  cases+=1
for mode in ("cli","stdio"):
 for o in [dict(items=[]),dict(items=[dict(id="a")]*2),dict(items=[dict(id="a",label="x"*4096)]),dict(items=[dict(id=str(i)) for i in range(65)])]:
  call(o,mode,True);refusals+=1
print(json.dumps(dict(workloads=12,positive=cases,typed_cells=checks,refusals=refusals,scope="independent typed CSV readback through CLI and stdio; inert synthetic inputs")))
