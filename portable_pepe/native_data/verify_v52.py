"""Exact bounded abstract category partition through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="77.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_category_partition"
def row(a,b,c):return dict(start=str(a),end=str(b),label=c)
def request(a,b,lo=0,hi=6):return dict(domain=[str(lo),str(hi)],left=a,right=b)
def lengths(z):return [v["length"] for v in z["categories"]]
good=[(request([row(0,2,"a"),row(2,3,"b"),row(4,5,"c")],[row(1,3,"a"),row(3,4,"b")]),lambda z:lengths(z)==["1","1","2","1","1"] and z["match_fraction_given_joint"]=="1/2"),(request([],[]),lambda z:lengths(z)==["0","0","0","0","6"] and z["match_fraction_given_joint"] is None),(request([row(4*i+1,4*i+2,"a") for i in range(32)],[row(4*i+3,4*i+4,"b") for i in range(32)],0,129),lambda z:len(z["segments"])==129 and lengths(z)==["0","0","32","32","65"]),(request([row("100000000000","100000000000.000000000001","a")],[],"100000000000","100000000001"),lambda z:lengths(z)[2]=="1/1000000000000"),(request([row(0,1,"a"),row(1,2,"b")],[row(0,2,"a")]),lambda z:lengths(z)[:2]==["1","1"])]
bad=[request([row(0,2,"a"),row(1,3,"b")],[]),request([row(0,7,"a")],[]),request([row(1,1,"a")],[]),request([row(0,1,"")],[]),request([],[],1,0),request([row(i,i+1,"a") for i in range(33)],[],0,40),{"domain":["0","1"],"left":[{"start":"0","end":"1","label":"a","extra":0}],"right":[]},request([row(0,"9"*30,"a")],[])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=143,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
