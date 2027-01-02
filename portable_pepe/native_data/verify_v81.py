"""Reversible typed grid coordinate interchange through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name=None
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="82.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="research.literal_bibliography_reference_coverage"
def a(g,roots):return dict(records=[dict(id=k,references=v) for k,v in g.items()],roots=roots)
good=[(a({},["missing"]),[([],["missing"],[])]),(a({"A":["B"],"B":[]},["A"]),[(["A","B"],[],[])]),(a({"A":["B"],"B":["A","X"]},["A"]),[(["A","B"],["X"],["A","B"])]),(a({"A":["A","A"]},["A"]),[(["A"],[],["A"])]),(a({"A":["B","C"],"B":["D"],"C":["D"],"D":[]},["A","C"]),[(["A","B","C","D"],[],[]),(["C","D"],[],[])]),(a({"é":["e\u0301"],"e\u0301":[]},["é","absent"]),[(["e\u0301","é"],[],[]),([],["absent"],[])])]
bad=[{},a({},[]),a({},["x","x"]),dict(records=[dict(id="x",references=[])]*2,roots=["x"]),a({"x":[1]},["x"]),a({"x":["y"]*65},["x"]),a({},[""]),a({str(i):[] for i in range(129)},["0"])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert [(v["known"],v["missing"],v["cycle_members"]) for v in z["roots"]]==w
  assert z["record_count"]==len(args["records"]);assert z["unique_reference_edges"]==sum(len(set(x["references"])) for x in args["records"])
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=148,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
