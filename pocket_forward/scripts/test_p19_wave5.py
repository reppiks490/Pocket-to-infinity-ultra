"""Portable locale and launcher regression on Linux. Windows encodings simulated, not native."""
import hashlib,http.client,json,os,pathlib,select,signal,subprocess,sys,tempfile,zipfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class PortableLocale(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='Pocket locale fixture ');self.base=pathlib.Path(self.t.name);self.root=self.base/'Pocket (Ω) & Spaces';self.root.mkdir()
  with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:self.assertIsNone(z.testzip());z.extractall(self.root)
  self.pin=hashlib.sha256((self.root/'SHA256SUMS.txt').read_bytes()).hexdigest()
 def tearDown(self):self.t.cleanup()
 def rpc(self,argv,encoding):
  text='München Ω 漢字 🐸'
  requests=[{'jsonrpc':'2.0','id':'Ω','method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':'漢字','method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'text.lines','arguments':{'text':text,'start':1,'limit':1},'mode':'execute'}}}]
  env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL') if k in os.environ};env['PYTHONIOENCODING']=encoding+':strict';env['PYTHONUTF8']='0'
  p=subprocess.run([sys.executable,*argv],cwd=self.base,env=env,input=('\n'.join(json.dumps(r,ensure_ascii=False) for r in requests)+'\n').encode('utf-8'),capture_output=True,timeout=25)
  self.assertEqual(p.returncode,0,p.stderr.decode('ascii','replace'));res=[json.loads(x) for x in p.stdout.decode('utf8','strict').splitlines()];self.assertEqual([r['id'] for r in res],['Ω','漢字'])
  v=json.loads(res[1]['result']['content'][0]['text']);self.assertEqual(v['status'],'EXECUTED');self.assertEqual(v['result']['lines'],[text])
  self.assertEqual(hashlib.sha256((self.root/'SHA256SUMS.txt').read_bytes()).hexdigest(),self.pin)
  self.assertFalse(list(self.root.rglob('__pycache__')))
 def test_direct_manifest_ascii_and_cp1252(self):
  for encoding in ('ascii','cp1252'):
   with self.subTest(encoding=encoding):self.rpc([str(self.root/'source/execution-bridge/mcp_stdio.py'),'--bundled-catalog',str(self.root/'source/remote-registry.json.gz')],encoding)
 def test_wrapper_ascii_and_cp1252(self):
  for encoding in ('ascii','cp1252'):
   with self.subTest(encoding=encoding):self.rpc([str(self.root/'MCPLaunch.py')],encoding)
 def test_shell_forwards_no_browser(self):
  # Fake interpreter records arguments only; never opens a real browser.
  if os.name!='posix':self.skipTest('POSIX shell test')
  fake=self.base/'bin';fake.mkdir();p=fake/'python3';p.write_text('#!/bin/sh\nprintf "%s\n" "$@"\n');p.chmod(0o755)
  env={**os.environ,'PATH':str(fake)+os.pathsep+os.environ['PATH']}
  r=subprocess.run(['sh',str(self.root/'Launch.command'),'--no-browser'],env=env,cwd=self.base,capture_output=True,text=True,timeout=5)
  self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout.splitlines(),['-I','-B','./Launch.py','--no-browser'])
 def test_actual_shell_no_browser(self):
  if os.name!='posix':self.skipTest('POSIX shell test')
  p=subprocess.Popen(['sh',str(self.root/'Launch.command'),'--no-browser'],cwd=self.base,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   ready,_,_=select.select([p.stdout],[],[],10);self.assertTrue(ready,'launcher did not report startup')
   line=p.stdout.readline();self.assertIn('http://127.0.0.1:',line);port=int(line.split(':')[-1].strip().rstrip('/'))
   c=http.client.HTTPConnection('127.0.0.1',port,timeout=5);c.request('GET','/');r=c.getresponse();self.assertEqual(r.status,200);self.assertIn(b'Pocket',r.read());c.close()
  finally:
   if p.poll() is None:p.send_signal(signal.SIGINT);p.wait(timeout=10)
   p.stdout.close();p.stderr.close()
  self.assertEqual(p.returncode,0);self.assertFalse(list(self.root.rglob('__pycache__')))
  p=subprocess.run([sys.executable,'-I','-B',str(self.root/'Verify.py'),'--root',str(self.root),'--expected-manifest-sha256',self.pin],cwd=self.base,text=True,capture_output=True,timeout=20)
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
