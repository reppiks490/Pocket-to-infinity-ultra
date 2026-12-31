"""Independent finite-unit oracle for reviewed exact weighted-trim and CSV sources."""
import csv, io, json, math, random, hashlib
from collections import Counter
from fractions import Fraction as F
from weighted_trim import evaluate
from trim_csv import export

def receipt(raw):
    x=evaluate(raw)
    rows=list(csv.reader(io.StringIO(export(raw).decode("utf8"),newline=""),strict=True))
    assert rows[0]==["kind","key","value","weight","retained_weight"]
    got={"bins":[]}
    for kind,key,v,w,t in rows[1:]:
        assert not any(s.startswith(("=","+","-","@")) for s in (kind,key,v,w,t))
        if kind=="field":got[key]=int(v[2:]) if v[:2]=="i:" else v[2:]
        else:got["bins"].append({"value":key[2:],"weight":w[2:],"retained_weight":t[2:]})
    assert got==x
    return x
def run():
    rng=random.Random(92431)
    for case in range(192):
        obs=[(F(rng.randrange(-20,21),rng.randrange(1,7)),F(rng.randrange(0,9),rng.randrange(1,7))) for _ in range(rng.randrange(1,11))]
        if not any(w for _,w in obs):obs[0]=(obs[0][0],F(1))
        scale=math.lcm(*(w.denominator for _,w in obs))
        expanded=sorted(v for v,w in obs for _ in range(int(w*scale)))
        k=rng.randrange((len(expanded)-1)//2+1)
        middle=expanded[k:len(expanded)-k];winsor=[max(middle[0],min(middle[-1],v)) for v in expanded]
        raw=json.dumps({"trim_each_tail":str(F(k,len(expanded))),"observations":[{"value":str(v),"weight":str(w)} for v,w in obs]}).encode()
        x=receipt(raw)
        assert F(x["mean"])==sum(expanded)/len(expanded)
        assert F(x["trimmed_mean"])==sum(middle)/len(middle)
        assert F(x["winsorized_mean"])==sum(winsor)/len(winsor)
        assert F(x["median"])==expanded[(len(expanded)-1)//2]
        assert F(x["retained_weight"])==F(len(middle),scale)
        assert x["input_sha256"]==hashlib.sha256(raw).hexdigest()
        for row in x["bins"]:
            v=F(row["value"]);assert F(row["weight"])==F(Counter(expanded)[v],scale);assert F(row["retained_weight"])==F(Counter(middle)[v],scale)
    cases=[b'{}',b'null',b'{"trim_each_tail":"0","observations":[]}',b'{"trim_each_tail":"0","observations":[{"value":"1","weight":"0"}]}',b'{"trim_each_tail":"1/2","observations":[{"value":"1","weight":"1"}]}',b'{"trim_each_tail":"0","observations":[{"value":"1/0","weight":"1"}]}',b'{"trim_each_tail":"0","observations":[{"value":"1","weight":"-1"}]}',b'{"trim_each_tail":"0","observations":[{"value":"NaN","weight":"1"}]}',b'{"trim_each_tail":"0","trim_each_tail":"0","observations":[]}',b'\xff',b' '*65537]
    for raw in cases:
        for f in (evaluate,export):
            try:f(raw)
            except (ValueError,UnicodeError):pass
            else:raise AssertionError("invalid candidate accepted")
    print("192 fractional weighted cases; 192 full CSV typed roundtrips; 22 matched refusals")
if __name__=="__main__":run()
