import pathlib, tempfile, zipfile, subprocess, sys, json, gzip, hashlib
root=pathlib.Path(__file__).resolve().parents[1]
ob=json.loads((root/'p07-wave2-host-observed.json').read_text())
sys.path.insert(0,str(root/'execution-bridge'))
from host_negotiation import reconcile,declaration_sha256
with gzip.open(root/'remote-registry.json.gz','rt') as f: historical=json.load(f)['actions']
r=reconcile(historical,[{'name':ob['name'],'declaration':ob['declaration']}])
actual=[x for x in r['records'] if x['name']==ob['name']]
assert len(actual)==1
print('Actual historical/current comparator:',actual[0]['status'], 'historical',actual[0]['historical_declaration_sha256'],'current',actual[0]['live_declaration_sha256'])
assert not actual[0]['execution_authorized'] and not actual[0]['public_fallback_exact_equivalent']
assert ob['projection']['visibility']=='public' and not ob['isError']
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 with zipfile.ZipFile(root/'build-galaxy/pocket.zip') as z:
  assert z.testzip() is None
  assert 'source/execution-bridge/host_registration.py' in z.namelist()
  z.extractall(p)
 # Test module source from clean portable archive; test script deliberately supplied
 # separately so no packaging assumption about test files.
 t=p/'source/execution-bridge/test_host_registration.py'
 t.write_bytes((root/'execution-bridge/test_host_registration.py').read_bytes())
 q=subprocess.run([sys.executable,'-m','unittest','test_host_registration','-q'],cwd=t.parent,capture_output=True,text=True,timeout=30,check=True)
 print(q.stderr.strip())
 # A normal portable MCP list must not expose the operator-only connection broker.
 req={'jsonrpc':'2.0','id':1,'method':'tools/list'}
 q=subprocess.run([sys.executable,str(t.parent/'mcp_stdio.py'),'--bundled-catalog',str(p/'source/remote-registry.json.gz')],cwd=p,input=json.dumps(req)+'\n',capture_output=True,text=True,timeout=30,check=True)
 names=[x['name'] for x in json.loads(q.stdout)['result']['tools']]
 assert set(names)=={'pocket_execution_routes','pocket_execute'}
 print('Clean portable: host registration tests and no new remotely exposed tools PASS')
