"""Exact tail-depletion oracle, independent of the producer's interval-overlap calculation."""
from collections import defaultdict
from fractions import Fraction as F
import hashlib,json,random,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1])
pin="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"weighted_trim.py").read_bytes())==pin
def oracle(rows,trim):
    bins=defaultdict(F)
    for v,w in rows:
        if F(w):bins[F(v)]+=F(w)
    order=sorted(bins);total=sum(bins.values());cut=total*F(trim)
    active=dict(bins)
    for values in (order,list(reversed(order))):
        remaining=cut
        for v in values:
            removed=min(remaining,active[v]);active[v]-=removed;remaining-=removed
            if not remaining:break
        assert remaining==0
    keep=[v for v in order if active[v]]
    lo,hi=keep[0],keep[-1]
    mid=total/2
    for v in order:
        mid-=bins[v]
        if mid<=0:median=v;break
    return {"mean":str(sum(v*w for v,w in bins.items())/total),"median":str(median),
      "trimmed_mean":str(sum(v*active[v] for v in order)/sum(active.values())),
      "winsorized_mean":str(sum(max(lo,min(hi,v))*w for v,w in bins.items())/total),
      "total_weight":str(total),"retained_weight":str(sum(active.values())),"trimmed_weight_each_tail":str(cut),
      "retained_min":str(lo),"retained_max":str(hi),
      "bins":[{"value":str(v),"weight":str(bins[v]),"retained_weight":str(active[v])} for v in order]}
def verify(name,rows,trim):
    raw=json.dumps({"trim_each_tail":trim,"observations":[{"value":v,"weight":w} for v,w in rows]},sort_keys=True).encode()
    p=subprocess.run([sys.executable,"-B",str(root/"weighted_trim.py")],input=raw,capture_output=True,timeout=20)
    assert p.returncode==0,p.stderr
    output=json.loads(p.stdout);expected=oracle(rows,trim)
    assert all(output[k]==v for k,v in expected.items()),name
    assert output["input_sha256"]==sha(raw)
    wrong=dict(expected,trimmed_mean="0" if expected["trimmed_mean"]!="0" else "1")
    assert any(output[k]!=v for k,v in wrong.items())
    return {"id":name,"rows":len(rows),"input_sha256":sha(raw),"output_sha256":sha(p.stdout),"output_bytes":len(p.stdout),"mean_string_length":len(output["mean"]),"trimmed_mean_string_length":len(output["trimmed_mean"]),"bin_count":len(output["bins"]),"exact_independent_tail_depletion":True,"wrong_mean_control_detected":True}
rows=[(f"{(-1)**i*(i+1)}/{999999999989-2*i}",f"{i+1}/{999999999937-2*i}") for i in range(64)]
cases=[verify("max64_large_heterogeneous_denominators",rows,"1/7"),verify("near_half_large_denominators",rows,"499999999998/999999999999")]
rng=random.Random(237);scrambled=rows[:];rng.shuffle(scrambled)
cases.append(verify("permuted_64_heterogeneous_denominators",scrambled,"1/7"))
cases.append(verify("equal_value_combines_exact_weights", [("1/3","1/999999999989"),("2/6","1/999999999937"),("-2/5","1/999999999893"),("2/7","0")],"1/3"))
raw=json.dumps({"trim_each_tail":"0","observations":[{"value":"1/1000000000000","weight":"1"}]}).encode()
p=subprocess.run([sys.executable,"-B",str(root/"weighted_trim.py")],input=raw,capture_output=True)
assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated source CLI, independent exact tail subtraction, not native transport or browser","source_ref":"02f23f7e109950669111fbde9fbd56d924f94438","source_sha256":pin,"python":sys.version.split()[0],"cases":cases,"refusal":{"input_sha256":sha(raw),"reason":p.stderr.decode().strip()}},sort_keys=True,indent=2))
