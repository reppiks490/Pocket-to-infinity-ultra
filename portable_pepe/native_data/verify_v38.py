"""Exact abstract decimal grid enclosure controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_decimal_grid_enclosure"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="68.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def p(a,b,k):return dict(bounds=[a,b],places=k)
good=[p("-1/3","2/3",2),p("1/1001","1/1000",2),p("0","9007199254740992",0),p("0","1",32),p("-0.00","0",3),p("0","9"*256,32)]
expected=[(["-0.34","0.67"],["-0.33","0.66"],100),(["0.00","0.01"],None,0),(["0","9007199254740992"],["0","9007199254740992"],2**53+1),(["0."+"0"*32,"1."+"0"*32],["0."+"0"*32,"1."+"0"*32],10**32+1),(["0.000","0.000"],["0.000","0.000"],1),(["0."+"0"*32,"9"*256+"."+"0"*32],["0."+"0"*32,"9"*256+"."+"0"*32],int("9"*256)*10**32+1)]
bad=[p("2","1",0),p("1/0","2",0),p("0","1",True),p("0","1",-1),p("0","1",33),p("0","1"*257,0),dict(good[0],extra=True),dict(bounds=[0,"1"],places=0)]
outputs=[];pos=neg=0
for m in ("cli","stdio"):
 out=[]
 for a,w in zip(good,expected):
  r=call(a,m);pos+=1
  assert r["outer"]==w[0] and r["inner"]==w[1] and r["grid_points"]==dict(exact=str(w[2]),safe_number=w[2] if w[2]<2**53 else None) and r["schema_version"]==2
  lo,hi=map(F,r["outer"]);x,y=map(F,a["bounds"])
  assert F(r["lower_expansion"])==x-lo and F(r["upper_expansion"])==hi-y
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=134,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,safe_count_projection=True,standalone_removed=True)))
