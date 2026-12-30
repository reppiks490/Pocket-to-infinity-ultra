import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp)
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
 for row in (root/'SHA256SUMS.txt').read_text().splitlines():
  h,n=row.split('  ',1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 p=subprocess.Popen([sys.executable,'-I','-B',str(root/'MCPLaunch.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
 try:
  def rpc(method,params):
   p.stdin.write(json.dumps(dict(id=1,jsonrpc='2.0',method=method,params=params))+'\n');p.stdin.flush();return json.loads(p.stdout.readline())['result']
  assert rpc('initialize',{'protocolVersion':'2025-11-25'})['protocolVersion']=='2025-11-25'
  cases=json.load(open('execution-bridge/p10w8-cases.json'))
  for route in sorted({c['route'] for c in cases['positive']}):
   c=next(x for x in reversed(cases['positive']) if x['route']==route)
   r=json.loads(rpc('tools/call',{'name':'pocket_execute','arguments':{'route':route,'arguments':c['args'],'mode':'execute'}})['content'][0]['text'])
   assert r['status']=='EXECUTED' and r['result']==c['expected'],route
   c=next(x for x in cases['negative'] if x['route']==route)
   r=json.loads(rpc('tools/call',{'name':'pocket_execute','arguments':{'route':route,'arguments':c['args'],'mode':'execute'}})['content'][0]['text'])
   assert r['status']=='REFUSED' and r['attempted'] is False,route
  p.stdin.close();assert p.wait(timeout=5)==0
 finally:
  if p.poll() is None:p.terminate();p.wait(timeout=5)
print('Clean portable CRC/manifest, initialize, 4 exact executions and 4 refusals PASS')
