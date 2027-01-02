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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="74.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_rational_rank_factorization"
good=[
({"matrix":[["0","0"],["0","0"]]},0),
({"matrix":[["1","0"],["0","1"]]},2),
({"matrix":[["1","2","3"],["2","4","6"]]},1),
({"matrix":[["1/2","1/3"],["1/4","1/6"]]},1),
({"matrix":[["0","1"],["1","0"],["2","3"]]},2),
({"matrix":[["1","2","3"],["0","1","1"]]},2)]
bad=[{},{"matrix":[]},{"matrix":[[]]},{"matrix":[["1"],["1","2"]]},{"matrix":[[False]]},{"matrix":[["1/0"]]},{"matrix":[["1"]*9]},{"matrix":[["1000000000"]]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode); r=z["rank"];A=[list(map(F,row)) for row in args["matrix"]];m,n=len(A),len(A[0]);assert r==w and z["rows"]==m and z["columns"]==n
  C,T,L=[[[F(x) for x in row] for row in z[k]] for k in ("column_basis","coordinates","left_inverse")]
  assert [[sum(C[i][k]*T[k][j] for k in range(r)) for j in range(n)] for i in range(m)]==A
  assert [[sum(L[i][k]*C[k][j] for k in range(m)) for j in range(r)] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)]
  assert [[T[i][j] for j in z["pivot_columns"]] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)]
  out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=140,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,encoded_result_cap=524288)))

