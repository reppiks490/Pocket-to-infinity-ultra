"""Actual packaged evidence_stdio + direct pinned replay, no physical network."""
import zipfile,tempfile,pathlib,subprocess,json,sys,hashlib
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp)
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
 for line in (root/'SHA256SUMS.txt').read_text().splitlines():
  h,n=line.split('  ',1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 bridge=root/'source/execution-bridge';catalog=root/'source/remote-registry.json.gz';page=root/'Pocket-Galaxy.html';ledger=root/'evidence-local.json'
 request={'id':1,'jsonrpc':'2.0','method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'pocket.overview','arguments':{},'mode':'execute'}}}
 cmd=[sys.executable,'-B',str(bridge/'evidence_stdio.py'),'--evidence-log',str(ledger),'--bundled-catalog',str(catalog)]
 p=subprocess.run(cmd,input=(json.dumps(request)+'\n').encode(),capture_output=True,timeout=40)
 assert p.returncode==0,p.stderr.decode()[-2000:]
 raw=json.loads(json.loads(p.stdout)['result']['content'][0]['text']);assert raw['status']=='EXECUTED' and raw['evidence_status']=='RECORDED',raw
 assert raw['route_kind']=='local_compute' and raw['result']['live_provider_calls'] is False,raw
 m=json.loads(ledger.read_text());head=raw['evidence_head_sha256'];assert m['runtime']['files']['catalog/Pocket-Galaxy.html']==hashlib.sha256(page.read_bytes()).hexdigest()
 result=root/'result.json';result.write_text(json.dumps(raw['result']))
 rpt=subprocess.run([sys.executable,'-B',str(bridge/'evidence_manifest.py'),'replay',str(ledger),'--expected-head',head,'--request-id',raw['request_id'],'--result-json',str(result)],capture_output=True,check=True,timeout=25)
 out=json.loads(rpt.stdout);assert out['hash_matches'] and not out['provider_reexecuted'] and not out['authenticity_proven'],out
 print(json.dumps({'actual_portable':True,'catalog_page_sha256':m['runtime']['files']['catalog/Pocket-Galaxy.html'],'catalog_stub_sha256':m['runtime']['files']['catalog/remote-registry.json.gz'],'receipt_head':head,'result_sha256':raw['result_sha256'],'result_replay':out,'public_provider_calls':False}))
