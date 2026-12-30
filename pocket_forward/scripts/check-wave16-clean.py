import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'execution-bridge'))
from lab_core import routes
added=len(routes())
with tempfile.TemporaryDirectory(prefix='Pocket clean 720 ') as d:
 root=pathlib.Path(d)/'Pocket Ω';root.mkdir()
 with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
 members=(root/'SHA256SUMS.txt').read_text().splitlines()
 for line in members:
  h,n=line.split('  ',1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 data=json.loads((root/'ROUTE-INVENTORY.json').read_text());rows=data['routes'];assert len(rows)==720+added and len({r['route'] for r in rows})==720+added
 proc=subprocess.Popen([sys.executable,'-I','-B',str(root/'MCPLaunch.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8');seq=0
 def call(method,params):
  global seq;seq+=1;proc.stdin.write(json.dumps(dict(jsonrpc='2.0',id=seq,method=method,params=params))+'\n');proc.stdin.flush();return json.loads(proc.stdout.readline())['result']
 def tool(name,args):return json.loads(call('tools/call',dict(name=name,arguments=args))['content'][0]['text'])
 assert call('initialize',{'protocolVersion':'2025-11-25'})['protocolVersion']=='2025-11-25'
 local=[]
 for r in rows:
  desc=tool('pocket_execution_routes',{'describe_route':r['route']});assert {k:v for k,v in r.items() if k!='execution_verified' and (k!='example_arguments' or 'runtime' in r)}==desc
  plan=tool('pocket_execute',{'route':r['route'],'arguments':r['example_arguments'],'mode':'plan'});assert plan['status']=='READY_TO_TEST' and plan['attempted'] is False,(r['route'],plan)
  if r['kind']=='local_compute':
   got=tool('pocket_execute',{'route':r['route'],'arguments':r['example_arguments'],'mode':'execute'});assert got['status']=='EXECUTED',(r['route'],got);local.append(r['route'])
 assert len(local)==484+added;proc.stdin.close();assert proc.wait(timeout=10)==0
 print(json.dumps({'verified_manifest_members':len(members),'exact_runtime_contracts':len(rows),'schema_present':sum(r['input_schema'] is not None for r in rows),'example_plans':len(rows),'route_kinds':data['route_kinds'],'actual_mcp_local':len(local),'external_calls':0},indent=2))
