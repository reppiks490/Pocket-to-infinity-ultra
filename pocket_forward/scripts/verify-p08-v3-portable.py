from pathlib import Path
import zipfile,tempfile,subprocess,json,hashlib,sys
with tempfile.TemporaryDirectory() as d:
 root=Path(d)
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None; z.extractall(root)
 for row in (root/'SHA256SUMS.txt').read_text().splitlines():
  h,n=row.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 matrix=json.load(open("p08-v3-parity.json"))
 for route in sorted({x["route"] for x in matrix}):
  x=next(i for i in matrix if i["route"]==route and i["expected_status"]=="EXECUTED")
  r=rpc("tools/call",{"name":"pocket_execute","arguments":{"route":route,"arguments":x["arguments"],"mode":"execute"}})
  v=json.loads(r["content"][0]["text"]);assert v["status"]=="EXECUTED" and v["result"]==x["expected"]
 p.stdin.close();assert p.wait(timeout=5)==0
print("Clean portable CRC/SHA256; actual stdio initialize and three exact results passed")
