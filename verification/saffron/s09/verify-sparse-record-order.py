import json,hashlib,platform
from pathlib import Path
from sparse_records import encode,decode
def typed(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def run():
    cols=["z","a","middle","extra","end"]
    rows=[{"end":-0.0,"z":None,"middle":False},{"a":"", "end":0},{"extra":0.0},{}]
    rec=[{"present":"10101","values":[None,False,-0.0]},{"present":"01001","values":["",0]},{"present":"00010","values":[0.0]},{"present":"00000","values":[]}]
    rev=list(reversed(cols))
    revrec=[{"present":"10101","values":[-0.0,False,None]},{"present":"10010","values":[0,""]},{"present":"01000","values":[0.0]},{"present":"00000","values":[]}]
    wide=[f"field{i:02}" for i in range(64)]
    cases=[]
    for name,columns,rs,records in [
      ("four-disjoint-rows",cols,rows,rec),
      ("reverse-declared-column-order",rev,rows,revrec),
      ("wide-column-mask",wide,[{"field63":0,"field00":False,"field32":None},{"field31":-0.0}],[{"present":"1"+"0"*31+"1"+"0"*30+"1","values":[False,None,0]},{"present":"0"*31+"1"+"0"*32,"values":[-0.0]}]),
    ]:
        a={"columns":columns,"rows":rs};expected={"columns":columns,"records":records};actual=encode(a)
        assert typed(actual)==typed(expected),(name,actual,expected)
        restored=decode(json.loads(typed(actual)));assert typed(restored)==typed(a)
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"restored":restored,"status":"PASS"})
    for name,fn,a,expected in [
      ("decode-second-row-length",decode,{"columns":cols,"records":[rec[0],{"present":"10001","values":[None]}]},"Invalid compact value count"),
      ("decode-second-row-extra-field",decode,{"columns":cols,"records":[rec[0],{"present":"01000","values":[0],"extra":None}]},"Invalid packed row"),
      ("encode-late-unknown-field",encode,{"columns":cols,"rows":[rows[0],{"unknown":None}]},"Unexpected field"),
      ("columns-one-over",encode,{"columns":wide+["field64"],"rows":[]},"Invalid columns"),
    ]:
        try:fn(a)
        except ValueError as exc:actual=str(exc)
        else:raise AssertionError(name)
        assert actual==expected
        cases.append({"id":name,"input":a,"operation":fn.__name__,"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL"})
    assert typed(cases[0]["actual"]["records"])!=typed(cases[1]["actual"]["records"])
    wrong={"present":"11111","values":[None,None,False,None,-0.0]}
    assert typed(wrong)!=typed(rec[0])
    return {"source_pin":"7aa683d8fed50d9669990d239289f984d73e3b51","source_sha256":hashlib.sha256(Path(__file__).with_name("sparse_records.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"column-order_ignored":"DETECTED","absent_as_null":"DETECTED"},"scope":"reviewed data-only candidate, declared column order and scalar identity, not original dictionary insertion order; no native host or file mutation"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True,ensure_ascii=True))
