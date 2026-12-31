import base64,csv,hashlib,io,json,platform
from pathlib import Path
from portable_lattice.l14.chunks.chunk_transport import split,assemble
p=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def token_decode(t):
 assert t.startswith("L14_")
 s=t[4:];return json.loads(base64.urlsafe_b64decode(s+"="*(-len(s)%4)))
t={"headers":["item","notes","amount"],"rows":[["e\u0301","a,b; c\t d",0],["é",'said "yes"\r\nnext',None],["🪴","",7],["plain","line\nbreak",""]]}
rows=[]
for size,offsets,counts in [(1,[0,1,2,3],[1,1,1,1]),(2,[0,2],[2,2]),(4,[0],[4])]:
 b=split(t,size);allrows=[];bytes_count=0;transport_digests=[]
 for c in b["chunks"]:
  raw=c["transport"].encode("ascii");bytes_count+=len(raw);transport_digests.append(sha(raw))
  assert sha(raw)==c["manifest"]["transport_sha256"]
  matrix=[[token_decode(x) for x in row] for row in csv.reader(io.StringIO(c["transport"],newline=""),strict=True)]
  assert matrix[0]==t["headers"];allrows.extend(matrix[1:])
 a=assemble(b)
 actual={"offsets":[x["offset"] for x in b["chunks"]],"counts":[x["count"] for x in b["chunks"]],"hash":b["manifest"]["table_sha256"],"recovered_exact":canon(a["table"])==canon(t),"oracle_exact":canon({"headers":t["headers"],"rows":allrows})==canon(t)}
 expected={"offsets":offsets,"counts":counts,"hash":sha(canon(t)),"recovered_exact":True,"oracle_exact":True}
 assert actual==expected
 rows.append({"id":f"partition-{size}","args":{"table":t,"max_chunk_rows":size},"expected":expected,"actual":actual,"transport_bytes":bytes_count,"transport_digests":transport_digests,"pass_":True,"prior_input_reused":"S08 PR192"})
assert len({x["actual"]["hash"] for x in rows})==1
assert rows[0]["transport_bytes"]>rows[1]["transport_bytes"]>rows[2]["transport_bytes"]
rev=dict(headers=t["headers"],rows=list(reversed(t["rows"])))
a=assemble(split(rev,2));actual={"changed_hash":a["table_sha256"]!=rows[0]["actual"]["hash"],"exact":canon(a["table"])==canon(rev)}
expected={"changed_hash":True,"exact":True};assert actual==expected
rows.append({"id":"row-order-digest-distinction","args":{"table":rev,"max_chunk_rows":2},"actual":actual,"expected":expected,"pass_":True})
bad={"headers":t["headers"],"rows":[t["rows"][0][:-1]]}
try:split(bad,1);actual="accepted"
except ValueError:actual="refused"
assert actual=="refused";rows.append({"id":"absent-cell-not-empty","args":{"table":bad,"max_chunk_rows":1},"expected":"refused","actual":actual,"pass_":True})
print(json.dumps({"target_commit":"e5588e07c2838c4b045576570edfe668764bc54b","target_sha256":sha((p/"portable_lattice/l14/chunks/chunk_transport.py").read_bytes()),"dependency_sha256":sha((p/"portable_lattice/l14/inert_table.py").read_bytes()),"python":platform.python_version(),"cases":rows,"passed":len(rows),"scope":"Actual isolated partition invariance; exact prior table reused on new target, no spreadsheet execution, no authenticity claim."},indent=2))
