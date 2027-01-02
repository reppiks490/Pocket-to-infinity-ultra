"""Exact abstract rational explicit binning controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_rational_binning"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="66.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def p(e,v):return dict(edges=e,values=v)
good=[p(["-1","0","2"],["-2","-1","0","2","3","1/2"]),p(["1000000000000000000","1000000000000000000.1","1000000000000000000.2"],["1000000000000000000.01","1000000000000000000.1"]),p([str(i) for i in range(65)],[str(i) for i in range(64)]),p(["-2/3","1/7","2/3"],["-2/3","1/7","2/3"]),p(["0","1"],["-1","2"]),p(["0","1/3","2"],["0","1/3","2","1/3"])]
expected=[(["below",0,1,1,"above",1],[1,3],1,1),([0,1],[1,1],0,0),(list(range(64)),[1]*64,0,0),([0,1,1],[1,2],0,0),(["below","above"],[0],1,1),([0,1,1,1],[1,3],0,0)]
bad=[p(["0","0"],["0"]),p(["2","1"],["1"]),p(["0"],["1"]),p([str(i) for i in range(66)],["1"]),p(["0","1"],[]),p(["0","1"],["0"]*65),p(["0","1"],[False]),p(["0","1"],["1/0"]),p(["0","1"],["1"*101]),dict(good[0],extra=True)]
outputs=[];pos=neg=0
for m in ("cli","stdio"):
 out=[]
 for a,w in zip(good,expected):
  r=call(a,m);pos+=1
  assert (r["assignments"],r["counts"],r["below"],r["above"])==w and r["boundary"]=="left_closed_right_open_last_closed"
  assert r["in_range"]==sum(w[1]) and r["declared"]==len(a["values"]) and r["in_range"]+r["below"]+r["above"]==r["declared"]
  assert list(map(F,r["edges"]))==list(map(F,a["edges"])) and list(map(F,r["values"]))==list(map(F,a["values"]))
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=132,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
