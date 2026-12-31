import hashlib,json,platform
from pathlib import Path
from column_order import reorder
from header_paths import header_paths,restore_headers
p=Path(__file__).parent
def sha(name):return hashlib.sha256((p/name).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
raw=[["G",None,"H",None,"",None],["x","x","x","y","x","y"]]
data=[[None,False,0,-0.0,"é","e\u0301"]]
order=[3,1,0,5,2,4];inverse=[2,1,4,0,5,3]
def eff(r):return [list(x) for x in zip(*(c["effective"] for c in r["columns"]))]
rows=[]
for policy in ("literal","carry_horizontal_missing"):
 a=header_paths({"headers":raw,"policy":policy})
 original=restore_headers(a);assert original=={"headers":raw,"policy":policy}
 raw_moved=reorder({"rows":raw,"order":order})
 data_moved=reorder({"rows":data,"order":order})
 carried=reorder({"rows":eff(a),"order":order})["rows"]
 recalculated=eff(header_paths({"headers":raw_moved["rows"],"policy":policy}))
 restored_raw=reorder({"rows":raw_moved["rows"],"order":raw_moved["inverse_order"]})["rows"]
 restored_data=reorder({"rows":data_moved["rows"],"order":data_moved["inverse_order"]})["rows"]
 actual={"raw_moved":raw_moved["rows"],"data_moved":data_moved["rows"],"inverse":raw_moved["inverse_order"],"resolved_then_reordered":carried,"reordered_then_resolved":recalculated,"raw_roundtrip":canon(restored_raw)==canon(raw),"data_roundtrip":canon(restored_data)==canon(data)}
 raw_expected=[[None,None,"G",None,"H",""],["y","x","x","y","x","x"]]
 moved=[[-0.0,False,None,"e\u0301",0,"é"]]
 expected={"raw_moved":raw_expected,"data_moved":moved,"inverse":inverse,"resolved_then_reordered":raw_expected if policy=="literal" else [["H","G","G","","H",""],raw_expected[1]],"reordered_then_resolved":raw_expected if policy=="literal" else [[None,None,"G","G","H",""],raw_expected[1]],"raw_roundtrip":True,"data_roundtrip":True}
 assert canon(actual)==canon(expected),(policy,actual,expected)
 rows.append({"id":policy,"args":{"headers":raw,"rows":data,"order":order,"policy":policy},"expected":expected,"actual":actual,"pass_":True})
assert rows[0]["actual"]["resolved_then_reordered"]==rows[0]["actual"]["reordered_then_resolved"]
assert rows[1]["actual"]["resolved_then_reordered"]!=rows[1]["actual"]["reordered_then_resolved"]
a={"rows":data,"order":[0,0,2,3,4,5]}
try:reorder(a);o="accepted"
except ValueError:o="refused"
assert o=="refused"
rows.append({"id":"duplicate-position-refusal","args":a,"actual":o,"expected":"refused","pass_":True})
print(json.dumps({"target_commit":"36ab10fd9e1c04e8a3b5ade9fed0b5331030b442","target_sha256":sha("column_order.py"),"header_commit":"a95d82db1019157b0c17f49c13caba6b03be8b21","header_sha256":sha("header_paths.py"),"python":platform.python_version(),"cases":rows,"passed":len(rows),"scope":"Actual isolated exact composition. Literal commute; horizontal carry does not commute with column permutation. Preserve original resolved position binding and raw original, not an implementation defect or permission to reorder source documents."},indent=2))
