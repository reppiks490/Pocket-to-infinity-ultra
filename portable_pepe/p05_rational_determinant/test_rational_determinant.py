from fractions import Fraction
from itertools import permutations
import json,pathlib,random,subprocess,sys,math
p=pathlib.Path(__file__).with_name("rational_determinant.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),text=True,encoding="utf-8",capture_output=True,timeout=5)
def encoded(m):return [[list(map(str,(x.numerator,x.denominator))) for x in r] for r in m]
def reference(m):
    n=len(m)
    return sum(((-1)**sum(x[i]>x[j] for i in range(n) for j in range(i+1,n))*math.prod(m[i][x[i]] for i in range(n)) for x in permutations(range(n))),Fraction(0))
rng=random.Random(619);n=0
for size in range(1,5):
    for _ in range(18):
        m=[[Fraction(rng.randint(-4,4),rng.randint(1,7)) for _ in range(size)] for _ in range(size)]
        expect=reference(m);r=call({"matrix":encoded(m)});assert r.returncode==0
        v=json.loads(r.stdout);assert Fraction(int(v["numerator"]),int(v["denominator"]))==expect and v["singular"]==(expect==0);n+=1
m=[[Fraction(0) if i!=j else Fraction(1,1000000) for j in range(8)] for i in range(8)]
v=json.loads(call({"matrix":encoded(m)}).stdout);assert v["numerator"]=="1" and v["denominator"]==str(1000000**8);n+=1
bad=[{"matrix":[]},{"matrix":[[["1","0"]]]},{"matrix":[[["01","1"]]]},{"matrix":[[[1,"1"]]]},{"matrix":[[["1","1"],["1","1"]]]},{"matrix":[[["1000001","1"]]]},{"matrix":[[["-0","1"]]]},{"matrix":[[["1","1"]]*9 for _ in range(9)]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
