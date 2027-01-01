import random,json,subprocess,hashlib
from fractions import Fraction as F
from pathlib import Path
from category_partition import evaluate
def main():
    rng=random.Random(7618);ds=[]
    for i in range(240):
        def gen():
            pts=sorted(rng.sample(range(-30,30),2*rng.randint(0,16)))
            return [dict(start=str(F(a,7)),end=str(F(b,7)),label=rng.choice("abc")) for a,b in zip(pts[::2],pts[1::2])]
        ds.append(dict(domain=["-5","5"],left=gen(),right=gen()))
    for i in range(60):
        y=100000000000+i;ds.append(dict(domain=[str(y),str(y+1)],left=[dict(start=str(y),end=f"{y}.000000000001",label="a")],right=[]))
    ds.append(dict(domain=["0","129"],left=[dict(start=str(4*i+1),end=str(4*i+2),label="a") for i in range(32)],right=[dict(start=str(4*i+3),end=str(4*i+4),label="b") for i in range(32)]))
    raw=json.dumps(ds).encode();out=subprocess.check_output(["node","node_oracle.mjs"],input=raw);assert out==subprocess.check_output(["node","node_oracle.mjs"],input=raw)
    checks=lost=0
    for i,(d,j) in enumerate(zip(ds,json.loads(out),strict=True)):
        p=evaluate(d);assert j==dict(categories=[x["length"] for x in p["categories"]],joint=p["joint_known_length"],fraction=p["match_fraction_given_joint"],domain=p["domain_length"]);checks+=8
        if 240<=i<300:lost+=int(float(d["left"][0]["start"])==float(d["left"][0]["end"]) and F(j["categories"][2])>0)
    assert lost==60
    return dict(cases=len(ds),exact_checks=checks,naive_float_collapse=lost,mismatches=0,node="24.24.0",oracle_sha256=hashlib.sha256(Path("node_oracle.mjs").read_bytes()).hexdigest(),scope="Independent Node BigInt pairwise intersection reference, complete supplied labels only, not installed host or schema parity")
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
