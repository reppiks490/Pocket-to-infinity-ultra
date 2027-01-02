"""Sparse abstract layout scalar observation coverage through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_layout_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="62.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from collections import Counter,defaultdict
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
I=[["1","0","0"],["0","1","0"]]
def p(items,m=I):return dict(matrix=m,items=items,places=0,mode="half_even")
good=[p([{"id":"a","x":"0","y":"0"},{"id":"b","x":"1/10","y":"0"},{"id":"c","x":"0"},{"id":"d","x":None,"y":" "},{"id":"e","x":True,"y":"0"}]),p([{"id":"a"},{"id":"b","x":"1","y":None}],[["0","0","3"],["0","0","1"]]),p([{"id":str(i),"x":str(i)+"/100","y":"0"} for i in range(64)]),p([{"id":"a","x":"0."+"1"*98,"y":"0"}]),p([{"id":"x","x":0,"y":False},{"id":"y","x":"1/0","y":"1"},{"id":"z","x":"1"*101,"y":"0"}]),p([{"id":"a","x":"2/4","y":"0"},{"id":"b","x":"1/2","y":"0"},{"id":"c","x":"1/3","y":"0"}])]
bad=[p([]),p([{"id":"a"}]*2),p([{"id":"x","foo":"0"}]),p([{"id":"x y"}]),dict(good[0],mode="floor"),dict(good[0],places=True),p([{"id":str(i)} for i in range(65)]),p([{"id":"a","x":[],"y":"0"}]),p([{"id":"a","x":{},"y":"0"}]),p([{"id":"a","x":"0"*129,"y":"0"}]),p([{"id":"a","x":9007199254740992,"y":"0"}]),dict(good[0],extra=1)]
expected=[(2,3,1),(0,2,0),(64,0,2),(1,0,0),(0,3,0),(3,0,1)]
outputs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q,(co,inc,_coll) in zip(good,expected):
  r=call(q,mode);pos+=1;assert r["complete"]==co and r["incomplete"]==inc and r["declared"]==co+inc
  total={k:Counter() for k in ("x","y")};groups=defaultdict(list);exact={}
  a,b,t=map(F,q["matrix"][0]);c,d,u=map(F,q["matrix"][1])
  for raw,row in zip(q["items"],r["records"]):
   vals={};assert row["id"]==raw["id"]
   for k in ("x","y"):
    if k not in raw:s="absent"
    elif raw[k] is None:s="null"
    elif isinstance(raw[k],str) and not raw[k].strip():s="blank"
    else:
     try:
      if not isinstance(raw[k],str) or len(raw[k])>100:raise ValueError
      vals[k]=F(raw[k]);s="observed"
     except (ValueError,ZeroDivisionError):s="invalid"
    total[k][s]+=1
    assert row[k+"_state"]==s and row[k]==(str(vals[k]) if k in vals else None)
    assert row[k+"_raw_json"]==(json.dumps(raw[k],ensure_ascii=True,sort_keys=True,separators=(",",":")) if k in raw else None)
   if len(vals)==2:
    x,y=vals["x"],vals["y"];v=(a*x+b*y+t,c*x+d*y+u)
    with localcontext() as ctx:
     ctx.prec=200
     label=tuple(str(int((Decimal(z.numerator)/Decimal(z.denominator)).quantize(Decimal(1),rounding=ROUND_HALF_EVEN))) for z in v)
    exact[raw["id"]]=v;groups[label].append(raw["id"])
    assert tuple(map(F,row["transformed"]))==v and row["display"]==list(label) and tuple(map(F,row["display_minus_exact"]))==(F(label[0])-v[0],F(label[1])-v[1])
   else:assert row["transformed"] is row["display"] is row["display_minus_exact"] is None
  assert r["coordinate_states"]=={k:{s:total[k][s] for s in ("absent","null","blank","invalid","observed")} for k in ("x","y")}
  assert r["display_collisions"]==[dict(display=list(k),ids=v) for k,v in groups.items() if len({exact[i] for i in v})>1]
  assert r["distinct_exact_points"]==len(set(exact.values())) and r["distinct_display_points"]==len(groups)
  out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=128,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

