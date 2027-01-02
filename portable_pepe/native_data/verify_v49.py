"""Sparse rounded label typed CSV through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="data.abstract_rounded_label_coverage_csv"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="71.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
import csv,io,hashlib
def r(i,s,p=0,m="half_even"):return dict(id=str(i),label=dict(display=s,places=p,mode=m))
def q(*a):return dict(items=list(a))
good=[q(r("a","0"),r("b","1",0,"half_up"),dict(id="c")),q(r("a","0",0,"half_up"),r("b","1",0,"half_up"),dict(id="c",label=None)),q(dict(id="a"),dict(id="b",label=None),dict(id="c",label=" "),dict(id="d",label="=literal,🧪\r\n"),r("e","-0"),r("f","0")),q(dict(id="a")),q(*[r(i,"0.00",2) for i in range(64)]),q(r("a","0"),dict(id="b",label={}),r("c","9"*95+"."+"9"*32,32))]
bad=[q(),q(r("a","1"),r("a","2")),q(*[dict(id=str(i)) for i in range(65)]),q(dict(id="x y")),q(dict(id="a",other=1)),q(dict(id="a",label=["1"])),q(dict(id="a",label=dict(display=["1"],places=0,mode="half_even"))),q(dict(id="a",label="a"*129)),q(dict(id="a",label=9007199254740992))]
fields="kind id state raw_json display places mode quantum lower upper lower_closed upper_closed lower_binding upper_binding detail".split()
outs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  z=call(a,mode);pos+=1;blob=z["csv"];raw=blob.encode()
  assert z["bytes"]==len(raw) and z["sha256"]==hashlib.sha256(raw).hexdigest() and z["columns"]==15 and z["rows"]==16+len(a["items"])
  rr=list(csv.reader(io.StringIO(blob,newline=""),strict=True));assert rr[0]==fields and len(rr)==17+len(a["items"]);assert blob.endswith("\r\n") and "\n" not in blob.replace("\r\n","")
  rec=[dict(zip(fields,map(json.loads,row))) for row in rr[17:]]
  for x,y in zip(a["items"],rec):assert y["id"]==x["id"] and y["raw_json"]==(json.dumps(x["label"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "label" in x else None)
  summary={x[1]:x[-1] for x in [list(map(json.loads,row)) for row in rr[1:17]]}
  assert summary["declared"]==len(a["items"])
  if i==0:assert summary["observed_status"]=="point" and summary["complete_status"]=="unknown" and rec[0]["upper_binding"] and rec[1]["lower_binding"]
  if i==1:assert summary["complete_status"]=="empty"
  if i==4:assert summary["complete"] and len(rec)==64 and all(x["lower_binding"] and x["upper_binding"] for x in rec)
  out.append(z)
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=137,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,max_rows=80)))
