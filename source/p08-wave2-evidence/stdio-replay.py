import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
root=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 with zipfile.ZipFile(root/"build-galaxy/pocket.zip") as z: assert z.testzip() is None;z.extractall(p)
 for line in (p/"SHA256SUMS.txt").read_text().splitlines():
  h,n=line.split("  ",1);assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h
 e=p/"source/execution-bridge"
 proc=subprocess.Popen([sys.executable,str(e/"mcp_stdio.py"),"--bundled-catalog",str(p/"source/remote-registry.json.gz")],cwd=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 try:
  def request(i,tool,a):
   msg={"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":tool,"arguments":a}}
   proc.stdin.write(json.dumps(msg)+"\n");proc.stdin.flush()
   x=json.loads(proc.stdout.readline());assert "result" in x,x;return json.loads(x["result"]["content"][0]["text"])
  l=request(1,"pocket_execution_routes",{"limit":100});print("List keys",list(l))
  cases=json.loads((root/"p08-wave2-evidence/parity.json").read_text())
  routes=set()
  for i in range(3):
   page=request(i+2,"pocket_execution_routes",{"limit":100,"offset":i*100})
   routes.update(r["route"] for r in page["routes"])
  assert len(routes)==265,len(routes)
  for i,t in enumerate(cases):
   o=request(i+5,"pocket_execute",{"route":t["route"],"arguments":t["arguments"],"mode":"execute"});assert o["status"]==t.get("expected_status","EXECUTED"),o
   if "expected" in t:assert o["result"]==t["expected"]
  print("Portable ZIP manifest, 265 actual routes, 34 stdio controls PASS")
 finally:
  proc.stdin.close();proc.wait(timeout=5)
