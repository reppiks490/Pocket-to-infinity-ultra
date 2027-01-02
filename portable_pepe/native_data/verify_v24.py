"""Native v24 fixed local percentage and fictional component coverage verification."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
R="math.synthetic_percentage_threshold";C="math.synthetic_weighted_component_coverage"
def call(n,a,m,bad=False):
 if m=="cli":
  p=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert p.returncode!=0 and not p.stdout;return
  assert p.returncode==0,p.stderr;return json.loads(p.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="66.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def p(e,m,t="90",places=2,mode="half_even"):return dict(earned=e,maximum=m,threshold_percent=t,places=places,mode=mode)
small=[(p(89995,100000),("17999/200","90.00",False,True)),(p(1,3,"33.333"),("100/3","33.33",True,False)),(p(885,1000,"89",0),("177/2","88",False,False)),(p(885,1000,"89",0,"half_up"),("177/2","89",False,True)),(p(0,1,"0",6),("0","0.000000",True,True)),(p(1,1,"100",6),("100","100.000000",True,True))]
items=[dict(id=f"C{i:03}",maximum=10,weight=i+1) for i in range(500)]
obs=[dict(id=x["id"],earned=5 if i%2 else 0) for i,x in enumerate(items) if i%5!=0]
a=dict(items=items,observations=obs,threshold_percent="50",places=2,mode="half_even")
weights={x["id"]:x["weight"] for x in items}
total=sum(weights.values());known=sum((F(x["earned"],10)*weights[x["id"]] for x in obs),F(0));ow=sum(weights[x["id"]] for x in obs)
empty=dict(a,items=[],observations=[])
bad=[(R,p(1,0)),(R,p(True,1)),(R,p(3,2)),(R,p(1,2,"101")),(R,p(1,2,"50",7)),(C,dict(a,items=items+[items[0]])),(C,dict(a,observations=obs+[obs[0]])),(C,dict(a,observations=[{"id":"unknown","earned":1}])),(C,dict(a,items=[dict(items[0],weight=0)])),(C,dict(a,observations=[{"id":"C000","earned":[1]}]))]
pos=neg=0;both=[]
for m in ("cli","stdio"):
 actual=[]
 for args,e in small:
  x=call(R,args,m);assert tuple(x[k] for k in ("percent_exact","display_percent","meets_exact","meets_display"))==e;assert x["rounding_changes_threshold"]==(e[2]!=e[3]);actual.append(x);pos+=1
 for args in [a,dict(a,items=list(reversed(items)),observations=list(reversed(obs))),empty]:
  x=call(C,args,m);s=x["summary"];pos+=1
  if args["items"]:
   assert s["total_weight"]==total and s["observed_weight"]==ow and s["observed_items"]==400
   assert F(s["weight_coverage"])==F(ow,total) and F(s["lower_percent"])==known*100/total and F(s["upper_percent"])==(known+total-ow)*100/total
   assert F(s["observed_score"]["percent_exact"])==known*100/ow and s["threshold_state"]==("guaranteed_meets" if known*100/total>=50 else "guaranteed_below" if (known+total-ow)*100/total<50 else "unresolved")
   assert len(x["items"])==500 and x["items"][0]["status"]=="absent" and x["items"][2]["score"]["percent_exact"]=="0"
  else:assert s["threshold_state"]=="no_items" and s["lower_percent"] is None
  assert len(json.dumps(x,ensure_ascii=True,separators=(",",":")).encode())<=524288
  actual.append(x)
 assert actual[6]==actual[7]
 for n,args in bad:call(n,args,m,True);neg+=1
 both.append(actual)
assert both[0]==both[1]
print(json.dumps({"fixed_methods":132,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_components":500,"result_cap_bytes":524288}))

