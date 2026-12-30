"""Actual direct import and launcher in clean portable package, no physical network."""
import json,sys,pathlib,tempfile,zipfile,subprocess,shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
PY=sys.executable
code=r'''
import sys,json
sys.path.insert(0,sys.argv[1]);from pocket_executor import Executor
calls=[]
def forbidden(*a,**kw):
 calls.append(1);raise RuntimeError("No network permitted in test")
e=Executor(http=forbidden)
cases=[("pocket.overview",{}),("pocket.search",{"query":"pocket","kind":"any","limit":1}),("pocket.get",{"query":"pocket","kind":"any"})]
rows=[]
for route,args in cases:
 r=e.run(route,args,"execute");rows.append({"route":route,"kind":e.routes[route].kind,"status":r["status"],"attempted":r["attempted"],"source":r.get("source"),"counts":r.get("result",{}).get("counts")})
x=e.run("math.summary",{"values":[2,4]},"execute")
print(json.dumps({"rows":rows,"network_attempts":len(calls),"mean":x.get("result",{}).get("mean")}))
'''
def inspect(bridge):
 p=subprocess.run([PY,'-I','-B','-c',code,str(bridge)],text=True,capture_output=True,check=True,timeout=15);return json.loads(p.stdout)
def rpc(root,alternate=None):
 req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"pocket.overview","arguments":{},"mode":"execute"}}}
 argv=[PY,'-I','-B',str(root/'MCPLaunch.py')] if alternate is None else [PY,'-B',str(root/'source/execution-bridge/mcp_stdio.py'),'--bundled-catalog',str(alternate)]
 p=subprocess.run(argv,input=json.dumps(req)+'\n',text=True,capture_output=True,check=True,timeout=15);return json.loads(json.loads(p.stdout)['result']['content'][0]['text'])
with tempfile.TemporaryDirectory(prefix="Pocket direct import ") as d:
 root=pathlib.Path(d);bridge=root/'source/execution-bridge'
 with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
 normal=inspect(bridge);print('normal',json.dumps(normal),flush=True)
 assert normal['network_attempts']==0 and normal['mean']==3
 assert all(r['kind']=='local_compute' and r['status']=='EXECUTED' and r['source']=='bundled registry' for r in normal['rows'])
 assert sum(normal['rows'][0]['counts'].values())==8326
 actual=rpc(root);assert actual['status']=='EXECUTED' and actual['result']['counts']==normal['rows'][0]['counts']
 catalog=root/'source/remote-registry.json.gz';alternate=catalog.with_name('alternate-registry.json.gz');shutil.copy2(catalog,alternate)
 for state in ('missing','malformed'):
  if catalog.exists():catalog.unlink()
  if state=='malformed':catalog.write_bytes(b'not a gzip')
  bad=inspect(bridge);print(state,json.dumps(bad),flush=True)
  assert bad['network_attempts']==0 and bad['mean']==3
  assert all(r['kind']=='local_compute' and r['status']=='REFUSED' and r['attempted'] is False for r in bad['rows'])
  explicit=rpc(root,alternate);assert explicit['status']=='EXECUTED' and explicit['result']['counts']==actual['result']['counts']
 shutil.copy2(alternate,catalog)
 (root/'Pocket-Galaxy.html').unlink()
 bad=inspect(bridge);print('missing embedded HTML',json.dumps(bad),flush=True)
 assert bad['network_attempts']==0 and bad['mean']==3 and all(r['status']=='REFUSED' and r['attempted'] is False for r in bad['rows'])
 source=inspect(ROOT/'execution-bridge');assert all(r['kind']=='public_read' for r in source['rows']);assert source['network_attempts']==3
 print("Actual extracted direct import, missing/malformed fail-closed, explicit override, MCPLaunch, unbundled developer binding PASS; physical requests zero.")
