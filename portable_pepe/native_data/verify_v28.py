"""Exact bounded inert CSV transport checks for fictional ordinary craft supplies."""
import csv,io,json,pathlib,subprocess,sys,hashlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="data.ordinary_craft_pack_coverage_csv"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="47.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def item(i,p="1",z="0.3"):return dict(id=f"paper{i:03}",unit="sheet",per_batch=p,pack_size=z)
def stock(i,v="0"):return dict(id=f"paper{i:03}",unit="sheet",available=v)
def req(n,i,s):return dict(batches=n,items=i,stock=s)
mixed=req(2,[item(i) for i in range(8)],[stock(0),stock(1,"0.4"),dict(id="paper002",unit="sheet"),stock(3,None),stock(4,""),stock(5,False),stock(6,'雪,\n"literal"')])
good=[req(0,[],[]),mixed,req(1,[item(i) for i in range(500)],[stock(i) for i in range(500)]),req(1,[item(0,"9007199254740991","1")],[stock(0)]),req(1,[item(0,"0.300000000000000000000000000001","0.1")],[stock(0)]),req(1,[item(0)],[stock(0,"=literal")])]
bad=[req(1,[item(0,"9007199254740992","1")],[stock(0)]),req(1,[item(0,"9007199254740991","1"),item(1,"1","1")],[stock(0),stock(1)]),req(1,[item(0),item(0)],[stock(0)]),req(1,[item(0)],[stock(1)]),req(1,[item(0,"1","0")],[stock(0)]),req(True,[item(0)],[stock(0)]),req(1,[item(i) for i in range(501)],[]),req(1,[item(i) for i in range(500)],[stock(i,"🌌"*128) for i in range(500)])]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 got=[]
 for a in good:
  x=call(a,m);pos+=1;s=x["csv"];raw=s.encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest() and len(raw)<=524288
  rows=list(csv.DictReader(io.StringIO(s,newline="")));assert len(rows)==len(a["items"])+2 and s.count("\r\n")==len(rows)+1
  by={i["id"]:i for i in a["items"]};st={i["id"]:i for i in a["stock"]};packs=planned=0
  for r in rows[2:]:
   k=r["id"];i=by[k];need=F(i["per_batch"])*a["batches"];size=F(i["pack_size"]);assert F(r["required"])==need
   if k in st and "available" in st[k]:assert json.loads(r["stock_json"][5:])==st[k]["available"] and r["stock_json"].startswith("json:")
   if r["status"]=="planned":
    p=int(r["packs"]);av=F(st[k]["available"]);assert av+p*size>=need and (p==0 or av+(p-1)*size<need);assert F(r["remaining"])==av+p*size-need;packs+=p;planned+=1
   else:assert not any(r[z] for z in ("packs","remaining","shortfall","pack_quantity"))
  summary=json.loads(rows[0]["detail_json"][5:]);assert summary["known_packs"]==packs and summary["planned"]==planned
  got.append(x)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(got)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":112,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_data_rows":502,"result_cap_bytes":524288}))
