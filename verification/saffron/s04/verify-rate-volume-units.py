import copy,hashlib,json,platform
from fractions import Fraction as Q
from pathlib import Path
from discharge_volume import calculate
sha=lambda b:hashlib.sha256(b).hexdigest()
def row(t,v,u):
    return {"type":"Feature","properties":{"time_series_id":"SYN-A","monitoring_location_id":"SYN-SITE","parameter_code":"00060","statistic_id":"00000","unit_of_measure":u,"time":"2026-01-01T00:00:"+t+"Z","value":v,"approval_status":"Approved","qualifier":None}}
def packet(pts,u):
    return {"model":"linear_between_adjacent_accepted_samples","max_gap_seconds":2,"collection":{"type":"FeatureCollection","features":[row(t,v,u) for t,v in pts]}}
def q(x):
    x=Q(x);return f"{x.numerator}/{x.denominator}"
def project(o):
    return {k:o[k] for k in ["rate_unit","volume_unit","included_volume_exact","included_seconds_exact","omitted_seconds_exact","row_reason_counts","interval_reason_counts"]}
def call(p):
    raw=json.dumps(p,sort_keys=True,separators=(",",":")).encode();o=calculate(p,raw);assert o["input_sha256"]==sha(raw);return project(o)
cases=[]
def check(name,p,vol,rate,unit,rows):
    expected={"rate_unit":rate,"volume_unit":unit,"included_volume_exact":q(vol),"included_seconds_exact":"5/4","omitted_seconds_exact":"0/1","row_reason_counts":{"accepted":rows},"interval_reason_counts":{"included":rows-1}}
    actual=call(p);assert actual==expected,(name,actual,expected)
    cases.append({"id":name,"input":p,"expected":expected,"actual":actual,"status":"PASS"})
# Exact international foot = 0.3048 metre; cubic conversion, no floating approximation.
factor=Q(3048,10000)**3;assert factor==Q("0.028316846592")
# Independently integrate the two linear pieces: (1+2)/2*(1/4) + (2+3)/2*1.
vol=Q(3,2)*Q(1,4)+Q(5,2);assert vol==Q(23,8)
ft=[("00","1"),("00.250000","2"),("01.250000","3")]
metres=[("00","0.028316846592"),("00.250000","0.056633693184"),("01.250000","0.084950539776")]
check("foot-rate-times-time",packet(ft,"ft3/s"),vol,"ft3/s","ft3",3)
check("metre-rate-times-time",packet(metres,"m3/s"),vol*factor,"m3/s","m3",3)
assert Q(cases[1]["actual"]["included_volume_exact"])/Q(cases[0]["actual"]["included_volume_exact"])==factor
# Subdivide the same piecewise linear curve, preserving volume exactly.
check("split-linear-piece",packet([("00","1"),("00.125000","1.5"),("00.250000","2"),("00.750000","2.5"),("01.250000","3")],"ft3/s"),vol,"ft3/s","ft3",5)
wrong=vol*Q("0.3048");assert wrong!=Q(cases[1]["actual"]["included_volume_exact"])
for name,p,reason in [("volume-as-rate",packet(ft,"ft3"),"unsupported_discharge_scope"),("unconverted-mixed-rates",packet(ft,"ft3/s"),"mixed_series_or_units")]:
    if name=="unconverted-mixed-rates":p["collection"]["features"][1]["properties"]["unit_of_measure"]="m3/s"
    try:call(p)
    except ValueError as e:assert str(e)==reason;cases.append({"id":name,"input":p,"expected":reason,"actual":str(e),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(name)
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_alpha_quarry/v2/aq13/discharge_volume/discharge_volume.py","ref":"8e2d48777381fa5dc2c4cf44fe44969db477a299","sha256":sha(Path("discharge_volume.py").read_bytes())},"python":platform.python_version(),"command":"python3 -B verify-rate-volume-units.py > rate-volume-units-result.json","factor_m3_per_ft3":q(factor),"dimension":"L^3/T times T = L^3","cases":cases,"summary":{"passed":5,"failed":0,"positive":3,"refusals":2},"negative_control":"linear rather than cubic factor detected","limits":"Synthetic exact interpolation model; no conversion inside candidate, no real measurement, live fetch, operational flow inference or deployment."},indent=2))
