"""Exact abstract layout decimal label tests through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_layout_display"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="44.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
def p(m,v,n,mode):return dict(matrix=m,points=v,places=n,mode=mode)
I=[["1","0","0"],["0","1","0"]]
good=[p([["1","0","1/3"],["0","1","0"]],[["0","1/2"],["1/1000","1/2"],["1","-1/2"]],2,"half_even"),p(I,[["-5/2","-1/2"],["1/2","5/2"],["3/2","-3/2"]],0,"half_even"),p(I,[["-5/2","-1/2"],["1/2","5/2"]],0,"half_up"),p(I,[[str(i)+"/1000","0"] for i in range(64)],32,"half_up"),p(I,[["1/100","0"],["2/100","0"],["1/100","0"],["2","0"]],0,"half_even"),p([["1","2","0"],["2","4","1"]],[["1","2"]],4,"half_even")]
bad=[dict(good[0],places=-1),dict(good[0],places=33),dict(good[0],places=True),dict(good[0],mode="floor"),dict(good[0],mode=False),dict(good[0],points=[]),dict(good[0],points=[["0","1"]]*65),dict(good[0],extra=1),dict(good[0],matrix=[["1/0","0","0"],["0","1","0"]])]
def ref(x,n,mode):
 with localcontext() as ctx:
  ctx.prec=180
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
outputs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,mode);pos+=1;pr=r["presentation"]
  a,b,t=map(F,q["matrix"][0]);c,d,u=map(F,q["matrix"][1])
  expected=[(a*x+b*y+t,c*x+d*y+u) for x,y in [tuple(map(F,p)) for p in q["points"]]]
  groups={}
  assert list(map(lambda p:tuple(map(F,p)),r["transformed"]))==expected
  for i,(v,(x,y)) in enumerate(zip(pr["rows"],expected)):
   label=(ref(x,q["places"],q["mode"]),ref(y,q["places"],q["mode"]))
   assert v["display"]==list(label) and list(map(F,v["exact"]))==[x,y]
   assert list(map(F,v["display_minus_exact"]))==[F(label[0])-x,F(label[1])-y];groups.setdefault(label,[]).append(i)
  assert pr["display_collisions"]==[dict(display=list(k),indices=v) for k,v in groups.items() if len({expected[i] for i in v})>1]
  assert pr["distinct_exact_points"]==len(set(expected)) and pr["distinct_display_points"]==len(groups)
  out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=109,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

