"""Clean portable host-config preserves explicitly selected Python environment; Linux proof only."""
import hashlib,json,os,pathlib,subprocess,sys,tempfile,venv,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='Pocket selected interpreter ') as d:
  base=pathlib.Path(d);root=base/'Pocket (Ω) & Spaces';root.mkdir();envroot=base/'Selected Python'
  # Standard library disposable interpreter environment; no pip or third-party installs.
  venv.EnvBuilder(with_pip=False,symlinks=(os.name!='nt')).create(envroot)
  python=envroot/('Scripts/python.exe' if os.name=='nt' else 'bin/python');assert python.is_file()
  with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
  pin=hashlib.sha256((root/'SHA256SUMS.txt').read_bytes()).hexdigest();cwd=base/'Unrelated cwd';cwd.mkdir()
  env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL') if k in os.environ}
  def run(argv,**kw):return subprocess.run(argv,cwd=cwd,env=env,text=True,capture_output=True,check=True,timeout=20,**kw)
  identity=json.loads(run([str(python),'-I','-B','-c','import sys,json; print(json.dumps({"executable":sys.executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix}))']).stdout);assert identity['prefix']!=identity['base_prefix']
  cfg=json.loads(run([str(python),'-I','-B',str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',pin,'--host-config']).stdout)['mcpServers']['pocket-execution']
  observed=json.loads(run([cfg['command'],'-I','-B','-c','import sys,json; print(json.dumps({"executable":sys.executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix}))']).stdout)
  assert observed==identity, f'Host configuration lost selected Python environment: {identity!r} vs {observed!r}'
  assert cfg['args']==['-I','-B',str(root/'MCPLaunch.py')]
  req=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'math.summary','arguments':{'values':[2,4,6]},'mode':'execute'}}}]
  reply=[json.loads(x) for x in run([cfg['command'],*cfg['args']],input='\n'.join(map(json.dumps,req))+'\n').stdout.splitlines()];assert reply[0]['result']['protocolVersion']=='2025-11-25';r=json.loads(reply[1]['result']['content'][0]['text']);assert r['status']=='EXECUTED' and r['result']['mean']==4
  assert json.loads(run([str(python),'-I','-B',str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',pin]).stdout)['status']=='INTEGRITY_VERIFIED';assert not list(root.rglob('__pycache__'))
  # Positive control: symlink-resolved base binary loses venv prefix on POSIX.
  resolution_changed=str(pathlib.Path(identity['executable']).resolve())!=identity['executable']
  if resolution_changed:
   bad=json.loads(run([str(pathlib.Path(identity['executable']).resolve()),'-I','-B','-c','import sys,json;print(json.dumps({"prefix":sys.prefix}))']).stdout);assert bad['prefix']!=identity['prefix']
  print(json.dumps({'selected_interpreter_preserved':True,'resolved_interpreter_would_change':resolution_changed,'actual_mcp_summary':r['result']['mean'],'result_sha256':r['result_sha256'],'clean_manifest_preserved':True,'no_pip':True,'platform':sys.platform,'host_registered':False},indent=2))
if __name__=='__main__':main()
