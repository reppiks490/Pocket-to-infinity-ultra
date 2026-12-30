"""Actual clean package launcher regression; Linux subprocess test only."""
import hashlib,http.client,json,os,pathlib,subprocess,sys,tempfile,zipfile,signal,select
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='Pocket launcher fixture ') as d:
  base=pathlib.Path(d);root=base/'Pocket (Ω) & Spaces';root.mkdir();cwd=base/'unrelated cwd';cwd.mkdir()
  with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
  pin=hashlib.sha256((root/'SHA256SUMS.txt').read_bytes()).hexdigest()
  env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL') if k in os.environ}
  def verify():
   p=subprocess.run([sys.executable,'-I','-B',str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',pin],cwd=cwd,env=env,text=True,capture_output=True,timeout=20)
   assert p.returncode==0,p.stdout+p.stderr;assert json.loads(p.stdout)['status']=='INTEGRITY_VERIFIED'
   assert not list(root.rglob('__pycache__'))
  def mcp(args):
   req=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'math.summary','arguments':{'values':[1,2,6]},'mode':'execute'}}}]
   p=subprocess.run([sys.executable,*args],cwd=cwd,env=env,input='\n'.join(map(json.dumps,req))+'\n',text=True,capture_output=True,timeout=20,check=True)
   reply=[json.loads(x) for x in p.stdout.splitlines()];assert reply[0]['result']['protocolVersion']=='2025-11-25'
   r=json.loads(reply[1]['result']['content'][0]['text']);assert r['status']=='EXECUTED' and r['result']['mean']==3
  verify();mcp([str(root/'MCPLaunch.py')]);verify()
  mcp([str(root/'source/execution-bridge/mcp_stdio.py'),'--bundled-catalog',str(root/'source/remote-registry.json.gz')]);verify()
  p=subprocess.run([sys.executable,str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',pin,'--desktop-smoke'],cwd=cwd,env=env,text=True,capture_output=True,timeout=40)
  assert p.returncode==0,p.stdout+p.stderr;assert json.loads(p.stdout)['desktop_smoke']=='PASSED';verify()
  p=subprocess.Popen([sys.executable,str(root/'Launch.py'),'--no-browser'],cwd=cwd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   ready,_,_=select.select([p.stdout],[],[],10);assert ready,'Launcher did not announce startup'
   line=p.stdout.readline();assert 'http://127.0.0.1:' in line,line
   port=int(line.split(':')[-1].strip().rstrip('/'));c=http.client.HTTPConnection('127.0.0.1',port,timeout=5);c.request('GET','/');r=c.getresponse();assert r.status==200 and b'Pocket' in r.read();c.close()
  finally:
   if p.poll() is None:p.send_signal(signal.SIGINT);p.wait(timeout=10)
  assert p.returncode==0;verify()
 print('Actual clean launcher tests PASS: two MCP starts, verifier desktop smoke, no-browser loopback desktop; no package pycache; unrelated cwd, Unicode path, exact manifest before/after')
if __name__=='__main__':main()
