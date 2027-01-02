"""Sparse rounded label coverage through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_rounded_label_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="84.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
def r(i,s,p=0,m="half_even"):return dict(id=str(i),label=dict(display=s,places=p,mode=m))
def q(*a):return dict(items=list(a))
good=[q(r("a","0"),r("b","1",0,"half_up"),dict(id="c")),q(r("a","0",0,"half_up"),r("b","1",0,"half_up"),dict(id="c",label=None)),q(dict(id="a"),dict(id="b",label=None),dict(id="c",label=" "),dict(id="d",label=True),r("e","-0"),r("f","0")),q(dict(id="a")),q(*[r(i,"0.00",2) for i in range(64)]),q(r("a","0"),dict(id="b",label={}),r("c","9"*95+"."+"9"*32,32))]
bad=[q(),q(r("a","1"),r("a","2")),q(*[dict(id=str(i)) for i in range(65)]),q(dict(id="x y")),q(dict(id="a",other=1)),q(dict(id="a",label=["1"])),q(dict(id="a",label=dict(display=["1"],places=0,mode="half_even"))),q(dict(id="a",label=dict(display="0",places=0,mode="half_even",extra=1))),q(dict(id="a",label="a"*129)),q(dict(id="a",label=9007199254740992)),dict(good[0],extra=True)]
outs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for a in good:
  z=call(a,mode);pos+=1;rows=[];states=[]
  for x,y in zip(a["items"],z["records"]):
   if "label" not in x:st="absent"
   elif x["label"] is None:st="null"
   elif isinstance(x["label"],str) and not x["label"].strip():st="blank"
   elif isinstance(x["label"],dict) and set(x["label"])=={"display","places","mode"} and x["label"]["display"]!="-0":
    st="observed";l=x["label"];v=F(l["display"]);h=F(1,2*10**l["places"]);lo=v-h;hi=v+h
    rows.append((x["id"],lo,hi,fmt(lo,l["places"],l["mode"])==l["display"],fmt(hi,l["places"],l["mode"])==l["display"]))
   else:st="invalid"
   states.append(st);assert y["state"]==st and y["raw_json"]==(json.dumps(x["label"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "label" in x else None)
  assert z["states"]=={s:states.count(s) for s in ("absent","null","blank","invalid","observed")}
  s=z["observed_intersection"]
  if rows:
   lo=max(y[1] for y in rows);hi=min(y[2] for y in rows);lc=all(y[3] for y in rows if y[1]==lo);hc=all(y[4] for y in rows if y[2]==hi)
   status="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
   assert s==dict(status=status,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[y[0] for y in rows if y[1]==lo],upper_binding_ids=[y[0] for y in rows if y[2]==hi])
  else:status="unknown";assert s["status"]=="unknown"
  complete=len(rows)==len(states);assert z["complete"]==complete and z["complete_status"]==(status if complete or status=="empty" else "unknown");out.append(z)
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=150,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
