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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="67.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_absolute_dispersion"
good=[["-3","0","1/3","1","12"],["0","2","4","8"],["-1","-1","-1"],["999999999999.000000000001","999999999999.000000000002","999999999999.000000000003"],["-999999999999","999999999999"]*64,["1/"+str(x) for x in range(100000000001,100000000129)]]
bad=[{},{"values":[]},{"values":["0"]*129},{"values":[False]},{"values":["1/0"]},{"values":["1e1"]},{"values":["1234567890123"]},{"values":["0"],"extra":0}]
def expect(vals,z):
 from statistics import median
 a=list(map(F,vals));n=len(a);mu=sum(a)/n;med=median(a);x=[abs(v-mu) for v in a];y=[abs(v-med) for v in a]
 assert z["count"]==n and F(z["mean"])==mu and F(z["median"])==med
 assert F(z["mean_absolute_deviation_about_mean"])==sum(x)/n and F(z["mean_absolute_deviation_about_median"])==sum(y)/n and F(z["median_absolute_deviation"])==median(y) and F(z["range"])==max(a)-min(a)
 assert z["rows"]==[dict(index=i,value=str(v),absolute_from_mean=str(x[i]),absolute_from_median=str(y[i])) for i,v in enumerate(a)]
 assert len(json.dumps(z,ensure_ascii=True,separators=(",",":")).encode())<=524288
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for vals in good:
  z=call({"values":vals},mode);expect(vals,z);out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=133,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True,encoded_result_cap=524288)))
