"""Independent fresh-process formal polynomial resultant multiplication and scaling workload."""
import json,sys,subprocess,pathlib,random,hashlib
from itertools import product
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_polynomial_resultant"
from fractions import Fraction as F
R=random.Random(6603)
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="68.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])



def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def args(a,b):return {"left":list(map(str,a)),"right":list(map(str,b))}
def mul(a,b):
 r=[F(0)]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):r[i+j]+=x*y
 return r
def p(n):
 a=[F(R.randint(-5,5),R.randint(1,3)) for _ in range(n)]
 a[-1]=a[-1] or F(1);return a
cases=[(p(a),p(b),p(c)) for a,b,c in [(1,1,1),(2,2,2),(3,2,4),(4,3,4),(5,5,9),(4,5,3)]]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for p1,p2,q in cases:
  a=call(args(p1,q),mode);b=call(args(p2,q),mode);c=call(args(mul(p1,p2),q),mode);d=call(args([F(-2)*x for x in p1],q),mode);positive+=4
  assert F(c["resultant"])==F(a["resultant"])*F(b["resultant"])
  assert F(d["resultant"])==(-2)**(len(q)-1)*F(a["resultant"])
  assert c["common_root_over_algebraic_closure"]==(a["common_root_over_algebraic_closure"] or b["common_root_over_algebraic_closure"])
  assert c["left_degree"]==len(p1)+len(p2)-2 and c["right_degree"]==len(q)-1;checks+=5
  results.append((a,b,c,d))
 for a in ({},{"left":["0"],"right":["1"]},{"left":["1","0"],"right":["1"]},{"left":["1"]*10,"right":["1"]},{"left":["1/0"],"right":["1"]},{"left":[False],"right":["1"]}):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
