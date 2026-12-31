import copy,hashlib,json,platform
from pathlib import Path
from portable_lattice.l01.chunks.schema_chunks import produce,merge
sha=lambda b:hashlib.sha256(b).hexdigest()
def profile(p,a,z,types,required):return {"present":p,"absent":a,"null":z,"types":types,"required_observed":required}
def field(name,b,a,pres,add,remove,absent,null):return {"field":name,"before":b,"after":a,"presence_change":pres,"types_added":add,"types_removed":remove,"absent_rate_change":absent,"null_rate_change":null}
b=[{"a":True,"é":None},{"a":1},{}];a=[{"a":1.0,"e\u0301":""},{"a":None},{"a":False},{}]
fields=[field("a",profile(2,1,0,{"boolean":1,"integer":1},False),profile(3,1,1,{"boolean":1,"real":1},False),"observed_on_both_sides",["real"],["integer"],"decreased","increased"),field("e\u0301",profile(0,3,0,{},False),profile(1,3,0,{"string":1},False),"introduced",["string"],[],"decreased","unchanged"),field("é",profile(1,2,1,{},False),profile(0,4,0,{},False),"removed",[],[],"increased","decreased")]
expected={"schema":"pocket.lattice.l01.observed_schema_drift.v1","observation_only":True,"rows_before":3,"rows_after":4,"comparison_available":True,"fields":fields}
cases=[]
def check(name,pieces):
    rec=[produce(id,x,y) for id,x,y in pieces];ids=[id for id,x,y in pieces]
    r=merge(list(reversed(ids)),list(reversed(rec)));assert r["result"]==expected
    assert r["declared_receipt_inventory_verified"] and r["receipt_count_conservation_verified"]
    assert all(r[k] is False for k in ["disjointness_verified","source_completeness_verified","receipt_authenticity_verified"])
    actual={"result":r["result"],"authority_flags":{k:r[k] for k in ["disjointness_verified","source_completeness_verified","receipt_authenticity_verified"]}}
    cases.append({"id":name,"input":pieces,"expected":{"result":expected,"authority_flags":actual["authority_flags"]},"actual":actual,"status":"PASS"})
check("uneven-snapshots-disjoint-field-names",[["one",b[:2],a[:1]],["two",b[2:],a[1:]],["empty",[],[]]])
check("independent-partition-and-order",[["tail",b[1:],a[2:]],["head",b[:1],a[:2]]])
wrong=copy.deepcopy(expected);wrong["fields"][0]["before"]["types"]={"integer":2}
assert cases[0]["actual"]["result"]!=wrong
rec=produce("one",b,a)
for name,ids,records in [("missing-declared-chunk",["one","empty"],[rec]),("repeated-chunk",["one"],[rec,rec])]:
    try:merge(ids,records)
    except ValueError as e:
        assert str(e)=="invalid chunk or receipt";cases.append({"id":name,"input":{"ids":ids,"receipts":records},"expected":"invalid chunk or receipt","actual":str(e),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(name)
print(json.dumps({"grade":"actual isolated","sources":[{"path":"portable_lattice/l01/chunks/schema_chunks.py","ref":"ec562e958b05f5a725c9f79b121d44c0d2d59327","sha256":sha(Path("portable_lattice/l01/chunks/schema_chunks.py").read_bytes())},{"path":"portable_lattice/l01/schema_drift.py","ref":"ec562e958b05f5a725c9f79b121d44c0d2d59327","sha256":sha(Path("portable_lattice/l01/schema_drift.py").read_bytes())}],"python":platform.python_version(),"command":"python3 -B verify-typed-schema-composition.py > typed-schema-composition-result.json","cases":cases,"summary":{"passed":4,"failed":0,"positive":2,"refusals":2},"negative_control":"boolean versus integer conflation detected","limits":"Synthetic observed field counts only, no raw value alignment, source completeness, disjointness, authenticity, or deployed migration."},indent=2,ensure_ascii=False))
