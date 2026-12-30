import base64,hashlib,json,pathlib,subprocess,sys,zipfile,tempfile,runpy
t=runpy.run_path('scripts/check-p03-site-artifacts.py');e=t['Executor']();pos=t['POS'];bad=t['BAD']
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/'Pocket Ω';p.mkdir()
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(p)
 members=(p/'SHA256SUMS.txt').read_text().splitlines()
 for line in members:
  h,n=line.split('  ',1);assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h
 q=subprocess.Popen([sys.executable,'-I','-B',str(p/'MCPLaunch.py')],cwd=p,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);i=0
 def call(name,args):
  global i;i+=1;q.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':name,'arguments':args}})+'\n');q.stdin.flush();return json.loads(json.loads(q.stdout.readline())['result']['content'][0]['text'])
 try:
  for r,a in pos:
   v=call('pocket_execute',{'route':r,'arguments':a,'mode':'execute'});assert v['status']=='EXECUTED' and v['result']==e.run(r,a,'execute')['result'];t['inspect'](r,v['result'],a)
  for r,a in bad:
   v=call('pocket_execute',{'route':r,'arguments':a,'mode':'execute'});assert v['status']=='REFUSED' and not v['attempted']
  print(json.dumps({'verified_members':len(members),'actual_mcp_positive':len(pos),'negative_refusals':len(bad),'artifact_bytes_identical':True}))
 finally:q.stdin.close();q.wait(timeout=10)
