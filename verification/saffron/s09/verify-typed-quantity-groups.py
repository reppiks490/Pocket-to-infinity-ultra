"""Synthetic compound key and literal unit grouping; no real financial data."""
import hashlib,json,platform
from pathlib import Path
from quantity_identity import audit
def row(k,u="pieces",q="1",amount="2"):
    return dict(key=k,unit=u,quantity=q,unit_price="2",amount=amount)
def req(rows):return dict(rows=rows,rounding="half_even",amount_scale=0,value_unit="fictional")
def group(k,u,ids,quantity,amount,expected,mis=[]):
    return dict(key=k,unit=u,source_indices=ids,quantity_total=quantity,declared_amount_total=amount,expected_amount_total=expected,mismatch_indices=mis)
def projection(r):
    return dict(status=r["status"],groups=[{k:x[k] for k in ("key","unit","source_indices","quantity_total","declared_amount_total","expected_amount_total","mismatch_indices")} for x in r["groups"]],mixed_unit_items=r["mixed_unit_items"])
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
cases=[]
def check(id,q,want):
    got=projection(audit(q));assert canon(got)==canon(want),(id,got,want)
    cases.append(dict(id=id,input=q,expected=want,actual=got,status="PASS"))
keys=[[True],[1],["1"],[None],[""]]
rows=[row(k) for k in keys]+[row([True],q="2",amount="4"),row([1],"boxes"),row([None],amount="3")]
want=dict(status="review_required",groups=[group([True],"pieces",[0,5],"3.000000","6","6"),group([1],"pieces",[1],"1.000000","2","2"),group(["1"],"pieces",[2],"1.000000","2","2"),group([None],"pieces",[3,7],"2.000000","5","4",[7]),group([""],"pieces",[4],"1.000000","2","2"),group([1],"boxes",[6],"1.000000","2","2")],mixed_unit_items=[dict(key=[1],units=["pieces","boxes"],quantity_total=None)])
check("typed-key-and-unit-separation",req(rows),want)
check("compound-key-order",req([row([True,1]),row([1,True]),row([True,1],"pieces","2","4")]),dict(status="pass",groups=[group([True,1],"pieces",[0,2],"3.000000","6","6"),group([1,True],"pieces",[1],"1.000000","2","2")],mixed_unit_items=[]))
check("literal-units-are-not-interchangeable",req([row(["a"],"piece"),row(["a"],"pieces")]),dict(status="review_required",groups=[group(["a"],"piece",[0],"1.000000","2","2"),group(["a"],"pieces",[1],"1.000000","2","2")],mixed_unit_items=[dict(key=["a"],units=["piece","pieces"],quantity_total=None)]))
def refuse(id,q):
    try:audit(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("key-arity-mismatch",req([row(["a"]),row(["a","b"])]))
refuse("float-key",req([row([1.0])]))
refuse("absent-unit",req([dict(key=["a"],quantity="1",unit_price="2",amount="2")]))
assert len({tuple(k) for k in keys})==4
print(json.dumps(dict(source_pin="1f60ff080e8b5f41d3ca15b52eddca382c2dec83",source_sha256=hashlib.sha256(Path("quantity_identity.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,counterfactual="Untyped keys conflate True and 1; literal unit lanes must not sum.",limits="Fictional quantity/amount identity, not actual finance, unit conversion, spreadsheet evaluation or deployment."),sort_keys=True,indent=2))
