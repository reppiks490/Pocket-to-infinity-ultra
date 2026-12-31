import hashlib,json,math,platform
from pathlib import Path
from rational_dot import rational_dot
p=Path(__file__).parent
def oracle(a):
 ns=[];ds=[]
 for l,r in zip(a["left"],a["right"]):
  ns.append(int(l[0])*int(r[0]));ds.append(int(l[1])*int(r[1]))
 d=math.lcm(*ds);n=sum(x*(d//y) for x,y in zip(ns,ds));g=math.gcd(n,d)
 return {"numerator":str(n//g),"denominator":str(d//g),"terms":len(ns),"scope":"EXACT_RATIONAL_DOT_PRODUCT"}
def request(l,r):return {"left":[list(map(str,x)) for x in l],"right":[list(map(str,x)) for x in r]}
primes=[2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109,113,127,131]
a=request([(1,x) for x in primes],[(1,x) for x in primes])
b=request([(1000000000,1),(1,1000000000),(-1000000000,1)],[(1000000000,1),(1,1000000000),(1000000000,1)])
cases=[("32-distinct-squared-denominators",a),("32-reversed-term-order",{"left":list(reversed(a["left"])),"right":list(reversed(a["right"]))}),("tiny-residual-between-large-terms",b)]
rows=[]
for id,arg in cases:
 exp=oracle(arg);got=rational_dot(arg);assert got==exp
 rows.append({"id":id,"args":arg,"expected":exp,"actual":got,"pass_":True})
assert rows[0]["actual"]==rows[1]["actual"]
assert len(rows[0]["actual"]["denominator"])>100
assert rows[2]["actual"]["numerator"]=="1" and rows[2]["actual"]["denominator"]=="1000000000000000000"
naive=0.0
for l,r in zip(b["left"],b["right"]):naive+=(int(l[0])/int(l[1]))*(int(r[0])/int(r[1]))
assert naive==0.0
for id,arg in [("33-terms-refused",request([(1,1)]*33,[(1,1)]*33)),("negative-zero-spelling-refused",{"left":[["-0","1"]],"right":[["1","1"]]}),("denominator-over-limit",request([(1,1000000001)],[(1,1)]))]:
 try:rational_dot(arg);actual="accepted"
 except ValueError:actual="refused"
 assert actual=="refused"
 rows.append({"id":id,"args":arg,"expected":"refused","actual":actual,"pass_":True})
print(json.dumps({"target_commit":"a95d82db1019157b0c17f49c13caba6b03be8b21","target_sha256":hashlib.sha256((p/"rational_dot.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":rows,"passed":len(rows),"negative_control":{"naive_binary64":naive,"exact_residual":"1/1000000000000000000"},"scope":"Actual isolated fixed rational dot arithmetic; independent integer LCM/GCD oracle; no workbook/formula evaluator, no live data."},indent=2))
