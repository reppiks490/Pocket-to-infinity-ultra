import json,subprocess,random,hashlib
from pathlib import Path
from curve_difference import evaluate
from fractions import Fraction as F
def main():
    rng=random.Random(7518);ds=[]
    for i in range(180):
        def gen():return [[str(x),str(F(rng.randrange(-20,21),rng.randrange(1,9)))] for x in sorted(rng.sample(range(-10,20),rng.randint(2,10)))]
        ds.append({"left":gen(),"right":gen()})
    for i in range(60):
        y=100000000000+i
        ds.append({"left":[["0",f"{y}.000000000001"],["1",f"{y}.000000000003"]],"right":[["0",str(y)],["1",str(y)]]})
    ds.append({"left":[[str(i*2),"1"] for i in range(32)],"right":[[str(i*2+1),"0"] for i in range(32)]})
    raw=json.dumps(ds).encode();cmd=["node","node_oracle.mjs"];out=subprocess.check_output(cmd,input=raw);assert out==subprocess.check_output(cmd,input=raw)
    checks=0;lost=0
    for d,j in zip(ds,json.loads(out),strict=True):
        p=evaluate(d);rows=[[s[k] for k in ("start","end","difference_start","difference_end","signed_area","absolute_area","interior_crossing")] for s in p["segments"]]
        assert j=={"length":p["compared_length"],"signed":p["signed_area"],"absolute":p["absolute_area"],"rows":rows}
        checks+=3+7*len(rows)
        if d in ds[180:240]:lost+=int(float(d["left"][0][1])==float(d["right"][0][1]) and F(p["absolute_area"])>0)
    assert lost==60
    return {"cases":len(ds),"exact_checks":checks,"naive_float_collapse":lost,"mismatches":0,"node":"24.24.0","oracle_sha256":hashlib.sha256(Path("node_oracle.mjs").read_bytes()).hexdigest(),"scope":"Independent Node BigInt arithmetic reference for complete abstract curves, not installed host or full schema parity"}
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
