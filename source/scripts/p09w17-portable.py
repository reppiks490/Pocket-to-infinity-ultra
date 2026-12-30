import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
ref=json.load(open('p09w17-reference.json'))
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp)
 with zipfile.ZipFile("build-galaxy/pocket.zip") as z:assert z.testzip() is None;z.extractall(root)
 for row in (root/"SHA256SUMS.txt").read_text().splitlines():
  h,n=row.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 def call(args):return json.loads(rpc("tools/call",{"name":"pocket_execute","arguments":args})["content"][0]["text"])
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 for route,a,want in ref['matrix']:
  r=call(dict(route=route,arguments=a,mode='execute'));assert r['status']=='EXECUTED' and r['result']==want
 for route,a in ref['negative']:assert call(dict(route=route,arguments=a,mode='execute'))['status']=='REFUSED'
 w=call(dict(steps=ref['steps'],mode='execute'));assert w['status']=='WORKFLOW_EXECUTED';assert {x['id']:x['receipt']['result'] for x in w['steps']}==ref['expected']
 p.stdin.close();assert p.wait(timeout=5)==0
print('Clean portable CRC+manifest',len(ref['matrix']),'positives',len(ref['negative']),'refusals, actual 4-step workflow PASS')
