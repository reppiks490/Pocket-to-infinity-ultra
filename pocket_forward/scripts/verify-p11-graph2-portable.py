import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
with tempfile.TemporaryDirectory() as tmp:
  root=pathlib.Path(tmp)
  with zipfile.ZipFile("build-galaxy/pocket.zip") as z:
    assert z.testzip() is None;z.extractall(root)
  for row in (root/"SHA256SUMS.txt").read_text().splitlines():
    h,p=row.split("  ",1);assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h
  p=subprocess.Popen([sys.executable,str(root/"source/execution-bridge/mcp_stdio.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
  def rpc(method,params):
    p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush()
    return json.loads(p.stdout.readline())["result"]
  assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
  args=json.load(open("galaxy/examples.json"));oracle=json.load(open("p11-graph2-parity.json"))
  for route in ("graph.all_pairs_distance","graph.dag_path_counts","optimize.coin_change"):
    u=next(c for c in oracle if c["route"]==route and c["status"]=="EXECUTED")
    result=rpc("tools/call",{"name":"pocket_execute","arguments":{"route":route,"arguments":u["args"],"mode":"execute"}})
    r=json.loads(result["content"][0]["text"]);assert r["status"]=="EXECUTED" and r["result"]==u["result"]
  p.stdin.close();assert p.wait(timeout=5)==0
print("Clean portable archive: CRC, all SHA256, stdio initialize and all 3 new routes exact")
