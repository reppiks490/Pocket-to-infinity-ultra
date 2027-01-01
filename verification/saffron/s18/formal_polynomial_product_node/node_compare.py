"""Cross-runtime exact rational comparison, original bounded formal algebra."""
import subprocess,json,random
from fractions import Fraction as F
from polynomial_product import evaluate
def main():
    rng=random.Random(731607)
    cases=[]
    for _ in range(240):
        cases.append(([str(F(rng.randint(-80,80),rng.randint(1,37))) for i in range(rng.randint(1,10))],[str(F(rng.randint(-80,80),rng.randint(1,37))) for i in range(rng.randint(1,10))]))
    for i in range(60):cases.append(([str(100000000000+i),str(F(1,999999999989-i)),str(-100000000000-i)],["1","1","1"]))
    cases.extend([(["1"]*32,["1"]*32),(["0"]*32,["-1"]*32)])
    js=json.loads(subprocess.check_output(["node","node_oracle.mjs"],input=json.dumps(cases).encode(),timeout=30))
    checks=naive=0
    for i,((a,b),got) in enumerate(zip(cases,js)):
        want=evaluate({"left":a,"right":b})["coefficients"];assert got==want,(i,got,want)
        checks+=len(got)
        if 240<=i<300:naive+=int(float(F(a[0]))+float(F(a[1]))+float(F(a[2]))==0 and F(got[2])!=0)
    assert len(js)==len(cases)
    altered=js[0][:];altered[0]=str(F(altered[0])+1)
    assert altered!=evaluate({"left":cases[0][0],"right":cases[0][1]})["coefficients"]
    print(json.dumps({"cases":len(cases),"coefficient_checks":checks,"naive_float_cancellations":naive,"mismatches":0,"altered_coefficient_rejected":True,"scope":"Independent BigInt rational formal polynomial coefficient product; no actual Pocket host or physical signal interpretation."},sort_keys=True,indent=2))
if __name__=="__main__":main()
