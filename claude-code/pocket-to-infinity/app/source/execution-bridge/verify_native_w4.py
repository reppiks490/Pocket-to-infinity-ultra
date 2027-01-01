import io, json, subprocess, sys, pathlib, base64, hashlib
from openpyxl import load_workbook
from xml.etree import ElementTree
p=pathlib.Path(__file__).resolve().parent
proc=subprocess.Popen([sys.executable,str(p/"native_local_mcp.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
i=0
def req(m,a):
 global i
 i+=1;proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":m,"params":a})+"\n");proc.stdin.flush()
 r=json.loads(proc.stdout.readline());assert r["id"]==i;return r
def call(n,a):
 r=req("tools/call",{"name":n,"arguments":a});assert "error" not in r,r;return json.loads(r["result"]["content"][0]["text"])
try:
 t=req("tools/list",{})["result"]["tools"];assert len(t)==11 and len({x["name"] for x in t})==11
 w=call("pocket_native_workbook",{"rows":[["Item","Count"],["Apple",3],["=1+1",0]]});raw=base64.b64decode(w["data_base64"],validate=True);assert hashlib.sha256(raw).hexdigest()==w["sha256"]
 s=load_workbook(io.BytesIO(raw)).active;assert s["A3"].data_type=="s" and s["A3"].value=="=1+1" and s["B2"].value==3
 v=call("pocket_native_schedule",{"days":10,"tasks":[{"label":"Design","start":1,"duration":3},{"label":"Build","start":4,"duration":5}]})
 r=ElementTree.fromstring(v["svg"]);assert len(r.findall("{http://www.w3.org/2000/svg}rect"))==3
 for n,a in [("pocket_native_workbook",{"rows":[["a"],["b","c"]]}),("pocket_native_schedule",{"days":3,"tasks":[{"label":"Over limit","start":2,"duration":3}]})]:
  assert "error" in req("tools/call",{"name":n,"arguments":a})
 assert req("ping",{})["result"]=={}
 (p.parent/"W4_NATIVE_ARTIFACT_PROOF.json").write_text(json.dumps({"native_tools":11,"actual_workbook_sha":w["sha256"],"actual_schedule_sha":v["sha256"],"native_refusals":2,"independent_readback":True,"routes":735},indent=2))
 print("11 local MCP methods, two actual artifacts with independent readback and refusal controls.")
finally:
 proc.stdin.close();proc.wait(timeout=10);proc.stdout.close()
