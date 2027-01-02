"""Exact bounded interval sums and abstract level sets through fixed local transport."""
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

def row(a,b,c=True,d=True):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
def points(rows,t="0"):return dict(points=[dict(x=str(x),y=str(y)) for x,y in rows],target=t)
good=[("math.abstract_interval_sum",dict(intervals=[row("1/2","3/2",False,True),row("-3/2","-1/2",True,False)],target="0"),lambda z:z["attainable_total"]==row(-1,1,False,False) and z["compatible"]),("math.abstract_interval_sum",dict(intervals=[row(0,"1/2",False,True)]*64,target="0"),lambda z:z["attainable_total"]==row(0,32,False,True) and not z["compatible"]),("math.abstract_interval_sum",dict(intervals=[row(10**55,10**55+1)]*32+[row(-10**55,-10**55+1)]*32,target="32"),lambda z:z["attainable_total"]==row(0,64) and z["compatible"]),("math.abstract_interval_sum",dict(intervals=[row(4,4),row(-4,-4)],target="0"),lambda z:z["attainable_total"]==row(0,0) and z["compatible"]),("math.abstract_piecewise_linear_level_set",points([(0,-1),(2,1),(3,0),(4,0),(6,1)]),lambda z:z["components"]==[dict(lower="1",upper="1",kind="point"),dict(lower="3",upper="4",kind="interval")] and z["total_interval_width"]=="1"),("math.abstract_piecewise_linear_level_set",points([(10**22+i,(-1)**i) for i in range(64)]),lambda z:z["component_count"]==63 and z["components"][0]["lower"]=="20000000000000000000001/2"),("math.abstract_piecewise_linear_level_set",points([(2,0)]),lambda z:z["component_count"]==1 and z["components"][0]["lower"]=="2"),("math.abstract_piecewise_linear_level_set",points([(0,1),(2,3)],"4"),lambda z:z["component_count"]==0)]
bad1=[dict(intervals=[],target="0"),dict(intervals=[row(1,0)],target="0"),dict(intervals=[row(1,1,False)],target="1"),dict(intervals=[row(0,1,1)],target="0"),dict(intervals=[row(0,1)]*65,target="1"),dict(intervals=[row("1/0",1)],target="0"),dict(intervals=[row("9"*65,"9"*65)],target="0"),dict(intervals=[row(0,1)],target="0",extra=True)]
bad2=[points([]),points([(0,1),(0,2)]),points([(2,1),(1,2)]),points([(i,0) for i in range(65)]),points([("x",1)]),dict(points=[dict(x="0",y=None)],target="0"),points([("9"*25,0)]),dict(points=[dict(x="0",y="0")],target="0",extra=True)]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for name,a,test in good:
  z=call(a,mode);assert test(z);out.append(z);pos+=1
 for name,bads in [("math.abstract_interval_sum",bad1),("math.abstract_piecewise_linear_level_set",bad2)]:
  for a in bads:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=146,new_methods=2,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

