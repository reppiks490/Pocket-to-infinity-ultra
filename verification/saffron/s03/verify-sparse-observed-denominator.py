import json,hashlib,platform
from fractions import Fraction
from pathlib import Path
from sparse_records import encode,decode
def stats(rows,k):
    absent=null=blank=other=0;nums=[]
    for row in rows:
        if k not in row:absent+=1;continue
        v=row[k]
        if v is None:null+=1
        elif type(v) is str and v=="":blank+=1
        elif type(v) in (int,float):nums.append(Fraction(v))
        else:other+=1
    return {"absent":absent,"null":null,"blank":blank,"other":other,"observed":len(nums),"sum":str(sum(nums)),"mean":str(sum(nums)/len(nums)) if nums else None}
def run():
    vectors=[
      ("mixed-observation",[{},{"x":None},{"x":""},{"x":False},{"x":"0"},{"x":0},{"x":6},{"x":-0.0}],{"absent":1,"null":1,"blank":1,"other":2,"observed":3,"sum":"6","mean":"2"}),
      ("no-numeric",[{},{"x":None},{"x":""},{"x":True}],{"absent":1,"null":1,"blank":1,"other":1,"observed":0,"sum":"0","mean":None}),
      ("zero-only",[{},{"x":0},{"x":0.0}],{"absent":1,"null":0,"blank":0,"other":0,"observed":2,"sum":"0","mean":"0"}),
      ("signed-sum",[{"x":-3},{"x":0.5},{"x":None},{"x":2.5}],{"absent":0,"null":1,"blank":0,"other":0,"observed":3,"sum":"0","mean":"0"}),
    ]
    cases=[]
    for name,rows,expected in vectors:
        a={"columns":["x"],"rows":rows}
        packed=encode(a)
        restored=decode(json.loads(json.dumps(packed,allow_nan=False)))["rows"]
        actual=stats(restored,"x");assert actual==expected
        assert stats(rows,"x")==expected
        assert json.dumps(restored,sort_keys=True)==json.dumps(rows,sort_keys=True)
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"packed":packed,"status":"PASS"})
    for name,packed in [
      ("absent-mask-with-null",{"columns":["x"],"records":[{"present":"0","values":[None]}]}),
      ("present-mask-with-no-value",{"columns":["x"],"records":[{"present":"1","values":[]}]}),
    ]:
        try:decode(packed)
        except ValueError as e:actual=str(e)
        else:raise AssertionError(name)
        expected="Invalid compact value count";assert actual==expected
        cases.append({"id":name,"input":packed,"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL"})
    assert cases[0]["actual"]["mean"]!=str(Fraction(6,8))
    assert cases[1]["actual"]["mean"] is None and cases[2]["actual"]["mean"]=="0"
    return {"source_pin":"64cee0bbf864a68bc83098841e2e5c7b6b606d55","source_sha256":hashlib.sha256(Path(__file__).with_name("sparse_records.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"all_rows_denominator":"DETECTED","no_observation_as_zero_mean":"DETECTED"},"scope":"fixture-owned descriptive summary after exact sparse roundtrip; product codec does not calculate statistics; repeat malformed mask controls were producer cases; no native invocation"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
