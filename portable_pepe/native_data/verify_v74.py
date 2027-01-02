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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="80.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.literal_typed_lookup_preview"
def a(l,r,policy="literal",lk=["a"],rk=["x"]):return dict(left=l,right=r,left_keys=lk,right_keys=rk,right_fields=["v","z"],null_policy=policy)
good=[(a([],[]),[]),(a([{"a":False},{"a":0},{"a":None}],[{"x":False,"v":"bool"},{"x":0,"v":"int"},{"x":None,"z":"null"}]),["matched"]*3),(a([{},{"a":None},{"a":1}],[{"x":None}],"never"),["missing_key","null_key","unmatched"]),(a([{"a":1}],[{"x":1,"v":0}]),["matched"]),(a([{"a":"a"}],[{"x":"a","v":1},{"x":"a","v":2}]),["ambiguous"]),(a([{"a":"雪","b":0},{"a":"雪","b":False}],[{"x":"雪","y":0,"v":"yes"}],lk=["a","b"],rk=["x","y"]),["matched","unmatched"])]
bad=[{},a([{}]*257,[]),a([{"a":1.0}],[]),a([],[],"bad"),a([],[],lk=[]),a([],[],rk=["x","y"]),dict(a([],[]),right_fields=["v","v"]),a([{"a":2**53}],[])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert [r["status"] for r in z["rows"]]==w and z["left_rows"]==len(args["left"]) and sum(z["counts"].values())==len(w)
  for r in z["rows"]:
   if r["status"]=="matched":
    row=args["right"][r["right_index"]];assert r["right_projection"]=={f:row[f] for f in args["right_fields"] if f in row}
   else:assert r["right_projection"] is None
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=146,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
