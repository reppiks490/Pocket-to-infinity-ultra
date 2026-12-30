import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp)
 with zipfile.ZipFile("build-galaxy/pocket.zip") as z:assert z.testzip() is None;z.extractall(root)
 for row in (root/"SHA256SUMS.txt").read_text().splitlines():
  h,n=row.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 cases=json.load(open("p11-graph10-parity.json"))
 for route in sorted({c["route"] for c in cases}):
  u=next(c for c in cases if c["route"]==route and c["status"]=="EXECUTED")
  result=rpc("tools/call",{"name":"pocket_execute","arguments":{"route":route,"arguments":u["args"],"mode":"execute"}})
  r=json.loads(result["content"][0]["text"]);assert r["status"]=="EXECUTED" and r["result"]==u["result"]
 fixture=json.load(open("p11-graph10-workflow.json"))
 result=rpc("tools/call",{"name":"pocket_execute","arguments":{"steps":fixture["steps"],"mode":"execute"}})
 r=json.loads(result["content"][0]["text"]);assert r["status"]=="WORKFLOW_EXECUTED" and {x["id"]:x["receipt"]["result"] for x in r["steps"]}==fixture["expected"]
 p.stdin.close();assert p.wait(timeout=5)==0
print("Clean portable CRC, all manifests, stdio initialize and 4 exact new route executions and practical 3-step project chain PASS")
