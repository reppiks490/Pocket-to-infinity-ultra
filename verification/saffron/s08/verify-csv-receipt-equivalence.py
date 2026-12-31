import csv,hashlib,io,json,platform
from pathlib import Path
from csvqa import audit as scan
from receipt_audit import audit
sha=lambda b:hashlib.sha256(b).hexdigest()
# Explicit byte forms: same logical data except physical row delimiters/outer quotation.
left='item,notes,amount\n"é","alpha\r\nbeta",0\n"e\u0301","comma,quote ""ok""",\n'
right='\ufeff"item","notes","amount"\r\n"é","alpha\r\nbeta","0"\r\n"e\u0301","comma,quote ""ok""",""\r\n'
changed=right.replace("alpha\r\nbeta","alpha\nbeta")
expected_rows=[["item","notes","amount"],["é","alpha\r\nbeta","0"],["e\u0301",'comma,quote "ok"', ""]]
def parse(s):return list(csv.reader(io.StringIO(s.removeprefix("\ufeff"),newline=""),strict=True))
def produce(s,numeric,csize=1):
    rows=[];rc=scan(io.BytesIO(s.encode()),numeric,csize,rows.append);assert rc==0
    return "\n".join(json.dumps(x,sort_keys=True,separators=(",",":")) for x in rows)+"\n",rows
def project(r):
    return {k:r[k] for k in ["status","matching_claimed_prefix_chunks","matching_claimed_prefix_rows","mismatched_chunk_indexes","ambiguous_length_indexes","summary_difference_fields","raw_byte_authenticity_verified","automatic_resume_supported","numeric_column_identity_verified"]}
def expected(status,prefix,mismatch,diff):
    return {"status":status,"matching_claimed_prefix_chunks":prefix,"matching_claimed_prefix_rows":prefix,"mismatched_chunk_indexes":mismatch,"ambiguous_length_indexes":[],"summary_difference_fields":diff,"raw_byte_authenticity_verified":False,"automatic_resume_supported":False,"numeric_column_identity_verified":False}
cases=[]
def test(name,a,b,na,nb,expect,ca=1,cb=1):
    aa,ar=produce(a,na,ca);bb,br=produce(b,nb,cb)
    actual=project(audit({"left":aa,"right":bb}));assert actual==expect,(name,actual,expect)
    cases.append({"id":name,"input":{"left_csv":a,"right_csv":b,"left_numeric":na,"right_numeric":nb,"left_chunk_rows":ca,"right_chunk_rows":cb},"expected":expect,"actual":actual,"left_bytes_sha256":sha(a.encode()),"right_bytes_sha256":sha(b.encode()),"left_receipt_sha256":sha(aa.encode()),"right_receipt_sha256":sha(bb.encode()),"status":"PASS"})
assert parse(left)==parse(right)==expected_rows and sha(left.encode())!=sha(right.encode())
test("logical-equal-byte-distinct",left,right,["amount"],["amount"],expected("complete_equal",2,[],["bytes_read"]))
assert parse(changed)[1][1]=="alpha\nbeta" and parse(changed)!=expected_rows
test("embedded-newline-is-cell-data",right,changed,["amount"],["amount"],expected("complete_changed",0,[1],["bytes_read"]))
test("numeric-policy-not-identity",left,left,["amount"],[],expected("complete_equal",2,[],["numeric_cells","missing"]))
test("different-partition-not-comparable",left,left,["amount"],["amount"],expected("partition_changed",0,[],[]),1,2)
assert not cases[0]["actual"]["raw_byte_authenticity_verified"]
print(json.dumps({"grade":"actual isolated","sources":[{"path":"portable_alpha_quarry/v2/aq03/csvqa.py","ref":"9f03f870f02a94baad9d2fe17551c56dd4c88e84","sha256":sha(Path("csvqa.py").read_bytes())},{"path":"portable_alpha_quarry/v2/aq03/receipt_audit/receipt_audit.py","ref":"450c151c712df380ad640618a919c1db3fe321cf","sha256":sha(Path("receipt_audit.py").read_bytes())}],"python":platform.python_version(),"command":"python3 -B verify-csv-receipt-equivalence.py > csv-receipt-equivalence-result.json","cases":cases,"summary":{"passed":4,"failed":0},"negative_control":"raw byte digest differs despite complete logical equality; embedded newline normalization changes logical receipt","limits":"Synthetic inert logical records, no formulas or spreadsheet app, no raw byte authenticity, numeric-column policy identity or automatic resume verified."},indent=2,ensure_ascii=False))
