import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1];pins=json.loads((ROOT/'worker/upstream-pins.json').read_text());examples=json.loads((ROOT/'galaxy/examples.json').read_text())
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(p)
 members=(p/'SHA256SUMS.txt').read_text().splitlines()
 for line in members:
  h,n=line.split('  ',1);assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h
 proc=subprocess.Popen([sys.executable,'-I','-B',str(p/'MCPLaunch.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def call(method,params):
  proc.stdin.write(json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params))+'\n');proc.stdin.flush();return json.loads(proc.stdout.readline())['result']
 def tool(n,args):return json.loads(call('tools/call',{'name':n,'arguments':args})['content'][0]['text'])
 assert call('initialize',{'protocolVersion':'2025-11-25'})['protocolVersion']=='2025-11-25';count=0
 for route,pin in pins.items():
  if 'publicInputSchema' not in pin:continue
  x=tool('pocket_execution_routes',{'describe_route':route});assert x['input_schema']==pin['publicInputSchema'] and x['input_schema']!=pin['schema']
  r=tool('pocket_execute',{'route':route,'arguments':examples[route],'mode':'plan'});assert r['status']=='READY_TO_TEST' and r['attempted'] is False
  count+=1
 proc.stdin.close();assert proc.wait(timeout=5)==0
 print(json.dumps({'verified_members':len(members),'actual_portable_contracts':count,'no_dispatch_plans':count},indent=2))
