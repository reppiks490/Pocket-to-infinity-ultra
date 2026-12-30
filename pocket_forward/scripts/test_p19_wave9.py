"""Actual manifest argv isolation; inert ambient startup fixture, no host registration."""
import hashlib,json,os,pathlib,subprocess,sys,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='Pocket manifest fixture ') as d:
  base=pathlib.Path(d);root=base/'Pocket (Ω) & Spaces';root.mkdir();ambient=base/'ambient';ambient.mkdir();marker=base/'ambient-loaded'
  (ambient/'sitecustomize.py').write_text('from pathlib import Path\nPath('+repr(str(marker))+').write_text("unexpected startup import")\n')
  with zipfile.ZipFile(ROOT/'build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
  mf=root/'SHA256SUMS.txt';pin=hashlib.sha256(mf.read_bytes()).hexdigest();manifest=json.loads((root/'mcp.json').read_text())['mcpServers']['pocket-execution'];expand=lambda x:x.replace('${PLUGIN_ROOT}',str(root));assert manifest['command']=='python';argv=[sys.executable,*map(expand,manifest['args'])];cwd=expand(manifest['cwd'])
  req=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'math.summary','arguments':{'values':[1,2,6]},'mode':'execute'}}}]
  env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL') if k in os.environ};env['PYTHONPATH']=str(ambient)
  p=subprocess.run(argv,cwd=cwd,env=env,input='\n'.join(map(json.dumps,req))+'\n',text=True,capture_output=True,timeout=20,check=True);reply=[json.loads(x) for x in p.stdout.splitlines()];assert reply[0]['result']['protocolVersion']=='2025-11-25';r=json.loads(reply[1]['result']['content'][0]['text']);assert r['status']=='EXECUTED' and r['result']['mean']==3
  assert not marker.exists(),'Ambient Python startup hook executed by declared MCP manifest';assert not list(root.rglob('__pycache__'))
  v=subprocess.run([sys.executable,'-I','-B',str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',pin],env=env,cwd=base,text=True,capture_output=True,check=True,timeout=20);assert json.loads(v.stdout)['status']=='INTEGRITY_VERIFIED';assert not marker.exists()
  # Legacy launch args fail even after an attacker recomputes the self-manifest; no authenticity claim.
  bad=json.loads((root/'mcp.json').read_text());bad['mcpServers']['pocket-execution']['args']=['${PLUGIN_ROOT}/source/execution-bridge/mcp_stdio.py','--bundled-catalog','${PLUGIN_ROOT}/source/remote-registry.json.gz'];(root/'mcp.json').write_text(json.dumps(bad));mf.write_text(''.join((hashlib.sha256((root/'mcp.json').read_bytes()).hexdigest()+'  mcp.json' if row.endswith('  mcp.json') else row)+'\n' for row in mf.read_text().splitlines()));badpin=hashlib.sha256(mf.read_bytes()).hexdigest();v=subprocess.run([sys.executable,'-I','-B',str(root/'Verify.py'),'--root',str(root),'--expected-manifest-sha256',badpin],env=env,cwd=base,text=True,capture_output=True,timeout=20);assert v.returncode!=0 and json.loads(v.stdout)['status']=='REFUSED' and 'Unexpected MCP command' in json.loads(v.stdout)['detail']
  subprocess.run([sys.executable,'-c','pass'],env=env,cwd=base,check=True,timeout=10);assert marker.read_text()=='unexpected startup import'
  print(json.dumps({'declared_manifest_mcp_actual':'PASS','ambient_hook_isolated':True,'positive_control_loaded':True,'manifest_unchanged_after_mcp':True,'legacy_manifest_refused':True,'platform':sys.platform,'host_registered':False,'result_sha256':r['result_sha256']},indent=2))
if __name__=='__main__':main()
