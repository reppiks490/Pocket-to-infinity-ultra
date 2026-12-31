import copy,hashlib,json,platform
from pathlib import Path
from multiset_delta import compare,InputError
sha=lambda b:hashlib.sha256(b).hexdigest()
before=[{"id":"absent"},{"id":"null","v":None},{"id":"blank","v":""},{"id":"zero","v":0},{"id":"duplicate","v":None},{"id":"duplicate","v":0},{"id":"stable","v":False}]
after=[{"id":"absent","v":None},{"id":"null"},{"id":"blank","v":0},{"id":"zero","v":""},{"id":"duplicate","v":None},{"id":"duplicate","v":""},{"id":"stable","v":False}]
def project(o):
    return {"counts":{k:o[k] for k in ("rows_before","rows_after","unchanged_rows","removed_rows","added_rows","duplicate_key_groups","unique_changed_groups")},"groups":{g["key"][0]:{"status":g["status"],"changes":g["changes"],"unchanged_count":g["unchanged_count"]} for g in o["groups"]}}
def change(b,a,**kw):return {"field":"v","before_present":b,"after_present":a,**kw}
def group(status,changes,unchanged=0):return {"status":status,"changes":changes,"unchanged_count":unchanged}
expected={"counts":{"rows_before":7,"rows_after":7,"unchanged_rows":2,"removed_rows":5,"added_rows":5,"duplicate_key_groups":1,"unique_changed_groups":4},
 "groups":{"absent":group("unique_changed",[change(False,True,after_value=None)]),"null":group("unique_changed",[change(True,False,before_value=None)]),"blank":group("unique_changed",[change(True,True,before_value="",after_value=0)]),"zero":group("unique_changed",[change(True,True,before_value=0,after_value="")]),"duplicate":group("duplicate_delta",[],1),"stable":group("unique_unchanged",[],1)}}
cases=[]
for name,b,a in [("missing-null-blank-zero",before,after),("reversed-order",list(reversed(before)),list(reversed(after)))]:
    inp={"before":b,"after":a,"key_fields":["id"]};result=compare(**inp);actual=project(result)
    assert actual==expected
    dup=next(g for g in result["groups"] if g["key"]==["duplicate"])
    assert dup["before_residual"]==[{"row":{"id":"duplicate","v":0},"count":1}]
    assert dup["after_residual"]==[{"row":{"id":"duplicate","v":""},"count":1}]
    cases.append({"id":name,"input":inp,"expected":expected,"actual":actual,"duplicate_residuals":{"before":dup["before_residual"],"after":dup["after_residual"]},"status":"PASS"})
wrong=copy.deepcopy(expected);wrong["groups"]["absent"]["status"]="unique_unchanged";assert cases[0]["actual"]!=wrong
for name,rows in [("missing-key",[{}]),("null-key",[{"id":None}])]:
    inp={"before":rows,"after":[],"key_fields":["id"]}
    try:compare(**inp)
    except InputError as e:
        assert str(e)=="key field is missing or null";cases.append({"id":name,"input":inp,"expected":str(e),"actual":str(e),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(name)
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_pepe/native_data/multiset_delta.py","ref":"daaab1b702d461363525f704d2b4dc624ab259f4","sha256":sha(Path("multiset_delta.py").read_bytes())},"python":platform.python_version(),"command":"python3 -B verify-multiset-missing.py > multiset-missing-result.json","cases":cases,"summary":{"passed":4,"failed":0,"positive":2,"refusals":2},"negative_control":"wrong absent/null equivalence detected","limits":"Synthetic keyed snapshots only; field-level changes only for unique groups, no duplicate alignment, imputation or deployment."},indent=2))
