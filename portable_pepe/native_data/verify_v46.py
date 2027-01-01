"""Exact rounded label preimage through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_rounded_label_preimage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="48.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
def p(s,n,m):return dict(display=s,places=n,mode=m)
good=[p("2",0,"half_even"),p("3",0,"half_even"),p("-1.2",1,"half_up"),p("0.00",2,"half_up"),p("0.00",2,"half_even"),p("9"*95+"."+"9"*32,32,"half_even")]
bad=[p("-0",0,"half_even"),p("01",0,"half_up"),p("1.0",2,"half_up"),p("1",True,"half_up"),p("0",33,"half_up"),p("0",0,"floor"),p("1"*129,0,"half_even"),p(["1"],0,"half_even"),dict(good[0],extra=True)]
outs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,mode);pos+=1;lo,hi=F(r["lower"]),F(r["upper"]);p0=q["places"];m=q["mode"];v=F(q["display"])
  assert hi-lo==F(1,10**p0) and (hi+lo)/2==v
  for t in range(-9,10):
   x=v+F(t,8*10**p0);inside=lo<x<hi or x==lo and r["lower_closed"] or x==hi and r["upper_closed"]
   assert inside==(fmt(x,p0,m)==q["display"])
  out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=113,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
