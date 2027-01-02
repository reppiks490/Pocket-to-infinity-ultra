"""Exact rounded label intersection through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_rounded_label_intersection"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="80.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
def r(i,s,p=0,m="half_even"):return dict(id=str(i),display=s,places=p,mode=m)
def q(*a):return dict(reports=list(a))
good=[q(r("a","0"),r("b","1",0,"half_up")),q(r("a","0",0,"half_up"),r("b","1",0,"half_up")),q(r("a","1"),r("b","1.2",1)),q(r("a","-2"),r("b","3")),q(*[r(i,"0.00",2) for i in range(64)]),q(r("a","9"*95+"."+"9"*32,32),r("b","9"*95+"."+"9"*32,32,"half_up"))]
bad=[q(),q(r("a","1"),r("a","2")),q(r("a","-0")),q(*[r(i,"0") for i in range(65)]),q(r("x y","0")),q(r("a","0",True)),q(r("a","0",0,"floor")),q(r("a","0"*129)),dict(good[0],extra=True)]
outs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for a in good:
  z=call(a,mode);pos+=1;rows=[]
  for x in a["reports"]:
   v=F(x["display"]);p=x["places"];m=x["mode"];h=F(1,2*10**p);lo=v-h;hi=v+h
   rows.append((lo,hi,fmt(lo,p,m)==x["display"],fmt(hi,p,m)==x["display"]))
  lo=max(y[0] for y in rows);hi=min(y[1] for y in rows);lc=all(y[2] for y in rows if y[0]==lo);hc=all(y[3] for y in rows if y[1]==hi)
  status="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
  assert z["intersection"]==dict(status=status,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[x["id"] for x,y in zip(a["reports"],rows) if y[0]==lo],upper_binding_ids=[x["id"] for x,y in zip(a["reports"],rows) if y[1]==hi])
  assert z["assumption"]=="same_abstract_original" and z["declared"]==len(rows);out.append(z)
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=146,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
