import unittest,subprocess,sys,json
from pathlib import Path
from offline_catalog import Catalog
from pocket_executor import Executor
class OfflineCatalogTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.path=Path(__file__).resolve().parent.parent/"remote-registry.json.gz";cls.cat=Catalog(cls.path)
 def test_counts(self):
  self.assertEqual(self.cat.counts,{"tool":3484,"skill":3334,"repository":153,"plugin":400,"mcp":38,"ecosystem":82,"model":16,"space":0,"dataset":0,"workflow":7,"adapter":89,"recipe":1,"frontier":68,"plugin_lead":654})
 def test_local_routes_without_network(self):
  e=Executor(lambda *a: self.fail("unexpected network"));e.routes.update(self.cat.routes())
  self.assertEqual(e.run("pocket.overview",{},"execute")["result"]["counts"]["tool"],3484)
  r=e.run("pocket.get",{"kind":"tool","query":"mcp__codex_apps__github_fetch"},"execute")
  self.assertEqual(r["status"],"EXECUTED");self.assertEqual(r["result"]["records"][0]["name"],"mcp__codex_apps__github_fetch")
 def test_real_process(self):
  args={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"pocket.overview","arguments":{},"mode":"execute"}}}
  p=subprocess.run([sys.executable,"mcp_stdio.py","--bundled-catalog",str(self.path)],input=json.dumps(args)+"\n",text=True,capture_output=True,check=True,timeout=20)
  r=json.loads(json.loads(p.stdout)["result"]["content"][0]["text"]);self.assertEqual(r["result"]["counts"]["skill"],3334)
