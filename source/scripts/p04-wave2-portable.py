import json, pathlib, subprocess, sys, tempfile, zipfile, hashlib
root=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 with zipfile.ZipFile(root/'build-galaxy/pocket.zip') as z:
  assert z.testzip() is None
  z.extractall(p)
 cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
 calls=[]
 def add(name,args):
  calls.append({'jsonrpc':'2.0','id':len(calls)+1,'method':'tools/call','params':{'name':name,'arguments':args}})
 for c in cases:
  add('pocket_execution_routes',{'describe_route':c['route']})
  add('pocket_execute',{'route':c['route'],'arguments':c['args'],'mode':'execute'})
  add('pocket_execute',{'route':c['route'],'arguments':c['invalid'],'mode':'execute'})
 proc=subprocess.run([sys.executable,str(p/'source/execution-bridge/mcp_stdio.py'),'--bundled-catalog',str(p/'source/remote-registry.json.gz')],cwd=p,input='\n'.join(map(json.dumps,calls))+'\n',capture_output=True,text=True,timeout=60,check=True)
 replies=[json.loads(json.loads(line)['result']['content'][0]['text']) for line in proc.stdout.splitlines()]
 assert len(replies)==len(calls)
 for i,c in enumerate(cases):
  a,b,e=replies[3*i:3*i+3]
  assert a.get('input_schema') or a.get('schema') or a.get('route'),a
  assert b['status']=='EXECUTED' and e['status']=='REFUSED',(b,e)
 print('Clean archive portable STDIO: 10 route descriptions + 10 executions + 10 refusals PASS')
