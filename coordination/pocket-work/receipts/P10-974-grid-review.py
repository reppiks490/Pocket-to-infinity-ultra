"""Independent decimal grid enclosure review of bounded ordinary numeric data."""
import sys,pathlib,json,subprocess,random
from fractions import Fraction as F
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from portable_enclosure import evaluate
from exact_count import decode
rng=random.Random(974);rows=[];points=fields=neg=0
for j in range(96):
 a=F(rng.randrange(-150,150),rng.randrange(1,31));b=a+F(rng.randrange(0,10),rng.randrange(1,31));p=j%4;m=10**p
 # independently enumerate grid inside a conservative integer neighborhood.
 start=int(a*m)-2;stop=int(b*m)+3
 candidates=[F(i,m) for i in range(start,stop+1)];points+=len(candidates)
 inside=[q for q in candidates if a<=q<=b];lower=max(q for q in candidates if q<=a);upper=min(q for q in candidates if q>=b)
 r=evaluate(dict(bounds=[str(a),str(b)],places=p));assert list(map(F,r["outer"]))==[lower,upper]
 assert r["inner"]==None if not inside else list(map(F,r["inner"]))==[inside[0],inside[-1]]
 assert decode(r["grid_points"])==len(inside) and F(r["lower_expansion"])==a-lower and F(r["upper_expansion"])==upper-b and r["schema_version"]==2;fields+=6
 rows.append(r)
for n in [0,1,2**53-1,2**53,2**53+1,10**32,10**180,10**256-1]:
 if n==0:r=evaluate(dict(bounds=["1/3","1/3"],places=0))
 else:r=evaluate(dict(bounds=["0",str(n-1)],places=0))
 assert decode(r["grid_points"])==n and r["grid_points"]["safe_number"]==(n if n<2**53 else None);fields+=2;rows.append(r)
for x in [dict(bounds=["2","1"],places=3),dict(bounds=["1/0","2"],places=2),dict(bounds=["0","2"],places=True),dict(bounds=["0","2"],places=33),dict(bounds=["0","2"],places=-1),dict(bounds=["0","1"*257],places=0)]:
 try:evaluate(x)
 except ValueError:neg+=1
 else:raise AssertionError("expected refusal")
script="const x=JSON.parse(require('fs').readFileSync(0,'utf8'));for(const r of x){const n=BigInt(r.grid_points.exact),v=r.grid_points.safe_number;if(n<=9007199254740991n){if(BigInt(v)!==n)process.exit(2)}else if(v!==null)process.exit(3)}console.log(x.length)"
r=subprocess.run(["node","-e",script],input=json.dumps(rows),text=True,capture_output=True,check=True);assert int(r.stdout)==len(rows)
print(json.dumps(dict(grid_cases=96,large_count_cases=8,enumerated_points=points,field_assertions=fields,refusals=neg,node_roundtrips=len(rows),scope="abstract decimal grid only; fixed evaluator, no standalone JSON duplicate-key qualification")))
