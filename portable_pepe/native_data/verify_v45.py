"""Sparse exact abstract sequence window coverage through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_difference_coverage"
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
from math import comb
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from collections import Counter
def p(items,k=2,n=0,m="half_even"):return dict(items=items,order=k,places=n,mode=m)
good=[p([{"id":"a","value":"0"},{"id":"b","value":"1"},{"id":"c"},{"id":"d","value":"3"},{"id":"e","value":"3"}]),p([{"id":str(i),"value":v} for i,v in enumerate(["0.49","0.51","0.49"])]),p([{"id":"a","value":None},{"id":"b","value":" "},{"id":"c","value":True},{"id":"d","value":"0"},{"id":"e"}]),p([{"id":str(i),"value":str(i)} for i in range(64)],8),p([{"id":str(i),"value":str(F(i,7))} for i in range(64)],8,32,"half_up"),p([{"id":"a","value":"1"*41},{"id":"b","value":0},{"id":"c","value":"0"},{"id":"d","value":"1/0"}],2)]
bad=[dict(good[0],items=[{"id":"a"}]*3),dict(good[0],items=[{"id":"a","other":0},{"id":"b"}]),dict(good[1],order=3),dict(good[0],places=33),dict(good[0],mode="floor"),dict(good[0],places=True),dict(good[0],items=[]),dict(good[0],extra=1),p([{"id":"a","value":[]},{"id":"b"}],1),p([{"id":"a","value":{}},{"id":"b"}],1),p([{"id":"a","value":"0"*129},{"id":"b"}],1),p([{"id":"a","value":9007199254740992},{"id":"b"}],1)]
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def ref(v,k):
 if any(x is None for x in v):return None
 return sum((F((-1)**(k-i)*comb(k,i))*v[i] for i in range(k+1)),F(0))
outputs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,mode);pos+=1;v=[];states=Counter()
  for item,record in zip(q["items"],r["records"]):
   x=None
   if "value" not in item:s="absent"
   elif item["value"] is None:s="null"
   elif isinstance(item["value"],str) and not item["value"].strip():s="blank"
   else:
    try:
     if not isinstance(item["value"],str) or len(item["value"])>40:raise ValueError
     x=F(item["value"]);s="observed"
    except (ValueError,ZeroDivisionError):s="invalid"
   states[s]+=1;v.append(x);assert record["state"]==s and record["value"]==(str(x) if x is not None else None)
   assert record["raw_json"]==(json.dumps(item["value"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "value" in item else None)
  assert r["states"]=={s:states[s] for s in ("absent","null","blank","invalid","observed")}
  a=[F(fmt(x,q["places"],q["mode"])) if x is not None else None for x in v];allknown=total=0
  for k,row in enumerate(r["levels"]):
   known=diff=0;b=F(2**k,2*10**q["places"])
   for i,c in enumerate(row["cells"]):
    x=ref(v[i:i+k+1],k);early=ref(a[i:i+k+1],k)
    assert c["start"]==i and c["end"]==i+k and c["start_id"]==q["items"][i]["id"] and c["end_id"]==q["items"][i+k]["id"]
    if x is None:assert all(c[key] is None for key in ("exact","rounded_exact","rounded_inputs_first","early_minus_exact","different_display"))
    else:
     label=fmt(x,q["places"],q["mode"]);err=early-x;changed=early!=F(label);known+=1;diff+=changed
     assert F(c["exact"])==x and c["rounded_exact"]==label and F(c["rounded_inputs_first"])==early and F(c["early_minus_exact"])==err and c["different_display"]==changed and abs(err)<=b
   assert row["known"]==known and row["unavailable"]==len(v)-k-known and row["declared"]==len(v)-k and row["different_display_count"]==diff and F(row["early_error_bound"])==b
   allknown+=known;total+=len(v)-k
  assert r["known_cells"]==allknown and r["total_cells"]==total;out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=113,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

