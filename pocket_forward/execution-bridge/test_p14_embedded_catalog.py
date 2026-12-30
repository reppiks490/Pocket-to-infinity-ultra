"""Exact ordinary bundled-catalog read lineage and fingerprint, no provider."""
import gzip,json,tempfile,unittest,subprocess,sys,hashlib
from pathlib import Path
from evidence_manifest import runtime_identity,Refused,EvidenceLedger,read_json,replay_result,verify_manifest
from offline_catalog import Catalog
from pocket_executor import Executor
GROUPS=['recipe','tool','skill','repository','plugin','mcp','ecosystem','model','space','dataset','workflow','adapter','frontier','plugin_lead']
class CatalogEvidence(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.src=self.root/'source';self.src.mkdir()
  self.stub=self.src/'remote-registry.json.gz';self.html=self.root/'Pocket-Galaxy.html'
  self.stub.write_bytes(gzip.compress(json.dumps({'name':'Fixture','version':'1','embedded_galaxy_index':True}).encode(),mtime=0))
  self.runtime=Path(__file__).parent;self.page('First')
 def tearDown(self):self.t.cleanup()
 def page(self,text):
  index={'fields':['kind','name','title','optional_trailing_field'],'rows':[['tool','ordinary',text]],'counts':{k:int(k=='tool') for k in GROUPS}}
  self.html.write_text('<html><script id="snapshot" type="application/json">'+json.dumps(index)+'</script></html>',encoding='utf8')
 def local(self):
  e=Executor(lambda *a:self.fail('network'));e.routes.update(Catalog(self.stub).routes())
  return e.run('pocket.get',{'kind':'tool','query':'ordinary'},'execute')
 def test_actual_changed_result_changes_identity(self):
  before=runtime_identity(self.runtime,self.stub);r1=self.local();self.assertEqual(r1['status'],'EXECUTED');self.assertEqual(r1['result']['records'][0]['record']['title'],'First')
  ledger=EvidenceLedger(self.root/'ledger.json',before);h=ledger.append(r1,'runtime');self.page('Second')
  after=runtime_identity(self.runtime,self.stub);r2=self.local();self.assertEqual(r2['result']['records'][0]['record']['title'],'Second')
  self.assertNotEqual(r1['result_sha256'],r2['result_sha256']);self.assertTrue(before!=after,'Different consumed catalog bytes must change runtime identity')
  self.assertIn('catalog/Pocket-Galaxy.html',before['files']);self.assertNotEqual(before['files']['catalog/Pocket-Galaxy.html'],after['files']['catalog/Pocket-Galaxy.html'])
  self.assertEqual(before['files']['catalog/remote-registry.json.gz'],after['files']['catalog/remote-registry.json.gz'])
  with self.assertRaises(Refused):EvidenceLedger(self.root/'ledger.json',after).read(h)
  self.assertFalse(verify_manifest(ledger.export(h),h)['authenticity_proven'])
 def test_missing_or_malformed_html_refused_and_standalone_unchanged(self):
  for raw in (b'<html></html>',b'<script id="snapshot" type="application/json">{broken}</script>',b'<script id="snapshot" type="application/json">[]</script>',b'<script id="snapshot" type="application/json">{"fields":["kind"],"rows":[],"counts":{}}</script>'):
   self.html.write_bytes(raw)
   with self.subTest(raw=raw),self.assertRaises(Refused):runtime_identity(self.runtime,self.stub)
  self.html.unlink()
  with self.assertRaises(Refused):runtime_identity(self.runtime,self.stub)
  self.stub.write_bytes(gzip.compress(json.dumps({'name':'Standalone','version':'1','actions':[]}).encode(),mtime=0))
  r=runtime_identity(self.runtime,self.stub);self.assertNotIn('catalog/Pocket-Galaxy.html',r['files'])
 def test_actual_stdio_pinned_replay(self):
  req={'id':1,'jsonrpc':'2.0','method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'pocket.get','arguments':{'kind':'tool','query':'ordinary'},'mode':'execute'}}}
  ledger=self.root/'stdio.json';script=self.runtime/'evidence_stdio.py'
  p=subprocess.run([sys.executable,'-B',str(script),'--evidence-log',str(ledger),'--bundled-catalog',str(self.stub)],input=(json.dumps(req)+'\n').encode(),capture_output=True,check=True,timeout=15)
  raw=json.loads(json.loads(p.stdout)['result']['content'][0]['text']);self.assertEqual(raw['status'],'EXECUTED');self.assertEqual(raw['evidence_status'],'RECORDED')
  m=read_json(ledger);h=raw['evidence_head_sha256'];self.assertIn('catalog/Pocket-Galaxy.html',m['runtime']['files']);self.assertEqual(m['runtime']['files']['catalog/Pocket-Galaxy.html'],hashlib.sha256(self.html.read_bytes()).hexdigest())
  self.assertTrue(replay_result(m,h,raw['request_id'],raw['result'])['hash_matches'])
  self.page('Second');p=subprocess.run([sys.executable,'-B',str(script),'--evidence-log',str(ledger),'--expected-head',h,'--bundled-catalog',str(self.stub)],input=(json.dumps(req)+'\n').encode(),capture_output=True,timeout=15)
  self.assertNotEqual(p.returncode,0);self.assertEqual(p.stdout,b'');self.assertEqual(read_json(ledger)['head'],h)
if __name__=='__main__':unittest.main()
