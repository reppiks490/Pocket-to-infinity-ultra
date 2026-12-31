import base64,copy,hashlib,json,math,platform,subprocess
from pathlib import Path
from inert_table import encode,decode
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda v:json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
digest=lambda v:sha(canon(v))
prior=json.loads(Path("prior-typed-csv.json").read_text())
assert sha(Path("prior-typed-csv.json").read_bytes())=="ebfbd2c78481272f3125d98708262df67fd8c24dda98b88b9bff88bb1bff8f08"
def tags(v):
    if type(v) is bool:return {"type":"boolean","value":v}
    if v is None:return {"type":"null","value":None}
    if type(v) is str:return {"type":"string","value":v}
    return {"type":"integer" if type(v) is int else "real","value":repr(v)}
def bundle(t,size):
    h=t["headers"];rs=t["rows"];chunks=[]
    for j in range(max(1,(len(rs)+size-1)//size)):
        rows=rs[j*size:(j+1)*size];e=encode({"headers":h,"rows":rows})
        assert decode(e["transport"],e["manifest"])=={"headers":h,"rows":rows}
        # Verify raw encoded scalar spelling independently of the decoder.
        expected="".join(",".join("L14_"+base64.urlsafe_b64encode(canon(v)).decode().rstrip("=") for v in r)+"\n" for r in [h,*rows])
        assert e["transport"]==expected
        c={"index":j,"offset":j*size,"count":len(rows),**e}
        chunks.append({**c,"chunk_sha256":digest(c)})
    return {"manifest":{"schema":"l14-ordered-row-chunks-v1","max_chunk_rows":size,"total_rows":len(rs),"columns":len(h),"chunk_count":len(chunks),"header_sha256":digest(h),"table_sha256":digest(t)},"chunks":chunks}
def invoke(b):
    p=subprocess.run(["node","recovery-driver.mjs"],input=canon(b),capture_output=True,check=True,timeout=15)
    return json.loads(p.stdout)
cases=[]
for name,t,size,ref in [
 ("prior-csv-loss-input",prior["cases"][0]["args"],2,prior["cases"][0]),
 ("utf8-limit-emoji",prior["cases"][1]["args"],1,prior["cases"][1]),
 ("dyadic-tags",{"headers":["sample","value"],"rows":[["bool",True],["integer",1],["real",1.0],["negative-zero",-0.0],["fraction",0.015625],["big",9007199254740993]]},2,None),
 ("header-only",{"headers":["empty"],"rows":[]},2,None)]:
    e=encode(t)
    assert decode(e["transport"],e["manifest"])==t
    if ref:
        assert e["manifest"]["table_sha256"]==ref["table_sha256"] and e["manifest"]["transport_sha256"]==ref["transport_sha256"]
    b=bundle(t,size)
    expected={"ok":True,"value":{"headers":t["headers"],"rows":[[tags(v) for v in row] for row in t["rows"]],"table_sha256":digest(t),"header_sha256":digest(t["headers"]),"manifest_verified":True}}
    actual=invoke(b);assert actual==expected,(name,actual)
    cases.append({"id":name,"input":t,"input_sha256":digest(t),"chunk_size":size,"bundle_sha256":digest(b),"expected":expected,"actual":actual,"reused":bool(ref),"status":"PASS"})
# Deliberately wrong scalar-kind oracle catches integer/real conflation.
wrong=copy.deepcopy(cases[2]["expected"]);wrong["value"]["rows"][2][1]["type"]="integer"
assert wrong!=cases[2]["actual"]
t={"headers":["sample"],"rows":[[0.1]]};b=bundle(t,1)
actual=invoke(b);assert actual=={"ok":False,"error":"INVALID_INPUT"}
cases.append({"id":"nondyadic-python-only","input":t,"input_sha256":digest(t),"chunk_size":1,"bundle_sha256":digest(b),"expected":{"ok":False,"error":"INVALID_INPUT"},"actual":actual,"python_roundtrip":True,"status":"EXPECTED_REFUSAL","scope":"documented JS subset, not a Python error"})
t=prior["cases"][0]["args"];b=bundle(t,2);b["chunks"][0]["transport"]=b["chunks"][0]["transport"][:-1]
actual=invoke(b);assert actual=={"ok":False,"error":"INVALID_INPUT"}
cases.append({"id":"truncated-transport","input":t,"input_sha256":digest(t),"chunk_size":2,"mutation":"remove terminal newline without changing receipt","bundle_sha256":digest(b),"expected":{"ok":False,"error":"INVALID_INPUT"},"actual":actual,"status":"EXPECTED_REFUSAL"})
print(json.dumps({"grade":"actual isolated differential","sources":[{"path":"portable_lattice/l14/inert_table.py","ref":"119965166434b73c7edef08391f89b32c80e68ad","sha256":sha(Path("inert_table.py").read_bytes())},{"path":"portable_lattice/l14/js-recovery/recovery.mjs","ref":"d77bcf066bb4c39182a9d4771095d412e5088d10","sha256":sha(Path("recovery.mjs").read_bytes())},{"path":"evidence/saffron/s08/typed-csv-boundary-result.json","ref":"7c6fa4a7aa712ce19a535906a4cb931c79c3a02c","sha256":sha(Path("prior-typed-csv.json").read_bytes())}],"command":"python3 -B verify-typed-recovery.py > typed-recovery-result.json","python":platform.python_version(),"node":subprocess.check_output(["node","--version"],text=True).strip(),"cases":cases,"summary":{"passed":len(cases),"failed":0,"positive":4,"refusals":2},"negative_control":"changed expected real tag detected","not_run":["native browser","spreadsheet application","registry or deployment"]},ensure_ascii=False,indent=2))
