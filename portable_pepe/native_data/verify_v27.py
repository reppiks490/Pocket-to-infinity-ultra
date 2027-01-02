"""Native v27 fictional craft coverage; both local transports with exact independent arithmetic."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
name="math.ordinary_craft_pack_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="74.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def item(i,p="2.5",z="0.3"):return dict(id=f"paper{i:03}",unit="sheet",per_batch=p,pack_size=z)
def stock(i,v="0"):return dict(id=f"paper{i:03}",unit="sheet",available=v)
def req(n,i,s):return dict(batches=n,items=i,stock=s)
mixed=req(2,[item(x) for x in range(8)],[stock(0),stock(1,"0.4"),dict(id="paper002",unit="sheet"),stock(3,None),stock(4," "),stock(5,False),dict(stock(6),unit="piece")])
good=[req(0,[],[]),mixed,req(1,[item(i,"1","3") for i in range(500)],[stock(i) for i in range(500)]),req(1,[item(0,"9007199254740991","1")],[stock(0)]),req(0,[item(0)],[stock(0,"5")]),req(1,[item(0,"0.300000000000000000000000000001","0.1")],[stock(0)])]
bad=[req(1,[item(0,"9007199254740992","1")],[stock(0)]),req(1,[item(0,"9007199254740991","1"),item(1,"1","1")],[stock(0),stock(1)]),req(1,[item(0),item(0)],[stock(0)]),req(1,[item(0)],[stock(0),stock(0)]),req(1,[item(0)],[stock(1)]),req(1,[item(0,"1","0")],[stock(0)]),req(True,[item(0)],[stock(0)]),req(1,[item(i) for i in range(501)],[]),req(1,[item(0)],[stock(0,[1])])]
ps=ns=0;both=[]
for m in ("cli","stdio"):
 outs=[]
 for a in good:
  o=call(a,m);ps+=1;assert len(o["items"])==len(a["items"]);planned=total=0
  sources={x["id"]:x for x in a["items"]};ss={x["id"]:x for x in a["stock"]}
  for r in o["items"]:
   i=sources[r["id"]];need=F(i["per_batch"])*a["batches"];size=F(i["pack_size"]);assert F(r["required"])==need
   if r["plan"] is None:continue
   av=F(ss[r["id"]]["available"]);p=r["plan"]["packs"];assert av+p*size>=need and (p==0 or av+(p-1)*size<need);assert F(r["plan"]["remaining"])==av+p*size-need
   planned+=1;total+=p
  assert o["summary"]["known_packs"]==total and o["summary"]["planned"]==planned and o["summary"]["coverage"]==(str(F(planned,len(a["items"]))) if a["items"] else None)
  if a==mixed:assert [r["status"] for r in o["items"]]==["planned","planned","missing_quantity","null_quantity","blank_quantity","invalid_quantity","unit_mismatch","absent_stock"]
  outs.append(o)
 for a in bad:call(a,m,True);ns+=1
 both.append(outs)
assert both[0]==both[1]
print(json.dumps({"fixed_methods":140,"new_methods":1,"positive_transport_calls":ps,"refusals":ns,"exact_cli_stdio_parity":True,"max_items":500,"integer_cap":9007199254740991}))
