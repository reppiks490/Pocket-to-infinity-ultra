"""Actual portable route contract index readback through a clean MCP process."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='Pocket inventory readback ') as d:
 root=pathlib.Path(d)/'Pocket Ω';root.mkdir()
 with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:
  assert z.testzip() is None;z.extractall(root)
 members=(root/'SHA256SUMS.txt').read_text().splitlines()
 for line in members:
  h,n=line.split('  ',1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 index_path=root/'ROUTE-INVENTORY.json'
 assert index_path.is_file(),'Portable onboarding has no complete generated route inventory'
 data=json.loads(index_path.read_text());rows=data['routes'];assert data['bound_routes']==len(rows)==len({r['route'] for r in rows});assert data['route_kinds']==dict(Counter(r['kind'] for r in rows))
 proc=subprocess.Popen([sys.executable,'-I','-B',str(root/'MCPLaunch.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
 def call(method,params):
  proc.stdin.write(json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params))+'\n');proc.stdin.flush();return json.loads(proc.stdout.readline())['result']
 def tool(name,args):return json.loads(call('tools/call',dict(name=name,arguments=args))['content'][0]['text'])
 assert call('initialize',{'protocolVersion':'2025-11-25'})['protocolVersion']=='2025-11-25'
 listed=[]
 for offset in range(0,len(rows),100):
  page=tool('pocket_execution_routes',{'offset':offset,'limit':100});assert page['total']==len(rows);listed+=page['routes']
 assert [r['route'] for r in rows]==[r['route'] for r in listed]
 for r in rows:
  desc=tool('pocket_execution_routes',{'describe_route':r['route']});assert {k:v for k,v in r.items() if k not in ('example_arguments','execution_verified')}==desc;assert r['execution_verified'] is False
  plan=tool('pocket_execute',{'route':r['route'],'arguments':r['example_arguments'],'mode':'plan'});assert plan['status']=='READY_TO_TEST' and plan['attempted'] is False,(r['route'],plan)
 # One actual local execution; no external requests.
 result=tool('pocket_execute',{'route':'math.summary','arguments':{'values':[2,4,6]},'mode':'execute'});assert result['result']['mean']==4
 proc.stdin.close();assert proc.wait(timeout=10)==0
 assert not list(root.rglob('__pycache__'))
 print(json.dumps({'verified_manifest_members':len(members),'exact_runtime_contracts':len(rows),'schema_present':sum(r['input_schema'] is not None for r in rows),'example_plans':len(rows),'route_kinds':data['route_kinds'],'actual_mcp_local_mean':result['result']['mean'],'external_calls':0,'platform':sys.platform,'index_bytes':index_path.stat().st_size},indent=2))
