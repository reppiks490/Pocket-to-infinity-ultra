"""Exact maximum typed CSV Python/ECMAScript readback, fixed synthetic input."""
import json,hashlib,csv,io,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent
PIN={"score_csv.mjs":"64bb22c61d9ebb6cc06d5868d8ff704b9dc5678385a79ed1986b5db70452c177","score_csv.py":"7c5c5d658e897023f668890f675f024161d28ec94ac36449fc2bdb6e8f1b94de","score_coverage.mjs":"f3da9786530c874ded2faeb34cd308eb6143d19a168c01471095e593149f8e44","score_coverage.py":"ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604","score_round.mjs":"597d4f9ca6fbb8d7761f7a07af56adf02a7658b21a508fbfd1906b7f13e357ec","score_round.py":"1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618"}
for p,h in PIN.items(): assert hashlib.sha256((P/p).read_bytes()).hexdigest()==h,p
from score_csv import export
def call(a):
    return subprocess.run(["node",str(P/"grid_node.mjs")],input=json.dumps(a).encode(),capture_output=True,check=True,timeout=30).stdout
items=[];obs=[];truth={}
for i in range(500):
    k=f"R{i:03}";items.append(dict(id=k,maximum=32,weight=i+1))
    kind=i%10
    if kind==0:truth[k]=("absent","");continue
    if kind==1:obs.append(dict(id=k));truth[k]=("missing","");continue
    v=[None,"",0,32,False,"雪,e\u0301🙂\r\n\"x\"","\u001c\u0085","\ufeff"][kind-2]
    obs.append(dict(id=k,earned=v))
    t={type(None):"null",str:"text",int:"integer",bool:"boolean"}[type(v)]
    truth[k]=(t,"json:"+json.dumps(v,ensure_ascii=True,separators=(",",":")))
a=dict(items=items,observations=obs,threshold_percent="50",places=3,mode="half_even")
expected=export(a).encode()
actual=call(a)
assert actual==expected
a["items"].reverse();a["observations"].reverse();assert call(a)==expected
parsed=list(csv.DictReader(io.StringIO(actual.decode(),newline="")))
assert len(parsed)==520 and len(parsed[0])==13
for row in parsed:
    if row["kind"]=="item":assert (row["earned_type"],row["earned_json"])==truth[row["id"]]
assert actual.replace(b"json:0",b"json:1",1)!=expected and actual.replace(b"\r\n",b"\n")!=expected
print(json.dumps(dict(rows=520,columns=13,item_rows=500,typed_item_fields=1000,byte_equal=True,reverse_equal=True,changed_bytes_detected=2,bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest(),pins=PIN,python=sys.version.split()[0],node=subprocess.check_output(["node","--version"],text=True).strip()),sort_keys=True,indent=2))
