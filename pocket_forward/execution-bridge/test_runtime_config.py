import tempfile,json,sys,unittest
from pathlib import Path
from runtime_config import Runtime
from pocket_executor import Refused,digest
from pocket_public_provider import SCHEMAS
from mcp_stdio_client import StdioTransport
from mcp_http import MCPClient

ROOT=Path(__file__).resolve().parent
def config(grants=()):
    return {"providers":[{"id":"public_backend","transport":"stdio","argv":[sys.executable,str(ROOT/"pocket_public_provider.py")],"cwd":str(ROOT),"grants":list(grants)}]}
def grant(n):
    return {"route":"public_backend."+n,"tool_name":n,"schema_sha256":digest(SCHEMAS[n][1]),"free_read_only_verified":True}
class TestRuntime(unittest.TestCase):
    def test_requires_operator_opt_in(self):
        with self.assertRaises(Refused):Runtime(config())
    def test_discover_no_automatic_grants(self):
        rt=Runtime(config(),allow_local_exec=True)
        try:
            self.assertEqual(len(rt.proposals),10)
            self.assertTrue(all(x["state"]=="NEEDS_OWNER_REVIEW" for x in rt.proposals))
            self.assertEqual(rt.executor.run("public_backend.math_summary",{"values":[1,2]},"execute")["status"],"UNBOUND")
        finally:rt.close()
    def test_real_process_direct_computation(self):
        rt=Runtime(config([grant("math_summary")]),allow_local_exec=True)
        try:
            r=rt.executor.run("public_backend.math_summary",{"values":[2,4,6]},"execute")
            self.assertEqual(r["status"],"EXECUTED")
            inner=r["result"]["structuredContent"]
            self.assertEqual(inner["status"],"EXECUTED");self.assertEqual(inner["result"]["mean"],4)
            self.assertEqual(inner["result_sha256"],digest(inner["result"]))
        finally:rt.close()
    def test_missing_schema_refused(self):
        g=grant("math_summary");g["schema_sha256"]="not-the-schema"
        with self.assertRaises(Refused):Runtime(config([g]),allow_local_exec=True)
    def test_no_unreviewed_grant(self):
        g=grant("math_summary");g["free_read_only_verified"]=False
        with self.assertRaises(Refused):Runtime(config([g]),allow_local_exec=True)
    def test_configured_parent_stdio_chain(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/"op.json";f.write_text(json.dumps(config([grant("math_summary")])))
            t=StdioTransport([sys.executable,str(ROOT/"mcp_stdio.py"),"--config",str(f),"--allow-local-exec"],str(ROOT))
            try:
                c=MCPClient(t);c.initialize();r=c.call_tool("pocket_execute",{"route":"public_backend.math_summary","arguments":{"values":[10,20]},"mode":"execute"})
                outer=json.loads(r["content"][0]["text"])
                self.assertEqual(outer["result"]["structuredContent"]["result"]["mean"],15)
            finally:t.close()
if __name__=="__main__":unittest.main()
