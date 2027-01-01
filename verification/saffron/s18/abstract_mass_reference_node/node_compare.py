"""Independent BigInt rational abstract mass-reference comparison."""
import json,itertools,random,subprocess
from fractions import Fraction as F
from mass_reference import evaluate
def table(m):return dict(rows=[str(i) for i in range(len(m))],columns=[str(j) for j in range(len(m[0]))],values=m)
def main():
    rng=random.Random(741637)
    cases=[[[str(a),str(b)],[str(c),str(d)]] for a,b,c,d in itertools.product(range(4),repeat=4)]
    cases.extend([[str(F(rng.randint(0,60),rng.randint(1,19))) for j in range(4)] for i in range(3)] for _ in range(100))
    cases.extend([[str(10**11+i),str(F(1,999999999989-i))],["0","1"]] for i in range(60))
    cases.append([["1"]*8 for _ in range(8)])
    js=json.loads(subprocess.check_output(["node","node_oracle.mjs"],input=json.dumps(cases).encode(),timeout=30))
    checks=naive=0
    for i,(m,g) in enumerate(zip(cases,js)):
        r=evaluate(table(m));want={"reference_defined":r["reference_defined"],"total":r["total"],"cells":[[x["reference"],x["difference"]] for x in r["cells"]],"normalized_half_l1":r["normalized_half_l1"]}
        assert want==g,i;checks+=3+2*len(g["cells"])
        if 356<=i<416:
            # Native float loses tiny supplied mass in the row total.
            naive+=int(float(F(m[0][0]))+float(F(m[0][1]))==float(F(m[0][0])))
    assert len(js)==len(cases)
    altered=dict(js[1]);altered["total"]="999999";assert altered!=js[1]
    print(json.dumps({"cases":len(cases),"exact_checks":checks,"naive_float_loss_cases":naive,"mismatches":0,"altered_total_rejected":True,"scope":"Synthetic abstract rational reference only; independent Node oracle, not an installed Pocket host."},sort_keys=True,indent=2))
if __name__=="__main__":main()
