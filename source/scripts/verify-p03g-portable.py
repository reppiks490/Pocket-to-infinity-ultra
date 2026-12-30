import tempfile,zipfile,pathlib,subprocess,sys,json,hashlib
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d)
 with zipfile.ZipFile("build-galaxy/pocket.zip") as z:assert z.testzip() is None;z.extractall(root)
 for row in (root/"SHA256SUMS.txt").read_text().splitlines():
  h,n=row.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 rows=[]
 for route,args in json.load(open("p03g-cases.json")).items():
  r=rpc("tools/call",{"name":"pocket_execute","arguments":{"route":route,"arguments":args,"mode":"execute"}})
  x=json.loads(r["content"][0]["text"]);assert x["status"]=="EXECUTED" and x["attempted"],x; rows.append(x);pathlib.Path("p03g-evidence/portable-live.json").write_text(json.dumps(rows,indent=2));print("PORTABLE LIVE",route,x["status"],flush=True)
 p.stdin.close();assert p.wait(timeout=5)==0
print("Clean portable archive CRC and all hashes, actual stdio initialize and 3 live executions")
