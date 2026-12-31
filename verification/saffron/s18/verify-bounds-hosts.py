"""Reviewed exact closed bounds on both hosts; no conversion bridge invocation."""
import hashlib,json,platform,subprocess
from pathlib import Path
from portable_lattice.l18.intervals.bounds_audit import audit
prior=json.loads(Path("prior.json").read_bytes())
assert hashlib.sha256(Path("prior.json").read_bytes()).hexdigest()=="32f335aadc698885b255019ea2be2bd7520f3512d1dcfe5a46d6cef4917447ed"
cases=[dict(id=c["id"],input={"claims":c["args"].get("normalized",c["args"]["claims"])},expected=c["expected"],reused=True) for c in prior["cases"][:3]]
def claim(s,lo,hi,rev="1"):
    return dict(measurement_id="synthetic",window_start="2026-01-01T00:00:00Z",window_end="2026-01-01T00:01:00Z",unit="mm",source_id=s,revision_id=rev,lower=lo,upper=hi)
tiny="0."+"0"*31+"1"
def proj(g):
    return {k:g[k] for k in ("unit","qualified","intersection","gap","pair_counts")}
def want(intersection,gap,pairs,qualified=True):
    return [dict(unit="mm",qualified=qualified,intersection=intersection,gap=gap,pair_counts=pairs)]
cases += [dict(id="32-decimal-place-touch",input={"claims":[claim("a","0",tiny),claim("b",tiny,"1")]},expected=want(dict(lower=tiny,upper=tiny),"0",dict(total=1,overlap=0,touching=1,disjoint=0)),reused=False),
dict(id="32-decimal-place-gap",input={"claims":[claim("a","0","1"),claim("b","1."+("0"*31)+"1","2")]},expected=want(None,tiny,dict(total=1,overlap=0,touching=0,disjoint=1)),reused=False),
dict(id="same-source-ambiguous",input={"claims":[claim("a","0","1"),claim("a","0","2","2"),claim("b","0","1")]},expected=want(None,None,None,False),reused=False),
dict(id="inverted-interval",input={"claims":[claim("a","1","0")]},expected="refused",reused=False)]
assert float("1."+("0"*31)+"1")==1.0
Path("requests.json").write_text(json.dumps([c["input"] for c in cases]))
js=json.loads(subprocess.check_output(["node","bounds-driver.mjs"],timeout=15,text=True))
assert len(js)==len(cases)
out=[]
for c,j in zip(cases,js):
    try:p=audit(c["input"]["claims"])
    except ValueError:
        assert c["expected"]=="refused" and j=={"refused":True}
        out.append(dict(**c,actual="refused",status="EXPECTED_REFUSAL"));continue
    # Both intentionally use different schema identifiers; Python has extra endpoint custody.
    p_schema=p.pop("schema");p_prov=p.pop("endpoint_validation")
    jj=j["result"];j_schema=jj.pop("schema")
    assert p==jj,(c["id"],p,jj)
    actual=[proj(g) for g in p["groups"]]
    assert actual==c["expected"],(c["id"],actual,c["expected"])
    if c["id"]=="same-source-ambiguous":assert p["groups"][0]["blocker_codes"]==["AMBIGUOUS_SOURCE"]
    out.append(dict(**c,actual=actual,common_result=p,full_common_equal=True,python_schema=p_schema,js_schema=j_schema,python_endpoint_validation=p_prov,status="PASS"))
def sha(name):return hashlib.sha256(Path(name).read_bytes()).hexdigest()
print(json.dumps(dict(source_pin="e0b61d03884c03fd2033ed3bf553f82cbbb8f292",sources={n:sha(n) for n in ("closed_bounds.mjs","portable_lattice/l18/intervals/bounds_audit.py","portable_lattice/l18/reconcile.py","prior.json","bounds-driver.mjs")},python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip(),cases=out,not_run=[dict(id="nonterminating-decimal-handoff-refusal",status="NOT_RUN",reason="Saffron bridge outside both interval targets")],negative_control="Binary64 collapses a 1e-32 gap near 1, but exact decimal gap in fixture is retained.",limits="Exact normalized inputs reused from S04; no unit conversion in either target. Different schema and Python endpoint validation excluded from parity; no physical measurement truth, browser, native or deployed."),sort_keys=True,separators=(",",":"),ensure_ascii=True))
