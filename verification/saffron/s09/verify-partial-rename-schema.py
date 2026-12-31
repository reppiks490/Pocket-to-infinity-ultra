import json,hashlib,platform
from pathlib import Path
from rename_fields import rename
def exact(v):return json.dumps(v,ensure_ascii=True,separators=(",",":"))
def run():
    cases=[]
    vectors=[
      ("partial-chain", [{"A":None,"B":False,"Keep":-0.0},{"B":0,"Keep":""},{"A":0.0},{}], [["A","B"],["B","C"]], [{"B":None,"C":False,"Keep":-0.0},{"C":0,"Keep":""},{"B":0.0},{}], [["B","A"],["C","B"]],4),
      ("chain-with-absent-middle", [{"A":True,"Keep":0},{"Keep":None}], [["A","B"],["B","C"]],[{"B":True,"Keep":0},{"Keep":None}],[["B","A"],["C","B"]],1),
      ("identity-and-empty-source", [{"A":0,"B":False},{}], [["A","A"],["absent","C"]],[{"A":0,"B":False},{}],[["A","A"],["C","absent"]],0),
      ("nonadjacent-field-order", [{"Z":0,"A":False,"Keep":None,"B":-0.0}], [["A","B"],["B","C"]],[{"Z":0,"B":False,"Keep":None,"C":-0.0}],[["B","A"],["C","B"]],2),
      ("no-rows", [], [["A","B"]], [], [["B","A"]],0),
    ]
    for name,rows,mapping,expected_rows,inverse,count in vectors:
        a={"rows":rows,"mapping":mapping}
        expected={"rows":expected_rows,"inverse":inverse,"renamed_cells":count}
        actual=rename(a)
        assert exact(actual)==exact(expected),(name,actual,expected)
        restored=rename({"rows":actual["rows"],"mapping":actual["inverse"]})["rows"]
        assert exact(restored)==exact(rows)
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"restored":restored,"status":"PASS"})
    for name,a in [
      ("collision-only-other-row",{"rows":[{"A":1},{"B":None}],"mapping":[["A","B"]]}),
      ("absent-source-target-occupied",{"rows":[{"B":0}],"mapping":[["absent","B"]]}),
      ("chain-end-unmapped",{"rows":[{"A":1},{"C":None}],"mapping":[["A","B"],["B","C"]]}),
      ("extra-envelope-field",{"rows":[],"mapping":[["A","B"]],"extra":None}),
      ("malformed-pair",{"rows":[],"mapping":[["A","B","C"]]}),
    ]:
        try:rename(a)
        except ValueError:actual="ValueError"
        else:raise AssertionError(name)
        cases.append({"id":name,"input":a,"expected":"ValueError","actual":actual,"status":"EXPECTED_REFUSAL"})
    wrong=[{"B":None,"C":False,"Keep":0.0},{"C":False,"Keep":""},{"B":0},{}]
    assert exact(cases[0]["actual"]["rows"])!=exact(wrong)
    assert cases[0]["actual"]["renamed_cells"]!=len(vectors[0][2])
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(Path(__file__).with_name("rename_fields.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"positive_count":5,"refusal_count":5,"countercontrols":{"typed_null_zero_and_signed_zero":"DETECTED","mapping_count_as_renamed_cells":"DETECTED"},"scope":"standalone literal record rename only; no native host, spreadsheets, files or production"}
if __name__=="__main__":print(json.dumps(run(),indent=2,ensure_ascii=True))
