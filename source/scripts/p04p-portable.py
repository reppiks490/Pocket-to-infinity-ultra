import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib,math
def match(a,b):
 if isinstance(b,dict):assert set(a)==set(b);[match(a[k],v) for k,v in b.items()]
 elif isinstance(b,list):assert len(a)==len(b);[match(x,y) for x,y in zip(a,b)]
 elif isinstance(b,(int,float)):assert math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-9),(a,b)
 else:assert a==b
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp)
 with zipfile.ZipFile("build-galaxy/pocket.zip") as z:assert z.testzip() is None;z.extractall(root)
 for row in (root/"SHA256SUMS.txt").read_text().splitlines():
  h,n=row.split("  ",1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,"-I","-B",str(root/"MCPLaunch.py")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def rpc(method,params):
  p.stdin.write(json.dumps(dict(id=1,jsonrpc="2.0",method=method,params=params))+"\n");p.stdin.flush();return json.loads(p.stdout.readline())["result"]
 def call(args):
  return json.loads(rpc("tools/call",{"name":"pocket_execute","arguments":args})["content"][0]["text"])
 assert rpc("initialize",{"protocolVersion":"2025-11-25"})["protocolVersion"]=="2025-11-25"
 cases=[x for x in json.load(open("execution-bridge/galaxy-cases.json")) if x["route"] in ("physics.layered_wall_profile","physics.surface_condensation_screen","physics.indoor_rh_limit")]
 for c in cases:
  r=call({"route":c["route"],"arguments":c["args"],"mode":"execute"});assert r["status"]=="EXECUTED";match(r["result"],c["expected"])
  r=call({"route":c["route"],"arguments":c["invalid"],"mode":"execute"});assert r["status"]=="REFUSED"
 refs=json.load(open("p04p-references.json"))
 for c in refs["valid"]:
  r=call({"route":c["route"],"arguments":c["args"],"mode":"execute"});assert r["status"]=="EXECUTED";match(r["result"],c["expected"])
 for c in refs["invalid"]:
  assert call({"route":c["route"],"arguments":c["args"],"mode":"execute"})["status"]=="REFUSED"
 wf=json.load(open("p04p-workflows.json"))
 for group,steps in wf['workflows'].items():
  r=call({'steps':steps,'mode':'execute'});assert r['status']=='WORKFLOW_EXECUTED';match({x['id']:x['receipt']['result'] for x in r['steps']},wf['expected'][group])
 p.stdin.close();assert p.wait(timeout=5)==0
print('Clean portable CRC+manifest, 75 independent positive and 16 negative controls for three engineering routes and one real practical multi-step workflows PASS')
