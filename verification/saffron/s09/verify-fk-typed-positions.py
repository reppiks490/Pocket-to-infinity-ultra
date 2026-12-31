import copy,hashlib,json,platform
from pathlib import Path
from foreign_key_audit import audit
P=[{"id":v,"group":"x"} for v in [True,1,1.0,"1",0.0,-0.0,"",""]]+[{"id":None},{"group":"x","id":None}]
C=[{"k":v,"g":"x"} for v in [True,1,1.0,"1",0.0,-0.0,"",0]]+[{"k":None},{"k":None,"g":"x"},{"g":"x"},{"k":1,"g":"y"}]
def row(i,status,**kw):return {"index":i,"status":status,**kw}
parents=[row(i,"unique") for i in range(6)]+[row(6,"duplicate",group_id=0),row(7,"duplicate",group_id=0),row(8,"absent",absent_positions=[1],null_positions=[0]),row(9,"null",absent_positions=[],null_positions=[0])]
children=[row(i,"valid",parent_index=i) for i in range(6)]+[row(6,"ambiguous",group_id=0),row(7,"orphan"),row(8,"absent",absent_positions=[1],null_positions=[0]),row(9,"null",absent_positions=[],null_positions=[0]),row(10,"absent",absent_positions=[0],null_positions=[]),row(11,"orphan")]
expected={"parent_keys":["id","group"],"child_keys":["k","g"],"parents":parents,"children":children,"duplicate_parent_groups":[{"group_id":0,"parent_indices":[6,7]}],"counts":{"parents":{"input":10,"unique":6,"duplicate":2,"absent":1,"null":1},"children":{"input":12,"valid":6,"ambiguous":1,"orphan":2,"absent":2,"null":1}}}
cases=[]
def test(name,inp,e):
    actual=audit(**inp);assert actual==e,(name,actual,e)
    for c in actual["counts"].values():assert c["input"]==sum(v for k,v in c.items() if k!="input")
    cases.append({"id":name,"input":inp,"expected":e,"actual":actual,"status":"PASS"})
inp={"parents":P,"children":C,"parent_keys":["id","group"],"child_keys":["k","g"]}
test("typed-composite-and-signed-zero",inp,expected)
swapped=copy.deepcopy(inp);swapped["parent_keys"].reverse();swapped["child_keys"].reverse()
e=copy.deepcopy(expected);e["parent_keys"].reverse();e["child_keys"].reverse()
for rowset in [e["parents"],e["children"]]:
    for r in rowset:
        for k in ["absent_positions","null_positions"]:
            if k in r:r[k]=[1-x for x in r[k]]
test("ordered-key-positions-preserved",swapped,e)
wrong=copy.deepcopy(expected);wrong["children"][5]["parent_index"]=4;assert wrong!=cases[0]["actual"]
for label,mut,reason in [("repeated-key-field",lambda p:p.update(parent_keys=["id","id"]),"Repeated key field."),("ignored-payload-not-scalar",lambda p:p["children"][0].update(extra=[]),"Expected a portable JSON scalar.")]:
    p=copy.deepcopy(inp);mut(p)
    try:audit(**p)
    except ValueError as err:assert str(err)==reason;cases.append({"id":label,"input":p,"expected":reason,"actual":str(err),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(label)
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_pepe/native_data/foreign_key_audit.py","ref":"daaab1b702d461363525f704d2b4dc624ab259f4","sha256":hashlib.sha256(Path("foreign_key_audit.py").read_bytes()).hexdigest()},"python":platform.python_version(),"command":"python3 -B verify-fk-typed-positions.py > fk-typed-positions-result.json","cases":cases,"summary":{"passed":4,"failed":0,"positive":2,"refusals":2},"negative_control":"incorrect signed-zero parent index detected","limits":"Synthetic exact typed keys, no join, database or deployed schema migration."},indent=2))
