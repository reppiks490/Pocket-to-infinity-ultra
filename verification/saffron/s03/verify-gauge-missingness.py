"""S03 gauge missingness priority and observed-time denominator."""
import hashlib,json,platform
from pathlib import Path
from gauge_intervals import audit
PIN="db0b6da960390bb640a1d09b0a73bb60f70e61ae"
def req(rows,limit=5):
    return dict(samples=[dict(second=t,epoch=e,cumulative_micrometres=v) for t,e,v in rows],max_gap_seconds=limit)
def project(r):
    return dict(increments=[[x["status"],x["increment_micrometres"]] for x in r["intervals"]],observed=r["observed_micrometres"],observed_seconds=r["observed_seconds"],window_seconds=r["window_seconds"],complete=r["complete_within_supplied_window"],counts=r["interval_counts"])
def expected(seq,total,seconds,window,complete):
    return dict(increments=seq,observed=total,observed_seconds=seconds,window_seconds=window,complete=complete,counts={k:sum(x[0]==k for x in seq) for k in ("observed","gap","missing","epoch_change","decrease")})
cases=[]
def check(name,x,exp):
    try:actual=project(audit(x))
    except ValueError as e:actual=str(e)
    assert actual==exp,(name,actual,exp)
    cases.append(dict(id=name,input=x,expected=exp,actual=actual,status="refused_as_expected" if isinstance(exp,str) else "pass"))
rows=[(0,"A",0),(5,"A",0),(11,"A",None),(20,"B",None),(25,"B",4),(31,"B",3),(32,"B",2),(37,"B",5),(42,"B",5)]
seq=[["observed",0],["missing",None],["epoch_change",None],["missing",None],["gap",None],["decrease",None],["observed",3],["observed",0]]
check("priority-and-observed-denominator",req(rows),expected(seq,3,15,42,False))
check("all-missing-not-observed-zero",req([(0,"A",None),(5,"A",None)]),expected([["missing",None]],0,0,5,False))
check("measured-zero-complete",req([(0,"A",0),(5,"A",0)]),expected([["observed",0]],0,5,5,True))
check("post-missing-recovery",req([(0,"A",2),(1,"A",None),(2,"A",9),(7,"A",11)]),expected([["missing",None],["missing",None],["observed",2]],2,5,7,False))
for name,v in [("blank-reading",""),("numeric-string","0"),("bool-reading",False)]:
    check(name,req([(0,"A",0),(5,"A",v)]),"invalid gauge reading")
# False inference: use full window instead of observed duration or treat unknown delta as zero.
assert cases[0]["actual"]["observed_seconds"]==15!=42
assert cases[1]["actual"]["increments"][0][1] is None and cases[2]["actual"]["increments"][0][1]==0
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/native_data/gauge_intervals.py",source_sha256=hashlib.sha256(Path("gauge_intervals.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_full_window_denominator=42,expected_observed_seconds=15,detected=True),limitations="Supplied synthetic integer gauge observations only. No rate extrapolation, weather forecast, external measurement, native invocation or deployment."),sort_keys=True,indent=2))
