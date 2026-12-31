import copy,hashlib,json,platform
from fractions import Fraction as Q
from decimal import Decimal
from pathlib import Path
from calibration import evaluate,Refusal
def req(rows,policy="include"):
    return {"edges":["0","0.5","0.7","1"],"empty_bins":policy,"observations":[{"probability":p,"event":y} for p,y in rows]}
def run(p):
    v=copy.deepcopy(p);v["edges"]=[Decimal(x) for x in v["edges"]]
    for row in v["observations"]:row["probability"]=Decimal(row["probability"])
    return evaluate(v)
def q(v):return str(Q(v))
def project(o):
    return {"count":o["count"],"rate":o["event_rate"],"counts":[b["count"] for b in o["bins"]],"empty":o["empty_bin_count"],"weighted_raw_brier":[b["weighted_raw_brier"] for b in o["bins"]],"totals":{k:o["grouped_decomposition"][k] for k in ["reliability","resolution","uncertainty","raw_brier","group_mean_brier","residual"]},"tie_residual":o["exact_probability_decomposition"]["residual"]}
rows=[("0.25",0)]*8+[("0.75",1),("0.75",0)]
expected={"count":10,"rate":"1/10","counts":[8,0,2],"empty":1,"weighted_raw_brier":["1/20",None,"1/16"],"totals":{"reliability":"1/16","resolution":"1/25","uncertainty":"9/100","raw_brier":"9/80","group_mean_brier":"9/80","residual":"0"},"tie_residual":"0"}
# Independently verify exact empirical mean score and decomposition for the fixed groups.
assert sum((Q(p)-y)**2 for p,y in rows)/len(rows)==Q(9,80)
assert Q(8,10)*Q(1,16)+Q(2,10)*Q(1,16)==Q(1,16)
assert Q(8,10)*Q(1,100)+Q(2,10)*Q(16,100)==Q(1,25)
cases=[]
def check(name,p,expected):
    actual=project(run(p));assert actual==expected,(name,actual,expected)
    cases.append({"id":name,"input":p,"expected":expected,"actual":actual,"status":"PASS"})
check("concentrated-count-weight",req(rows),expected)
rep=copy.deepcopy(expected);rep["count"]=30;rep["counts"]=[24,0,6]
check("uniform-triplication-weight-invariance",req(list(reversed(rows))*3),rep)
omit=copy.deepcopy(expected);omit["counts"]=[8,2];omit["weighted_raw_brier"]=["1/20","1/16"]
check("empty-bin-omit-does-not-renormalize",req(rows,"omit"),omit)
p=req(rows,"reject")
try:run(p)
except Refusal as e:
    assert str(e)=="empty_bin";cases.append({"id":"empty-bin-reject","input":p,"expected":"empty_bin","actual":str(e),"status":"EXPECTED_REFUSAL"})
else:raise AssertionError("expected empty-bin refusal")
wrong=(Q(1,16)+Q(5,16))/2;assert wrong==Q(3,16) and wrong!=Q(expected["totals"]["raw_brier"])
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_alpha_quarry/v2/aq07/calibration.py","ref":"37744f32a69e043c792874c9d41e2f75c1a6968f","sha256":hashlib.sha256(Path("calibration.py").read_bytes()).hexdigest()},"python":platform.python_version(),"command":"python3 -B verify-empirical-bin-weights.py > empirical-bin-weights-result.json","cases":cases,"summary":{"passed":4,"failed":0,"positive":3,"refusals":1},"negative_control":{"wrong_equal_bin_brier":str(wrong),"correct_sample_weighted_brier":"9/80"},"limits":"Empirical count-weighted Brier only, not arbitrary weights, quantile calculation, probability calibration outside supplied synthetic samples, forecast skill or deployment."},indent=2))
