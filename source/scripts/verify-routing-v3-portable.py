import tempfile,zipfile,pathlib,subprocess,sys,json,hashlib
with tempfile.TemporaryDirectory() as t:
 root=pathlib.Path(t)
 with zipfile.ZipFile("build-galaxy/pocket.zip") as z:
  assert z.testzip() is None;z.extractall(root)
 for line in (root/"SHA256SUMS.txt").read_text().splitlines():
  h,n=line.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 def call(n,a):return json.loads(rpc("tools/call",dict(name=n,arguments=a))["content"][0]["text"])
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 r=call("pocket_execution_routes",{"intent":"Please use optimize.coin_change.","routing_options":{"route_arguments":{"coins":[1,3,4],"target":6}}})
 assert r["status"]=="MATCH_READY" and r["selected"]=="optimize.coin_change"
 q=call("pocket_execution_routes",{"intent":"Local coin analysis","routing_options":{"workflow_intents":[{"id":"a","intent":"minimum coin change","arguments":{"coins":[1,3,4],"target":6}},{"id":"b","intent":"Please use math.summary","arguments":{"values":{"$ref":"a","path":"/coins"}}}]}})
 assert q["status"]=="INTENT_WORKFLOW_PLANNED" and not q["attempted"]
 e=call("pocket_execute",{"steps":q["steps"],"mode":"execute"})
 assert e["status"]=="WORKFLOW_EXECUTED" and e["steps"][1]["receipt"]["result"]["mean"]==3
 p.stdin.close();assert p.wait(timeout=5)==0
print("Clean portable CRC/all SHA256; real MCP stdio explicit route + composed workflow mean 3 PASS")
