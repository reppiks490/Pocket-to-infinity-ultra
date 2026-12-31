"""Explicit shape and scalar identity under double transposition."""
import hashlib,json,platform
from pathlib import Path
from typed_transpose import transpose
cases=[]
def table(n,m,rows):return dict(row_count=n,column_count=m,rows=rows)
def exact(o):return json.dumps(o,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def check(id,q,want):
    got=transpose(q);assert exact(got)==exact(want),(id,got,want)
    restored=transpose(got);assert exact(restored)==exact(q)
    cases.append(dict(id=id,input=q,expected=want,actual=got,restoration_exact=True,status="PASS"))
q=table(2,4,[[None,True,0,0.0],["",False,-0.0,"é"]])
check("mixed-scalar-types",q,table(4,2,[[None,""],[True,False],[0,-0.0],[0.0,"é"]]))
check("zero-by-three",table(0,3,[]),table(3,0,[[],[],[]]))
check("three-by-zero",table(3,0,[[],[],[]]),table(0,3,[]))
check("zero-by-zero",table(0,0,[]),table(0,0,[]))
check("max-safe-int-and-canonical-forms",table(1,3,[[2**53-1,"é","e\u0301"]]),table(3,1,[[2**53-1],["é"],["e\u0301"]]))
def refuse(id,q):
    try:transpose(q)
    except (ValueError,UnicodeError):cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("ragged-row",table(2,2,[[1,2],[3]]))
refuse("absent-row",table(2,0,[[]]))
refuse("unsafe-integer",table(1,1,[[2**53]]))
refuse("boolean-shape",table(True,1,[[1]]))
refuse("nested-object",table(1,1,[[{"value":0}]]))
assert list(zip(*table(0,3,[])["rows"]))==[]
assert exact(q)!=exact(table(2,4,[[None,1,False,0],["",0,0.0,"é"]]))
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("typed_transpose.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="zip on no rows erases 0x3 shape. Ordinary equality conflates bool/int/float; exact JSON distinguishes types and signed zero.",limits="Typed JSON rectangular data only; no spreadsheet formula execution, native host or deployment."),sort_keys=True,indent=2,ensure_ascii=True))
