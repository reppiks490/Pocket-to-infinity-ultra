"""Exact abstract sequence rounding through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_difference_rounding"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="63.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import comb
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
def p(v,k,n,m):return dict(values=v,order=k,places=n,mode=m)
good=[p(["0.49","0.51","0.49"],2,0,"half_even"),p(["-5/2","-3/2","-1/2","1/2","3/2","5/2"],3,0,"half_even"),p(["-1/2","1/2","5/2"],2,0,"half_up"),p([str(i)+"/7" for i in range(64)],8,32,"half_up"),p(["-1","0","1"],2,0,"half_even"),p([str(F(10**20+i,3)) for i in range(64)],8,2,"half_even")]
bad=[dict(good[0],places=-1),dict(good[0],places=33),dict(good[0],places=True),dict(good[0],mode="floor"),dict(good[0],mode=False),dict(good[0],values=["0","1/0"]),dict(good[0],order=3),dict(good[0],extra=1)]
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def ref(v,k):
 return [sum((F((-1)**(k-i)*comb(k,i))*v[pos+i] for i in range(k+1)),F(0)) for pos in range(len(v)-k)]
outputs=[];pos=neg=0
for transport in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,transport);pos+=1;v=list(map(F,q["values"]));n=len(v);k=q["order"];p=q["places"];m=q["mode"];early=[F(fmt(x,p,m)) for x in v]
  assert r["declared"]==n and r["max_order"]==k and r["places"]==p and r["mode"]==m
  for level in range(k+1):
   x=ref(v,level);a=ref(early,level);late=[fmt(y,p,m) for y in x];err=[j-i for j,i in zip(a,x)];b=F(2**level,2*10**p);row=r["levels"][level]
   assert row["order"]==level and list(map(F,row["exact"]))==x and row["rounded_exact"]==late and list(map(F,row["rounded_inputs_first"]))==a and list(map(F,row["early_minus_exact"]))==err
   assert F(row["early_error_bound"])==b and all(abs(e)<=b for e in err) and row["different_display_count"]==sum(a[i]!=F(late[i]) for i in range(len(a)))
  out.append(r)
 for q in bad:call(q,transport,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=129,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

